

# EKS control plane API endpoint
output "cluster_endpoint" {
  description = "Endpoint for EKS control plane"
  value       = module.eks.cluster_endpoint
}

# Name of the EKS cluster
output "cluster_name" {
  description = "Name of the EKS cluster"
  value       = module.eks.cluster_name
}

# Unique identifier (ARN) of the EKS cluster
output "cluster_arn" {
  description = "The Amazon Resource Name (ARN) of the cluster"
  value       = module.eks.cluster_arn
}

# Certificate authority data used to authenticate with the cluster
output "cluster_certificate_authority_data" {
  description = "Base64 encoded certificate data required to communicate with the cluster"
  value       = module.eks.cluster_certificate_authority_data
}

# Kubernetes version running on the cluster
output "cluster_version" {
  description = "The Kubernetes version for the EKS cluster"
  value       = module.eks.cluster_version
}


# ARN of the managed EKS node group
output "node_group_arn" {
  description = "Amazon Resource Name (ARN) of the EKS Node Group"
  value       = module.eks.eks_managed_node_groups["single_node"].node_group_arn
}

# Current status of the node group
output "node_group_status" {
  description = "Status of the EKS Node Group"
  value       = module.eks.eks_managed_node_groups["single_node"].node_group_status
}


# Command to configure kubectl access to the EKS cluster
output "configure_kubectl" {
  description = "Run this command to update kubeconfig and access the cluster using kubectl"
  value       = "aws eks --region ${var.region} update-kubeconfig --name ${module.eks.cluster_name}"
}