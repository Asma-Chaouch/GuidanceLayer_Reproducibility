import requests
from flask import Flask, request, jsonify
import base64
import json

app = Flask(__name__)


@app.route("/mutate", methods=["POST"])
def mutate():
    request_info = request.get_json()
    uid = request_info["request"]["uid"]
    object_kind = request_info["request"]["object"].get("kind")  # Pod ou Node
    object_metadata = request_info["request"]["object"].get("metadata", {})
    labels = object_metadata.get("labels", {})
    
    type_app = labels.get("workload")
    
    resources = {
        "general_purpose": {"cpu": "1", "memory": "4Gi"},
        "memory_optimized": {"cpu": "3", "memory": "34Gi"},
        "compute_optimized": {"cpu": "19", "memory": "12Gi"},
        "HPC": {"cpu": "19", "memory": "34Gi"}
    }
    
    patch = []
    
    if type_app not in ["general_purpose", "memory_optimized", "compute_optimized", "HPC"]:
        return jsonify({
            "apiVersion": "admission.k8s.io/v1",
            "kind": "AdmissionReview",
            "response": {
                "uid": uid,
                "allowed": False,
                "status": {
                    "code": 400,
                    "message": "The label workload is required and must be one of the following values: general_purpose, memory_optimized, compute_optimized, HPC."
                }
            }
        })


    if object_kind == "Pod":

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

    return jsonify({
        "apiVersion": "admission.k8s.io/v1",
        "kind": "AdmissionReview",
        "response": admission_response
    }), 200, {"Content-Type": "application/json"}


def patch_to_base64(patch):
    return base64.b64encode(json.dumps(patch).encode()).decode()

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=443, ssl_context=("certs/tls.crt", "certs/tls.key"))
