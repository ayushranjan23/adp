#!/usr/bin/env python3
"""
Monitoring setup script

Creates CloudWatch alarms, dashboards, and SNS topics for pipeline monitoring.
"""

import boto3
import json
from datetime import datetime

cloudwatch = boto3.client('cloudwatch')
sns = boto3.client('sns')


def setup_monitoring(environment: str = 'dev'):
    """Setup monitoring infrastructure"""
    
    print("Setting up CloudWatch monitoring...")
    
    # Create SNS topic for alarms
    topic_response = sns.create_topic(Name=f'data-pipeline-alerts-{environment}')
    topic_arn = topic_response['TopicArn']
    
    print(f"✓ SNS Topic created: {topic_arn}")
    
    # Subscribe to topic (add your email here)
    # sns.subscribe(
    #     TopicArn=topic_arn,
    #     Protocol='email',
    #     Endpoint='your-email@example.com'
    # )
    
    # Create CloudWatch dashboard
    dashboard_body = {
        'widgets': [
            {
                'type': 'metric',
                'properties': {
                    'metrics': [
                        ['AWS/Lambda', 'Invocations', {'stat': 'Sum'}],
                        ['.', 'Duration', {'stat': 'Average'}],
                        ['.', 'Errors', {'stat': 'Sum'}],
                    ],
                    'period': 300,
                    'stat': 'Average',
                    'region': 'us-east-1',
                    'title': 'Lambda Performance'
                }
            }
        ]
    }
    
    cloudwatch.put_dashboard(
        DashboardName=f'DataPipeline-{environment}',
        DashboardBody=json.dumps(dashboard_body)
    )
    
    print(f"✓ CloudWatch Dashboard created")
    
    # Create alarms
    alarms = [
        {
            'AlarmName': f'lambda-high-errors-{environment}',
            'MetricName': 'Errors',
            'Namespace': 'AWS/Lambda',
            'Statistic': 'Sum',
            'Period': 300,
            'EvaluationPeriods': 2,
            'Threshold': 10,
            'ComparisonOperator': 'GreaterThanThreshold',
            'AlarmActions': [topic_arn],
        },
        {
            'AlarmName': f'dynamodb-high-capacity-{environment}',
            'MetricName': 'ConsumedWriteCapacityUnits',
            'Namespace': 'AWS/DynamoDB',
            'Statistic': 'Sum',
            'Period': 300,
            'EvaluationPeriods': 2,
            'Threshold': 1000,
            'ComparisonOperator': 'GreaterThanThreshold',
            'AlarmActions': [topic_arn],
        }
    ]
    
    for alarm in alarms:
        cloudwatch.put_metric_alarm(**alarm)
        print(f"✓ Alarm created: {alarm['AlarmName']}")
    
    print(f"\nMonitoring setup complete!")
    print(f"SNS Topic ARN: {topic_arn}")


if __name__ == '__main__':
    import argparse
    
    parser = argparse.ArgumentParser()
    parser.add_argument('--environment', default='dev')
    args = parser.parse_args()
    
    setup_monitoring(environment=args.environment)
