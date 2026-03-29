"""Valuation models for real estate properties."""

import logging
import numpy as np
import pandas as pd
from typing import Dict, List, Optional, Any, Tuple
from dataclasses import dataclass
from datetime import datetime
import json
import joblib
import boto3
from botocore.exceptions import ClientError
from sklearn.ensemble import RandomForestRegressor, GradientBoostingRegressor
from sklearn.linear_model import LinearRegression
from sklearn.model_selection import train_test_split
from sklearn.metrics import mean_squared_error, r2_score, mean_absolute_error
from sklearn.preprocessing import StandardScaler

from ..config import settings

logger = logging.getLogger(__name__)


@dataclass
class ValuationResult:
    """Result of property valuation."""
    property_id: str
    estimated_value: float
    confidence_score: float
    value_range: Dict[str, float]
    comparable_properties: List[Dict[str, Any]]
    key_factors: List[str]
    adjustments: Dict[str, float]
    valuation_method: str
    valuation_timestamp: datetime
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for serialization."""
        return {
            'property_id': self.property_id,
            'estimated_value': self.estimated_value,
            'confidence_score': self.confidence_score,
            'value_range': self.value_range,
            'comparable_properties': self.comparable_properties,
            'key_factors': self.key_factors,
            'adjustments': self.adjustments,
            'valuation_method': self.valuation_method,
            'valuation_timestamp': self.valuation_timestamp.isoformat()
        }


class ValuationModel:
    """Machine learning model for property valuation."""
    
    def __init__(self, model_type: str = 'random_forest'):
        self.model_type = model_type
        self.model = None
        self.scaler = None
        self.is_trained = False
        self.feature_names = []
        
        # Initialize model based on type
        if model_type == 'random_forest':
            self.model = RandomForestRegressor(
                n_estimators=100,
                max_depth=10,
                min_samples_split=5,
                min_samples_leaf=2,
                random_state=42
            )
        elif model_type == 'gradient_boosting':
            self.model = GradientBoostingRegressor(
                n_estimators=100,
                max_depth=6,
                learning_rate=0.1,
                random_state=42
            )
        elif model_type == 'linear':
            self.model = LinearRegression()
        else:
            raise ValueError(f"Unknown model type: {model_type}")
        
        self.scaler = StandardScaler()
    
    def train(self, X: np.ndarray, y: np.ndarray) -> Dict[str, float]:
        """Train the valuation model."""
        try:
            # Split data for validation
            X_train, X_val, y_train, y_val = train_test_split(
                X, y, test_size=0.2, random_state=42
            )
            
            # Scale features
            X_train_scaled = self.scaler.fit_transform(X_train)
            X_val_scaled = self.scaler.transform(X_val)
            
            # Train model
            self.model.fit(X_train_scaled, y_train)
            
            # Evaluate on validation set
            y_pred = self.model.predict(X_val_scaled)
            
            # Calculate metrics
            mse = mean_squared_error(y_val, y_pred)
            mae = mean_absolute_error(y_val, y_pred)
            r2 = r2_score(y_val, y_pred)
            
            self.is_trained = True
            
            return {
                'mse': mse,
                'mae': mae,
                'r2': r2,
                'rmse': np.sqrt(mse)
            }
            
        except Exception as e:
            logger.error(f"Error training model: {str(e)}")
            return {
                'mse': float('inf'),
                'mae': float('inf'),
                'r2': 0.0,
                'rmse': float('inf')
            }
    
    def predict(self, X: np.ndarray) -> np.ndarray:
        """Make predictions using the trained model."""
        if not self.is_trained:
            raise ValueError("Model must be trained before making predictions")
        
        X_scaled = self.scaler.transform(X)
        return self.model.predict(X_scaled)
    
    def get_feature_importance(self) -> Dict[str, float]:
        """Get feature importance from the model."""
        if not self.is_trained:
            return {}
        
        if hasattr(self.model, 'feature_importances_'):
            importance = self.model.feature_importances_
            return dict(zip(self.feature_names, importance))
        
        return {}
    
    def save_model(self, filepath: str):
        """Save the trained model to disk."""
        if not self.is_trained:
            raise ValueError("Model must be trained before saving")
        
        model_data = {
            'model': self.model,
            'scaler': self.scaler,
            'model_type': self.model_type,
            'feature_names': self.feature_names,
            'is_trained': self.is_trained
        }
        
        joblib.dump(model_data, filepath)
        logger.info(f"Model saved to {filepath}")
    
    def load_model(self, filepath: str):
        """Load a trained model from disk."""
        try:
            model_data = joblib.load(filepath)
            
            self.model = model_data['model']
            self.scaler = model_data['scaler']
            self.model_type = model_data['model_type']
            self.feature_names = model_data.get('feature_names', [])
            self.is_trained = model_data.get('is_trained', False)
            
            logger.info(f"Model loaded from {filepath}")
            
        except Exception as e:
            logger.error(f"Error loading model: {str(e)}")


class PropertyValuator:
    """Property valuation using multiple ML models."""
    
    def __init__(self):
        self.models = {
            'random_forest': ValuationModel('random_forest'),
            'gradient_boosting': ValuationModel('gradient_boosting'),
            'linear': ValuationModel('linear')
        }
        self.s3_client = boto3.client(
            's3',
            aws_access_key_id=settings.aws_access_key_id,
            aws_secret_access_key=settings.aws_secret_access_key,
            region_name=settings.aws_default_region
        )
    
    def extract_features(self, property_data: Dict[str, Any]) -> np.ndarray:
        """Extract features from property data for ML model."""
        features = []
        
        # Basic property features
        features.append(property_data.get('beds', 0))
        features.append(property_data.get('baths', 0))
        features.append(property_data.get('sqft', 0))
        features.append(property_data.get('lot_size', 0))
        features.append(property_data.get('year_built', 2000))
        
        # Age of property
        current_year = datetime.now().year
        features.append(current_year - property_data.get('year_built', 2000))
        
        # Property type encoding
        property_type = property_data.get('property_type', '').lower()
        type_encoding = [1 if 'house' in property_type else 0,
                         1 if 'apartment' in property_type else 0,
                         1 if 'condo' in property_type else 0,
                         1 if 'townhouse' in property_type else 0]
        features.extend(type_encoding)
        
        # Location features (would need geocoding in real implementation)
        # For now, use zip code as a feature
        zip_code = property_data.get('zip_code', '')
        if zip_code:
            # Extract first 3 digits for regional encoding
            zip_prefix = int(zip_code[:3]) if zip_code[:3].isdigit() else 0
            features.append(zip_prefix)
        else:
            features.append(0)
        
        # Quality indicators (if available from analysis)
        quality_score = property_data.get('quality_score', 50)
        condition_score = property_data.get('condition_score', 50)
        
        features.append(quality_score)
        features.append(condition_score)
        
        return np.array(features).reshape(1, -1)
    
    def train_models(self, training_data: List[Dict[str, Any]]) -> Dict[str, Dict[str, float]]:
        """Train all valuation models."""
        if not training_data:
            logger.warning("No training data provided")
            return {}
        
        # Prepare training data
        X_list = []
        y_list = []
        
        for prop in training_data:
            features = self.extract_features(prop)
            X_list.append(features)
            y_list.append(prop.get('price', 0))
        
        X = np.vstack(X_list)
        y = np.array(y_list)
        
        # Store feature names
        feature_names = [
            'beds', 'baths', 'sqft', 'lot_size', 'year_built', 'age',
            'type_house', 'type_apartment', 'type_condo', 'type_townhouse',
            'zip_prefix', 'quality_score', 'condition_score'
        ]
        
        # Train each model
        results = {}
        for model_name, model in self.models.items():
            logger.info(f"Training {model_name} model")
            
            # Set feature names
            model.feature_names = feature_names
            
            metrics = model.train(X, y)
            results[model_name] = metrics
        
        return results
    
    def value_property(self, property_data: Dict[str, Any]) -> Optional[ValuationResult]:
        """Value a property using trained models."""
        try:
            property_id = property_data.get('property_id', 'unknown')
            
            # Extract features
            X = self.extract_features(property_data)
            
            # Get predictions from all models
            predictions = {}
            for model_name, model in self.models.items():
                if model.is_trained:
                    pred = model.predict(X)[0]
                    predictions[model_name] = pred
                else:
                    logger.warning(f"Model {model_name} is not trained")
                    predictions[model_name] = 0
            
            # Ensemble prediction (weighted average)
            weights = {
                'random_forest': 0.4,
                'gradient_boosting': 0.4,
                'linear': 0.2
            }
            
            ensemble_value = sum(predictions[name] * weight for name, weight in weights.items())
            
            # Calculate confidence based on model agreement
            pred_values = list(predictions.values())
            pred_std = np.std(pred_values) if pred_values else 0
            confidence = max(0.0, 1.0 - (pred_std / 1000000))  # Normalize confidence
            
            # Determine value range
            std_deviation = pred_std if pred_std > 0 else ensemble_value * 0.1
            value_range = {
                'low': max(0, ensemble_value - std_deviation),
                'high': ensemble_value + std_deviation
            }
            
            # Extract key factors
            key_factors = self._extract_key_factors(property_data, predictions)
            
            # Calculate adjustments
            adjustments = self._calculate_adjustments(property_data, predictions)
            
            # Determine valuation method
            if all(model.is_trained for model in self.models.values()):
                valuation_method = 'ensemble_ml'
            else:
                valuation_method = 'basic_estimate'
            
            return ValuationResult(
                property_id=property_id,
                estimated_value=ensemble_value,
                confidence_score=confidence,
                value_range=value_range,
                comparable_properties=[],  # Would be populated by comparable analysis
                key_factors=key_factors,
                adjustments=adjustments,
                valuation_method=valuation_method,
                valuation_timestamp=datetime.utcnow()
            )
            
        except Exception as e:
            logger.error(f"Error valuing property: {str(e)}")
            return None
    
    def _extract_key_factors(self, property_data: Dict[str, Any], predictions: Dict[str, float]) -> List[str]:
        """Extract key factors affecting property value."""
        factors = []
        
        # Size-related factors
        sqft = property_data.get('sqft', 0)
        if sqft > 2500:
            factors.append("Large square footage")
        elif sqft < 1000:
            factors.append("Compact size")
        
        # Bedroom/bathroom ratio
        beds = property_data.get('beds', 0)
        baths = property_data.get('baths', 0)
        if beds > 0 and baths > 0:
            ratio = baths / beds
            if ratio > 1.5:
                factors.append("High bathroom-to-bedroom ratio")
            elif ratio < 0.5:
                factors.append("Low bathroom-to-bedroom ratio")
        
        # Age-related factors
        year_built = property_data.get('year_built', 2000)
        age = datetime.now().year - year_built
        if age < 5:
            factors.append("New construction")
        elif age > 30:
            factors.append("Historic property")
        elif age > 50:
            factors.append("Older property requiring updates")
        
        # Lot size factors
        lot_size = property_data.get('lot_size', 0)
        if lot_size > 10000:
            factors.append("Large lot size")
        elif lot_size > 0 and sqft > 0:
            lot_ratio = lot_size / sqft
            if lot_ratio > 3:
                factors.append("Spacious lot-to-home ratio")
        
        return factors[:5]  # Limit to top 5 factors
    
    def _calculate_adjustments(self, property_data: Dict[str, Any], predictions: Dict[str, float]) -> Dict[str, float]:
        """Calculate value adjustments based on property characteristics."""
        adjustments = {}
        
        # Age adjustments
        year_built = property_data.get('year_built', 2000)
        age = datetime.now().year - year_built
        if age < 5:
            adjustments['new_construction_premium'] = 0.05
        elif age > 30:
            adjustments['age_depreciation'] = -0.10
        elif age > 50:
            adjustments['age_depreciation'] = -0.15
        
        # Size adjustments
        sqft = property_data.get('sqft', 0)
        if sqft > 3000:
            adjustments['size_premium'] = 0.05
        elif sqft < 800:
            adjustments['size_discount'] = -0.08
        
        # Condition adjustments (if available)
        condition_score = property_data.get('condition_score', 50)
        if condition_score > 85:
            adjustments['condition_premium'] = 0.08
        elif condition_score < 40:
            adjustments['condition_discount'] = -0.12
        
        # Location adjustments (would be based on market analysis)
        # For now, use a simple zip code based adjustment
        zip_code = property_data.get('zip_code', '')
        if zip_code:
            # This is a simplified approach - in production would use detailed location analysis
            first_digit = int(zip_code[0]) if zip_code[0].isdigit() else 5
            if first_digit >= 8:  # Higher value areas
                adjustments['location_premium'] = 0.10
            elif first_digit <= 3:  # Lower value areas
                adjustments['location_discount'] = -0.05
        
        return adjustments
    
    def get_model_info(self) -> Dict[str, Dict[str, Any]]:
        """Get information about loaded models."""
        model_info = {}
        
        for model_name, model in self.models.items():
            model_info[model_name] = {
                'model_type': model.model_type,
                'is_trained': model.is_trained,
                'feature_importance': model.get_feature_importance()
            }
        
        return model_info
    
    async def load_latest_models(self):
        """Load the latest trained models from S3."""
        try:
            model_files = {
                'random_forest': 'valuation_random_forest_model.joblib',
                'gradient_boosting': 'valuation_gradient_boosting_model.joblib',
                'linear': 'valuation_linear_model.joblib'
            }
            
            for model_name, filename in model_files.items():
                try:
                    # Download from S3
                    s3_key = f"{settings.s3_processed_data_prefix}models/{filename}"
                    response = self.s3_client.get_object(
                        Bucket=settings.s3_bucket_name,
                        Key=s3_key
                    )
                    
                    # Save to temporary file and load
                    import tempfile
                    with tempfile.NamedTemporaryFile(delete=False) as tmp_file:
                        tmp_file.write(response['Body'].read())
                        tmp_file.flush()
                        
                        self.models[model_name].load_model(tmp_file.name)
                    
                    logger.info(f"Loaded {model_name} model from S3")
                    
                except ClientError as e:
                    if e.response['Error']['Code'] == 'NoSuchKey':
                        logger.warning(f"Model {filename} not found in S3")
                    else:
                        logger.error(f"Error loading {model_name} model: {str(e)}")
                        
        except Exception as e:
            logger.error(f"Error loading models from S3: {str(e)}")
    
    def save_models(self, training_results: Dict[str, Dict[str, float]]):
        """Save trained models to S3."""
        try:
            for model_name, model in self.models.items():
                if model.is_trained:
                    # Save to temporary file first
                    import tempfile
                    with tempfile.NamedTemporaryFile(delete=False, suffix='.joblib') as tmp_file:
                        model.save_model(tmp_file.name)
                        
                        # Upload to S3
                        s3_key = f"{settings.s3_processed_data_prefix}models/valuation_{model_name}_model.joblib"
                        
                        with open(tmp_file.name, 'rb') as f:
                            self.s3_client.put_object(
                                Bucket=settings.s3_bucket_name,
                                Key=s3_key,
                                Body=f.read(),
                                ContentType='application/octet-stream'
                            )
                    
                    logger.info(f"Saved {model_name} model to S3: {s3_key}")
                    
        except Exception as e:
            logger.error(f"Error saving models to S3: {str(e)}")
    
    def evaluate_model_performance(self, test_data: List[Dict[str, Any]]) -> Dict[str, Dict[str, float]]:
        """Evaluate model performance on test data."""
        if not test_data:
            return {}
        
        # Prepare test data
        X_list = []
        y_list = []
        
        for prop in test_data:
            features = self.extract_features(prop)
            X_list.append(features)
            y_list.append(prop.get('price', 0))
        
        X = np.vstack(X_list)
        y = np.array(y_list)
        
        # Evaluate each model
        results = {}
        for model_name, model in self.models.items():
            if not model.is_trained:
                continue
            
            # Make predictions
            X_scaled = model.scaler.transform(X)
            y_pred = model.model.predict(X_scaled)
            
            # Calculate metrics
            mse = mean_squared_error(y, y_pred)
            mae = mean_absolute_error(y, y_pred)
            r2 = r2_score(y, y_pred)
            
            results[model_name] = {
                'mse': mse,
                'mae': mae,
                'r2': r2,
                'rmse': np.sqrt(mse)
            }
        
        return results
