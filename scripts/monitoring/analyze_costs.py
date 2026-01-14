#!/usr/bin/env python3
"""
Cost analysis and optimization script

Analyzes current AWS usage and provides cost optimization recommendations.
"""

import boto3
import json
from datetime import datetime, timedelta
from typing import Dict, List, Any

ce_client = boto3.client('ce')
pricing_client = boto3.client('pricing')


def analyze_costs(days: int = 30) -> Dict[str, Any]:
    """Analyze costs for the last N days"""
    
    end_date = datetime.utcnow().date()
    start_date = end_date - timedelta(days=days)
    
    print(f"Analyzing costs from {start_date} to {end_date}...")
    
    try:
        response = ce_client.get_cost_and_usage(
            TimePeriod={
                'Start': start_date.isoformat(),
                'End': end_date.isoformat()
            },
            Granularity='MONTHLY',
            Metrics=['UnblendedCost'],
            GroupBy=[
                {'Type': 'DIMENSION', 'Key': 'SERVICE'},
                {'Type': 'DIMENSION', 'Key': 'PURCHASE_TYPE'}
            ]
        )
        
        costs = {}
        for result in response['ResultsByTime']:
            for group in result['Groups']:
                service = group['Keys'][0]
                cost = float(group['Metrics']['UnblendedCost']['Amount'])
                
                if service not in costs:
                    costs[service] = 0
                costs[service] += cost
        
        return {
            'total_cost': sum(costs.values()),
            'service_breakdown': costs,
            'period_days': days
        }
        
    except Exception as e:
        print(f"Error analyzing costs: {str(e)}")
        return {}


def get_optimization_recommendations() -> List[str]:
    """Get cost optimization recommendations"""
    
    recommendations = []
    
    # Check DynamoDB usage
    dynamodb = boto3.client('dynamodb')
    try:
        tables = dynamodb.list_tables()['TableNames']
        for table in tables:
            table_info = dynamodb.describe_table(TableName=table)['Table']
            
            if table_info['BillingModeSummary']['BillingMode'] == 'PROVISIONED':
                recommendations.append(
                    f"📊 Table '{table}' uses provisioned billing. "
                    "Consider switching to on-demand for variable workloads."
                )
    except Exception as e:
        print(f"Error checking DynamoDB: {str(e)}")
    
    # Check RDS usage
    rds = boto3.client('rds')
    try:
        instances = rds.describe_db_instances()['DBInstances']
        for instance in instances:
            if not instance['MultiAZ']:
                recommendations.append(
                    f"🔄 RDS instance '{instance['DBInstanceIdentifier']}' is not multi-AZ. "
                    "Enable for high availability."
                )
    except Exception as e:
        print(f"Error checking RDS: {str(e)}")
    
    # Check Lambda usage
    lambda_client = boto3.client('lambda')
    try:
        functions = lambda_client.list_functions()['Functions']
        for func in functions:
            if func['Timeout'] > 300:
                recommendations.append(
                    f"⏱️  Lambda function '{func['FunctionName']}' has high timeout. "
                    "Consider optimizing execution time."
                )
    except Exception as e:
        print(f"Error checking Lambda: {str(e)}")
    
    # Check S3 usage
    s3 = boto3.client('s3')
    try:
        buckets = s3.list_buckets()['Buckets']
        for bucket in buckets:
            try:
                lifecycle = s3.get_bucket_lifecycle_configuration(
                    Bucket=bucket['Name']
                )
                if not lifecycle.get('Rules'):
                    recommendations.append(
                        f"♻️  S3 bucket '{bucket['Name']}' has no lifecycle policy. "
                        "Add to transition old data to Glacier."
                    )
            except s3.exceptions.NoSuchLifecycleConfiguration:
                recommendations.append(
                    f"♻️  S3 bucket '{bucket['Name']}' has no lifecycle policy. "
                    "Add to transition old data to Glacier."
                )
    except Exception as e:
        print(f"Error checking S3: {str(e)}")
    
    # General recommendations
    recommendations.extend([
        "💡 Enable AWS Cost Anomaly Detection for automated alerts",
        "📉 Use AWS Compute Savings Plans for predictable workloads",
        "🗑️  Clean up unused resources (old Lambda versions, unused buckets)",
        "📊 Use AWS Trusted Advisor for additional optimization tips",
        "🔍 Review and remove unattached EBS volumes and elastic IPs"
    ])
    
    return recommendations


def print_cost_report(cost_data: Dict[str, Any]):
    """Print formatted cost report"""
    
    if not cost_data:
        print("No cost data available")
        return
    
    print("\n" + "=" * 50)
    print("AWS COST ANALYSIS REPORT")
    print("=" * 50)
    
    print(f"\nTotal Cost (Last {cost_data['period_days']} days): " 
          f"${cost_data['total_cost']:.2f}")
    
    print("\nService Breakdown:")
    for service, cost in sorted(
        cost_data['service_breakdown'].items(),
        key=lambda x: x[1],
        reverse=True
    ):
        percentage = (cost / cost_data['total_cost']) * 100
        print(f"  {service:<30} ${cost:>10.2f} ({percentage:>5.1f}%)")
    
    # Monthly projection
    daily_rate = cost_data['total_cost'] / cost_data['period_days']
    monthly_projection = daily_rate * 30
    
    print(f"\nMonthly Projection: ${monthly_projection:.2f}")
    print(f"Yearly Projection: ${monthly_projection * 12:.2f}")
    
    print("\n" + "=" * 50)
    print("OPTIMIZATION RECOMMENDATIONS")
    print("=" * 50)
    
    recommendations = get_optimization_recommendations()
    for i, rec in enumerate(recommendations, 1):
        print(f"{i}. {rec}")


if __name__ == '__main__':
    import argparse
    
    parser = argparse.ArgumentParser(
        description='Analyze AWS costs and get optimization recommendations'
    )
    parser.add_argument('--days', type=int, default=30,
                       help='Number of days to analyze')
    
    args = parser.parse_args()
    
    cost_data = analyze_costs(days=args.days)
    print_cost_report(cost_data)
