# ------------------------------------------------------------
# Availability Zones Data Source
# Retrieves the list of available AZs in the selected region
# ------------------------------------------------------------
data "aws_availability_zones" "available" {
  state = "available"
}

# ------------------------------------------------------------
# VPC Module
# Creates the networking infrastructure required for the EKS cluster
# ------------------------------------------------------------
module "vpc" {
  source  = "terraform-aws-modules/vpc/aws"
  version = "~> 5.0"

  # Name of the VPC
  name = "${var.cluster_name}-vpc"

  # Main CIDR block for the VPC
  cidr = var.vpc_cidr

  # Select the first two available AZs in the region
  azs = slice(data.aws_availability_zones.available.names, 0, 2)

  # Private subnets
  private_subnets = ["10.0.1.0/24", "10.0.2.0/24"]

  # Public subnets
  public_subnets = ["10.0.3.0/24", "10.0.4.0/24"]

  # Enable NAT Gateway to allow private subnet instances to access the internet
  enable_nat_gateway = true

  # Use a single NAT Gateway to reduce cost
  single_nat_gateway = true

  # Enable DNS hostnames inside the VPC
  enable_dns_hostnames = true

  # Enable DNS resolution within the VPC
  enable_dns_support = true

  # Tags required for Kubernetes to create public-facing load balancers
  public_subnet_tags = {
    "kubernetes.io/role/elb" = "1"
  }

  # Tags required for Kubernetes internal load balancers
  private_subnet_tags = {
    "kubernetes.io/role/internal-elb" = "1"
  }

  # Tag to associate the VPC with the EKS cluster
  tags = {
    "kubernetes.io/cluster/${var.cluster_name}" = "shared"
  }
}