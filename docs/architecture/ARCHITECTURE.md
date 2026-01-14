# Architecture Guide

## System Architecture Overview

### High-Level Flow

```
User/API Request
    ↓
API Gateway
    ↓
Lambda Functions (Concurrent Execution)
    ├→ Data Ingestion → S3 Raw Bucket
    ├→ Data Transformation → S3 Processed Bucket + DynamoDB
    └→ Report Generation → S3 Reports
    ↓
Frontend Dashboard (React)
    ↓
End User
```

## Component Details

### 1. Ingestion Layer

**AWS Lambda (data-ingestion)**
- Handles both API Gateway and S3 events
- Validates incoming data
- Stores in raw S3 bucket
- Generates batch IDs for tracking

**API Gateway**
- REST endpoint: POST /ingest
- Request validation
- Rate limiting (2000 req/min)
- CORS enabled

**S3 Raw Bucket**
- Lifecycle policy: Transition to Glacier after 90 days
- Versioning: Disabled (cost optimization)
- Encryption: S3-managed
- Event notifications to trigger transformation

### 2. Processing Layer

**AWS Lambda (data-transformation)**
- Triggered by S3 events automatically
- Processes data in parallel batches
- Implements:
  - Schema validation
  - Deduplication
  - Type conversion
  - Quality scoring
- Stores processed data as Parquet in S3
- Writes metrics to DynamoDB

**AWS Glue (Optional Enhancement)**
- More complex ETL workflows
- Serverless data integration
- Catalog for data discovery

**AWS Step Functions (Optional)**
- Orchestrates multi-step workflows
- Retry and error handling
- Visual workflow monitoring

### 3. Storage Layer

**S3 Processed Bucket**
- Parquet format (columnar, compressed)
- Versioning: Enabled
- Lifecycle: TTL 30 days for old versions
- Partitioned by date: `s3://bucket/processed/YYYY/MM/DD/`

**DynamoDB Metrics Table**
- Partition Key: `batchId`
- Sort Key: `timestamp`
- Global Secondary Index on `entityId`
- On-demand billing (auto-scales)
- TTL: 30 days automatic expiration
- Stores aggregated metrics and quality scores

**DynamoDB Benefits Over RDS**:
- Auto-scaling without provisioning
- Microsecond latency
- Fully managed (no maintenance)
- Built-in replication (high availability)
- Pay per request (cost optimization)

### 4. Analytics Layer

**CloudWatch Dashboards**
- Real-time metrics visualization
- Lambda performance (invocations, duration, errors)
- DynamoDB capacity (read/write units)
- S3 object counts

**CloudWatch Alarms**
- Lambda error rate > 5
- Lambda duration > 30 seconds
- DynamoDB write capacity > 1000
- Triggers SNS notifications

**QuickSight (Optional)**
- Advanced visualization
- Interactive dashboards
- Scheduled reports
- Direct S3 data source integration

### 5. API Layer

**API Gateway Endpoints**

| Method | Path | Function | Response |
|--------|------|----------|----------|
| POST | /ingest | Data Ingestion | 202 Accepted |
| POST | /transform | Transformation | 200 OK |
| GET | /reports | Report Generation | 200 OK |
| GET | /metrics | Metrics Fetch | 200 OK |

**Features**:
- Request/response transformation
- API keys and authorization
- CloudWatch logging
- X-Ray tracing (optional)

### 6. Monitoring & Logging

**CloudWatch Logs**
- Lambda execution logs
- Custom metrics via CloudWatch Agent
- Log groups with retention policies
- Metric filters for pattern matching

**CloudTrail**
- API call audit trail
- Resource modifications
- Authentication events
- Compliance tracking

**X-Ray (Optional)**
- Distributed tracing
- Service map visualization
- Performance bottleneck identification
- Error analysis

## Data Flow Detailed

### Scenario 1: CSV Upload via S3

1. User uploads CSV to S3
2. S3 triggers data-ingestion Lambda
3. Lambda validates file format
4. Raw data stored in S3 with metadata
5. S3 event notification triggers data-transformation
6. Transformation Lambda:
   - Reads Parquet file
   - Validates schema
   - Deduplicates records
   - Calculates quality score
   - Stores results in processed bucket
   - Writes metrics to DynamoDB
7. CloudWatch metrics updated
8. User views results in dashboard

### Scenario 2: Real-time API Ingestion

1. Frontend/Client sends POST to /ingest
2. API Gateway validates request
3. data-ingestion Lambda:
   - Creates batch ID
   - Validates data structure
   - Stores JSON to S3
   - Returns 202 Accepted
4. EventBridge rule triggers transformation
5. Same flow as Scenario 1 continues
6. Results available in dashboard within seconds

### Scenario 3: Report Generation

1. Scheduled EventBridge rule (daily at 2 AM)
2. Triggers report-generation Lambda
3. Lambda queries processed data from S3
4. Reads metrics from DynamoDB
5. Aggregates daily/weekly summaries
6. Stores report JSON to S3
7. Updates CloudWatch dashboard
8. SNS notification sent to stakeholders

## Scaling Architecture

### Horizontal Scaling

**Lambda Concurrency**:
- Default limit: 1,000 concurrent executions
- Auto-scales without intervention
- Reserved concurrency prevents throttling

**DynamoDB**:
- On-demand billing (best for variable load)
- Auto-scales read/write capacity
- Pay per request (no waste)

**S3**:
- Unlimited capacity
- 3,500 PUT/COPY/POST/DELETE per second per partition key
- Partition by date/ID for parallelism

### Vertical Scaling

**Lambda Memory**:
- Default: 512 MB
- Max: 10,240 MB (10 GB)
- More memory = More CPU = Faster execution
- Cost scales linearly with memory

**DynamoDB Capacity** (if using provisioned):
- Read capacity units: 4KB per unit
- Write capacity units: 1KB per unit
- Can adjust on-demand

### Cost Optimization

**Implemented**:
- On-demand DynamoDB (no waste)
- S3 lifecycle policies
- Lambda reserved concurrency
- CloudWatch log retention (2 weeks)
- Parquet format (compressed storage)

**Best Practices**:
- Right-size Lambda memory
- Use S3 intelligent tiering
- Archive old logs to Glacier
- Monitor unused resources
- Use S3 batch operations for bulk changes

## Security Architecture

### IAM Roles

**Lambda Execution Role**:
```json
{
  "Effect": "Allow",
  "Action": [
    "s3:GetObject",
    "s3:PutObject",
    "dynamodb:PutItem",
    "dynamodb:Query",
    "logs:CreateLogStream",
    "logs:PutLogEvents"
  ],
  "Resource": ["arn:aws:..."]
}
```

Implements least privilege principle.

### Encryption

**At Rest**:
- S3: AES-256 (managed keys)
- DynamoDB: AWS-managed encryption
- RDS: AWS KMS encryption

**In Transit**:
- HTTPS enforced for API Gateway
- TLS 1.2+ for AWS API calls
- VPC endpoints for private connectivity

### Network

**VPC Integration** (optional):
- Lambda in private subnets
- NAT gateway for S3/DynamoDB access
- Security groups restrict traffic
- No internet exposure

## High Availability & Disaster Recovery

### High Availability

**Multi-AZ by Default**:
- Lambda: Distributed across AZs
- DynamoDB: Auto-replication across AZs
- S3: Replicated across regions (option)

**Failover**:
- No single point of failure
- Auto-scaling handles temporary outages
- Route 53 health checks (optional)

### Disaster Recovery

**Backup Strategy**:
- S3 versioning enabled
- DynamoDB point-in-time recovery (optional)
- Cross-region replication (optional)
- Regular backups to Glacier

**Recovery**:
- RTO (Recovery Time Objective): < 1 hour
- RPO (Recovery Point Objective): < 1 day
- Automated backups via AWS Backup service

## Monitoring & Observability

### Key Metrics

**Lambda**:
- Invocations per minute
- Average duration
- Error rate
- Concurrent executions

**DynamoDB**:
- Read/write capacity consumed
- Throttling events
- Item count
- Query latency

**S3**:
- Object count
- Storage size
- Request rate
- Access patterns

**Application**:
- Data quality score
- Records processed
- Processing latency
- Error classification

### Alerting

**CloudWatch Alarms**:
- Lambda error rate > 5 → SNS
- DynamoDB write throttle → SNS
- Data quality < 90% → SNS
- Pipeline latency > 30s → SNS

### Logging

**Structured Logging**:
```python
logger.info("Processing batch", extra={
    "batchId": "550e8400...",
    "recordCount": 1000,
    "duration": 1234
})
```

All logs are JSON formatted for CloudWatch Insights queries.

## Technology Choices & Trade-offs

| Component | Choice | Why | Trade-offs |
|-----------|--------|-----|-----------|
| Lambda | Python 3.11 | Data-friendly, AWS integration | Cold starts, package size |
| DynamoDB | On-demand | Auto-scaling, no provisioning | Slightly higher per-req cost |
| S3 | Versioning Enabled | Data recovery, audit trail | Extra storage cost (~10%) |
| Parquet | Format | Compression, columnar (analytics) | Not human-readable |
| React | Frontend | Component-based, fast | Client-side rendering |
| TypeScript | CDK | Type safety, refactoring | Build step required |

## Alternative Architectures

### Option 1: Streaming (Kinesis)
- For real-time data streams
- Requires on-demand pricing
- Better for >1M events/second

### Option 2: Batch Processing (Glue)
- For large batch jobs
- More cost-effective for TB+ datasets
- Scheduled processing only

### Option 3: RDS Instead of DynamoDB
- Better for relational data
- SQL queries available
- Requires provisioning/maintenance

### Option 4: Redshift (Data Warehouse)
- Best for analytics at scale
- Columnar storage optimized
- High upfront cost

## Performance Optimization

### Implemented Optimizations

1. **Parquet Format**: 10x compression vs CSV
2. **Deduplication**: Reduces processing load
3. **Batch Processing**: Fewer Lambda invocations
4. **Indexing**: GSI on frequently queried fields
5. **Connection Pooling**: Reuse SDK connections
6. **Caching**: Frontend caching with TTL

### Bottlenecks & Solutions

| Bottleneck | Cause | Solution |
|-----------|-------|----------|
| S3 API rate | Partition key entropy | Add random prefix |
| Lambda timeout | Large file | Increase memory/timeout |
| DynamoDB throttle | Hot partition | Use better partition key |
| Network latency | Regional | Use VPC endpoints |
| Cold starts | First invocation | Reserved concurrency |

---

For implementation details, see [README.md](../../README.md).
