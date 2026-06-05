terraform {

  # Required providers for this project
  required_providers {
    aws = {
      source  = "hashicorp/aws"   # Official AWS provider maintained by HashiCorp
      version = "~> 5.92"         # Use AWS provider version 5.92 or compatible minor versions
    }
  }

  # Minimum Terraform CLI version required to run this configuration
  required_version = ">= 1.2"
}

provider "aws" {

  # AWS region where resources will be deployed
  region = var.region

  # Skip AWS credentials validation
  skip_credentials_validation = true

  # Disable EC2 metadata API check
  skip_metadata_api_check = true

  # Skip requesting AWS account ID
  skip_requesting_account_id = true
}