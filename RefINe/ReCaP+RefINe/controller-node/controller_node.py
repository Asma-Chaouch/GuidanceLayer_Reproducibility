from kubernetes import client, watch, config
import pandas as pd
from flask import Flask, request, jsonify
app = Flask(__name__)
try:
    config.load_incluster_config()
except config.ConfigException:
    config.load_kube_config()
v1 = client.CoreV1Api()
nameSpace = "ai-edited-pod"
quota_name = "ai-edited-pod-limit"
ressources = {
    "general_purpose": {"cpu": 1, "memory": 4},
    "memory_optimized": {"cpu": 3, "memory": 34},
    "compute_optimized": {"cpu": 19, "memory": 12},
    "HPC": {"cpu": 19, "memory": 34},
}
def cpu_v(cpu):
    cpu= str(cpu).strip()
    if cpu.endswith("m"):
        return float(cpu[:-1])/1000
    return float(cpu)
def mem_gi(memory):
    memory = str(memory).strip()
    units = {
        "Ki" : 1/ (1024*1024),
        "Mi" : 1 / 1024,
        "Gi": 1,
        "Ti" :1024
    }
    for unit , i in units.items():
        if memory.endswith(unit):
            return float(memory[:-2])*i
    return float(memory)

def reserved_ressources(allocatable_cpu,allocatable_mem,request_cpu,request_mem):
    cpu = int(allocatable_cpu//request_cpu)
    mem = int(allocatable_mem//request_mem)
    n_max = min(cpu,mem)
    return request_cpu*n_max,  request_mem*n_max

def node_annotations(node_name,reserved_cpu,reserved_memory):
    annotation = {
        "metadata": {
            "annotations": {
                "reserved_cpu": str(reserved_cpu)+"vCPU",
                "reserved_mem": str(reserved_memory)+"Gi"
            }
        }
    }
    v1.patch_node(node_name,annotation)
def node_label(node_name,node):
    labels = node.metadata.labels or {}
    existe = labels.get("kubernetes.io/hostname")
    if existe is not None:
        return
    label = {
        "metadata": {
            "labels": {
                "kubernetes.io/hostname": node_name
                    }
                    }
            }
    v1.patch_node(node_name,label)
def update_ressources_quota(allocatable_cpu,allocatable_mem,reserved_cpu,reserved_memory):
    resources_quota = v1.read_namespaced_resource_quota(quota_name,nameSpace)
    cpu_limit = cpu_v(resources_quota.spec.hard["requests.cpu"])
    mem_limit = mem_gi(resources_quota.spec.hard["requests.memory"])
    cpu_limit += max(0,allocatable_cpu-reserved_cpu)
    mem_limit+= max(0,allocatable_mem-reserved_memory)
    limits = client.V1ResourceQuota(
        metadata=client.V1ObjectMeta(name=quota_name,namespace=nameSpace),
        spec=client.V1ResourceQuotaSpec(
            hard={
                "requests.cpu": str(cpu_limit),
                "requests.memory": f"{mem_limit}Gi"
    }))
    v1.replace_namespaced_resource_quota(quota_name,nameSpace,limits)
def watch_node(node_name):
    w = watch.Watch()
    for event in w.stream(v1.list_node):
        node = event['object']
        if node.metadata.name != node_name:
            continue
        if event['type'] in ["ADDED", "MODIFIED"]:
            conditions = node.status.conditions or []
            for condition in conditions:
                if condition.type == "Ready" and condition.status == "True":
                    w.stop()
                    return True
    return False

@app.route("/Node", methods=["POST"])
def quota():
    data = request.get_json()
    node_name = data.get("node_name")
    workload = data.get("workload")
    ready = watch_node(node_name)
    if not ready:
        return jsonify({
            "message": f"Node {node_name} not Ready after timeout.",
            "node_name": node_name
        }), 408
    node = v1.read_node(node_name)
    allocatable_cpu = cpu_v(node.status.allocatable["cpu"])
    allocatable_mem = mem_gi(node.status.allocatable["memory"])
    cpu_size_container, mem_size_container = ressources[workload]["cpu"], ressources[workload]["memory"]
    reserved_cpu, reserved_memory = reserved_ressources(allocatable_cpu,allocatable_mem,cpu_size_container,mem_size_container)
    node_annotations(node_name,reserved_cpu,reserved_memory)
    node_label(node_name,node)
    update_ressources_quota(allocatable_cpu,allocatable_mem,reserved_cpu,reserved_memory)
    return jsonify({
        "message": "resourceQuta updated and annotations apllied",
        "node_name": node_name,
        "quota_name": quota_name
    }), 200
    
if __name__ == "__main__":
    app.run(host="0.0.0.0", port=8080)
    
    