"""Pytest configuration and fixtures."""

import pytest
import os
import sys
from unittest.mock import Mock, patch
from pathlib import Path

# Add src directory to Python path
src_path = Path(__file__).parent.parent / "src"
sys.path.insert(0, str(src_path))


@pytest.fixture(scope="session")
def test_config():
    """Test configuration fixture."""
    return {
        "test_aws_region": "us-east-1",
        "test_s3_bucket": "test-real-estate-bucket",
        "test_bedrock_model": "anthropic.claude-3-sonnet-20240229-v1:0"
    }


@pytest.fixture(autouse=True)
def mock_env_vars(monkeypatch):
    """Mock environment variables for testing."""
    monkeypatch.setenv("AWS_ACCESS_KEY_ID", "test_access_key")
    monkeypatch.setenv("AWS_SECRET_ACCESS_KEY", "test_secret_key")
    monkeypatch.setenv("AWS_DEFAULT_REGION", "us-east-1")
    monkeypatch.setenv("BEDROCK_REGION", "us-east-1")
    monkeypatch.setenv("S3_BUCKET_NAME", "test-bucket")
    monkeypatch.setenv("REDIS_HOST", "localhost")
    monkeypatch.setenv("REDIS_PORT", "6379")


@pytest.fixture
def mock_aws_services():
    """Mock AWS services for testing."""
    with patch('boto3.client') as mock_boto3:
        # Mock S3 client
        mock_s3 = Mock()
        # Mock Bedrock client
        mock_bedrock = Mock()
        
        def client_factory(service, **kwargs):
            if service == 's3':
                return mock_s3
            elif service == 'bedrock-runtime':
                return mock_bedrock
            else:
                return Mock()
        
        mock_boto3.side_effect = client_factory
        yield mock_s3, mock_bedrock


@pytest.fixture
def sample_property_data():
    """Sample property data for testing."""
    return {
        "property_id": "test_123",
        "address": "123 Test Street",
        "city": "Test City",
        "state": "TS",
        "zip_code": "12345",
        "price": 250000,
        "beds": 3,
        "baths": 2.5,
        "sqft": 2000,
        "lot_size": 5000,
        "year_built": 2000,
        "property_type": "house",
        "description": "Beautiful 3-bedroom house with modern kitchen",
        "image_urls": [
            "http://example.com/image1.jpg",
            "http://example.com/image2.jpg"
        ],
        "source": "test_source",
        "listing_url": "http://example.com/listing",
        "latitude": 40.7128,
        "longitude": -74.0060
    }


@pytest.fixture
def sample_valuation_result():
    """Sample valuation result for testing."""
    return {
        "property_id": "test_123",
        "estimated_value": 250000,
        "confidence_score": 0.85,
        "value_range": {
            "low": 230000,
            "high": 270000
        },
        "comparable_properties": [
            {
                "property_id": "comp_1",
                "address": "121 Test Street",
                "price": 245000,
                "similarity_score": 0.9
            }
        ],
        "key_factors": [
            "Good location",
            "Well maintained",
            "Modern kitchen"
        ],
        "adjustments": {
            "location_premium": 0.05,
            "condition_premium": 0.03,
            "size_discount": -0.02
        },
        "valuation_method": "ensemble_ml",
        "valuation_timestamp": "2023-01-01T12:00:00"
    }


@pytest.fixture
def sample_market_data():
    """Sample market data for testing."""
    return {
        "zip_code": "12345",
        "median_price": 240000,
        "average_price_per_sqft": 120,
        "price_trend": "increasing",
        "trend_percentage": 5.0,
        "days_on_market": 45,
        "inventory_level": "medium",
        "market_temperature": "warm",
        "price_volatility": 0.15,
        "forecast_trend": "stable",
        "confidence_score": 0.8,
        "last_updated": "2023-01-01T12:00:00"
    }


@pytest.fixture
def sample_training_data():
    """Sample training data for ML models."""
    import numpy as np
    import random
    
    training_data = []
    for i in range(100):
        training_data.append({
            "property_id": f"train_{i}",
            "address": f"{100 + i} Training St",
            "city": "Training City",
            "state": "TC",
            "zip_code": f"{random.randint(10000, 99999)}",
            "price": random.randint(100000, 1000000),
            "beds": random.randint(1, 6),
            "baths": random.choice([1, 1.5, 2, 2.5, 3, 3.5, 4]),
            "sqft": random.randint(800, 4000),
            "lot_size": random.randint(0, 15000),
            "year_built": random.randint(1950, 2023),
            "property_type": random.choice(["house", "apartment", "condo", "townhouse"]),
            "condition_score": random.uniform(30, 95),
            "quality_score": random.uniform(30, 95)
        })
    
    return training_data


@pytest.fixture
def mock_image_data():
    """Mock image data for testing."""
    # Small 1x1 PNG image (base64 encoded)
    return "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mNkYPhfDwAChwGA60e6kgAAAABJRU5ErkJggg=="


@pytest.fixture
def mock_bedrock_response():
    """Mock Bedrock API response."""
    import json
    from datetime import datetime
    
    return {
        "content": [
            {
                "text": json.dumps({
                    "condition_score": 75,
                    "quality_score": 80,
                    "features_detected": ["modern kitchen", "hardwood floors"],
                    "room_types": ["kitchen", "living room"],
                    "condition_issues": ["minor wear"],
                    "upgrades_needed": ["fresh paint"],
                    "estimated_age": "5-10 years",
                    "overall_impression": "Well-maintained property",
                    "confidence_score": 0.85
                })
            }
        ]
    }


@pytest.fixture
def mock_text_analysis_response():
    """Mock text analysis response."""
    import json
    
    return {
        "content": [
            {
                "text": json.dumps({
                    "key_features": ["3 bedrooms", "2 bathrooms", "2000 sqft"],
                    "amenities": ["pool", "garage", "modern kitchen"],
                    "property_highlights": ["Spacious layout", "Updated kitchen"],
                    "potential_concerns": ["Old roof"],
                    "sentiment_score": 0.3,
                    "quality_indicators": ["well maintained", "modern features"],
                    "renovation_mentions": ["new kitchen"],
                    "location_benefits": ["good schools", "shopping nearby"],
                    "market_positioning": "family home",
                    "confidence_score": 0.8
                })
            }
        ]
    }


@pytest.fixture
def mock_sales_recommendation_response():
    """Mock sales recommendation response."""
    import json
    
    return {
        "content": [
            {
                "text": json.dumps({
                    "recommended_price_range": {
                        "minimum": 240000,
                        "optimal": 250000,
                        "maximum": 260000
                    },
                    "pricing_strategy": "competitive",
                    "best_time_to_sell": "Current market conditions",
                    "expected_days_on_market": 45,
                    "target_buyer_profile": {
                        "demographics": ["families", "young professionals"],
                        "motivations": ["home ownership", "lifestyle upgrade"],
                        "preferences": ["good schools", "modern amenities"]
                    },
                    "key_selling_points": ["Spacious layout", "Modern kitchen", "Great location"],
                    "recommended_improvements": [
                        {
                            "improvement": "Fresh paint",
                            "priority": "low",
                            "estimated_cost": 2000,
                            "expected_roi": 1.2,
                            "timeline": "1 week"
                        }
                    ],
                    "marketing_channels": ["online_listings", "social_media", "open_houses"],
                    "negotiation_tips": ["Be prepared to negotiate", "Know your bottom line"],
                    "market_positioning": "Competitive pricing in family-friendly neighborhood",
                    "confidence_score": 0.85,
                    "reasoning": "Based on comprehensive market analysis and property features"
                })
            }
        ]
    }


class AsyncContextManagerMock:
    """Mock async context manager."""
    
    def __init__(self, return_value=None):
        self.return_value = return_value
    
    async def __aenter__(self):
        return self.return_value
    
    async def __aexit__(self, exc_type, exc_val, exc_tb):
        pass


@pytest.fixture
def mock_async_context():
    """Mock async context manager fixture."""
    return AsyncContextManagerMock


# Test markers for different test categories
def pytest_configure(config):
    """Configure pytest markers."""
    config.addinivalue_line(
        "markers", "unit: Unit tests (no external dependencies)"
    )
    config.addinivalue_line(
        "markers", "integration: Integration tests (may require external services)"
    )
    config.addinivalue_line(
        "markers", "slow: Slow running tests"
    )
    config.addinivalue_line(
        "markers", "aws: Tests that require AWS services"
    )
    config.addinivalue_line(
        "markers", "bedrock: Tests that require AWS Bedrock"
    )
    config.addinivalue_line(
        "markers", "s3: Tests that require S3"
    )


# Helper functions for tests
def create_mock_property_data(**overrides):
    """Create mock property data with optional overrides."""
    base_data = {
        "property_id": "test_property",
        "address": "123 Test St",
        "city": "Test City",
        "state": "TS",
        "zip_code": "12345",
        "price": 250000,
        "beds": 3,
        "baths": 2.5,
        "sqft": 2000,
        "lot_size": 5000,
        "year_built": 2000,
        "property_type": "house"
    }
    base_data.update(overrides)
    return base_data


def create_mock_valuation_result(**overrides):
    """Create mock valuation result with optional overrides."""
    base_result = {
        "property_id": "test_property",
        "estimated_value": 250000,
        "confidence_score": 0.85,
        "value_range": {"low": 230000, "high": 270000},
        "key_factors": ["Good location"],
        "adjustments": {"location_premium": 0.05},
        "valuation_method": "ensemble_ml"
    }
    base_result.update(overrides)
    return base_result


def assert_valid_property_data(data):
    """Assert that property data has required fields."""
    required_fields = ["property_id", "address", "city", "state", "zip_code"]
    for field in required_fields:
        assert field in data, f"Missing required field: {field}"
        assert data[field] is not None, f"Field {field} cannot be None"


def assert_valid_valuation_result(result):
    """Assert that valuation result has required fields."""
    required_fields = ["property_id", "estimated_value", "confidence_score", "value_range"]
    for field in required_fields:
        assert field in result, f"Missing required field: {field}"
        assert result[field] is not None, f"Field {field} cannot be None"
    
    # Validate value range
    assert "low" in result["value_range"]
    assert "high" in result["value_range"]
    assert result["value_range"]["high"] > result["value_range"]["low"]
    assert result["value_range"]["low"] <= result["estimated_value"] <= result["value_range"]["high"]


def assert_valid_analysis_result(result):
    """Assert that analysis result has required fields."""
    required_fields = ["property_id", "analysis_timestamp"]
    for field in required_fields:
        assert field in result, f"Missing required field: {field}"
        assert result[field] is not None, f"Field {field} cannot be None"
