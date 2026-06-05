from kubernetes import client, watch, config
import joblib
import os
import pandas as pd
import copy
from flask import Flask, request, jsonify
import time

try:
    config.load_incluster_config()
except config.ConfigException:
    config.load_kube_config()

v1 = client.CoreV1Api()
nameSpace = "ai-edited-pod"

exigence_list = {
    "general_purpose": 1,
    "memory_optimized": 2,
    "compute_optimized": 2,
    "hpc": 3
}

ressources = {
    "general_purpose": {"cpu": 1, "memory": 4},
    "memory_optimized": {"cpu": 3, "memory": 34},
    "compute_optimized": {"cpu": 19, "memory": 12},
    "hpc": {"cpu": 19, "memory": 34},
}

model_path = os.getenv("model_path", "app/models/random_forest_model.joblib")
random_forest_model = joblib.load(model_path)


def cpu_v(cpu):
    cpu = str(cpu).strip()
    if cpu.endswith("vCPU"):
        cpu = cpu[:-4].strip()
    if cpu.endswith("m"):
        return float(cpu[:-1]) / 1000
    return float(cpu)


def mem_gi(memory):
    memory = str(memory).strip()
    units = {
        "Ki": 1 / (1024 * 1024),
        "Mi": 1 / 1024,
        "Gi": 1
    }
    for unit, i in units.items():
        if memory.endswith(unit):
            return float(memory[:-2]) * i
    return float(memory)


def availble_ressources(allocatable_cpu, allocatable_mem, node_name, reserved_cpu, reserved_mem):
    pods = v1.list_namespaced_pod(namespace=nameSpace, field_selector=f"spec.nodeName={node_name}").items
    used_cpu = 0
    used_mem = 0
    for pod in pods:
        container = pod.spec.containers[0]
        req = getattr(container, "resources", None)
        if req and req.requests:
            used_cpu += cpu_v(req.requests.get("cpu", "0"))
            used_mem += mem_gi(req.requests.get("memory", "0"))
    available_cpu = allocatable_cpu - reserved_cpu - used_cpu
    available_mem = allocatable_mem - reserved_mem - used_mem
    return available_cpu, available_mem


def valid_nodes(workload):
    cpu_size_container, mem_size_container = ressources[workload]["cpu"], ressources[workload]["memory"]
    valid_list = []

    for node in v1.list_node().items:
        labels = node.metadata.labels or {}
        node_name = node.metadata.name
        if labels.get("workload") == workload or "node-role.kubernetes.io/control-plane" in labels or "control-plane" in node_name:
            continue

        allocatable_cpu = cpu_v(node.status.allocatable["cpu"])
        allocatable_mem = mem_gi(node.status.allocatable["memory"])
        annotations = node.metadata.annotations or {}
        reserved_cpu = cpu_v(annotations.get("reserved_cpu", "0"))
        reserved_mem = mem_gi(annotations.get("reserved_mem", "0"))

        cpu_available_machine, mem_available_machine = availble_ressources(
            allocatable_cpu, allocatable_mem, node_name, reserved_cpu, reserved_mem)

        exigence = exigence_list[workload]
        features = pd.DataFrame([{
            "categorie": workload,
            "cpu_availble_machine": cpu_available_machine,
            "mem_availble_machine": mem_available_machine,
            "cpu_size_container": cpu_size_container,
            "mem_size_container": mem_size_container,
            "exigence": exigence
        }])


        prediction = random_forest_model.predict(features)[0]

        if prediction == 1:
            valid_list.append(node_name)


    return valid_list


def pending_reason(pod):
    if pod.status and pod.status.conditions:
        for condition in pod.status.conditions:
            if condition.type == "PodScheduled" and condition.status == "False":
                return condition.message
    return None


def ai_edited_pod(pod, nodes):
    new_pod = copy.deepcopy(pod)

    meta = new_pod.metadata
    for attr in [
        "uid", "resource_version", "self_link",
        "creation_timestamp", "managed_fields", "generation",
        "finalizers", "owner_references", "deletion_timestamp"
    ]:
        setattr(meta, attr, None)

    new_pod.status = None
    new_pod.spec.node_name = None

    meta.labels = meta.labels or {}
    meta.labels["ai_edited"] = "true"
    meta.namespace = "ai-edited-pod"

    meta.annotations = meta.annotations or {}
    meta.annotations.pop("kubectl.kubernetes.io/last-applied-configuration", None)

    new_term = client.V1NodeSelectorTerm(
        match_expressions=[
            client.V1NodeSelectorRequirement(
                key="kubernetes.io/hostname",
                operator="In",
                values=nodes
            )
        ]
    )
    new_pod.spec.affinity.node_affinity.required_during_scheduling_ignored_during_execution.node_selector_terms.append(new_term)

    return new_pod


def watch_pods(pod_name, workload, pod_namespace):
    t_total_start = time.perf_counter()  # MÉTRIQUE 1 : temps total
    t_insufficient = None

    w = watch.Watch()

    for event in w.stream(v1.list_namespaced_pod, namespace=pod_namespace,
                          field_selector=f"metadata.name={pod_name}", timeout_seconds=60):
        pod = event['object']
        phase = pod.status.phase

        if phase == "Running":
            w.stop()
            return

        if phase == "Pending":
            reason = pending_reason(pod)
            if reason and "Insufficient" in reason:
                t_insufficient = time.perf_counter()  # début détection Insufficient
                w.stop()
            else:
                continue

    # --- rescheduling path ---
    t_start_rf = time.perf_counter()
    nodes = valid_nodes(workload)
    t_end_rf = time.perf_counter()
    print(f"[RF_CLASSIFICATION] workload={workload} "
              f"latency={(t_end_rf - t_start_rf) * 1000:.3f}", flush=True)
    if not nodes:
        return

    original_pod = v1.read_namespaced_pod(pod_name, pod_namespace)
    edited_pod = ai_edited_pod(original_pod, nodes)
    edited_pod.metadata.namespace = nameSpace

    v1.delete_namespaced_pod(pod_name, pod_namespace)
    v1.create_namespaced_pod(nameSpace, edited_pod)
    t_recreate_end = time.perf_counter()

    # MÉTRIQUE 4 : temps de recréation en ms
    if t_insufficient is not None:
        print(f"[POD_RECREATION] pod={pod_name} workload={workload} "
              f"latency={(t_recreate_end - t_insufficient) * 1000:.3f}ms", flush=True)

    # MÉTRIQUE 1 : temps total en ms
    print(f"[TOTAL] pod={pod_name} workload={workload} "
          f"latency={(t_recreate_end - t_total_start) * 1000:.3f}ms", flush=True)


app = Flask(__name__)


@app.route("/ai", methods=["POST"])
def aihandler():
    body = request.get_json(force=True)
    pod_name = body.get("pod_name")
    workload = body.get("workload")
    pod_namespace = body.get("pod_namespace")

    if not pod_name or not workload or not pod_namespace:
        return jsonify({"error": "missing pod_name, workload or pod_namespace"}), 400

    watch_pods(pod_name, workload, pod_namespace)
    return jsonify({
        "pod": pod_name,
        "namespace": pod_namespace,
        "workload": workload,
    })


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.getenv("PORT", 8080)))