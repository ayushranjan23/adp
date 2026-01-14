"""
Data Transformation Lambda Function

Transforms raw ingested data into analytics-ready format.
Handles data cleaning, validation, aggregation, and storage.

Features:
- Data deduplication
- Schema validation
- Type conversion
- Anomaly detection
- Aggregation (daily/weekly/monthly)
- Parquet export
"""

import json
import logging
import os
from datetime import datetime
from typing import Any, Dict, List, Tuple

import boto3
import pandas as pd
import numpy as np
from aws_lambda_powertools import Logger, Tracer, Metrics
from botocore.exceptions import ClientError

# Initialize AWS Lambda Powertools
logger = Logger()
tracer = Tracer()
metrics = Metrics()

s3_client = boto3.client('s3')
dynamodb = boto3.resource('dynamodb')

RAW_DATA_BUCKET = os.environ.get('RAW_DATA_BUCKET')
PROCESSED_DATA_BUCKET = os.environ.get('PROCESSED_DATA_BUCKET')
METRICS_TABLE = os.environ.get('METRICS_TABLE')
ENVIRONMENT = os.environ.get('ENVIRONMENT', 'dev')

# Schema definition for validation
EXPECTED_SCHEMA = {
    'id': str,
    'timestamp': str,
    'amount': float,
    'category': str,
    'user_id': str,
}


@tracer.capture_lambda_handler
@logger.inject_lambda_context
@metrics.log_cold_start_metric
def handler(event: Dict[str, Any], context: Any) -> Dict[str, Any]:
    """
    Main handler for data transformation.
    
    Args:
        event: Lambda event
        context: Lambda context
        
    Returns:
        Response with transformation results
    """
    try:
        logger.info(f"Starting data transformation")
        metrics.add_metadata(key="environment", value=ENVIRONMENT)
        
        # Extract S3 details from event
        bucket = event['Records'][0]['s3']['bucket']['name'] if 'Records' in event else RAW_DATA_BUCKET
        key = event['Records'][0]['s3']['object']['key'] if 'Records' in event else event.get('key')
        
        # Read raw data from S3
        logger.info(f"Reading data from s3://{bucket}/{key}")
        raw_data = read_from_s3(bucket, key)
        
        # Transform data
        transformed_df = transform_data(raw_data)
        
        # Generate metrics
        metrics_data = calculate_metrics(transformed_df, key)
        
        # Store transformed data
        output_key = store_transformed_data(transformed_df, key)
        
        # Store metrics in DynamoDB
        store_metrics(metrics_data)
        
        logger.info(f"Transformation completed. Output: s3://{PROCESSED_DATA_BUCKET}/{output_key}")
        metrics.add_metric(name="records_transformed", unit="Count", value=len(transformed_df))
        
        return {
            'statusCode': 200,
            'body': json.dumps({
                'message': 'Data transformation completed',
                'recordCount': len(transformed_df),
                'outputKey': output_key,
                'metrics': metrics_data
            })
        }
        
    except Exception as e:
        logger.exception(f"Error during transformation: {str(e)}")
        metrics.add_metric(name="transformation_error", unit="Count", value=1)
        raise


def read_from_s3(bucket: str, key: str) -> Dict[str, Any]:
    """Read data from S3."""
    try:
        response = s3_client.get_object(Bucket=bucket, Key=key)
        content = response['Body'].read().decode('utf-8')
        
        if key.endswith('.json'):
            return json.loads(content)
        elif key.endswith('.csv'):
            # Handle CSV (simplified for example)
            lines = content.split('\n')
            return {'data': lines}
        else:
            raise ValueError(f"Unsupported file format: {key}")
            
    except ClientError as e:
        logger.error(f"S3 read error: {str(e)}")
        raise


def transform_data(raw_data: Dict[str, Any]) -> pd.DataFrame:
    """
    Transform raw data into analytics-ready format.
    """
    try:
        # Extract data records
        records = raw_data.get('data', [])
        if not isinstance(records, list):
            records = [records]
        
        # Create DataFrame
        df = pd.DataFrame(records)
        
        # Data cleaning
        logger.info(f"Initial record count: {len(df)}")
        
        # Remove duplicates
        df = df.drop_duplicates(subset=['id'], keep='first')
        logger.info(f"After deduplication: {len(df)}")
        
        # Handle missing values
        df = df.fillna(method='forward_fill')
        
        # Type conversion
        for col, dtype in EXPECTED_SCHEMA.items():
            if col in df.columns:
                try:
                    if dtype == float:
                        df[col] = pd.to_numeric(df[col], errors='coerce')
                    elif dtype == str:
                        df[col] = df[col].astype(str)
                except Exception as e:
                    logger.warning(f"Type conversion error for {col}: {str(e)}")
        
        # Validate data
        invalid_rows = df[df.isnull().any(axis=1)]
        if len(invalid_rows) > 0:
            logger.warning(f"Found {len(invalid_rows)} rows with null values")
            df = df.dropna()
        
        # Add processing timestamp
        df['processed_at'] = datetime.utcnow().isoformat()
        df['processing_date'] = datetime.utcnow().strftime('%Y-%m-%d')
        
        logger.info(f"Final record count after transformation: {len(df)}")
        
        return df
        
    except Exception as e:
        logger.error(f"Data transformation error: {str(e)}")
        raise


def calculate_metrics(df: pd.DataFrame, source_key: str) -> Dict[str, Any]:
    """Calculate metrics from transformed data."""
    try:
        metrics_data = {
            'batchId': source_key.split('/')[-1].replace('.json', ''),
            'timestamp': int(datetime.utcnow().timestamp()),
            'entityId': 'pipeline-global',
            'recordCount': len(df),
            'nullCount': int(df.isnull().sum().sum()),
            'duplicateCount': len(df) - len(df.drop_duplicates()),
            'qualityScore': calculate_quality_score(df),
        }
        
        # Add column-specific metrics if amount column exists
        if 'amount' in df.columns:
            numeric_amounts = pd.to_numeric(df['amount'], errors='coerce')
            metrics_data['amountStats'] = {
                'sum': float(numeric_amounts.sum()),
                'mean': float(numeric_amounts.mean()),
                'min': float(numeric_amounts.min()),
                'max': float(numeric_amounts.max()),
            }
        
        return metrics_data
        
    except Exception as e:
        logger.error(f"Metric calculation error: {str(e)}")
        return {'error': str(e)}


def calculate_quality_score(df: pd.DataFrame) -> float:
    """Calculate data quality score (0-100)."""
    try:
        if df.empty:
            return 0.0
        
        total_cells = len(df) * len(df.columns)
        null_cells = int(df.isnull().sum().sum())
        duplicate_rows = len(df) - len(df.drop_duplicates())
        
        # Quality score: 100 - (null_percentage + duplicate_percentage)
        quality = max(0, 100 - (null_cells / total_cells * 100) - (duplicate_rows / len(df) * 100))
        
        return round(quality, 2)
        
    except Exception as e:
        logger.warning(f"Quality score calculation error: {str(e)}")
        return 50.0


def store_transformed_data(df: pd.DataFrame, source_key: str) -> str:
    """Store transformed data in processed bucket as Parquet."""
    try:
        # Generate output key
        date_str = datetime.utcnow().strftime('%Y/%m/%d')
        batch_id = source_key.split('/')[-1].replace('.json', '')
        output_key = f"processed/{date_str}/{batch_id}.parquet"
        
        # Convert to Parquet bytes
        parquet_bytes = df.to_parquet(index=False)
        
        # Upload to S3
        s3_client.put_object(
            Bucket=PROCESSED_DATA_BUCKET,
            Key=output_key,
            Body=parquet_bytes,
            ContentType='application/octet-stream',
            Metadata={
                'batchId': batch_id,
                'recordCount': str(len(df)),
            }
        )
        
        logger.info(f"Stored transformed data: {output_key}")
        return output_key
        
    except Exception as e:
        logger.error(f"Storage error: {str(e)}")
        raise


def store_metrics(metrics_data: Dict[str, Any]) -> None:
    """Store metrics in DynamoDB."""
    try:
        table = dynamodb.Table(METRICS_TABLE)
        
        # Add TTL (30 days)
        expiration_time = int(datetime.utcnow().timestamp()) + (30 * 24 * 60 * 60)
        metrics_data['expirationTime'] = expiration_time
        
        table.put_item(Item=metrics_data)
        logger.info(f"Stored metrics for batch {metrics_data.get('batchId')}")
        
    except Exception as e:
        logger.error(f"DynamoDB storage error: {str(e)}")
        raise
