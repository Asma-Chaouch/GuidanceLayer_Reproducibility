# AWS region where all infrastructure resources will be deployed
variable "region" {
  type        = string
  default     = "us-east-1"
  description = "AWS region"
}


# Name assigned to the EKS cluster
variable "cluster_name" {
  type        = string
  default     = "simulation_cluster"
  description = "Name of the EKS cluster"
}

# Kubernetes version used by the EKS control plane
variable "cluster_version" {
  type        = string
  default     = "1.35"
  description = "Kubernetes version to use for the EKS cluster"
}


# Maximum number of worker nodes allowed in the node group
variable "node_group_max_capacity" {
  type        = number
  default     = 1
  description = "Maximum number of nodes in the node group"
}

# Minimum number of worker nodes in the node group
variable "node_group_min_capacity" {
  description = "Minimum number of nodes in the node group"
  type        = number
  default     = 1
}

# EC2 instance type used for worker nodes
variable "node_instance_types" {
  description = "Instance type used for worker nodes"
  type        = string
  default     = "t3.large"
}

variable "vpc_cidr" {
  type        = string
  default     = "10.0.0.0/16"
  description = "CIDR block for VPC"
}