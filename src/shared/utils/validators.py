"""
Shared utilities for Lambda functions and frontend.
"""

import hashlib
import json
from datetime import datetime
from typing import Any, Dict, List


class DataValidator:
    """Utility for data validation."""
    
    @staticmethod
    def validate_email(email: str) -> bool:
        """Validate email format."""
        import re
        pattern = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
        return re.match(pattern, email) is not None
    
    @staticmethod
    def validate_amount(amount: float) -> bool:
        """Validate amount is positive number."""
        try:
            val = float(amount)
            return val > 0
        except (ValueError, TypeError):
            return False
    
    @staticmethod
    def sanitize_input(data: str, max_length: int = 1000) -> str:
        """Sanitize user input."""
        return data.strip()[:max_length]


class DataTransformer:
    """Utility for data transformations."""
    
    @staticmethod
    def hash_pii(value: str) -> str:
        """Hash personally identifiable information."""
        return hashlib.sha256(value.encode()).hexdigest()[:16]
    
    @staticmethod
    def format_timestamp(ts: datetime) -> str:
        """Format timestamp to ISO 8601."""
        if isinstance(ts, str):
            return ts
        return ts.isoformat() if ts else None


class ResponseFormatter:
    """Utility for formatting API responses."""
    
    @staticmethod
    def success(data: Any, message: str = "Success", **kwargs) -> Dict[str, Any]:
        """Format successful response."""
        return {
            'success': True,
            'message': message,
            'data': data,
            'timestamp': datetime.utcnow().isoformat(),
            **kwargs
        }
    
    @staticmethod
    def error(message: str, error_code: str = "ERROR", **kwargs) -> Dict[str, Any]:
        """Format error response."""
        return {
            'success': False,
            'error': message,
            'code': error_code,
            'timestamp': datetime.utcnow().isoformat(),
            **kwargs
        }
