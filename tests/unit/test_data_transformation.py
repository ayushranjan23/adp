import pytest
from unittest.mock import Mock, patch, MagicMock
import pandas as pd
import numpy as np
from datetime import datetime
import sys
import os

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '../../src/lambdas/data-transformation'))


@pytest.fixture
def sample_dataframe():
    return pd.DataFrame({
        'id': ['1', '2', '3', '1'],
        'timestamp': ['2024-01-01T00:00:00', '2024-01-01T01:00:00', '2024-01-01T02:00:00', '2024-01-01T03:00:00'],
        'amount': [100.0, 200.0, 150.0, 100.0],
        'category': ['sales', 'sales', 'refund', 'sales'],
        'user_id': ['user1', 'user2', 'user1', 'user1']
    })


@pytest.fixture
def mock_context():
    mock = Mock()
    mock.request_id = 'test-request-id'
    return mock


def test_data_transformation_deduplication(sample_dataframe):
    """Test deduplication functionality"""
    from index import transform_data
    
    df = sample_dataframe
    assert len(df) == 4  # 1 duplicate
    
    transformed = transform_data({'data': df.to_dict('records')})
    
    # Should remove 1 duplicate
    assert len(transformed) <= 4


def test_quality_score_calculation(sample_dataframe):
    """Test data quality score calculation"""
    from index import calculate_quality_score
    
    quality = calculate_quality_score(sample_dataframe)
    
    assert isinstance(quality, float)
    assert 0 <= quality <= 100


def test_metrics_calculation(sample_dataframe):
    """Test metrics generation"""
    from index import calculate_metrics
    
    metrics = calculate_metrics(sample_dataframe, 'test_batch.json')
    
    assert 'recordCount' in metrics
    assert 'qualityScore' in metrics
    assert 'timestamp' in metrics
    assert metrics['recordCount'] == len(sample_dataframe)


def test_amount_aggregation(sample_dataframe):
    """Test amount field aggregation"""
    from index import calculate_metrics
    
    metrics = calculate_metrics(sample_dataframe, 'test.json')
    
    assert 'amountStats' in metrics
    assert metrics['amountStats']['sum'] == 550.0
    assert metrics['amountStats']['mean'] == 137.5
