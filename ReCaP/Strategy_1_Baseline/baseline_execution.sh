#!/bin/bash
set -e

echo "=== BASELINE STRATEGY ==="

# Paths
ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
RESULT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"


# Deploy infra
bash "$ROOT_DIR/Environment/Simulation_Infrastructure/deploy.sh"
bash "$ROOT_DIR/Environment/Simulation_Infrastructure/deploy_kwok.sh"

# Taint node
NODE_NAME=$(kubectl get nodes -l role=single-worker -o jsonpath='{.items[0].metadata.name}')
kubectl taint nodes $NODE_NAME role=single-worker:NoSchedule

# Nodes
bash "$ROOT_DIR/Environment/Nodes/nodeCreation.sh"
NORMAL_LOAD=30  # Normal load: 1 pod every 30 seconds
HIGH_LOAD=5     # High load: 1 pod every 5 seconds
BURST=0         # Burst: submit all pods immediately
SCENARIOS=("NORMAL_LOAD" "BURST" "HIGH_LOAD")
SEEDS=(42 123 456 789 1000 1337 2024 2026 31415 99999)

for scenario in "${SCENARIOS[@]}"; do

    case "$scenario" in
        NORMAL_LOAD) interval=$NORMAL_LOAD ;;
        HIGH_LOAD) interval=$HIGH_LOAD ;;
        BURST) interval=$BURST ;;
    esac

    echo "Scenario: $scenario (interval=$interval)"

    for seed in "${SEEDS[@]}"; do
        echo "========================================"
        echo "Running experiment with seed=$seed scenario=$scenario"
        echo "========================================"

        # Submit pods
        bash "$ROOT_DIR/Environment/Pods/podSubmission.sh" "$interval" "$seed"

        # CSV output
        CSV_FILE="$RESULT_DIR/pod_export_result_${scenario}_${seed}.csv"
        echo "Generating CSV at: $CSV_FILE"
        bash "$ROOT_DIR/Environment/Pods/pods_export.sh" "$CSV_FILE"

        FEASIBILITY="$RESULT_DIR/feasibility_result_${scenario}_${seed}.csv"

        py "$ROOT_DIR/metrics_script/feasibility.py" "$CSV_FILE" "$FEASIBILITY"

        rm "$CSV_FILE"

        # Clean up
        kubectl delete pods --all -n default
    done
done
