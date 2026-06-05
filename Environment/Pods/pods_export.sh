#!/bin/bash
set -e

# Output CSV file passed as argument
OUTPUT=$1


if [[ -z "$OUTPUT" ]]; then
    echo "Usage: $0 output.csv"
    exit 1
fi

# Function returning CPU / Memory requirements for a workload
pod_resource() {
    case "$1" in
        general_purpose) echo "1 4" ;;
        compute_optimized) echo "19 12" ;;
        memory_optimized) echo "3 34" ;;
        HPC) echo "19 34" ;;
        *) echo "0 0" ;;
    esac
}



# CSV HEADER
echo "timestamp,namespace,pod,workload,cpu_pod,mem_pod,node,status" > "$OUTPUT"

# Get pods from all namespaces except kube-system and webhook-scheduling
mapfile -t POD_LINES < <(

kubectl get pods -A -o json | jq -r '

.items[]
| select(.metadata.namespace != "kube-system" and .metadata.namespace != "webhook-scheduling")
| [.metadata.creationTimestamp,
   .metadata.namespace,
   .metadata.name,
   (.metadata.labels.workload // "NONE"),
   (.spec.nodeName // "NONE")]
| @tsv

' | sort -k4,4 -k1,1

)

# Process each pod
for line in "${POD_LINES[@]}"; do

    IFS=$'\t' read -r ts namespace pod workload node <<< "$line"

    node=$(echo "$node" | tr -d '\r')

    read cpu_pod mem_pod <<< $(pod_resource "$workload")

    # If pod not scheduled
    if [[ "$node" == "NONE" ]]; then

        echo "$ts,$namespace,$pod,$workload,$cpu_pod,$mem_pod,NONE,PENDING" >> "$OUTPUT"
        continue

    fi

    # Write CSV row
    echo "$ts,$namespace,$pod,$workload,$cpu_pod,$mem_pod,$node,RUNNING" >> "$OUTPUT"

done