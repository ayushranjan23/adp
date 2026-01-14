import pytest
from unittest.mock import Mock, patch, MagicMock
import json
import sys
import os

# Add lambda path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '../../src/lambdas/data-ingestion'))


@pytest.fixture
def mock_s3_client():
    with patch('boto3.client') as mock:
        yield mock.return_value


@pytest.fixture
def mock_context():
    mock = Mock()
    mock.request_id = 'test-request-id'
    mock.function_name = 'data-ingestion'
    return mock


def test_data_ingestion_api_gateway_event(mock_s3_client, mock_context):
    """Test API Gateway data ingestion"""
    from index import handler
    
    event = {
        'body': json.dumps({
            'data': [
                {'id': '1', 'amount': 100.0, 'category': 'sales'},
                {'id': '2', 'amount': 200.0, 'category': 'sales'}
            ],
            'contentType': 'application/json'
        })
    }
    
    mock_s3_client.put_object.return_value = {}
    
    response = handler(event, mock_context)
    
    assert response['statusCode'] == 202
    body = json.loads(response['body'])
    assert 'batchId' in body
    assert body['recordCount'] == 2
    mock_s3_client.put_object.assert_called_once()


def test_data_ingestion_missing_data(mock_s3_client, mock_context):
    """Test error handling for missing data"""
    from index import handler
    
    event = {
        'body': json.dumps({'contentType': 'application/json'})
    }
    
    response = handler(event, mock_context)
    
    assert response['statusCode'] == 400
    body = json.loads(response['body'])
    assert 'error' in body


def test_data_ingestion_s3_event(mock_s3_client, mock_context):
    """Test S3 event data ingestion"""
    from index import handler
    
    event = {
        'Records': [
            {
                's3': {
                    'bucket': {'name': 'test-bucket'},
                    'object': {'key': 'uploads/data.csv'}
                }
            }
        ]
    }
    
    mock_s3_client.head_object.return_value = {'ContentLength': 1024}
    mock_s3_client.get_object.return_value = {'Body': Mock(read=Mock(return_value=b'id,amount\n1,100'))}
    
    response = handler(event, mock_context)
    
    assert response['statusCode'] == 200
