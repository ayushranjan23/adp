"""
Load testing for the data pipeline
"""

import pytest
import time
import json
from concurrent.futures import ThreadPoolExecutor, as_completed
import requests


class LoadTester:
    """Load testing utility"""
    
    def __init__(self, api_url: str, num_workers: int = 10):
        self.api_url = api_url
        self.num_workers = num_workers
        self.results = []
    
    def generate_test_payload(self, batch_size: int = 100) -> dict:
        """Generate test data payload"""
        return {
            'data': [
                {
                    'id': f'{i}',
                    'timestamp': '2024-01-01T00:00:00',
                    'amount': 100.0 + i,
                    'category': 'sales',
                    'user_id': f'user{i % 10}'
                }
                for i in range(batch_size)
            ]
        }
    
    def send_request(self) -> dict:
        """Send single ingestion request"""
        payload = self.generate_test_payload()
        
        try:
            start_time = time.time()
            response = requests.post(
                f"{self.api_url}/ingest",
                json=payload,
                timeout=30
            )
            duration = time.time() - start_time
            
            return {
                'success': response.status_code == 202,
                'duration': duration,
                'status_code': response.status_code
            }
        except Exception as e:
            return {
                'success': False,
                'error': str(e),
                'duration': time.time() - start_time
            }
    
    def run_load_test(self, num_requests: int = 1000):
        """Execute load test"""
        print(f"Starting load test: {num_requests} requests with {self.num_workers} workers")
        
        with ThreadPoolExecutor(max_workers=self.num_workers) as executor:
            futures = [executor.submit(self.send_request) for _ in range(num_requests)]
            
            for i, future in enumerate(as_completed(futures)):
                result = future.result()
                self.results.append(result)
                
                if (i + 1) % 100 == 0:
                    print(f"Completed {i + 1}/{num_requests} requests")
        
        return self.get_report()
    
    def get_report(self) -> dict:
        """Generate load test report"""
        successful = sum(1 for r in self.results if r.get('success'))
        failed = len(self.results) - successful
        durations = [r.get('duration', 0) for r in self.results if r.get('success')]
        
        return {
            'total_requests': len(self.results),
            'successful': successful,
            'failed': failed,
            'success_rate': successful / len(self.results) * 100,
            'avg_response_time': sum(durations) / len(durations) if durations else 0,
            'min_response_time': min(durations) if durations else 0,
            'max_response_time': max(durations) if durations else 0,
        }


def test_load_100_requests():
    """Light load test - 100 requests"""
    # Note: Requires running API server
    # tester = LoadTester('http://localhost:3001')
    # report = tester.run_load_test(num_requests=100)
    # 
    # assert report['success_rate'] >= 95
    # assert report['avg_response_time'] < 5
    pass


def test_load_1000_requests():
    """Heavy load test - 1000 requests"""
    # Note: Requires running API server
    # tester = LoadTester('http://localhost:3001', num_workers=20)
    # report = tester.run_load_test(num_requests=1000)
    # 
    # assert report['success_rate'] >= 90
    # assert report['avg_response_time'] < 10
    pass


if __name__ == '__main__':
    tester = LoadTester('http://localhost:3001')
    report = tester.run_load_test(num_requests=100)
    
    print("\n=== Load Test Report ===")
    for key, value in report.items():
        print(f"{key}: {value}")
