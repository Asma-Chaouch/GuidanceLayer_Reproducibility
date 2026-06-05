#!/bin/bash
set -e

echo "=== Refine ==="

# Get absolute paths
ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
RESULT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
WEBHOOK_DIR="$ROOT_DIR/ReCaP/webhook_configuration"

echo "ROOT_DIR = $ROOT_DIR"
echo "RESULT_DIR = $RESULT_DIR"
echo "WEBHOOK_DIR = $WEBHOOK_DIR"

# AWS / ECR variables
AWS_REGION="us-east-1"
ACCOUNT_ID=$(aws sts get-caller-identity --query Account --output text)
REPO_NAME="refine"
IMAGE_TAG="v1"
ECR_URI="$ACCOUNT_ID.dkr.ecr.$AWS_REGION.amazonaws.com/$REPO_NAME"

echo "AWS Account: $ACCOUNT_ID"
echo "ECR URI: $ECR_URI"

# Create ECR repository (ignore if exists)
aws ecr create-repository --repository-name $REPO_NAME --region $AWS_REGION || true

# Login to ECR
aws ecr get-login-password --region $AWS_REGION | \
docker login --username AWS --password-stdin $ACCOUNT_ID.dkr.ecr.$AWS_REGION.amazonaws.com

# **Build Docker image from parent folder**
docker build -f Dockerfile -t $REPO_NAME:$IMAGE_TAG ..

# Tag and push to ECR
docker tag $REPO_NAME:$IMAGE_TAG $ECR_URI:$IMAGE_TAG
docker push $ECR_URI:$IMAGE_TAG

# Update Kubernetes YAML
sed -i "s|image:.*|image: $ECR_URI:$IMAGE_TAG|g" "$WEBHOOK_DIR/service.yaml"

# Deploy infrastructure
cd "$ROOT_DIR"
bash "$ROOT_DIR/Environment/Simulation_Infrastructure/deploy.sh"

# Apply webhook configurations
kubectl apply -f "$WEBHOOK_DIR/rbac.yaml"
kubectl apply -f "$WEBHOOK_DIR/secret.yaml"
kubectl apply -f "$WEBHOOK_DIR/service.yaml"


# Deploy KWOK simulation
bash "$ROOT_DIR/Environment/Simulation_Infrastructure/deploy_kwok.sh"

kubectl apply -f "$WEBHOOK_DIR/mutating.yaml"

# Taint single-worker node
NODE_NAME=$(kubectl get nodes -l role=single-worker -o jsonpath='{.items[0].metadata.name}')
kubectl taint nodes $NODE_NAME role=single-worker:NoSchedule

# Run simulation scripts
bash "$ROOT_DIR/Environment/Nodes/nodeCreation.sh"

NORMAL_LOAD=30  # Normal load: 1 pod every 30 seconds
HIGH_LOAD=5     # High load: 1 pod every 5 seconds
BURST=0         # Burst: submit all pods immediately
SCENARIOS=("BURST" "HIGH_LOAD" "NORMAL_LOAD")
SEEDS=(42 123 456 789 1000 1337 2024 2026 31415 99999)

for scenario in "${SCENARIOS[@]}"; do

    case "$scenario" in
        NORMAL_LOAD) interval=$NORMAL_LOAD ;;
        HIGH_LOAD) interval=$HIGH_LOAD ;;
        BURST) interval=$BURST ;;
    esac

    echo "Scenario: $scenario (interval=$interval)"

    for seed in "${SEEDS[@]}"; do
        START_TIME=$(date -u +"%Y-%m-%dT%H:%M:%SZ")
        echo "========================================"
        echo "Running experiment with seed=$seed scenario=$scenario"
        echo "========================================"
        # Submit pods
        bash "$ROOT_DIR/Environment/Pods/podSubmission.sh" "$interval" "$seed"

        # CSV output
        CSV_FILE="$RESULT_DIR/pod_export_result_${scenario}_${seed}.csv"
        
        echo "Generating CSV at: $CSV_FILE"
        
        bash "$ROOT_DIR/Environment/Pods/pods_export.sh" "$CSV_FILE"

        kubectl logs -n webhook-scheduling deployment/webhook \
                --since-time="$START_TIME" \
                | grep "latency" > process_time_${scenario}_${seed}.txt

        # Clean up
        kubectl delete pods --all -n default
    done
done
