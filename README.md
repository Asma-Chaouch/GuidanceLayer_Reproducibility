# GuidanceLayer_Reproducibility

**Reproducibility artifact for the intelligent resource allocation strategy for guided container placement**

## Overview

This repository contains the implementation and reproducibility material for Kubernetes scheduling strategies evaluated on AWS EKS and simulated Kubernetes environments.

The artifact includes scripts, Kubernetes manifests, Terraform infrastructure files, scheduling strategies, machine learning workflows, metrics scripts, and experimental outputs used to reproduce the reported results.

The project includes three main components:

- **ReCaP**: Resource-aware container placement strategies
- **RefINe**: AI-based optimization using machine learning
- **ReCaP + RefINe**: Combined resource-aware and learning-based scheduling workflow

The provided scripts automate Docker image building, pushing images to AWS Elastic Container Registry, deploying Kubernetes resources, running simulations, and collecting metrics.

## Repository Structure

```text
GuidanceLayer_Reproducibility/
├── Environment/
│   ├── Nodes/                       # Simulated node templates and node creation scripts
│   ├── Pods/                        # Workload pod templates, submission, and export scripts
│   └── Simulation_Infrastructure/   # Terraform files and cluster deployment scripts
├── Models/                          # Jupyter notebooks for KMeans and RandomForest models
├── ReCaP/
│   ├── Strategy_1_Baseline/         # Baseline scheduling experiment scripts and outputs
│   ├── Strategy_2_RD/               # RD admission webhook strategy
│   ├── Strategy_3_TD/               # TD admission webhook strategy
│   ├── Strategy_4_AD/               # AD admission webhook strategy
│   ├── ReCaP_results/               # ReCaP result processing scripts and figures
│   └── webhook_configuration/       # Kubernetes webhook manifests
├── RefINe/
│   ├── RefINe/                      # RefINe-only webhook implementation and outputs
│   ├── ReCaP+RefINe/                # Combined ReCaP and RefINe workflow
│   ├── RefINe_results/              # RefINe result processing scripts and figures
│   └── webhook_configuration/       # Kubernetes webhook manifests
├── metrics_script/                  # Feasibility evaluation script
├── RefINe_results/                  # Additional RefINe result files


## Requirements

Before running the experiments, install and configure the following tools:

- Git
- Python 3.9+
- Docker
- kubectl
- jq
- Terraform
- AWS CLI
- A configured AWS account
- A configured Kubernetes context

Python packages used by the project include:


pandas
numpy
matplotlib
flask
kubernetes
requests
joblib
jupyter


Example Python environment setup:


python -m venv .venv
source .venv/bin/activate
pip install pandas numpy matplotlib flask kubernetes requests joblib jupyter


## Running the Experiments

Each strategy folder contains an execution script. The scripts perform the main experimental workflow:

1. Build the required Docker images
2. Push Docker images to AWS Elastic Container Registry
3. Deploy Kubernetes resources
4. Run the scheduling simulation
5. Export metrics and experimental results

### Example: ReCaP AD Strategy

cd ReCaP/Strategy_4_AD
chmod +x AD_execution.sh
./AD_execution.sh


Other available strategy scripts include:

ReCaP/Strategy_2_RD/RD_execution.sh
ReCaP/Strategy_3_TD/TD_execution.sh
RefINe/RefINe/Refine_execution.sh
RefINe/ReCaP+RefINe/ReCaPRefine_execution.sh


Before running the scripts, review the configuration values such as Docker image names, AWS ECR repository names, Kubernetes context, and webhook configuration paths.



## Reproducibility Notes

The experiments were conducted using AWS EKS and simulated Kubernetes workloads.

To reproduce the results:

1. Configure AWS CLI, Docker, Terraform, kubectl, and Python.
2. Review the strategy scripts and update environment-specific values if needed.
3. Run the desired strategy execution script.
4. Collect the generated CSV and PNG outputs.
5. Use the metrics scripts to evaluate scheduling feasibility and resource usage.

## Ignored and Sensitive Files

The following files are intentionally excluded from the repository:

- Terraform state files, such as `*.tfstate`
- Terraform plan files, such as `tfplan`
- Generated Terraform directories, such as `.terraform/`
- Certificates and private keys, such as `*.key`, `*.crt`, and `*.csr`
- AWS credentials
- Python cache files
- Local logs and operating system files

Certificate folders are kept in the repository using `.gitkeep` files, while generated certificate files are ignored.

## Author

Asma Chaouch
