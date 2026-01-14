#!/bin/bash
# Deployment script for AWS Data Pipeline

set -e

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

# Variables
ENVIRONMENT=${1:-dev}
AWS_REGION=${2:-us-east-1}

echo -e "${YELLOW}========================================${NC}"
echo -e "${YELLOW}AWS Data Pipeline Deployment${NC}"
echo -e "${YELLOW}Environment: ${ENVIRONMENT}${NC}"
echo -e "${YELLOW}Region: ${AWS_REGION}${NC}"
echo -e "${YELLOW}========================================${NC}"

# Check AWS credentials
if ! aws sts get-caller-identity > /dev/null 2>&1; then
    echo -e "${RED}Error: AWS credentials not configured${NC}"
    exit 1
fi

# Install dependencies
echo -e "\n${YELLOW}Installing dependencies...${NC}"
npm install
pip install -r requirements.txt

# Build infrastructure
echo -e "\n${YELLOW}Building CDK stack...${NC}"
cd infrastructure
npm run build
cdk synth --context environment=${ENVIRONMENT}

# Deploy
echo -e "\n${YELLOW}Deploying to AWS...${NC}"
cdk deploy \
    --context environment=${ENVIRONMENT} \
    --region ${AWS_REGION} \
    --require-approval never

echo -e "\n${GREEN}Deployment completed successfully!${NC}"

# Get stack outputs
echo -e "\n${YELLOW}Stack Outputs:${NC}"
aws cloudformation describe-stacks \
    --stack-name data-pipeline-${ENVIRONMENT} \
    --region ${AWS_REGION} \
    --query 'Stacks[0].Outputs[*].[OutputKey,OutputValue]' \
    --output table
