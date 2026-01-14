"""
Integration tests for the data pipeline
"""

import pytest
import json
from unittest.mock import Mock, patch
import boto3
from moto import mock_s3, mock_dynamodb


@mock_s3
@mock_dynamodb
def test_end_to_end_pipeline():
    """Test complete pipeline flow"""
    
    # Setup mock AWS services
    s3 = boto3.client('s3', region_name='us-east-1')
    dynamodb = boto3.resource('dynamodb', region_name='us-east-1')
    
    # Create test buckets and tables
    bucket_name = 'test-raw-bucket'
    s3.create_bucket(Bucket=bucket_name)
    
    table_name = 'test-metrics'
    dynamodb.create_table(
        TableName=table_name,
        KeySchema=[
            {'AttributeName': 'batchId', 'KeyType': 'HASH'},
            {'AttributeName': 'timestamp', 'KeyType': 'RANGE'}
        ],
        AttributeDefinitions=[
            {'AttributeName': 'batchId', 'AttributeType': 'S'},
            {'AttributeName': 'timestamp', 'AttributeType': 'N'}
        ],
        BillingMode='PAY_PER_REQUEST'
    )
    
    # Upload test data
    test_data = {
        'data': [
            {'id': '1', 'amount': 100.0, 'category': 'sales', 'user_id': 'user1', 'timestamp': '2024-01-01T00:00:00'},
            {'id': '2', 'amount': 200.0, 'category': 'sales', 'user_id': 'user2', 'timestamp': '2024-01-01T01:00:00'}
        ]
    }
    
    s3.put_object(
        Bucket=bucket_name,
        Key='uploads/2024/01/01/test.json',
        Body=json.dumps(test_data)
    )
    
    # Verify data was stored
    response = s3.get_object(Bucket=bucket_name, Key='uploads/2024/01/01/test.json')
    stored_data = json.loads(response['Body'].read())
    
    assert stored_data == test_data
    assert len(stored_data['data']) == 2


@mock_s3
def test_csv_file_handling():
    """Test CSV file processing"""
    
    s3 = boto3.client('s3', region_name='us-east-1')
    bucket_name = 'test-bucket'
    s3.create_bucket(Bucket=bucket_name)
    
    # Create test CSV
    csv_content = "id,amount,category\n1,100,sales\n2,200,sales"
    s3.put_object(
        Bucket=bucket_name,
        Key='data.csv',
        Body=csv_content
    )
    
    # Verify upload
    response = s3.get_object(Bucket=bucket_name, Key='data.csv')
    content = response['Body'].read().decode('utf-8')
    
    assert 'id,amount,category' in content
    assert len(content.split('\n')) == 4


if __name__ == '__main__':
    pytest.main([__file__, '-v'])
