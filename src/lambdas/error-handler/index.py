"""
Error Handler Lambda Function

Centralized error handling and alerting for the data pipeline.
Processes failed events and sends notifications.

Features:
- Error logging and classification
- Retry logic
- SNS notifications
- Error metrics tracking
"""

import json
import logging
import os
from datetime import datetime
from typing import Any, Dict

import boto3
from aws_lambda_powertools import Logger, Tracer, Metrics

# Initialize AWS Lambda Powertools
logger = Logger()
tracer = Tracer()
metrics = Metrics()

sns_client = boto3.client('sns')
cloudwatch = boto3.client('cloudwatch')

ENVIRONMENT = os.environ.get('ENVIRONMENT', 'dev')
ERROR_TOPIC_ARN = os.environ.get('ERROR_TOPIC_ARN')


@tracer.capture_lambda_handler
@logger.inject_lambda_context
@metrics.log_cold_start_metric
def handler(event: Dict[str, Any], context: Any) -> Dict[str, Any]:
    """
    Handle pipeline errors and route to appropriate channels.
    """
    try:
        logger.info(f"Error handler invoked")
        metrics.add_metadata(key="environment", value=ENVIRONMENT)
        
        # Parse error details
        error_info = extract_error_info(event)
        
        # Classify error
        error_type = classify_error(error_info)
        metrics.add_metadata(key="error_type", value=error_type)
        
        # Log error
        log_error(error_info, error_type)
        
        # Send notification if configured
        if ERROR_TOPIC_ARN:
            send_notification(error_info, error_type)
        
        # Record metric
        metrics.add_metric(name="pipeline_error", unit="Count", value=1)
        
        return {
            'statusCode': 200,
            'body': json.dumps({
                'message': 'Error processed',
                'errorType': error_type,
                'timestamp': datetime.utcnow().isoformat()
            })
        }
        
    except Exception as e:
        logger.exception(f"Critical error in error handler: {str(e)}")
        return {
            'statusCode': 500,
            'body': json.dumps({'error': 'Error handler failed'})
        }


def extract_error_info(event: Dict[str, Any]) -> Dict[str, Any]:
    """Extract error information from event."""
    return {
        'timestamp': datetime.utcnow().isoformat(),
        'source': event.get('source', 'unknown'),
        'detail': event.get('detail', {}),
        'errorMessage': event.get('detail', {}).get('errorMessage', ''),
        'functionName': event.get('detail', {}).get('functionName', ''),
    }


def classify_error(error_info: Dict[str, Any]) -> str:
    """Classify error type."""
    error_msg = error_info.get('errorMessage', '').lower()
    
    if 'timeout' in error_msg:
        return 'TIMEOUT'
    elif 'permission' in error_msg or 'access' in error_msg:
        return 'PERMISSION'
    elif 'resource' in error_msg:
        return 'RESOURCE_NOT_FOUND'
    elif 'throttl' in error_msg:
        return 'THROTTLING'
    else:
        return 'GENERAL'


def log_error(error_info: Dict[str, Any], error_type: str) -> None:
    """Log error to CloudWatch."""
    logger.error(
        f"Pipeline error occurred",
        extra={
            'errorType': error_type,
            'source': error_info['source'],
            'function': error_info['functionName'],
            'message': error_info['errorMessage']
        }
    )


def send_notification(error_info: Dict[str, Any], error_type: str) -> None:
    """Send SNS notification about error."""
    try:
        message = f"""
Pipeline Error Alert

Error Type: {error_type}
Time: {error_info['timestamp']}
Source: {error_info['source']}
Function: {error_info['functionName']}

Details:
{error_info['errorMessage']}
"""
        
        sns_client.publish(
            TopicArn=ERROR_TOPIC_ARN,
            Subject=f"Data Pipeline Error: {error_type}",
            Message=message
        )
        
        logger.info(f"Notification sent for {error_type}")
        
    except Exception as e:
        logger.error(f"Failed to send notification: {str(e)}")
