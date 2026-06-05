# Retrieve the AWS account ID and information about the current caller
data "aws_caller_identity" "current" {}

module "eks" {
  # Use the official Terraform AWS EKS module
  source  = "terraform-aws-modules/eks/aws"
  version = "~> 18.31.2"

  # Define the EKS cluster name and Kubernetes version
  cluster_name    = var.cluster_name
  cluster_version = var.cluster_version

  # Do not create a new IAM role for the cluster
  # Instead, use an existing IAM role
  create_iam_role = false
  iam_role_arn    = "arn:aws:iam::235855779576:role/LabRole"

  # Disable IAM Roles for Service Accounts (IRSA)
  enable_irsa = false

  # Attach the cluster to the VPC created in another module
  vpc_id     = module.vpc.vpc_id
  subnet_ids = module.vpc.private_subnets

  # Allow public access to the Kubernetes API endpoint
  cluster_endpoint_public_access = true


  # Configuration of EKS Managed Node Groups
  eks_managed_node_groups = {
    single_node = {

      # Name of the node group
      name = "single-worker-node"

      # Instance type used for the node
      instance_types = [var.node_instance_types]

      # Set scaling configuration to always keep exactly one node
      min_size     = 1
      max_size     = 1
      desired_size = 1

      # Use on-demand EC2 instances
      capacity_type = "ON_DEMAND"
      
      # Size of the root EBS disk attached to the node (in GB)
      disk_size = 20
      
      # Useful for scheduling pods
      labels = {
        role = "single-worker"
      }

      # Tags applied to the EC2 instance
      tags = {
        Name = "${var.cluster_name}-single-node"
      }

      # Do not create a new IAM role for the node group
      # Reuse the existing LabRole
      create_iam_role = false
      iam_role_arn    = "arn:aws:iam::235855779576:role/LabRole"
    }
  }

  # Global tags applied to all resources created by this module
  tags = {
    Environment = "development"
    Terraform   = "true"
    NodeCount   = "1"
  }
}