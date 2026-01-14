#!/usr/bin/env python3
"""
Sample data generation script

Generates realistic e-commerce/sales data for pipeline testing.
Creates CSV and JSON files with intentional anomalies for validation testing.
"""

import csv
import json
import random
from datetime import datetime, timedelta
from pathlib import Path
import argparse


def generate_sample_data(num_records: int = 10000, output_format: str = 'both'):
    """
    Generate sample e-commerce data
    
    Args:
        num_records: Number of records to generate
        output_format: 'csv', 'json', or 'both'
    """
    
    categories = ['Electronics', 'Clothing', 'Home', 'Sports', 'Books', 'Food']
    payment_methods = ['credit_card', 'debit_card', 'paypal', 'bank_transfer']
    regions = ['US', 'EU', 'APAC', 'LATAM']
    
    records = []
    base_date = datetime.utcnow() - timedelta(days=30)
    
    for i in range(num_records):
        # Create intentional anomalies (5% of records)
        if random.random() < 0.05:
            # Anomalous record
            if random.random() < 0.5:
                # Invalid amount
                amount = random.choice([-100, 99999, None])
            else:
                # Missing data
                category = None
        else:
            # Normal record
            amount = round(random.uniform(10, 5000), 2)
            category = random.choice(categories)
        
        record = {
            'id': f'TXN-{i:07d}',
            'timestamp': (base_date + timedelta(
                hours=random.randint(0, 720),
                minutes=random.randint(0, 59)
            )).isoformat(),
            'amount': amount,
            'category': category,
            'user_id': f'USER-{random.randint(1, 1000):05d}',
            'payment_method': random.choice(payment_methods),
            'region': random.choice(regions),
            'status': random.choice(['completed', 'pending', 'failed']),
        }
        
        records.append(record)
    
    output_dir = Path('sample_data')
    output_dir.mkdir(exist_ok=True)
    
    if output_format in ['csv', 'both']:
        generate_csv(records, output_dir)
    
    if output_format in ['json', 'both']:
        generate_json(records, output_dir)
    
    print(f"Generated {num_records} sample records in {output_dir}")
    return records


def generate_csv(records: list, output_dir: Path):
    """Generate CSV file"""
    csv_file = output_dir / 'sample_data.csv'
    
    with open(csv_file, 'w', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=records[0].keys())
        writer.writeheader()
        writer.writerows(records)
    
    print(f"✓ CSV file created: {csv_file}")


def generate_json(records: list, output_dir: Path):
    """Generate JSON file"""
    json_file = output_dir / 'sample_data.json'
    
    data = {
        'batchId': f'BATCH-{datetime.utcnow().strftime("%Y%m%d%H%M%S")}',
        'timestamp': datetime.utcnow().isoformat(),
        'recordCount': len(records),
        'data': records
    }
    
    with open(json_file, 'w') as f:
        json.dump(data, f, indent=2)
    
    print(f"✓ JSON file created: {json_file}")


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description='Generate sample data for pipeline')
    parser.add_argument('--records', type=int, default=10000, help='Number of records')
    parser.add_argument('--format', choices=['csv', 'json', 'both'], default='both', help='Output format')
    
    args = parser.parse_args()
    
    generate_sample_data(num_records=args.records, output_format=args.format)
