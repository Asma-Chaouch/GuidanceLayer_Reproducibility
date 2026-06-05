#!/bin/bash

# Stops the script immediately if any command fails (non-zero exit code)
set -e

# Determines the absolute path of the directory where the script is located
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"



# Move to the script directory
cd "$SCRIPT_DIR"
# Ensures Terraform commands run from the correct folder
# (where the Terraform configuration files are located)

# AWS region where the infrastructure will be deployed
REGION="us-east-1"

# Name of the EKS cluster that Terraform will create or manage
CLUSTER_NAME="simulation_cluster"


echo "=== Initialisation de Terraform ==="

# Initializes the Terraform working directory
terraform init


# Generates an execution plan showing what Terraform will create/change
# The plan is saved in a file called "tfplan" to ensure consistency during apply
terraform plan -out=tfplan

# Applies the previously generated Terraform plan
# -auto-approve skips the interactive confirmation prompt
terraform apply -auto-approve tfplan

# Updates the local kubeconfig file to connect kubectl to the EKS cluster
aws eks update-kubeconfig --region $REGION --name $CLUSTER_NAME
