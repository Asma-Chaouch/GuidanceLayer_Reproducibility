#!/bin/bash
set -e
set -o pipefail

# Get the directory where the script is located
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

# Arguments
SLEEP_TIME=$1   # Delay between deployments (seconds)
SEED=$2         # Random seed for reproducibility

# Counters for naming pods
gp=1; mo=1; co=1; hpc=1

# -----------------------------
# Function: generate shuffled pod list
# -----------------------------
generate_pods() {
  local pods=()

  # Populate pod types
  for i in {1..75}; do pods+=("gp"); done
  for i in {1..75}; do pods+=("mo"); done
  for i in {1..50}; do pods+=("co"); done
  for i in {1..25}; do pods+=("hpc"); done

  # Apply seed for reproducibility if provided
  [[ -n "$SEED" ]] && RANDOM=$SEED

  # Fisher-Yates shuffle (in-place random shuffle)
  for ((i=${#pods[@]}-1; i>0; i--)); do
    j=$((RANDOM % (i + 1)))
    tmp=${pods[i]}
    pods[i]=${pods[j]}
    pods[j]=$tmp
  done

  # Output shuffled list
  printf '%s\n' "${pods[@]}"
}

mapfile -t PODS < <(generate_pods)

echo "Seed: ${SEED:-random} | Total pods: ${#PODS[@]}"


# Progressive deployment mode
#if [[ -n "$SLEEP_TIME" && "$SLEEP_TIME" -gt 0 ]]; then
echo "Deploying progressively (sleep=$SLEEP_TIME seconds)..."

for p in "${PODS[@]}"; do
    case $p in
        gp) NAME="pod-gp-$((gp++))"; FILE="podgp.yaml" ;;
        mo) NAME="pod-mo-$((mo++))"; FILE="podmo.yaml" ;;
        co) NAME="pod-co-$((co++))"; FILE="podco.yaml" ;;
        hpc) NAME="pod-hpc-$((hpc++))"; FILE="podhpc.yaml" ;;
    esac

    # Replace metadata.name in YAML and apply it
    sed "/metadata:/,/spec:/ s/^\([[:space:]]*name:\).*/\1 ${NAME}/" "$SCRIPT_DIR/$FILE" \
        |  kubectl apply -f -

        # Wait before next deployment
    sleep "$SLEEP_TIME"
done
