"""
Report Generation Lambda Function

Generates aggregated reports from processed data.
Creates daily, weekly, and monthly summaries.

Features:
- Time-based aggregation
- Statistical analysis
- CSV/JSON export
- Trend detection
"""

import json
import logging
import os
from datetime import datetime, timedelta
from typing import Any, Dict, List

import boto3
import pandas as pd
from aws_lambda_powertools import Logger, Tracer, Metrics

# Initialize AWS Lambda Powertools
logger = Logger()
tracer = Tracer()
metrics = Metrics()

s3_client = boto3.client('s3')
dynamodb = boto3.resource('dynamodb')

PROCESSED_DATA_BUCKET = os.environ.get('PROCESSED_DATA_BUCKET')
METRICS_TABLE = os.environ.get('METRICS_TABLE')
ENVIRONMENT = os.environ.get('ENVIRONMENT', 'dev')


@tracer.capture_lambda_handler
@logger.inject_lambda_context
@metrics.log_cold_start_metric
def handler(event: Dict[str, Any], context: Any) -> Dict[str, Any]:
    """
    Main handler for report generation.
    
    Args:
        event: Lambda event
        context: Lambda context
        
    Returns:
        Report details
    """
    try:
        logger.info("Starting report generation")
        metrics.add_metadata(key="environment", value=ENVIRONMENT)
        
        # Retrieve processed data
        processed_data = retrieve_processed_data()
        
        if processed_data.empty:
            logger.warning("No processed data found for report generation")
            return {
                'statusCode': 204,
                'body': json.dumps({'message': 'No data available'})
            }
        
        # Generate reports
        daily_report = generate_daily_report(processed_data)
        weekly_report = generate_weekly_report(processed_data)
        
        # Store reports
        daily_key = store_report(daily_report, 'daily')
        weekly_key = store_report(weekly_report, 'weekly')
        
        logger.info(f"Reports generated: {daily_key}, {weekly_key}")
        metrics.add_metric(name="reports_generated", unit="Count", value=2)
        
        return {
            'statusCode': 200,
            'body': json.dumps({
                'message': 'Reports generated successfully',
                'reports': {
                    'daily': daily_key,
                    'weekly': weekly_key
                }
            })
        }
        
    except Exception as e:
        logger.exception(f"Error generating reports: {str(e)}")
        metrics.add_metric(name="report_generation_error", unit="Count", value=1)
        return {
            'statusCode': 500,
            'body': json.dumps({'error': str(e)})
        }


def retrieve_processed_data() -> pd.DataFrame:
    """Retrieve all processed data from current day."""
    try:
        today = datetime.utcnow().strftime('%Y/%m/%d')
        prefix = f"processed/{today}"
        
        # List all Parquet files for today
        response = s3_client.list_objects_v2(
            Bucket=PROCESSED_DATA_BUCKET,
            Prefix=prefix
        )
        
        if 'Contents' not in response:
            logger.info(f"No processed files found for {today}")
            return pd.DataFrame()
        
        # Read and combine all files
        dfs = []
        for obj in response['Contents']:
            try:
                file_obj = s3_client.get_object(Bucket=PROCESSED_DATA_BUCKET, Key=obj['Key'])
                df = pd.read_parquet(file_obj['Body'])
                dfs.append(df)
                logger.info(f"Loaded {len(df)} records from {obj['Key']}")
            except Exception as e:
                logger.warning(f"Error loading {obj['Key']}: {str(e)}")
        
        if dfs:
            combined_df = pd.concat(dfs, ignore_index=True)
            logger.info(f"Total records retrieved: {len(combined_df)}")
            return combined_df
        else:
            return pd.DataFrame()
            
    except Exception as e:
        logger.error(f"Error retrieving processed data: {str(e)}")
        raise


def generate_daily_report(df: pd.DataFrame) -> Dict[str, Any]:
    """Generate daily aggregation report."""
    try:
        report = {
            'reportType': 'daily',
            'generatedAt': datetime.utcnow().isoformat(),
            'date': datetime.utcnow().strftime('%Y-%m-%d'),
            'summary': {
                'totalRecords': len(df),
                'uniqueUsers': df['user_id'].nunique() if 'user_id' in df.columns else 0,
                'totalAmount': float(df['amount'].sum()) if 'amount' in df.columns else 0,
            }
        }
        
        # Category breakdown
        if 'category' in df.columns:
            category_summary = df.groupby('category').agg({
                'amount': 'sum',
                'id': 'count'
            }).rename(columns={'id': 'count'}).to_dict()
            report['categoryBreakdown'] = category_summary
        
        logger.info(f"Daily report generated with {report['summary']['totalRecords']} records")
        return report
        
    except Exception as e:
        logger.error(f"Error generating daily report: {str(e)}")
        raise


def generate_weekly_report(df: pd.DataFrame) -> Dict[str, Any]:
    """Generate weekly aggregation report."""
    try:
        report = {
            'reportType': 'weekly',
            'generatedAt': datetime.utcnow().isoformat(),
            'week': datetime.utcnow().strftime('%Y-W%V'),
            'summary': {
                'totalRecords': len(df),
                'avgAmountPerRecord': float(df['amount'].mean()) if 'amount' in df.columns else 0,
            }
        }
        
        logger.info(f"Weekly report generated")
        return report
        
    except Exception as e:
        logger.error(f"Error generating weekly report: {str(e)}")
        raise


def store_report(report: Dict[str, Any], report_type: str) -> str:
    """Store report in S3."""
    try:
        timestamp = datetime.utcnow().strftime('%Y%m%d_%H%M%S')
        key = f"reports/{report_type}/{timestamp}_{report_type}_report.json"
        
        s3_client.put_object(
            Bucket=PROCESSED_DATA_BUCKET,
            Key=key,
            Body=json.dumps(report, indent=2),
            ContentType='application/json'
        )
        
        logger.info(f"Stored report: {key}")
        return key
        
    except Exception as e:
        logger.error(f"Error storing report: {str(e)}")
        raise
