#!/bin/bash

set -e



SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
echo $SCRIPT_DIR




deploy_nodes () {
    # In a real Kubernetes cluster, the label kubernetes.io/hostname is automatically set by the kubelet.
    # It is added manually here because the nodes are simulated.
    FILE="$SCRIPT_DIR/$1"
    PREFIX=$2
    COUNT=$3
    START=$4
    
    for i in $(seq 0 $((COUNT-1))); do
        INDEX=$((START + i))
        NAME="${PREFIX}-${INDEX}"

        sed -e "s|^\([[:space:]]*name:[[:space:]]*\).*|\1${NAME}|" \
            -e "s|^\([[:space:]]*kubernetes.io/hostname[[:space:]]*:[[:space:]]*\).*|\1${NAME}|" \
            "$FILE" | kubectl apply -f -
    done
}
# Deploy different node groups

deploy_nodes nodegp.yaml node-gp 1 1
# Creates 1 node from nodegp.yaml: node-gp-1

deploy_nodes nodemov1.yaml node-mo 1 1
# Creates 1 node from node-mo-1

deploy_nodes nodemov2.yaml node-mo 1 2
# Creates 1  node: node-mo-2

deploy_nodes nodemov3.yaml node-mo 1 3
# Creates 1  node: node-mo-3

deploy_nodes nodehpc.yaml node-hpc 5 1
# Creates 5 HPC nodes: node-hpc-1 to node-hpc-5

deploy_nodes nodecov1.yaml node-co 10 1
# Creates 10 nodes: node-co-1 to node-co-10

deploy_nodes nodecov2.yaml node-co 10 11
# Creates 10 nodes: node-co-11 to node-co-20