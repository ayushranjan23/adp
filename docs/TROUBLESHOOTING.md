"""
Troubleshooting Guide

Common issues and solutions for the AWS Data Pipeline.
"""

# Common Issues and Solutions

## Lambda Issues

### Issue: Lambda timeout when processing large files

**Symptoms**: Lambda function fails with `Task timed out after 300.00 seconds`

**Solutions**:
1. Increase timeout in CDK stack:
```typescript
fn.timeout = Duration.minutes(15); // Increase from 5
```

2. Increase memory allocation:
```typescript
fn.memorySize = 1024; // 1GB for more CPU
```

3. Use S3 batch operations for very large files (1GB+)

4. Split data processing into smaller chunks

---

### Issue: "User is not authorized to perform iam:CreateRole"

**Symptoms**: CDK deploy fails with IAM permission error

**Solutions**:
1. Ensure IAM user has `AdministratorAccess` or these permissions:
   - `iam:CreateRole`
   - `iam:AttachRolePolicy`
   - `iam:PutRolePolicy`
   - `cloudformation:*`

2. Check if trust relationships are set correctly:
```bash
aws iam get-role --role-name data-pipeline-lambda-role
```

3. Verify no explicit deny policies:
```bash
aws iam list-user-policies --user-name your-user
```

---

### Issue: Lambda cold starts causing high latency

**Symptoms**: First invocation takes 5-10 seconds

**Solutions**:
1. Use provisioned concurrency:
```typescript
fn.currentVersionOptions = {
  provisionedConcurrentExecutions: 5
};
```

2. Optimize package size:
   - Remove unused dependencies
   - Use Lambda layers for shared code

3. Keep functions warm with scheduled invocations:
```bash
aws events put-rule --name keep-lambda-warm \
  --schedule-expression 'rate(5 minutes)'
```

---

## S3 Issues

### Issue: S3 bucket already exists error

**Symptoms**: `BucketAlreadyExists` or `BucketAlreadyOwnedByYou`

**Solutions**:
1. Use unique bucket names:
```bash
BUCKET_NAME="my-pipeline-${RANDOM}-$(date +%s)"
```

2. Check existing buckets:
```bash
aws s3 ls
```

3. Delete old buckets (after backing up data):
```bash
aws s3 rm s3://old-bucket-name --recursive
aws s3api delete-bucket --bucket old-bucket-name
```

---

### Issue: S3 API rate limiting (SlowDown)

**Symptoms**: `SlowDown` error when uploading files

**Solutions**:
1. Add random prefix to partition keys:
```python
import random
key = f"uploads/{random.randint(0,999):03d}/data.json"
```

2. Implement exponential backoff:
```python
import time
for attempt in range(3):
    try:
        s3.put_object(...)
        break
    except Exception as e:
        time.sleep(2 ** attempt)
```

3. Use AWS CLI multipart upload:
```bash
aws s3 cp large-file.zip s3://bucket/ \
  --metadata "description=test" \
  --storage-class STANDARD_IA
```

---

## DynamoDB Issues

### Issue: DynamoDB write throttling

**Symptoms**: `ValidationException` with "You exceeded your maximum allowed provisioned throughput"

**Solutions**:
1. Switch to on-demand billing (recommended):
```typescript
billingMode: BillingMode.PAY_PER_REQUEST
```

2. If using provisioned capacity, increase it:
```bash
aws dynamodb update-table \
  --table-name metrics \
  --billing-mode PROVISIONED \
  --provisioned-throughput ReadCapacityUnits=100,WriteCapacityUnits=100
```

3. Implement exponential backoff in application code

4. Use batch writes for multiple records:
```python
with dynamodb.batch_write_item(
    RequestItems={'table': items}
) as batch:
    pass
```

---

### Issue: High DynamoDB costs

**Symptoms**: Unexpected AWS bill

**Solutions**:
1. Enable DynamoDB Streams for efficient processing:
```typescript
stream: StreamSpecification.NEW_AND_OLD_IMAGES
```

2. Set TTL for automatic cleanup:
```typescript
ttl: {
  attributeName: 'expirationTime',
  enabled: true
}
```

3. Use DynamoDB reserved capacity for predictable usage:
```bash
aws dynamodb describe-reserved-capacity-offerings
```

4. Archive old data to S3:
```bash
aws dynamodb export-table-to-point-in-time \
  --table-arn arn:aws:dynamodb:region:account:table/name \
  --s3-bucket archive-bucket
```

---

## API Gateway Issues

### Issue: 403 Forbidden on API calls

**Symptoms**: API Gateway returns 403 Forbidden

**Solutions**:
1. Check API key is valid:
```bash
aws apigateway get-api-key --api-key your-api-key-id
```

2. Verify resource policy allows access:
```bash
aws apigateway get-resource-policy --rest-api-id api-id
```

3. Check AWS IAM permissions:
```bash
aws iam simulate-principal-policy \
  --policy-source-arn arn:aws:iam::account:user/user-name \
  --action-names apigateway:Invoke
```

---

### Issue: CORS errors in frontend

**Symptoms**: Browser console: `Access to XMLHttpRequest blocked by CORS policy`

**Solutions**:
1. Enable CORS on API Gateway:
```typescript
defaultCorsPreflightOptions: {
  allowOrigins: ['http://localhost:3000'],
  allowMethods: ['GET', 'POST'],
  allowHeaders: ['Content-Type']
}
```

2. For production, specify exact origins:
```typescript
allowOrigins: ['https://yourdomain.com']
```

3. Add credentials to requests:
```javascript
fetch(url, { credentials: 'include' })
```

---

## Deployment Issues

### Issue: "Insufficient capacity"

**Symptoms**: CloudFormation fails with capacity error

**Solutions**:
1. Check service quotas:
```bash
aws service-quotas get-service-quota \
  --service-code lambda \
  --quota-code L-4FBB7137
```

2. Request quota increase (AWS Console → Service Quotas)

3. Split deployment across regions

4. Clean up old resources:
```bash
aws cloudformation list-stacks --query \
  'StackSummaries[?StackStatus==`DELETE_COMPLETE`]'
```

---

### Issue: Stack rollback during deployment

**Symptoms**: CloudFormation rolls back with `CREATE_FAILED` status

**Solutions**:
1. Check failure reason:
```bash
aws cloudformation describe-stack-resources \
  --stack-name your-stack-name
```

2. Check CloudFormation events:
```bash
aws cloudformation describe-stack-events \
  --stack-name your-stack-name
```

3. Check Lambda function logs:
```bash
aws logs tail /aws/lambda/function-name --follow
```

4. Verify IAM permissions are correct

---

## Monitoring & Logging Issues

### Issue: No Lambda logs appearing in CloudWatch

**Symptoms**: CloudWatch log group exists but no logs

**Solutions**:
1. Verify Lambda has logging permissions:
```json
{
  "Effect": "Allow",
  "Action": [
    "logs:CreateLogGroup",
    "logs:CreateLogStream",
    "logs:PutLogEvents"
  ],
  "Resource": "arn:aws:logs:*:*:*"
}
```

2. Check log group exists:
```bash
aws logs describe-log-groups --log-group-name-prefix /aws/lambda
```

3. Create log group if missing:
```bash
aws logs create-log-group \
  --log-group-name /aws/lambda/data-pipeline-ingestion
```

4. Check log retention:
```bash
aws logs describe-log-groups \
  --log-group-name-prefix /aws/lambda
```

---

### Issue: "CloudWatch Insights query timeout"

**Symptoms**: CloudWatch Insights queries take >60 seconds

**Solutions**:
1. Narrow time range:
```
fields @timestamp, @message
| filter @timestamp > "2024-01-01T00:00:00Z"
| stats count() by @message
```

2. Filter early in query:
```
filter @message like /ERROR/
| stats count() as error_count
```

3. Limit result set:
```
fields @timestamp, @message
| limit 1000
```

---

## Performance Issues

### Issue: Dashboard loads slowly

**Symptoms**: React dashboard takes >5 seconds to load

**Solutions**:
1. Enable frontend caching:
```javascript
const cache = new Map();
export function cachedFetch(url) {
  if (cache.has(url)) return cache.get(url);
  // ... fetch and cache
}
```

2. Implement pagination:
```
GET /metrics?limit=100&offset=0
```

3. Use CloudFront for static assets:
```typescript
new cloudfront.Distribution(this, 'Distribution', {
  defaultBehavior: {
    origin: new origins.S3Origin(bucket)
  }
});
```

4. Optimize database queries:
```python
# Use GSI for common queries
table.query(
  KeyConditionExpression='entityId = :id',
  ProjectionExpression='batchId,timestamp,quality_score'
)
```

---

## How to Get Help

1. **Check logs**:
   ```bash
   aws logs tail /aws/lambda/function-name --follow
   ```

2. **Check metrics**:
   ```bash
   aws cloudwatch get-metric-statistics \
     --namespace AWS/Lambda \
     --metric-name Errors
   ```

3. **Review stack events**:
   ```bash
   aws cloudformation describe-stack-events --stack-name your-stack
   ```

4. **Enable X-Ray tracing**:
   ```bash
   aws lambda update-function-configuration \
     --function-name my-function \
     --tracing-config Mode=Active
   ```

5. **Contact AWS Support** (if you have support plan)

---

## Prevention Tips

1. **Monitor regularly**:
   - Set up CloudWatch alarms
   - Review logs daily
   - Check billing for anomalies

2. **Test before deploying**:
   - Run unit tests locally
   - Use staging environment
   - Load test before production

3. **Document changes**:
   - Keep deployment logs
   - Document configuration changes
   - Maintain runbooks

4. **Backup data**:
   - Enable S3 versioning
   - Use DynamoDB backups
   - Archive to Glacier regularly

---

For more help, see:
- [AWS Documentation](https://docs.aws.amazon.com)
- [GitHub Issues](https://github.com/your-org/aws-data-pipeline/issues)
- [Stack Overflow AWS Tag](https://stackoverflow.com/questions/tagged/amazon-web-services)
