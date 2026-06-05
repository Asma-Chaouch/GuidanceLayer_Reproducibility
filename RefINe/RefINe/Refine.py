import base64
import json
import os
import logging
from flask import Flask, request, jsonify
from kubernetes import client, config
import joblib
import pandas as pd

# ---------------- LOGGING ---------------- #
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("ai-webhook")

# ---------------- K8S CONFIG ---------------- #
try:
    config.load_incluster_config()
    logger.info("Loaded in-cluster config")
except config.ConfigException:
    config.load_kube_config()
    logger.info("Loaded local kube config")

v1 = client.CoreV1Api()

# ---------------- FLASK APP ---------------- #
app = Flask(__name__)

# ---------------- MODEL LOAD ---------------- #
model_path = os.getenv("MODEL_PATH", "/app/models/random_forest_model.joblib")
random_forest_model = joblib.load(model_path)
logger.info("Model loaded successfully")

# ---------------- CONSTANTS ---------------- #
EXIGENCE = {
    "general_purpose": 1,
    "memory_optimized": 2,
    "compute_optimized": 2,
    "HPC": 3
}

RESSOURCES = {
    "general_purpose": {"cpu": 1, "memory": 4},
    "memory_optimized": {"cpu": 3, "memory": 34},
    "compute_optimized": {"cpu": 19, "memory": 12},
    "HPC": {"cpu": 19, "memory": 34}
}

# ---------------- UTILS ---------------- #

def cpu_v(cpu):
    if not cpu:
        return 0.0
    cpu = str(cpu).strip()
    if cpu.endswith("vCPU"):
        cpu = cpu[:-4].strip()
    if cpu.endswith("m"):
        return float(cpu[:-1]) / 1000
    return float(cpu)

def mem_gi(memory):
    if not memory:
        return 0.0
    memory = str(memory).strip()
    units = {
        "Ki": 1 / (1024 * 1024),
        "Mi": 1 / 1024,
        "Gi": 1
    }
    for unit, factor in units.items():
        if memory.endswith(unit):
            return float(memory[:-2]) * factor
    return float(memory)

def available_resources(node):
    node_name = node.metadata.name

    alloc_cpu = cpu_v(node.status.allocatable.get("cpu"))
    alloc_mem = mem_gi(node.status.allocatable.get("memory"))

    annotations = node.metadata.annotations or {}
    reserved_cpu = cpu_v(annotations.get("reserved_cpu", 0))
    reserved_mem = mem_gi(annotations.get("reserved_mem", 0))

    used_cpu = 0
    used_mem = 0

    pods = v1.list_pod_for_all_namespaces(
        field_selector=f"spec.nodeName={node_name}"
    ).items

    for pod in pods:
        for container in pod.spec.containers:
            req = getattr(container, "resources", None)
            if req and req.requests:
                used_cpu += cpu_v(req.requests.get("cpu"))
                used_mem += mem_gi(req.requests.get("memory"))

    return (
        alloc_cpu - reserved_cpu - used_cpu,
        alloc_mem - reserved_mem - used_mem
    )

def valid_nodes(workload):
    cpu_needed = RESSOURCES[workload]["cpu"]
    mem_needed = RESSOURCES[workload]["memory"]

    valid_list = []

    nodes = v1.list_node().items
    i=0

    for node in nodes:
        labels = node.metadata.labels or {}

        if (
            "node-role.kubernetes.io/control-plane" in labels
        ):
            continue
        i=i+1
        cpu_avail, mem_avail = available_resources(node)

        features = pd.DataFrame([{
            "categorie": workload,
            "cpu_availble_machine": cpu_avail,
            "mem_availble_machine": mem_avail,
            "cpu_size_container": cpu_needed,
            "mem_size_container": mem_needed,
            "exigence": EXIGENCE[workload]
        }])

        prediction = random_forest_model.predict(features)[0]
        print(prediction,node.metadata.name,workload,cpu_avail,mem_avail,cpu_needed,mem_needed,EXIGENCE[workload],i, flush=True)

        if prediction == 1:
            valid_list.append(node.metadata.name)

    return valid_list

# ---------------- WEBHOOK ---------------- #

@app.route("/health")
def health():
    return "OK", 200

@app.route("/mutate", methods=["POST"])
def mutate():
    try:
        request_info = request.get_json()
        uid = request_info["request"]["uid"]
        obj = request_info["request"]["object"]

        kind = obj.get("kind")
        metadata = obj.get("metadata", {})
        labels = metadata.get("labels", {})

        workload = labels.get("workload")


        if workload not in EXIGENCE:
            return admission_response(uid, False,
                "Invalid or missing workload label")

        patch = []

        if kind == "Pod":

            nodes = valid_nodes(workload)

            if not nodes:
                return admission_response(
                    uid,
                    False,
                    "No suitable nodes found by AI scheduler"
                )

            # ---------------- NODE AFFINITY PATCH ---------------- #
            patch.append({
                "op": "add",
                "path": "/spec/affinity",
                "value": {
                    "nodeAffinity": {
                        "requiredDuringSchedulingIgnoredDuringExecution": {
                            "nodeSelectorTerms": [{
                                "matchExpressions": [{
                                    "key": "kubernetes.io/hostname",
                                    "operator": "In",
                                    "values": nodes
                                }]
                            }]
                        }
                    }
                },
            })

            # ---------------- RESOURCES PATCH ---------------- #

            cpu_value = str(RESSOURCES[workload]["cpu"])
            mem_value = f'{RESSOURCES[workload]["memory"]}Gi'

            containers = obj["spec"]["containers"]

            for i in range(len(containers)):
                patch.append({
                    "op": "add",
                    "path": f"/spec/containers/{i}/resources",
                    "value": {
                        "requests": {
                            "cpu": cpu_value,
                            "memory": mem_value
                        },
                        "limits": {
                            "cpu": cpu_value,
                            "memory": mem_value
                        }
                    }
                })



        return admission_response(uid, True, patch=patch)

    except Exception as e:
        logger.exception("Webhook error")
        return admission_response(uid, False, str(e))

# ---------------- RESPONSE BUILDER ---------------- #

def admission_response(uid, allowed, message=None, patch=None):
    response = {
        "uid": uid,
        "allowed": allowed
    }

    if message and not allowed:
        response["status"] = {
            "code": 403,
            "message": message
        }

    if patch:
        response.update({
            "patchType": "JSONPatch",
            "patch": base64.b64encode(
                json.dumps(patch).encode()
            ).decode()
        })

    return jsonify({
        "apiVersion": "admission.k8s.io/v1",
        "kind": "AdmissionReview",
        "response": response
    })

# ---------------- MAIN ---------------- #


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=443, ssl_context=("certs/tls.crt", "certs/tls.key"))
