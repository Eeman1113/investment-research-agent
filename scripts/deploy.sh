#!/bin/bash
# Deploy Investment Research Agent to AWS

set -e

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_DIR="$(dirname "$SCRIPT_DIR")"
TERRAFORM_DIR="$PROJECT_DIR/infrastructure/terraform"

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

echo -e "${GREEN}Investment Research Agent Deployment${NC}"
echo "========================================"

# Check prerequisites
echo -e "\n${YELLOW}Checking prerequisites...${NC}"

# Check AWS CLI
if ! command -v aws &> /dev/null; then
    echo -e "${RED}AWS CLI not found. Please install it first.${NC}"
    exit 1
fi

# Check Terraform
if ! command -v terraform &> /dev/null; then
    echo -e "${RED}Terraform not found. Please install it first.${NC}"
    exit 1
fi

# Check AWS credentials
if ! aws sts get-caller-identity &> /dev/null; then
    echo -e "${RED}AWS credentials not configured. Please run 'aws configure' first.${NC}"
    exit 1
fi

echo -e "${GREEN}Prerequisites OK${NC}"

# Parse arguments
ENVIRONMENT=${1:-dev}
AWS_REGION=${AWS_REGION:-us-east-1}

echo -e "\n${YELLOW}Deployment Configuration:${NC}"
echo "  Environment: $ENVIRONMENT"
echo "  Region: $AWS_REGION"

# Build Lambda layer
echo -e "\n${YELLOW}Building Lambda layer...${NC}"
cd "$PROJECT_DIR"
chmod +x scripts/build_layer.sh
./scripts/build_layer.sh

# Build Lambda function
echo -e "\n${YELLOW}Building Lambda function...${NC}"
chmod +x scripts/build_lambda.sh
./scripts/build_lambda.sh

# Initialize Terraform
echo -e "\n${YELLOW}Initializing Terraform...${NC}"
cd "$TERRAFORM_DIR"
terraform init

# Create terraform.tfvars if it doesn't exist
if [ ! -f terraform.tfvars ]; then
    echo -e "\n${YELLOW}Creating terraform.tfvars...${NC}"
    cat > terraform.tfvars << EOF
aws_region    = "$AWS_REGION"
environment   = "$ENVIRONMENT"
project_name  = "investment-research-agent"
lambda_memory = 1024
lambda_timeout = 300
log_level     = "INFO"
EOF
fi

# Plan deployment
echo -e "\n${YELLOW}Planning deployment...${NC}"
terraform plan -out=tfplan

# Confirm deployment
echo -e "\n${YELLOW}Ready to deploy. Continue? (y/n)${NC}"
read -r CONFIRM
if [ "$CONFIRM" != "y" ]; then
    echo "Deployment cancelled."
    exit 0
fi

# Apply deployment
echo -e "\n${YELLOW}Deploying infrastructure...${NC}"
terraform apply tfplan

# Get outputs
echo -e "\n${GREEN}Deployment complete!${NC}"
echo -e "\n${YELLOW}Deployment Outputs:${NC}"
terraform output

# Save outputs to file
terraform output -json > "$PROJECT_DIR/deployment_outputs.json"

echo -e "\n${GREEN}API Endpoint:${NC}"
terraform output -raw api_endpoint

echo -e "\n\n${YELLOW}Next Steps:${NC}"
echo "1. Test the API: curl \$(terraform output -raw api_endpoint)/health"
echo "2. Initialize knowledge base: POST /admin/initialize-kb"
echo "3. Test research query: POST /analyze"
echo ""
echo "API Documentation: \$(terraform output -raw api_docs_url)"
