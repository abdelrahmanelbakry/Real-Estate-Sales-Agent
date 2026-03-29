"""Tests for valuation modules."""

import pytest
import numpy as np
import pandas as pd
from unittest.mock import Mock, patch, MagicMock
from datetime import datetime

from src.valuation.models import ValuationModel, PropertyValuator, ValuationResult


class TestValuationModel:
    """Test ValuationModel class."""
    
    def test_model_initialization(self):
        """Test model initialization."""
        # Test different model types
        rf_model = ValuationModel('random_forest')
        assert rf_model.model_type == 'random_forest'
        assert rf_model.model is not None
        assert rf_model.scaler is not None
        assert not rf_model.is_trained
        
        gb_model = ValuationModel('gradient_boosting')
        assert gb_model.model_type == 'gradient_boosting'
        
        linear_model = ValuationModel('linear')
        assert linear_model.model_type == 'linear'
        
        # Test invalid model type
        with pytest.raises(ValueError):
            ValuationModel('invalid_type')
    
    def test_model_training(self):
        """Test model training."""
        model = ValuationModel('random_forest')
        
        # Create sample data
        X = np.random.rand(100, 5)
        y = np.random.rand(100) * 500000  # Random house prices
        
        # Train model
        metrics = model.train(X, y)
        
        assert model.is_trained
        assert 'mse' in metrics
        assert 'mae' in metrics
        assert 'r2' in metrics
        assert 'rmse' in metrics
        assert metrics['mse'] >= 0
        assert metrics['r2'] >= 0  # R2 should be non-negative
    
    def test_model_prediction(self):
        """Test model prediction."""
        model = ValuationModel('random_forest')
        
        # Create and train model
        X_train = np.random.rand(100, 5)
        y_train = np.random.rand(100) * 500000
        model.train(X_train, y_train)
        
        # Test prediction
        X_test = np.random.rand(10, 5)
        predictions = model.predict(X_test)
        
        assert len(predictions) == 10
        assert all(pred > 0 for pred in predictions)  # All predictions should be positive
        
        # Test prediction on untrained model
        untrained_model = ValuationModel('linear')
        with pytest.raises(ValueError):
            untrained_model.predict(X_test)
    
    def test_feature_importance(self):
        """Test feature importance extraction."""
        model = ValuationModel('random_forest')
        
        # Set up feature names
        model.feature_names = ['feature1', 'feature2', 'feature3']
        
        # Train model
        X = np.random.rand(100, 3)
        y = np.random.rand(100) * 500000
        model.train(X, y)
        
        # Get feature importance
        importance = model.get_feature_importance()
        
        assert len(importance) == 3
        assert 'feature1' in importance
        assert 'feature2' in importance
        assert 'feature3' in importance
        assert all(0 <= imp <= 1 for imp in importance.values())
    
    def test_model_save_load(self):
        """Test model saving and loading."""
        model = ValuationModel('random_forest')
        
        # Train model
        X = np.random.rand(100, 5)
        y = np.random.rand(100) * 500000
        model.train(X, y)
        
        # Save model
        import tempfile
        import os
        
        with tempfile.NamedTemporaryFile(delete=False) as tmp_file:
            tmp_path = tmp_file.name
        
        try:
            model.save_model(tmp_path)
            assert os.path.exists(tmp_path)
            
            # Create new model and load
            new_model = ValuationModel('random_forest')
            new_model.load_model(tmp_path)
            
            assert new_model.is_trained
            assert new_model.model_type == 'random_forest'
            assert new_model.feature_names == model.feature_names
            
        finally:
            if os.path.exists(tmp_path):
                os.unlink(tmp_path)


class TestPropertyValuator:
    """Test PropertyValuator class."""
    
    @pytest.fixture
    def valuator(self):
        """Create PropertyValuator instance."""
        return PropertyValuator()
    
    @pytest.fixture
    def sample_property_data(self):
        """Sample property data."""
        return {
            'property_id': 'test_123',
            'address': '123 Test St',
            'city': 'Test City',
            'state': 'TS',
            'zip_code': '12345',
            'beds': 3,
            'baths': 2.5,
            'sqft': 2000,
            'lot_size': 5000,
            'year_built': 2000,
            'property_type': 'house',
            'price': 250000
        }
    
    def test_feature_extraction(self, valuator, sample_property_data):
        """Test feature extraction from property data."""
        features = valuator.extract_features(sample_property_data)
        
        assert features.shape == (1, 13)  # Should extract 13 features
        assert features[0, 0] == 3  # beds
        assert features[0, 1] == 2.5  # baths
        assert features[0, 2] == 2000  # sqft
        assert features[0, 3] == 5000  # lot_size
        assert features[0, 4] == 2000  # year_built
        assert features[0, 5] >= 20  # age (current year - 2000)
        assert features[0, 6] == 1  # type_house (should be 1 for 'house')
        assert features[0, 7] == 0  # type_apartment
        assert features[0, 8] == 0  # type_condo
        assert features[0, 9] == 0  # type_townhouse
    
    def test_feature_extraction_apartment(self, valuator):
        """Test feature extraction for apartment."""
        property_data = {
            'beds': 2,
            'baths': 2,
            'sqft': 1200,
            'lot_size': 0,
            'year_built': 2015,
            'property_type': 'apartment',
            'zip_code': '12345'
        }
        
        features = valuator.extract_features(property_data)
        
        assert features[0, 6] == 0  # type_house
        assert features[0, 7] == 1  # type_apartment
        assert features[0, 8] == 0  # type_condo
        assert features[0, 9] == 0  # type_townhouse
    
    def test_feature_extraction_condo(self, valuator):
        """Test feature extraction for condo."""
        property_data = {
            'beds': 2,
            'baths': 2,
            'sqft': 1200,
            'lot_size': 0,
            'year_built': 2015,
            'property_type': 'condo',
            'zip_code': '12345'
        }
        
        features = valuator.extract_features(property_data)
        
        assert features[0, 6] == 0  # type_house
        assert features[0, 7] == 0  # type_apartment
        assert features[0, 8] == 1  # type_condo
        assert features[0, 9] == 0  # type_townhouse
    
    def test_train_models(self, valuator):
        """Test training all models."""
        # Create sample training data
        training_data = []
        for i in range(100):
            training_data.append({
                'beds': np.random.randint(1, 6),
                'baths': np.random.choice([1, 1.5, 2, 2.5, 3]),
                'sqft': np.random.randint(800, 3500),
                'lot_size': np.random.randint(0, 10000),
                'year_built': np.random.randint(1950, 2023),
                'property_type': np.random.choice(['house', 'apartment', 'condo']),
                'zip_code': f'{np.random.randint(100, 999):03d}',
                'price': np.random.randint(100000, 1000000)
            })
        
        results = valuator.train_models(training_data)
        
        assert len(results) == 3  # Should train 3 models
        assert 'random_forest' in results
        assert 'gradient_boosting' in results
        assert 'linear' in results
        
        # Check that all models are now trained
        for model in valuator.models.values():
            assert model.is_trained
    
    def test_value_property(self, valuator, sample_property_data):
        """Test property valuation."""
        # Train models first
        training_data = [sample_property_data.copy() for _ in range(10)]
        results = valuator.train_models(training_data)
        
        # Value the property
        valuation = valuator.value_property(sample_property_data)
        
        assert valuation is not None
        assert isinstance(valuation, ValuationResult)
        assert valuation.property_id == 'test_123'
        assert valuation.estimated_value > 0
        assert 0 <= valuation.confidence_score <= 1
        assert 'low' in valuation.value_range
        assert 'high' in valuation.value_range
        assert valuation.value_range['high'] > valuation.value_range['low']
        assert isinstance(valuation.key_factors, list)
        assert isinstance(valuation.adjustments, dict)
        assert valuation.valuation_timestamp is not None
    
    def test_value_property_untrained(self, valuator, sample_property_data):
        """Test property valuation with untrained models."""
        valuation = valuator.value_property(sample_property_data)
        
        # Should still return a result but with basic estimation
        assert valuation is not None
        assert valuation.valuation_method == 'basic_estimate'
    
    def test_extract_key_factors(self, valuator):
        """Test key factors extraction."""
        property_data = {
            'beds': 4,
            'baths': 3,
            'sqft': 3000,
            'year_built': 2020,
            'lot_size': 15000
        }
        
        predictions = {'rf': 500000, 'gb': 480000, 'linear': 520000}
        factors = valuator._extract_key_factors(property_data, predictions)
        
        assert isinstance(factors, list)
        assert len(factors) <= 5  # Should limit to 5 factors
        # Should detect large square footage
        assert any('square footage' in factor.lower() for factor in factors)
    
    def test_calculate_adjustments(self, valuator):
        """Test value adjustments calculation."""
        property_data = {
            'year_built': 2020,  # New construction
            'sqft': 3500,        # Large
            'condition_score': 90,  # Excellent
            'zip_code': '90210'  # High value area
        }
        
        predictions = {'rf': 500000, 'gb': 480000, 'linear': 520000}
        adjustments = valuator._calculate_adjustments(property_data, predictions)
        
        assert isinstance(adjustments, dict)
        assert 'new_construction_premium' in adjustments
        assert adjustments['new_construction_premium'] > 0
        assert 'size_premium' in adjustments
        assert adjustments['size_premium'] > 0
        assert 'condition_premium' in adjustments
        assert adjustments['condition_premium'] > 0
        assert 'location_premium' in adjustments
        assert adjustments['location_premium'] > 0
    
    def test_get_model_info(self, valuator):
        """Test getting model information."""
        info = valuator.get_model_info()
        
        assert len(info) == 3
        assert 'random_forest' in info
        assert 'gradient_boosting' in info
        assert 'linear' in info
        
        for model_name, model_info in info.items():
            assert 'model_type' in model_info
            assert 'is_trained' in model_info
            assert 'feature_importance' in model_info
    
    @patch('src.valuation.models.boto3.client')
    async def test_load_latest_models(self, mock_boto3, valuator):
        """Test loading models from S3."""
        # Mock S3 client
        mock_s3 = Mock()
        mock_boto3.return_value = mock_s3
        
        # Mock S3 response
        mock_response = Mock()
        mock_response.read.return_value = b'mock_model_data'
        mock_s3.get_object.return_value = mock_response
        
        # Mock joblib.load
        with patch('src.valuation.models.joblib.load') as mock_load:
            mock_model = Mock()
            mock_load.return_value = {
                'model': mock_model,
                'scaler': Mock(),
                'model_type': 'random_forest',
                'feature_names': ['test'],
                'is_trained': True
            }
            
            await valuator.load_latest_models()
            
            # Should attempt to load all 3 models
            assert mock_s3.get_object.call_count == 3
    
    def test_evaluate_model_performance(self, valuator):
        """Test model performance evaluation."""
        # Train models first
        training_data = []
        for i in range(50):
            training_data.append({
                'beds': np.random.randint(1, 6),
                'baths': np.random.choice([1, 1.5, 2, 2.5, 3]),
                'sqft': np.random.randint(800, 3500),
                'lot_size': np.random.randint(0, 10000),
                'year_built': np.random.randint(1950, 2023),
                'property_type': np.random.choice(['house', 'apartment']),
                'zip_code': f'{np.random.randint(100, 999):03d}',
                'price': np.random.randint(100000, 1000000)
            })
        
        valuator.train_models(training_data)
        
        # Create test data
        test_data = training_data[:10]  # Use first 10 as test data
        
        results = valuator.evaluate_model_performance(test_data)
        
        assert isinstance(results, dict)
        # Should have results for trained models
        for model_name, model in valuator.models.items():
            if model.is_trained:
                assert model_name in results
                assert 'mse' in results[model_name]
                assert 'mae' in results[model_name]
                assert 'r2' in results[model_name]
                assert 'rmse' in results[model_name]


class TestValuationResult:
    """Test ValuationResult dataclass."""
    
    def test_valuation_result_creation(self):
        """Test creating ValuationResult."""
        result = ValuationResult(
            property_id="test_123",
            estimated_value=250000,
            confidence_score=0.85,
            value_range={'low': 230000, 'high': 270000},
            comparable_properties=[],
            key_factors=['Large square footage', 'New construction'],
            adjustments={'new_construction_premium': 0.05},
            valuation_method='ensemble_ml',
            valuation_timestamp=datetime.utcnow()
        )
        
        assert result.property_id == "test_123"
        assert result.estimated_value == 250000
        assert result.confidence_score == 0.85
        assert result.value_range['low'] == 230000
        assert result.value_range['high'] == 270000
        assert len(result.key_factors) == 2
        assert 'new_construction_premium' in result.adjustments
        assert result.valuation_method == 'ensemble_ml'
    
    def test_valuation_result_to_dict(self):
        """Test converting ValuationResult to dictionary."""
        result = ValuationResult(
            property_id="test_123",
            estimated_value=250000,
            confidence_score=0.85,
            value_range={'low': 230000, 'high': 270000},
            comparable_properties=[],
            key_factors=['Large square footage'],
            adjustments={'new_construction_premium': 0.05},
            valuation_method='ensemble_ml',
            valuation_timestamp=datetime.utcnow()
        )
        
        result_dict = result.to_dict()
        
        assert isinstance(result_dict, dict)
        assert result_dict['property_id'] == "test_123"
        assert result_dict['estimated_value'] == 250000
        assert result_dict['confidence_score'] == 0.85
        assert result_dict['value_range']['low'] == 230000
        assert result_dict['value_range']['high'] == 270000
        assert isinstance(result_dict['key_factors'], list)
        assert isinstance(result_dict['adjustments'], dict)
        assert 'valuation_timestamp' in result_dict


# Integration tests
@pytest.mark.integration
class TestValuationIntegration:
    """Integration tests for valuation modules."""
    
    def test_full_valuation_pipeline(self):
        """Test full valuation pipeline."""
        valuator = PropertyValuator()
        
        # Create training data
        training_data = []
        for i in range(100):
            training_data.append({
                'property_id': f'test_{i}',
                'beds': np.random.randint(1, 6),
                'baths': np.random.choice([1, 1.5, 2, 2.5, 3]),
                'sqft': np.random.randint(800, 3500),
                'lot_size': np.random.randint(0, 10000),
                'year_built': np.random.randint(1950, 2023),
                'property_type': np.random.choice(['house', 'apartment', 'condo']),
                'zip_code': f'{np.random.randint(100, 999):03d}',
                'price': np.random.randint(100000, 1000000)
            })
        
        # Train models
        training_results = valuator.train_models(training_data)
        assert len(training_results) == 3
        
        # Value a test property
        test_property = training_data[0]
        valuation = valuator.value_property(test_property)
        
        assert valuation is not None
        assert isinstance(valuation, ValuationResult)
        assert valuation.property_id == test_property['property_id']
        assert valuation.estimated_value > 0
