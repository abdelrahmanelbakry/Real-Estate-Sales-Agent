# Terraform Infrastructure for Real Estate AI Valuation Pipeline

This directory contains Terraform configuration for deploying the AWS infrastructure required for the Real Estate AI Valuation Pipeline.

## 🏗️ Infrastructure Components

### Storage Layer
- **S3 Bucket**: For storing property images, raw data, and processed results
- **DynamoDB Tables**: For property listings, valuations, and market data
- **Versioning & Encryption**: Enabled for data security and recovery

### Compute Layer
- **AWS Lambda**: Serverless functions for data processing, image analysis, and valuation
- **Memory & Timeout**: Configurable based on workload requirements
- **Environment Variables**: Secure configuration management

### API Layer
- **API Gateway**: RESTful API endpoints for all services
- **Stages & Deployments**: Environment-specific deployments
- **Logging & Monitoring**: Detailed CloudWatch integration

### Orchestration
- **Step Functions**: State machine for pipeline orchestration
- **SQS Queues**: Asynchronous message processing
- **Error Handling**: Retry logic and dead letter queues

### Monitoring & Logging
- **CloudWatch**: Centralized logging and metrics
- **X-Ray**: Distributed tracing
- **Log Retention**: Configurable retention policies

## 📁 File Structure

```
infrastructure/
├── main.tf              # Main Terraform configuration
├── variables.tf          # Input variables
├── outputs.tf           # Output values
├── storage.tf           # S3 and DynamoDB resources
├── lambda.tf           # Lambda functions and IAM
├── api.tf              # API Gateway configuration
├── sqs.tf              # SQS queues and policies
├── step_functions.tf    # Step Functions state machine
├── terraform.tfvars.example  # Variables example
├── deploy.sh           # Deployment script
└── README.md           # This file
```

## 🚀 Quick Start

### Prerequisites
- Terraform >= 1.0
- AWS CLI configured
- Bash shell

### 1. Configure Variables
```bash
# Copy the example variables file
cp terraform.tfvars.example terraform.tfvars

# Edit with your configuration
nano terraform.tfvars
```

### 2. Initialize Terraform
```bash
./deploy.sh dev init
```

### 3. Plan Changes
```bash
./deploy.sh dev plan
```

### 4. Apply Changes
```bash
./deploy.sh dev apply
```

## 🔧 Configuration

### Environment Variables
Key variables in `terraform.tfvars`:

```hcl
# Environment
environment = "dev"  # dev, staging, prod
aws_region  = "us-east-1"

# Resources
bucket_name = "real-estate-data-bucket"
lambda_memory_size = 1024
lambda_timeout = 300

# Features
enable_dynamodb_point_in_time_recovery = true
enable_api_gateway_logging = true
enable_xray_tracing = true
```

### Customization Options
- **Lambda Memory**: 128MB - 10GB
- **Lambda Timeout**: 1s - 900s
- **Log Retention**: 1-3653 days
- **SQS Retention**: 60s - 14 days

## 📊 Resource Naming

Resources follow this naming pattern:
- `{environment}-{service-name}-{suffix}`
- Example: `dev-real-estate-data-abc12345`

### Tags
All resources include these tags:
- `Project`: RealEstatePipeline
- `Environment`: {environment}
- `ManagedBy`: Terraform
- Custom tags from `terraform.tfvars`

## 🔐 Security

### IAM Roles
- **Lambda Execution Role**: Least privilege access
- **Step Functions Role**: Service-specific permissions
- **API Gateway**: No direct IAM integration

### Data Protection
- **S3 Encryption**: AES-256 at rest
- **S3 Public Access**: Blocked
- **DynamoDB Encryption**: AWS managed keys
- **API Gateway**: WAF integration ready

### Network Security
- **VPC Endpoints**: Configurable for private access
- **Security Groups**: Lambda-specific rules
- **IAM Policies**: Resource-based permissions

## 📈 Monitoring & Logging

### CloudWatch Metrics
- Lambda function performance
- API Gateway request/response
- DynamoDB throughput
- SQS queue depth

### Log Groups
- `/aws/lambda/{environment}-real-estate-pipeline`
- `/aws/vendedlogs/states/{state-machine-name}`

### Alarms (Optional)
Can be extended with CloudWatch alarm configurations.

## 🔄 State Management

### Terraform State
- **Backend**: S3 with versioning
- **Locking**: DynamoDB table (can be added)
- **State File**: `real-estate-pipeline/terraform.tfstate`

### State Bucket
```bash
# Create state bucket
aws s3 mb s3://real-estate-terraform-state
aws s3api put-bucket-versioning --bucket real-estate-terraform-state --versioning-configuration Status=Enabled
```

## 🌍 Environments

### Dev Environment
- Lower resource limits
- Development-only features
- Cost optimization

### Staging Environment
- Production-like configuration
- Testing and validation
- Performance tuning

### Production Environment
- High availability
- Full monitoring
- Security hardening

## 🛠️ Deployment Script

### Usage
```bash
# Deploy to dev
./deploy.sh dev apply

# Plan production changes
./deploy.sh prod plan

# Destroy dev environment
./deploy.sh dev destroy

# Refresh state
./deploy.sh dev refresh
```

### Features
- **Prerequisites Check**: Validates tools and credentials
- **State Management**: Automatic backend configuration
- **Validation**: Pre-deployment validation
- **Output Management**: Saves outputs to JSON

## 📋 Outputs

After deployment, the following outputs are available:
- S3 bucket name
- DynamoDB table names
- API Gateway endpoint
- Lambda function names
- SQS queue URLs
- Step Functions ARN
- CloudWatch log groups

### Access Outputs
```bash
# View all outputs
terraform output

# Get specific output
terraform output api_endpoint

# Export to environment
export API_ENDPOINT=$(terraform output -raw api_endpoint)
```

## 🔄 Updates and Maintenance

### Updating Infrastructure
1. Modify Terraform files
2. Run `terraform plan` to review changes
3. Apply changes with `terraform apply`

### Version Control
- All Terraform files in version control
- `terraform.tfvars` excluded (contains secrets)
- State files managed remotely

### Best Practices
- Review plans before applying
- Use workspaces for multiple environments
- Regular state backups
- Monitor costs and usage

## 🚨 Troubleshooting

### Common Issues
1. **State Bucket Access**: Ensure AWS credentials have S3 permissions
2. **Lambda Timeouts**: Increase timeout for large workloads
3. **API Gateway Limits**: Check request limits and throttling
4. **DynamoDB Capacity**: Monitor read/write capacity

### Debug Commands
```bash
# Validate configuration
terraform validate

# Check state
terraform show

# Import existing resources
terraform import aws_s3_bucket.example bucket-name

# Taint resources for recreation
terraform taint aws_lambda_function.data_processing
```

## 📚 Additional Resources

- [Terraform AWS Provider Documentation](https://registry.terraform.io/providers/hashicorp/aws/latest/docs)
- [AWS Lambda Documentation](https://docs.aws.amazon.com/lambda/)
- [API Gateway Documentation](https://docs.aws.amazon.com/apigateway/)
- [Step Functions Documentation](https://docs.aws.amazon.com/step-functions/)

## 🤝 Contributing

1. Follow existing code style
2. Add resource descriptions
3. Update documentation
4. Test in dev environment first
5. Use semantic versioning for releases
