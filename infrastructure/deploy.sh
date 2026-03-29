#!/bin/bash

# Terraform deployment script for Real Estate Pipeline
# Usage: ./deploy.sh [environment] [action]

set -e

# Configuration
ENVIRONMENT=${1:-dev}
ACTION=${2:-apply}
BACKEND_CONFIG="backend.tf"
VAR_FILE="terraform.tfvars"

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# Logging functions
log_info() {
    echo -e "${BLUE}[INFO]${NC} $1"
}

log_success() {
    echo -e "${GREEN}[SUCCESS]${NC} $1"
}

log_warning() {
    echo -e "${YELLOW}[WARNING]${NC} $1"
}

log_error() {
    echo -e "${RED}[ERROR]${NC} $1"
}

# Check prerequisites
check_prerequisites() {
    log_info "Checking prerequisites..."
    
    # Check if Terraform is installed
    if ! command -v terraform &> /dev/null; then
        log_error "Terraform is not installed. Please install Terraform first."
        exit 1
    fi
    
    # Check if AWS CLI is installed
    if ! command -v aws &> /dev/null; then
        log_error "AWS CLI is not installed. Please install AWS CLI first."
        exit 1
    fi
    
    # Check if AWS credentials are configured
    if ! aws sts get-caller-identity &> /dev/null; then
        log_error "AWS credentials are not configured. Please run 'aws configure' first."
        exit 1
    fi
    
    # Check if terraform.tfvars exists
    if [[ ! -f "$VAR_FILE" ]]; then
        log_warning "terraform.tfvars not found. Creating from example..."
        cp terraform.tfvars.example terraform.tfvars
        log_warning "Please edit terraform.tfvars with your configuration before running deploy again."
        exit 1
    fi
    
    log_success "Prerequisites check passed"
}

# Initialize Terraform
init_terraform() {
    log_info "Initializing Terraform..."
    
    # Create backend configuration if it doesn't exist
    if [[ ! -f "$BACKEND_CONFIG" ]]; then
        log_info "Creating Terraform backend configuration..."
        cat > "$BACKEND_CONFIG" << EOF
terraform {
  backend "s3" {
    bucket = "real-estate-terraform-state"
    key    = "real-estate-pipeline/terraform.tfstate"
    region = "us-east-1"
  }
}
EOF
    fi
    
    # Initialize Terraform
    terraform init \
        -backend-config="bucket=real-estate-terraform-state" \
        -backend-config="key=real-estate-pipeline/terraform.tfstate" \
        -backend-config="region=us-east-1"
    
    log_success "Terraform initialized"
}

# Validate Terraform configuration
validate_terraform() {
    log_info "Validating Terraform configuration..."
    
    terraform validate \
        -var-file="$VAR_FILE" \
        -var="environment=$ENVIRONMENT"
    
    log_success "Terraform configuration is valid"
}

# Plan Terraform changes
plan_terraform() {
    log_info "Planning Terraform changes..."
    
    terraform plan \
        -var-file="$VAR_FILE" \
        -var="environment=$ENVIRONMENT" \
        -out="tfplan"
    
    log_success "Terraform plan completed"
}

# Apply Terraform changes
apply_terraform() {
    log_info "Applying Terraform changes..."
    
    terraform apply \
        -var-file="$VAR_FILE" \
        -var="environment=$ENVIRONMENT" \
        "tfplan"
    
    log_success "Terraform changes applied"
}

# Destroy Terraform resources
destroy_terraform() {
    log_warning "This will destroy all Terraform-managed resources. Are you sure?"
    read -p "Type 'yes' to continue: " confirmation
    
    if [[ "$confirmation" != "yes" ]]; then
        log_info "Destroy operation cancelled."
        exit 0
    fi
    
    log_info "Destroying Terraform resources..."
    
    terraform destroy \
        -var-file="$VAR_FILE" \
        -var="environment=$ENVIRONMENT" \
        -auto-approve
    
    log_success "Terraform resources destroyed"
}

# Show outputs
show_outputs() {
    log_info "Retrieving Terraform outputs..."
    
    terraform output
    
    # Save outputs to file
    terraform output -json > outputs.json
    
    log_success "Outputs saved to outputs.json"
}

# Create state bucket if it doesn't exist
create_state_bucket() {
    log_info "Checking Terraform state bucket..."
    
    if ! aws s3 ls s3://real-estate-terraform-state 2>/dev/null; then
        log_info "Creating Terraform state bucket..."
        aws s3 mb s3://real-estate-terraform-state --region us-east-1
        aws s3api put-bucket-versioning --bucket real-estate-terraform-state --versioning-configuration Status=Enabled
        log_success "State bucket created"
    else
        log_info "State bucket already exists"
    fi
}

# Main deployment function
deploy() {
    log_info "Starting deployment for environment: $ENVIRONMENT"
    
    check_prerequisites
    create_state_bucket
    init_terraform
    validate_terraform
    
    case "$ACTION" in
        "plan")
            plan_terraform
            ;;
        "apply")
            plan_terraform
            apply_terraform
            show_outputs
            ;;
        "destroy")
            destroy_terraform
            ;;
        "refresh")
            log_info "Refreshing Terraform state..."
            terraform refresh \
                -var-file="$VAR_FILE" \
                -var="environment=$ENVIRONMENT"
            log_success "Terraform state refreshed"
            ;;
        *)
            log_error "Invalid action: $ACTION"
            log_info "Valid actions: plan, apply, destroy, refresh"
            exit 1
            ;;
    esac
}

# Show usage
show_usage() {
    echo "Usage: $0 [environment] [action]"
    echo ""
    echo "Environment: dev, staging, prod (default: dev)"
    echo "Action: plan, apply, destroy, refresh (default: apply)"
    echo ""
    echo "Examples:"
    echo "  $0 dev apply     # Deploy to dev environment"
    echo "  $0 prod plan     # Plan changes for prod environment"
    echo "  $0 dev destroy   # Destroy dev environment"
}

# Script entry point
main() {
    # Show help if requested
    if [[ "$1" == "-h" || "$1" == "--help" ]]; then
        show_usage
        exit 0
    fi
    
    # Validate environment
    if [[ ! "$ENVIRONMENT" =~ ^(dev|staging|prod)$ ]]; then
        log_error "Invalid environment: $ENVIRONMENT"
        log_info "Valid environments: dev, staging, prod"
        exit 1
    fi
    
    # Change to infrastructure directory
    cd "$(dirname "$0")"
    
    # Run deployment
    deploy
    
    log_success "Deployment completed successfully!"
}

# Run main function
main "$@"
