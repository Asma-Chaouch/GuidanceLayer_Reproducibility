#!/bin/bash
set -e

echo "=== ReCaPRefine Execution ==="
# Get absolute paths
ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
RESULT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
WEBHOOK_DIR="$ROOT_DIR/Refine/webhook_configuration"

echo "ROOT_DIR = $ROOT_DIR"
echo "RESULT_DIR = $RESULT_DIR"
echo "WEBHOOK_DIR = $WEBHOOK_DIR"

# AWS / ECR variables
AWS_REGION="us-east-1"
ACCOUNT_ID=$(aws sts get-caller-identity --query Account --output text)
IMAGE_TAG="v1"

AI_REPO="controller-ai"
NODE_REPO="controller-node"
STRATEGY_REPO="recaprefine"

AI_ECR_URI="$ACCOUNT_ID.dkr.ecr.$AWS_REGION.amazonaws.com/$AI_REPO"
NODE_ECR_URI="$ACCOUNT_ID.dkr.ecr.$AWS_REGION.amazonaws.com/$NODE_REPO"
STRATEGY_ECR_URI="$ACCOUNT_ID.dkr.ecr.$AWS_REGION.amazonaws.com/$STRATEGY_REPO"

echo "AWS Account: $ACCOUNT_ID"

# Create ECR repositories
aws ecr create-repository --repository-name $AI_REPO --region $AWS_REGION || true
aws ecr create-repository --repository-name $NODE_REPO --region $AWS_REGION || true
aws ecr create-repository --repository-name $STRATEGY_REPO --region $AWS_REGION || true

# Login to ECR
aws ecr get-login-password --region $AWS_REGION | \
docker login --username AWS --password-stdin \
$ACCOUNT_ID.dkr.ecr.$AWS_REGION.amazonaws.com

echo "=== Building controller-ai image ==="

docker build -t $AI_REPO:$IMAGE_TAG "$RESULT_DIR/controller-ai"

docker tag $AI_REPO:$IMAGE_TAG $AI_ECR_URI:$IMAGE_TAG
docker push $AI_ECR_URI:$IMAGE_TAG


echo "=== Building controller-node image ==="

docker build -t $NODE_REPO:$IMAGE_TAG "$RESULT_DIR/controller-node"

docker tag $NODE_REPO:$IMAGE_TAG $NODE_ECR_URI:$IMAGE_TAG
docker push $NODE_ECR_URI:$IMAGE_TAG

#echo "=== Building strategy image ==="

docker build -f Dockerfile -t $STRATEGY_REPO:$IMAGE_TAG ..

docker tag $STRATEGY_REPO:$IMAGE_TAG $STRATEGY_ECR_URI:$IMAGE_TAG
docker push $STRATEGY_ECR_URI:$IMAGE_TAG

#echo "=== Updating Kubernetes manifests ==="

sed -i "s|image:.*|image: $AI_ECR_URI:$IMAGE_TAG|g" \
"$RESULT_DIR/controller-ai/deployment.yaml"

sed -i "s|image:.*|image: $NODE_ECR_URI:$IMAGE_TAG|g" \
"$RESULT_DIR/controller-node/deployment.yaml"

sed -i "s|image:.*|image: $STRATEGY_ECR_URI:$IMAGE_TAG|g" "$WEBHOOK_DIR/service.yaml"


echo "=== Deploy infrastructure ==="

bash "$ROOT_DIR/Environment/Simulation_Infrastructure/deploy.sh"


echo "=== Deploy controllers ==="

kubectl apply -f "$WEBHOOK_DIR/rbac.yaml"
kubectl apply -f "$WEBHOOK_DIR/secret.yaml"
kubectl apply -f "$WEBHOOK_DIR/service.yaml"
kubectl apply -f "$WEBHOOK_DIR/namespace_quota.yaml"

kubectl apply -f "$RESULT_DIR/controller-ai/deployment.yaml"
kubectl apply -f "$RESULT_DIR/controller-ai/service.yaml"

kubectl apply -f "$RESULT_DIR/controller-node/deployment.yaml"
kubectl apply -f "$RESULT_DIR/controller-node/service.yaml"


echo "=== Apply webhook configuration ==="



echo "=== Deploy KWOK simulation ==="

bash "$ROOT_DIR/Environment/Simulation_Infrastructure/deploy_kwok.sh"

kubectl apply -f "$WEBHOOK_DIR/mutating.yaml"


echo "=== Taint single worker node ==="

NODE_NAME=$(kubectl get nodes -l role=single-worker -o jsonpath='{.items[0].metadata.name}')
kubectl taint nodes $NODE_NAME role=single-worker:NoSchedule --overwrite


echo "=== Create nodes ==="

bash "$ROOT_DIR/Environment/Nodes/nodeCreation.sh"




NORMAL_LOAD=30  # Normal load: 1 pod every 30 seconds
HIGH_LOAD=5     # High load: 1 pod every 5 seconds
BURST=0         # Burst: submit all pods immediately
SCENARIOS=("BURST" "HIGH_LOAD")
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
        START_TIME=$(date -u +"%Y-%m-%dT%H:%M:%SZ")
        # Submit pods
        bash "$ROOT_DIR/Environment/Pods/podSubmission.sh" "$interval" "$seed"

        # CSV output
        CSV_FILE="$RESULT_DIR/pod_export_result_${scenario}_${seed}_fi.csv"
        
        echo "Generating CSV at: $CSV_FILE"
        
        bash "$ROOT_DIR/Environment/Pods/pods_export.sh" "$CSV_FILE"
        
        kubectl logs -n webhook-scheduling deployment/webhook \
                --since-time="$START_TIME" \
                | grep "latency" > lat_result_${scenario}_${seed}_w.txt

        kubectl logs -n webhook-scheduling deployment/ai-controller \
                --since-time="$START_TIME" \
                | grep "latency" > lat_result_${scenario}_${seed}_rf.txt


        # Clean up
        kubectl delete pods --all -n default
        kubectl delete pods --all -n ai-edited-pod
    done
done