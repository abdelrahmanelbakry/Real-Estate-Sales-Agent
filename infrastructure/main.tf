terraform {
  required_version = ">= 1.0"
  required_providers {
    aws = {
      source  = "hashicorp/aws"
      version = "~> 5.0"
    }
  }

  backend "s3" {
    bucket = "real-estate-terraform-state"
    key    = "real-estate-pipeline/terraform.tfstate"
    region = "us-east-1"
  }
}

provider "aws" {
  region = var.aws_region
  
  default_tags {
    tags = {
      Project     = "RealEstatePipeline"
      Environment = var.environment
      ManagedBy   = "Terraform"
    }
  }
}

# Variables
variable "environment" {
  description = "Environment (dev, staging, prod)"
  type        = string
  default     = "dev"
}

variable "aws_region" {
  description = "AWS region"
  type        = string
  default     = "us-east-1"
}

variable "bucket_name" {
  description = "S3 bucket name for storing real estate data"
  type        = string
  default     = "real-estate-data-bucket"
}

variable "tags" {
  description = "Additional tags for resources"
  type        = map(string)
  default     = {}
}

# Random suffix for unique resource names
resource "random_string" "suffix" {
  length  = 8
  special = false
  upper   = false
}

# Local values
locals {
  bucket_name = var.environment == "prod" ? var.bucket_name : "${var.bucket_name}-${var.environment}-${random_string.suffix.result}"
  common_tags = merge(var.tags, {
    Project     = "RealEstatePipeline"
    Environment = var.environment
    ManagedBy   = "Terraform"
  })
}
