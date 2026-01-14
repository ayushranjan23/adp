"""
Data Ingestion Lambda Function

Handles incoming data uploads via API Gateway or S3 events.
Performs initial validation and stores data in raw data bucket.

Features:
- CSV/JSON file validation
- Data quality checks
- Error handling and logging
- Batch processing support
"""

import json
import logging
import os
import uuid
from datetime import datetime
from typing import Any, Dict, List

import boto3
from aws_lambda_powertools import Logger, Tracer, Metrics
from aws_lambda_powertools.utilities.data_classes.api_gateway_event import APIGatewayProxyEvent
from aws_lambda_powertools.utilities.data_classes.s3_event import S3Event
from botocore.exceptions import ClientError

# Initialize AWS Lambda Powertools
logger = Logger()
tracer = Tracer()
metrics = Metrics()

s3_client = boto3.client('s3')

RAW_DATA_BUCKET = os.environ.get('RAW_DATA_BUCKET')
PROCESSED_DATA_BUCKET = os.environ.get('PROCESSED_DATA_BUCKET')
ENVIRONMENT = os.environ.get('ENVIRONMENT', 'dev')


@tracer.capture_lambda_handler
@logger.inject_lambda_context
@metrics.log_cold_start_metric
def handler(event: Dict[str, Any], context: Any) -> Dict[str, Any]:
    """
    Main handler for data ingestion.
    
    Args:
        event: Lambda event (API Gateway or S3 event)
        context: Lambda context
        
    Returns:
        Response dictionary with status and details
    """
    try:
        logger.info(f"Received event: {json.dumps(event)}")
        metrics.add_metadata(key="environment", value=ENVIRONMENT)
        
        # Determine event source
        if 'Records' in event:
            # S3 event
            return handle_s3_event(event)
        elif 'body' in event:
            # API Gateway event
            return handle_api_gateway_event(event)
        else:
            raise ValueError("Unknown event type")
            
    except Exception as e:
        logger.exception(f"Error processing event: {str(e)}")
        metrics.add_metric(name="ingestion_error", unit="Count", value=1)
        return {
            'statusCode': 400,
            'body': json.dumps({
                'error': str(e),
                'requestId': context.request_id
            })
        }


def handle_api_gateway_event(event: Dict[str, Any]) -> Dict[str, Any]:
    """Handle API Gateway POST requests for data ingestion."""
    try:
        body = json.loads(event.get('body', '{}'))
        
        # Validate required fields
        if 'data' not in body:
            raise ValueError("Missing 'data' field in request body")
        
        data = body['data']
        
        # Validate data format
        if not isinstance(data, (list, dict)):
            raise ValueError("Data must be a list or dictionary")
        
        # Generate unique batch ID
        batch_id = str(uuid.uuid4())
        timestamp = datetime.utcnow().isoformat()
        
        # Create file key
        file_key = f"uploads/{datetime.utcnow().strftime('%Y/%m/%d')}/{batch_id}.json"
        
        # Prepare payload with metadata
        payload = {
            'batchId': batch_id,
            'timestamp': timestamp,
            'recordCount': len(data) if isinstance(data, list) else 1,
            'data': data,
            'metadata': {
                'source': 'api',
                'contentType': body.get('contentType', 'application/json'),
            }
        }
        
        # Upload to S3
        s3_client.put_object(
            Bucket=RAW_DATA_BUCKET,
            Key=file_key,
            Body=json.dumps(payload),
            ContentType='application/json',
            Metadata={
                'batchId': batch_id,
                'timestamp': timestamp,
            }
        )
        
        logger.info(f"Successfully uploaded batch {batch_id} to S3")
        metrics.add_metric(name="records_ingested", unit="Count", value=payload['recordCount'])
        
        return {
            'statusCode': 202,
            'body': json.dumps({
                'batchId': batch_id,
                'message': 'Data ingestion started',
                'recordCount': payload['recordCount']
            })
        }
        
    except Exception as e:
        logger.exception(f"Error handling API Gateway event: {str(e)}")
        raise


def handle_s3_event(event: Dict[str, Any]) -> Dict[str, Any]:
    """Handle S3 event notifications for file uploads."""
    try:
        s3_event = S3Event(event)
        
        processed_files = []
        
        for record in s3_event.records:
            bucket = record.s3.bucket.name
            key = record.s3.object.key
            
            logger.info(f"Processing S3 object: s3://{bucket}/{key}")
            
            try:
                # Get object metadata
                response = s3_client.head_object(Bucket=bucket, Key=key)
                file_size = response['ContentLength']
                
                # Validate file size (max 100MB for Lambda)
                if file_size > 100 * 1024 * 1024:
                    raise ValueError(f"File size {file_size} exceeds maximum allowed")
                
                # Get object content for validation
                obj = s3_client.get_object(Bucket=bucket, Key=key)
                content = obj['Body'].read().decode('utf-8')
                
                # Basic format validation
                if key.endswith('.json'):
                    json.loads(content)  # Validate JSON
                elif key.endswith('.csv'):
                    # Basic CSV validation
                    lines = content.split('\n')
                    if len(lines) < 2:
                        raise ValueError("CSV file must have at least 2 lines")
                
                processed_files.append({
                    'key': key,
                    'size': file_size,
                    'status': 'validated'
                })
                
                metrics.add_metric(name="file_validated", unit="Count", value=1)
                
            except Exception as e:
                logger.error(f"Error processing {key}: {str(e)}")
                processed_files.append({
                    'key': key,
                    'status': 'failed',
                    'error': str(e)
                })
                metrics.add_metric(name="validation_error", unit="Count", value=1)
        
        logger.info(f"Processed {len(processed_files)} files")
        
        return {
            'statusCode': 200,
            'body': json.dumps({
                'message': 'S3 event processed',
                'processedFiles': processed_files
            })
        }
        
    except Exception as e:
        logger.exception(f"Error handling S3 event: {str(e)}")
        raise
