"""
Test setup and utilities
"""

import os
import boto3
from moto import mock_s3, mock_dynamodb, mock_lambda
import pytest

# Mock AWS services
@pytest.fixture(scope='session')
def aws_credentials():
    """Setup fake AWS credentials for testing"""
    os.environ['AWS_ACCESS_KEY_ID'] = 'testing'
    os.environ['AWS_SECRET_ACCESS_KEY'] = 'testing'
    os.environ['AWS_SECURITY_TOKEN'] = 'testing'
    os.environ['AWS_SESSION_TOKEN'] = 'testing'
    os.environ['AWS_DEFAULT_REGION'] = 'us-east-1'


@pytest.fixture
def s3_client(aws_credentials):
    """Create mocked S3 client"""
    with mock_s3():
        yield boto3.client('s3', region_name='us-east-1')


@pytest.fixture
def dynamodb_client(aws_credentials):
    """Create mocked DynamoDB client"""
    with mock_dynamodb():
        yield boto3.client('dynamodb', region_name='us-east-1')


@pytest.fixture
def lambda_client(aws_credentials):
    """Create mocked Lambda client"""
    with mock_lambda():
        yield boto3.client('lambda', region_name='us-east-1')


# Test fixtures
@pytest.fixture
def sample_event():
    """Sample Lambda event"""
    return {
        'Records': [
            {
                's3': {
                    'bucket': {'name': 'test-bucket'},
                    'object': {'key': 'test-file.json'}
                }
            }
        ]
    }


@pytest.fixture
def sample_context():
    """Sample Lambda context"""
    class MockContext:
        def __init__(self):
            self.function_name = 'test-function'
            self.function_version = '1'
            self.invoked_function_arn = 'arn:aws:lambda:us-east-1:123456789012:function:test-function'
            self.memory_limit_in_mb = 128
            self.aws_request_id = 'test-request-id'
            self.log_group_name = '/aws/lambda/test-function'
            self.log_stream_name = 'test-stream'
            self.remaining_time_in_millis = lambda: 30000
    
    return MockContext()
