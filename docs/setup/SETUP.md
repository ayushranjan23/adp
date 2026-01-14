# Setup Guide

## Prerequisites

Before deploying, ensure you have:

- **AWS Account**: With appropriate IAM permissions
- **AWS CLI**: v2.13+
  ```bash
  aws --version
  ```
- **Node.js**: v18+
  ```bash
  node --version
  npm --version
  ```
- **Python**: v3.11+
  ```bash
  python --version
  ```
- **AWS CDK**: Installed globally
  ```bash
  npm install -g aws-cdk
  cdk --version
  ```
- **Docker**: (Optional, for local Lambda testing)
  ```bash
  docker --version
  ```

## Step 1: Configure AWS Credentials

### Option A: AWS CLI Configuration

```bash
aws configure
```

You'll be prompted for:
- AWS Access Key ID
- AWS Secret Access Key
- Default region (us-east-1 recommended)
- Default output format (json)

### Option B: Environment Variables

```bash
export AWS_ACCESS_KEY_ID="your-access-key"
export AWS_SECRET_ACCESS_KEY="your-secret-key"
export AWS_DEFAULT_REGION="us-east-1"
```

### Option C: AWS Profiles

```bash
aws configure --profile dev
aws configure --profile prod
```

Then use with commands:
```bash
export AWS_PROFILE=dev
```

## Step 2: Clone Repository

```bash
git clone https://github.com/your-org/aws-data-pipeline.git
cd aws-data-pipeline
```

## Step 3: Install Dependencies

```bash
# Install Node.js dependencies
npm install

# Install Python dependencies
pip install -r requirements.txt

# Install frontend dependencies
cd src/frontend && npm install && cd ../..
```

Or use the setup command:
```bash
npm run setup
```

## Step 4: Configure Environment

Create environment files:

**.env.dev**
```
ENVIRONMENT=dev
AWS_REGION=us-east-1
LOG_LEVEL=DEBUG
```

**.env.prod**
```
ENVIRONMENT=prod
AWS_REGION=us-east-1
LOG_LEVEL=ERROR
```

## Step 5: Generate Sample Data (Optional)

```bash
npm run generate:sample-data
```

This creates sample CSV and JSON files in `sample_data/` directory.

## Step 6: Deploy to AWS

### Development Deployment

```bash
npm run deploy:dev
```

### Production Deployment

```bash
npm run deploy:prod
```

The deployment will:
1. Build CDK infrastructure
2. Validate CloudFormation template
3. Create/update AWS resources
4. Output stack information

### Verify Deployment

```bash
# List stacks
aws cloudformation list-stacks --region us-east-1

# Describe specific stack
aws cloudformation describe-stacks \
  --stack-name data-pipeline-dev \
  --region us-east-1
```

## Step 7: Test the Pipeline

### Upload Sample Data

```bash
# Get the raw data bucket name
RAW_BUCKET=$(aws cloudformation describe-stacks \
  --stack-name data-pipeline-dev \
  --query 'Stacks[0].Outputs[?OutputKey==`RawDataBucketName`].OutputValue' \
  --output text)

# Upload sample data
aws s3 cp sample_data/sample_data.json s3://${RAW_BUCKET}/uploads/test.json
```

### Monitor Processing

```bash
# Watch Lambda logs
aws logs tail /aws/lambda/data-pipeline-data-transformation-dev --follow

# Check DynamoDB metrics
aws dynamodb describe-table \
  --table-name data-pipeline-metrics-dev \
  --query 'Table.TableStatus'
```

## Step 8: Setup Monitoring

```bash
npm run monitor
```

This will:
1. Create SNS topic for alerts
2. Create CloudWatch dashboard
3. Create alarms for key metrics
4. Configure notifications (email required)

### Subscribe to Alerts

```bash
aws sns subscribe \
  --topic-arn arn:aws:sns:us-east-1:ACCOUNT_ID:data-pipeline-alerts-dev \
  --protocol email \
  --notification-endpoint your-email@example.com
```

Check your email and confirm subscription.

## Step 9: Access Dashboard

### Frontend Development

```bash
cd src/frontend
npm run dev
```

Open http://localhost:3000

### CloudWatch Dashboard

```bash
echo "https://console.aws.amazon.com/cloudwatch/home?region=us-east-1#dashboards:name=DataPipelineMonitoring"
```

## Troubleshooting

### Common Issues

**Issue**: "User is not authorized to perform: iam:CreateRole"

**Solution**: Ensure your IAM user/role has AdministratorAccess or appropriate CloudFormation and IAM permissions.

---

**Issue**: "Unable to locate credentials"

**Solution**: Run `aws configure` or set environment variables.

---

**Issue**: S3 bucket name already exists

**Solution**: Bucket names are globally unique. The deployment includes account ID and region to minimize conflicts, but if you still get this error, ensure your AWS account is clean.

---

**Issue**: Lambda function deployment timeout

**Solution**: Check that you have sufficient Lambda execution role permissions and that the ZIP file size is under 250MB.

## Next Steps

1. **Generate Data**: `npm run generate:sample-data`
2. **Run Tests**: `npm run test`
3. **View Dashboard**: Access CloudWatch or React frontend
4. **Check Logs**: `aws logs tail /aws/lambda/data-pipeline-*`
5. **Scale Testing**: `npm run test:load`

## Cleanup

To remove all resources:

```bash
npm run destroy
```

This will delete:
- Lambda functions
- S3 buckets (if empty)
- DynamoDB tables
- API Gateway endpoints
- CloudWatch logs

**Warning**: This is irreversible. Data in S3 and DynamoDB will be deleted.

## Cost Estimation

Monthly estimates for typical usage:

| Service | Usage | Cost |
|---------|-------|------|
| Lambda | 10M invocations | $2.00 |
| DynamoDB | On-demand | $5.00 |
| S3 | 500GB storage | $11.50 |
| CloudWatch | Logs | $5.00 |
| Data Transfer | 100GB | $10.00 |
| **Total** | | **~$33.50** |

Actual costs may vary based on usage patterns.

---

For more information, see [README.md](../../README.md) and [API Documentation](../api/API.md).
