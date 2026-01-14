# API Documentation

## Overview

The Data Pipeline API provides REST endpoints for data ingestion, transformation, and reporting.

**Base URL**: `https://api.example.com/v1`

## Authentication

Currently uses API Key authentication. Add to request headers:

```
Authorization: Bearer YOUR_API_KEY
Content-Type: application/json
```

## Endpoints

### Data Ingestion

#### POST /ingest

Upload data to the pipeline.

**Request**
```bash
curl -X POST https://api.example.com/v1/ingest \
  -H "Authorization: Bearer YOUR_API_KEY" \
  -H "Content-Type: application/json" \
  -d '{
    "data": [
      {
        "id": "1",
        "timestamp": "2024-01-01T00:00:00Z",
        "amount": 100.0,
        "category": "sales",
        "user_id": "user123"
      }
    ],
    "contentType": "application/json"
  }'
```

**Response** (202 Accepted)
```json
{
  "batchId": "550e8400-e29b-41d4-a716-446655440000",
  "message": "Data ingestion started",
  "recordCount": 1
}
```

**Error Response** (400 Bad Request)
```json
{
  "error": "Missing 'data' field in request body",
  "requestId": "abc123"
}
```

### Data Transformation

#### POST /transform

Trigger data transformation for a batch.

**Request**
```bash
curl -X POST https://api.example.com/v1/transform \
  -H "Authorization: Bearer YOUR_API_KEY" \
  -H "Content-Type: application/json" \
  -d '{
    "batchId": "550e8400-e29b-41d4-a716-446655440000"
  }'
```

**Response** (200 OK)
```json
{
  "message": "Data transformation completed",
  "recordCount": 1,
  "outputKey": "processed/2024/01/01/550e8400.parquet",
  "metrics": {
    "qualityScore": 95.5,
    "processingTimeMs": 1234
  }
}
```

### Reports

#### GET /reports

Retrieve generated reports.

**Query Parameters**
- `type`: `daily` or `weekly` (default: `daily`)
- `date`: YYYY-MM-DD format (default: today)

**Request**
```bash
curl -X GET "https://api.example.com/v1/reports?type=daily&date=2024-01-01" \
  -H "Authorization: Bearer YOUR_API_KEY"
```

**Response** (200 OK)
```json
{
  "reports": [
    {
      "reportType": "daily",
      "generatedAt": "2024-01-01T12:00:00Z",
      "date": "2024-01-01",
      "summary": {
        "totalRecords": 1000,
        "uniqueUsers": 250,
        "totalAmount": 50000.00
      },
      "categoryBreakdown": {
        "sales": {
          "sum": 40000.00,
          "count": 800
        },
        "refunds": {
          "sum": -10000.00,
          "count": 200
        }
      }
    }
  ]
}
```

### Metrics

#### GET /metrics

Fetch aggregated metrics and statistics.

**Query Parameters**
- `limit`: Number of records (default: 100, max: 1000)
- `startDate`: YYYY-MM-DD format
- `endDate`: YYYY-MM-DD format

**Request**
```bash
curl -X GET "https://api.example.com/v1/metrics?limit=50" \
  -H "Authorization: Bearer YOUR_API_KEY"
```

**Response** (200 OK)
```json
{
  "metrics": [
    {
      "batchId": "550e8400-e29b-41d4-a716-446655440000",
      "timestamp": 1704067200,
      "recordCount": 1000,
      "qualityScore": 95.5,
      "nullCount": 10,
      "duplicateCount": 0,
      "amountStats": {
        "sum": 50000.00,
        "mean": 50.00,
        "min": 10.00,
        "max": 500.00
      }
    }
  ]
}
```

## Error Codes

| Code | Status | Description |
|------|--------|-------------|
| 400 | Bad Request | Invalid request format or missing required fields |
| 401 | Unauthorized | Missing or invalid API key |
| 404 | Not Found | Resource not found |
| 422 | Unprocessable Entity | Data validation failed |
| 429 | Too Many Requests | Rate limit exceeded |
| 500 | Internal Server Error | Server error |
| 503 | Service Unavailable | Service temporarily unavailable |

## Rate Limiting

- **Limit**: 2000 requests per minute
- **Burst**: 5000 requests per second
- **Header**: `X-RateLimit-Remaining: 1999`

## Examples

### Python

```python
import requests
import json

API_KEY = 'your-api-key'
BASE_URL = 'https://api.example.com/v1'

headers = {
    'Authorization': f'Bearer {API_KEY}',
    'Content-Type': 'application/json'
}

# Ingest data
data = {
    'data': [
        {'id': '1', 'amount': 100.0, 'category': 'sales', 'user_id': 'user123'}
    ]
}

response = requests.post(
    f'{BASE_URL}/ingest',
    json=data,
    headers=headers
)

if response.status_code == 202:
    result = response.json()
    print(f"Batch ID: {result['batchId']}")
else:
    print(f"Error: {response.status_code} - {response.text}")
```

### JavaScript

```javascript
const API_KEY = 'your-api-key';
const BASE_URL = 'https://api.example.com/v1';

async function ingestData(data) {
  const response = await fetch(`${BASE_URL}/ingest`, {
    method: 'POST',
    headers: {
      'Authorization': `Bearer ${API_KEY}`,
      'Content-Type': 'application/json'
    },
    body: JSON.stringify({ data })
  });

  if (response.status === 202) {
    const result = await response.json();
    console.log(`Batch ID: ${result.batchId}`);
  } else {
    console.error(`Error: ${response.status}`);
  }
}
```

### cURL

```bash
# Ingest data
curl -X POST https://api.example.com/v1/ingest \
  -H "Authorization: Bearer YOUR_API_KEY" \
  -H "Content-Type: application/json" \
  -d '{"data": [{"id": "1", "amount": 100.0}]}'

# Fetch reports
curl -X GET "https://api.example.com/v1/reports?type=daily" \
  -H "Authorization: Bearer YOUR_API_KEY"

# Get metrics
curl -X GET "https://api.example.com/v1/metrics" \
  -H "Authorization: Bearer YOUR_API_KEY"
```

## Webhook Events

Subscribe to pipeline events:

**Available Events**:
- `data.ingested` - Data successfully ingested
- `data.transformed` - Data transformation completed
- `data.failed` - Processing failed
- `report.generated` - Report generated

**Webhook Configuration**:
```json
{
  "url": "https://your-domain.com/webhooks/pipeline",
  "events": ["data.ingested", "data.transformed"],
  "secret": "your-webhook-secret"
}
```

---

For more information, visit the [full documentation](../README.md).
