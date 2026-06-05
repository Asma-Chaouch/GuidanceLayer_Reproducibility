#!/bin/bash

# Stops the script immediately if any command fails (returns a non-zero exit code)
set -e


echo "=== Deploying kwok ==="



# KWOK repository
KWOK_REPO=kubernetes-sigs/kwok
# Defines the GitHub repository where KWOK releases are stored

# Get latest
KWOK_LATEST_RELEASE=$(curl "https://api.github.com/repos/${KWOK_REPO}/releases/latest" | jq -r '.tag_name')
# Downloads the kwok.yaml manifest from the latest release
curl -sL "https://github.com/${KWOK_REPO}/releases/download/${KWOK_LATEST_RELEASE}/kwok.yaml" \
| awk '
/^---/ { if (doc && !skip) print doc; doc=""; skip=0 }
# When a YAML document separator (---) is found:
# print the previous document if it exists and is not marked to skip
# then reset variables

{ doc = doc $0 "\n" }
# Append each line to the current YAML document buffer

/^kind: FlowSchema$/ { skip=1 }
# If the resource type is FlowSchema, mark the document to be skipped

/^kind: PriorityLevelConfiguration$/ { skip=1 }
# If the resource type is PriorityLevelConfiguration, also skip it

END { if (doc && !skip) print doc }
# At the end of the file, print the last document if it is not skipped
' > kwok-eks.yaml
# Remove FlowSchema and PriorityLevelConfiguration resources
# because Amazon EKS manages API Priority and Fairness internally and does not allow users to create or modify these resources
# Save the filtered YAML manifest into a file called kwok-eks.yaml

# Apply the filtered manifest
kubectl apply -f kwok-eks.yaml
kubectl get all -n kube-system
# Wait for the kube-system components to initialize
sleep 60
kubectl get all -n kube-system
# Apply the stage-fast configuration from the same release
# This configures KWOK to simulate nodes quickly (fast stage mode)
kubectl apply -f "https://github.com/${KWOK_REPO}/releases/download/${KWOK_LATEST_RELEASE}/stage-fast.yaml"


echo "=== KWOK deployment completed ==="
# Prints message to indicate completion