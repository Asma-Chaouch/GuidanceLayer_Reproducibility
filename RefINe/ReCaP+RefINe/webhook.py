import requests
from flask import Flask, request, jsonify
import base64
import json
import os
import threading
import time  

# 'time' is imported solely to instrument Node Controller processing overhead;
# experiments were conducted on a KIND simulation environment which does not fully 
# reproduce production latencies, making internal instrumentation the only viable 
# method to approximate real overhead in this experimental setup.
app = Flask(__name__)
Node_CONTROLLER_URL = os.getenv("Node_CONTROLLER_URL", "http://node-controller-svc.webhook-scheduling.svc.cluster.local:8080/Node")
Ai_CONTROLLER_URL = os.getenv("Ai_CONTROLLER_URL", "http://ai-controller-svc.webhook-scheduling.svc.cluster.local:8080/ai")


@app.route("/mutate", methods=["POST"])
def mutate():
    t_start = time.perf_counter()
    request_info = request.get_json()
    uid = request_info["request"]["uid"]
    object_kind = request_info["request"]["object"].get("kind")  # Pod ou Node
    object_metadata = request_info["request"]["object"].get("metadata", {})
    labels = object_metadata.get("labels", {})
    
    type_app = labels.get("workload")
    ai_edited = labels.get("ai_edited")
    
    if type_app not in ["general_purpose", "memory_optimized", "compute_optimized", "HPC"]:
        return jsonify({
            "apiVersion": "admission.k8s.io/v1",
            "kind": "AdmissionReview",
            "response": {
                "uid": uid,
                "allowed": False,
                "status": {
                    "code": 400,
                    "message": "Le label 'workload' est requis et doit être l'une des valeurs : general_purpose, memory_optimized, compute_optimized, HPC"
                }
            }
        })

    resources = {
        "general_purpose": {"cpu": "1", "memory": "4Gi"},
        "memory_optimized": {"cpu": "3", "memory": "34Gi"},
        "compute_optimized": {"cpu": "19", "memory": "12Gi"},
        "HPC": {"cpu": "19", "memory": "34Gi"}
    }

    patch = []


    if object_kind == "Pod":
        pod_name = object_metadata.get("name")
        pod_namespace = object_metadata.get("namespace")
        if ai_edited is not None:
            pass
        else:
            threading.Thread(target=lambda: requests.post(Ai_CONTROLLER_URL, json={"pod_name": pod_name, "workload": type_app, "pod_namespace": pod_namespace})).start()
        
            patch = [
            
                {
                    "op": "add",
                    "path": "/spec/containers/0/resources",
                    "value": {
                        "requests": resources[type_app]
                    }
                },
                
                {
                    "op": "add",
                    "path": "/spec/tolerations",
                    "value": [
                        {
                            "key": "workload",
                            "operator": "Equal",
                            "value": type_app,
                            "effect": "PreferNoSchedule"
                        }
                    ]
                },
                
                {
                    "op": "add",
                    "path": "/spec/affinity",
                    "value": {
                        "nodeAffinity": {
                            "requiredDuringSchedulingIgnoredDuringExecution": {
                                "nodeSelectorTerms": [
                                    {
                                        "matchExpressions": [
                                            {
                                                "key": "workload",
                                                "operator": "In",
                                                "values": [type_app]
                                            }
                                        ]
                                    }
                                ]
                            }
                        }
                    }
                }


            ]
    elif object_kind == "Node":
        node_name = object_metadata.get("name")
        threading.Thread(target=lambda: requests.post(Node_CONTROLLER_URL, json={"node_name": node_name, "workload": type_app})).start()
        patch = [
            {
                "op": "add",
                "path": "/spec/taints",
                "value": [
                    {
                        "key": "workload",
                        "operator": "Equal",
                        "value": type_app,
                        "effect": "PreferNoSchedule"
                    }
                ]
            },
            
        ]
    

    admission_response = {
        "uid": uid,
        "allowed": True
    }

    if patch:      
        admission_response.update({
            "patchType": "JSONPatch",
            "patch": patch_to_base64(patch)
        })
        
    t_end = time.perf_counter()
    print(f"[{time.strftime('%Y-%m-%dT%H:%M:%S')}] pod={object_metadata.get('name')} kind={object_kind} namespace={object_metadata.get('namespace')}"
          f"workload={type_app} latency={(t_end - t_start) * 1000:.3f}ms", flush=True)

    return jsonify({
        "apiVersion": "admission.k8s.io/v1",
        "kind": "AdmissionReview",
        "response": admission_response
    }), 200, {"Content-Type": "application/json"}


def patch_to_base64(patch):
    return base64.b64encode(json.dumps(patch).encode()).decode()

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=443, ssl_context=("certs/tls.crt", "certs/tls.key"))
