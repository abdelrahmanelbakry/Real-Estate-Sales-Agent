"""Tests for API endpoints."""

import pytest
from fastapi.testclient import TestClient
from unittest.mock import Mock, AsyncMock, patch
import json
from datetime import datetime

from src.api.main import app


class TestAPIBasics:
    """Test basic API functionality."""
    
    @pytest.fixture
    def client(self):
        """Create test client."""
        return TestClient(app)
    
    def test_health_check(self, client):
        """Test health check endpoint."""
        response = client.get("/health")
        
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "healthy"
        assert "timestamp" in data
        assert "version" in data
    
    def test_api_info(self, client):
        """Test API info endpoint."""
        response = client.get("/")
        
        assert response.status_code == 200
        data = response.json()
        assert "name" in data
        assert "version" in data
        assert "description" in data
        assert "endpoints" in data
    
    def test_cors_headers(self, client):
        """Test CORS headers are present."""
        response = client.options("/health")
        
        # Should have CORS headers
        assert "access-control-allow-origin" in response.headers


class TestPropertyEndpoints:
    """Test property-related endpoints."""
    
    @pytest.fixture
    def client(self):
        """Create test client."""
        return TestClient(app)
    
    @pytest.fixture
    def sample_search_request(self):
        """Sample search request data."""
        return {
            "location": "New York, NY",
            "property_type": "house",
            "min_price": 200000,
            "max_price": 500000,
            "limit": 20
        }
    
    @patch('src.api.routes.property.IngestionManager')
    def test_search_properties_success(self, mock_manager_class, client, sample_search_request):
        """Test successful property search."""
        # Mock ingestion manager
        mock_manager = Mock()
        mock_manager_class.return_value = mock_manager
        
        # Mock search results
        mock_properties = [
            {
                'property_id': 'test_123',
                'address': '123 Test St',
                'city': 'New York',
                'state': 'NY',
                'zip_code': '10001',
                'price': 250000,
                'beds': 3,
                'baths': 2.5,
                'sqft': 2000,
                'source': 'zillow'
            }
        ]
        mock_manager.search_all_sources.return_value = mock_properties
        
        response = client.post("/api/v1/properties/search", json=sample_search_request)
        
        assert response.status_code == 200
        data = response.json()
        assert data["success"] is True
        assert data["count"] == 1
        assert len(data["properties"]) == 1
        assert data["properties"][0]["address"] == "123 Test St"
        assert data["properties"][0]["price"] == 250000
        
        mock_manager.search_all_sources.assert_called_once_with(
            location="New York, NY",
            property_type="house",
            min_price=200000,
            max_price=500000,
            limit_per_source=20
        )
    
    @patch('src.api.routes.property.IngestionManager')
    def test_search_properties_error(self, mock_manager_class, client, sample_search_request):
        """Test property search with error."""
        mock_manager = Mock()
        mock_manager_class.return_value = mock_manager
        mock_manager.search_all_sources.side_effect = Exception("Search failed")
        
        response = client.post("/api/v1/properties/search", json=sample_search_request)
        
        assert response.status_code == 500
        data = response.json()
        assert "detail" in data
    
    def test_search_properties_invalid_request(self, client):
        """Test property search with invalid request."""
        invalid_request = {
            "location": "",  # Empty location
            "min_price": -1000  # Negative price
        }
        
        response = client.post("/api/v1/properties/search", json=invalid_request)
        
        # Should handle validation error
        assert response.status_code == 422
    
    @patch('src.api.routes.property.IngestionManager')
    def test_get_property_details_success(self, mock_manager_class, client):
        """Test getting property details."""
        mock_manager = Mock()
        mock_manager_class.return_value = mock_manager
        
        # Mock property details
        mock_property = {
            'property_id': 'test_123',
            'address': '123 Test St',
            'city': 'New York',
            'state': 'NY',
            'zip_code': '10001',
            'price': 250000,
            'beds': 3,
            'baths': 2.5,
            'sqft': 2000,
            'source': 'zillow'
        }
        mock_manager.get_property_details.return_value = mock_property
        
        response = client.get("/api/v1/properties/test_123?source=zillow")
        
        assert response.status_code == 200
        data = response.json()
        assert data["property_id"] == "test_123"
        assert data["address"] == "123 Test St"
        assert data["price"] == 250000
        
        mock_manager.get_property_details.assert_called_once_with("test_123", "zillow")
    
    @patch('src.api.routes.property.IngestionManager')
    def test_get_property_details_not_found(self, mock_manager_class, client):
        """Test getting property details that don't exist."""
        mock_manager = Mock()
        mock_manager_class.return_value = mock_manager
        mock_manager.get_property_details.return_value = None
        
        response = client.get("/api/v1/properties/nonexistent?source=zillow")
        
        assert response.status_code == 404
        data = response.json()
        assert "detail" in data
        assert "not found" in data["detail"].lower()
    
    @patch('src.api.routes.property.IngestionManager')
    def test_ingest_properties_success(self, mock_manager_class, client):
        """Test starting property ingestion."""
        mock_manager = Mock()
        mock_manager_class.return_value = mock_manager
        
        response = client.post("/api/v1/properties/ingest?locations=New York,NY&locations=Boston,MA")
        
        assert response.status_code == 200
        data = response.json()
        assert data["success"] is True
        assert "task_id" in data
        assert data["status"] == "started"
        assert "Ingestion task started" in data["message"]
    
    def test_get_available_sources(self, client):
        """Test getting available data sources."""
        with patch('src.api.routes.property.settings') as mock_settings:
            mock_settings.enable_zillow_scraping = True
            mock_settings.enable_realtor_scraping = True
            mock_settings.enable_redfin_scraping = False
            
            response = client.get("/api/v1/properties/sources")
            
            assert response.status_code == 200
            data = response.json()
            assert "sources" in data
            assert len(data["sources"]) == 3
            
            # Check source details
            sources = {source["name"]: source for source in data["sources"]}
            assert sources["zillow"]["enabled"] is True
            assert sources["realtor"]["enabled"] is True
            assert sources["redfin"]["enabled"] is False
    
    @patch('src.api.routes.property.IngestionManager')
    def test_batch_ingest_properties(self, mock_manager_class, client):
        """Test batch property ingestion."""
        mock_manager = Mock()
        mock_manager_class.return_value = mock_manager
        
        batch_request = {
            "location": "New York, NY; Boston, MA",
            "property_type": "house",
            "limit_per_location": 25
        }
        
        response = client.post("/api/v1/properties/batch", json=batch_request)
        
        assert response.status_code == 200
        data = response.json()
        assert data["success"] is True
        assert "task_id" in data
        assert "Batch ingestion started" in data["message"]


class TestValuationEndpoints:
    """Test valuation-related endpoints."""
    
    @pytest.fixture
    def client(self):
        """Create test client."""
        return TestClient(app)
    
    @pytest.fixture
    def sample_valuation_request(self):
        """Sample valuation request."""
        return {
            "property_id": "test_123",
            "address": "123 Test St",
            "city": "New York",
            "state": "NY",
            "zip_code": "10001",
            "beds": 3,
            "baths": 2.5,
            "sqft": 2000,
            "year_built": 2000,
            "description": "Beautiful 3-bedroom house",
            "image_urls": ["http://example.com/image1.jpg"]
        }
    
    @patch('src.api.routes.valuation.PropertyValuator')
    def test_value_property_success(self, mock_valuator_class, client, sample_valuation_request):
        """Test successful property valuation."""
        # Mock valuator
        mock_valuator = Mock()
        mock_valuator_class.return_value = mock_valuator
        
        # Mock valuation result
        mock_valuation = Mock()
        mock_valuation.property_id = "test_123"
        mock_valuation.estimated_value = 250000
        mock_valuation.confidence_score = 0.85
        mock_valuation.value_range = {"low": 230000, "high": 270000}
        mock_valuation.comparable_properties = []
        mock_valuation.key_factors = ["Good location"]
        mock_valuation.adjustments = {"location_premium": 0.05}
        mock_valuation.valuation_method = "ensemble_ml"
        mock_valuation.valuation_timestamp = datetime.utcnow()
        
        mock_valuator.value_property.return_value = mock_valuation
        
        response = client.post("/api/v1/valuation/value", json=sample_valuation_request)
        
        assert response.status_code == 200
        data = response.json()
        assert data["success"] is True
        assert data["property_id"] == "test_123"
        assert data["estimated_value"] == 250000
        assert data["confidence_score"] == 0.85
        assert "value_range" in data
        assert data["value_range"]["low"] == 230000
        assert data["value_range"]["high"] == 270000
    
    @patch('src.api.routes.valuation.PropertyValuator')
    def test_value_property_error(self, mock_valuator_class, client, sample_valuation_request):
        """Test property valuation with error."""
        mock_valuator = Mock()
        mock_valuator_class.return_value = mock_valuator
        mock_valuator.value_property.return_value = None
        
        response = client.post("/api/v1/valuation/value", json=sample_valuation_request)
        
        assert response.status_code == 500
        data = response.json()
        assert "detail" in data
        assert "valuation failed" in data["detail"].lower()
    
    @patch('src.api.routes.valuation.MarketAnalyzer')
    def test_analyze_market_success(self, mock_analyzer_class, client):
        """Test successful market analysis."""
        mock_analyzer = Mock()
        mock_analyzer_class.return_value = mock_analyzer
        
        # Mock market metrics
        mock_metrics = Mock()
        mock_metrics.zip_code = "10001"
        mock_metrics.median_price = 240000
        mock_metrics.average_price_per_sqft = 120
        mock_metrics.price_trend = "increasing"
        mock_metrics.trend_percentage = 5.0
        mock_metrics.days_on_market = 45
        mock_metrics.inventory_level = "medium"
        mock_metrics.market_temperature = "warm"
        mock_metrics.price_volatility = 0.15
        mock_metrics.forecast_trend = "stable"
        mock_metrics.confidence_score = 0.8
        mock_metrics.last_updated = datetime.utcnow()
        
        mock_analyzer.analyze_market.return_value = mock_metrics
        
        response = client.post("/api/v1/valuation/market-analysis", json={"zip_code": "10001"})
        
        assert response.status_code == 200
        data = response.json()
        assert data["success"] is True
        assert data["zip_code"] == "10001"
        assert data["median_price"] == 240000
        assert data["price_trend"] == "increasing"
        assert data["confidence_score"] == 0.8
    
    @patch('src.api.routes.valuation.MarketAnalyzer')
    def test_analyze_market_not_found(self, mock_analyzer_class, client):
        """Test market analysis for unavailable ZIP code."""
        mock_analyzer = Mock()
        mock_analyzer_class.return_value = mock_analyzer
        mock_analyzer.analyze_market.return_value = None
        
        response = client.post("/api/v1/valuation/market-analysis", json={"zip_code": "99999"})
        
        assert response.status_code == 404
        data = response.json()
        assert "detail" in data
        assert "not available" in data["detail"].lower()
    
    @patch('src.api.routes.valuation.ComparableAnalyzer')
    def test_analyze_comparables_success(self, mock_analyzer_class, client, sample_valuation_request):
        """Test successful comparable analysis."""
        mock_analyzer = Mock()
        mock_analyzer_class.return_value = mock_analyzer
        
        # Mock comparable properties
        mock_comparables = [
            Mock()
        ]
        mock_analyzer.find_comparables.return_value = mock_comparables
        mock_analyzer.calculate_comparable_value.return_value = {"median": 245000}
        mock_analyzer._summarize_adjustments.return_value = {"total_adjustment": 5000}
        
        comparable_request = {
            "subject_property": sample_valuation_request,
            "max_distance": 5.0,
            "max_comparables": 10,
            "time_range_days": 180
        }
        
        response = client.post("/api/v1/valuation/comparable-analysis", json=comparable_request)
        
        assert response.status_code == 200
        data = response.json()
        assert data["success"] is True
        assert "comparable_value" in data
        assert "adjustments_summary" in data
    
    @patch('src.api.routes.valuation.PropertyValuator')
    def test_get_model_info(self, mock_valuator_class, client):
        """Test getting model information."""
        mock_valuator = Mock()
        mock_valuator_class.return_value = mock_valuator
        
        mock_valuator.get_model_info.return_value = {
            "random_forest": {
                "model_type": "random_forest",
                "is_trained": True,
                "feature_importance": {"beds": 0.3, "baths": 0.2}
            }
        }
        
        response = client.get("/api/v1/valuation/models/info")
        
        assert response.status_code == 200
        data = response.json()
        assert data["success"] is True
        assert "models" in data
        assert "total_models" in data
        assert "random_forest" in data["models"]
    
    def test_train_models(self, client):
        """Test starting model training."""
        response = client.post("/api/v1/valuation/models/train")
        
        assert response.status_code == 200
        data = response.json()
        assert data["success"] is True
        assert "task_id" in data
        assert "training task started" in data["message"]
    
    @patch('src.api.routes.valuation.MarketAnalyzer')
    def test_get_seasonal_trends(self, mock_analyzer_class, client):
        """Test getting seasonal trends."""
        mock_analyzer = Mock()
        mock_analyzer_class.return_value = mock_analyzer
        
        mock_analyzer.analyze_seasonal_trends.return_value = {
            "spring": {"avg_price": 260000, "volume": "high"},
            "summer": {"avg_price": 255000, "volume": "medium"},
            "fall": {"avg_price": 250000, "volume": "medium"},
            "winter": {"avg_price": 245000, "volume": "low"}
        }
        
        response = client.get("/api/v1/valuation/seasonal-trends/10001")
        
        assert response.status_code == 200
        data = response.json()
        assert data["success"] is True
        assert data["zip_code"] == "10001"
        assert "seasonal_trends" in data


class TestSalesEndpoints:
    """Test sales-related endpoints."""
    
    @pytest.fixture
    def client(self):
        """Create test client."""
        return TestClient(app)
    
    @pytest.fixture
    def sample_sales_request(self):
        """Sample sales recommendation request."""
        return {
            "property_id": "test_123",
            "property_data": {
                "address": "123 Test St",
                "city": "New York",
                "state": "NY",
                "beds": 3,
                "baths": 2.5,
                "sqft": 2000
            },
            "valuation_result": {
                "estimated_value": 250000,
                "confidence_score": 0.85
            },
            "urgent_sale": False
        }
    
    @patch('src.api.routes.sales.SalesRecommendationEngine')
    def test_get_sales_recommendations_success(self, mock_engine_class, client, sample_sales_request):
        """Test successful sales recommendations."""
        mock_engine = Mock()
        mock_engine_class.return_value = mock_engine
        
        # Mock recommendation
        mock_recommendation = Mock()
        mock_recommendation.property_id = "test_123"
        mock_recommendation.recommended_price_range = {"minimum": 240000, "optimal": 250000, "maximum": 260000}
        mock_recommendation.optimal_listing_price = 250000
        mock_recommendation.pricing_strategy = "competitive"
        mock_recommendation.best_time_to_sell = "Current market"
        mock_recommendation.expected_days_on_market = 45
        mock_recommendation.target_buyer_profile = {"demographics": ["families"]}
        mock_recommendation.key_selling_points = ["Spacious layout"]
        mock_recommendation.recommended_improvements = []
        mock_recommendation.marketing_channels = ["online_listings"]
        mock_recommendation.negotiation_tips = ["Be flexible"]
        mock_recommendation.market_positioning = "Competitive"
        mock_recommendation.confidence_score = 0.8
        mock_recommendation.reasoning = "Market analysis"
        mock_recommendation.recommendation_timestamp = datetime.utcnow()
        
        mock_engine.generate_sales_recommendation.return_value = mock_recommendation
        
        response = client.post("/api/v1/sales/recommendations", json=sample_sales_request)
        
        assert response.status_code == 200
        data = response.json()
        assert data["success"] is True
        assert data["property_id"] == "test_123"
        assert data["optimal_listing_price"] == 250000
        assert data["pricing_strategy"] == "competitive"
        assert data["expected_days_on_market"] == 45
    
    @patch('src.api.routes.sales.SalesRecommendationEngine')
    def test_get_sales_recommendations_error(self, mock_engine_class, client, sample_sales_request):
        """Test sales recommendations with error."""
        mock_engine = Mock()
        mock_engine_class.return_value = mock_engine
        mock_engine.generate_sales_recommendation.return_value = None
        
        response = client.post("/api/v1/sales/recommendations", json=sample_sales_request)
        
        assert response.status_code == 500
        data = response.json()
        assert "detail" in data
        assert "recommendations failed" in data["detail"].lower()
    
    @patch('src.api.routes.sales.PricingStrategy')
    def test_analyze_pricing_strategy_success(self, mock_strategy_class, client):
        """Test successful pricing strategy analysis."""
        mock_strategy = Mock()
        mock_strategy_class.return_value = mock_strategy
        
        # Mock pricing analysis
        mock_analysis = Mock()
        mock_analysis.property_id = "test_123"
        mock_analysis.recommended_strategy.value = "competitive"
        mock_analysis.optimal_price = 250000
        mock_analysis.price_range = {"minimum": 240000, "maximum": 260000}
        mock_analysis.market_positioning = "average"
        mock_analysis.competitive_analysis = {"total_comparables": 5}
        mock_analysis.price_elasticity = 0.5
        mock_analysis.time_to_sell_estimate = 45
        mock_analysis.confidence_score = 0.8
        mock_analysis.reasoning = "Market analysis"
        mock_analysis.analysis_timestamp = datetime.utcnow()
        
        mock_strategy.analyze_pricing_strategy.return_value = mock_analysis
        
        pricing_request = {
            "property_id": "test_123",
            "property_data": {"beds": 3, "baths": 2.5, "sqft": 2000},
            "valuation_result": {"estimated_value": 250000}
        }
        
        response = client.post("/api/v1/sales/pricing-strategy", json=pricing_request)
        
        assert response.status_code == 200
        data = response.json()
        assert data["success"] is True
        assert data["property_id"] == "test_123"
        assert data["recommended_strategy"] == "competitive"
        assert data["optimal_price"] == 250000
    
    @patch('src.api.routes.sales.MarketingOptimizer')
    def test_create_marketing_plan_success(self, mock_optimizer_class, client):
        """Test successful marketing plan creation."""
        mock_optimizer = Mock()
        mock_optimizer_class.return_value = mock_optimizer
        
        # Mock marketing plan
        mock_plan = Mock()
        mock_plan.property_id = "test_123"
        mock_plan.total_budget = 5000
        mock_plan.recommendations = []
        mock_plan.timeline = {"Week 1": "Launch"}
        mock_plan.target_audience = {"demographics": ["families"]}
        mock_plan.key_messages = ["Spacious layout"]
        mock_plan.success_metrics = {"expected_leads": 50}
        mock_plan.expected_roi = 1.2
        mock_plan.plan_duration_weeks = 8
        mock_plan.created_timestamp = datetime.utcnow()
        
        mock_optimizer.create_marketing_plan.return_value = mock_plan
        
        marketing_request = {
            "property_id": "test_123",
            "property_data": {"beds": 3, "baths": 2.5},
            "target_buyer_profile": {"demographics": ["families"]},
            "budget": 5000
        }
        
        response = client.post("/api/v1/sales/marketing-plan", json=marketing_request)
        
        assert response.status_code == 200
        data = response.json()
        assert data["success"] is True
        assert data["property_id"] == "test_123"
        assert data["total_budget"] == 5000
        assert data["expected_roi"] == 1.2
    
    def test_get_pricing_strategies(self, client):
        """Test getting available pricing strategies."""
        response = client.get("/api/v1/sales/pricing-strategies")
        
        assert response.status_code == 200
        data = response.json()
        assert data["success"] is True
        assert "strategies" in data
        
        strategies = data["strategies"]
        assert "competitive" in strategies
        assert "premium" in strategies
        assert "value_based" in strategies
        assert "market_penetration" in strategies
        assert "time_sensitive" in strategies
        
        # Check strategy structure
        for strategy_name, strategy_info in strategies.items():
            assert "name" in strategy_info
            assert "description" in strategy_info
            assert "best_for" in strategy_info
            assert "risk_level" in strategy_info
    
    def test_simulate_price_scenarios(self, client):
        """Test price scenario simulation."""
        request_data = {
            "base_price": 250000,
            "price_elasticity": 0.5,
            "scenarios": [-10, -5, 0, 5, 10]
        }
        
        response = client.post("/api/v1/sales/price-scenarios", json=request_data)
        
        assert response.status_code == 200
        data = response.json()
        assert data["success"] is True
        assert data["base_price"] == 250000
        assert data["price_elasticity"] == 0.5
        assert "scenarios" in data
        
        scenarios = data["scenarios"]
        assert len(scenarios) == 5
        assert "-10%" in scenarios
        assert "+10%" in scenarios
        
        # Check scenario structure
        for scenario_name, scenario_data in scenarios.items():
            assert "price" in scenario_data
            assert "demand_change" in scenario_data
            assert "time_to_sell_multiplier" in scenario_data
    
    def test_calculate_improvement_roi(self, client):
        """Test improvement ROI calculation."""
        improvements = [
            {
                "improvement": "Kitchen remodel",
                "estimated_cost": 25000,
                "expected_roi": 0.8
            },
            {
                "improvement": "Bathroom update",
                "estimated_cost": 10000,
                "expected_roi": 1.2
            }
        ]
        
        response = client.post("/api/v1/sales/improvement-roi", json=improvements)
        
        assert response.status_code == 200
        data = response.json()
        assert data["success"] is True
        assert "improvements" in data
        assert "total_investment" in data
        assert "total_roi_value" in data
        
        assert data["total_investment"] == 35000  # 25000 + 10000


class TestAnalysisEndpoints:
    """Test analysis-related endpoints."""
    
    @pytest.fixture
    def client(self):
        """Create test client."""
        return TestClient(app)
    
    @pytest.fixture
    def sample_analysis_request(self):
        """Sample analysis request."""
        return {
            "property_id": "test_123",
            "image_urls": ["http://example.com/image1.jpg", "http://example.com/image2.jpg"],
            "description": "Beautiful 3-bedroom house with modern kitchen"
        }
    
    @patch('src.api.routes.analysis.PropertyAnalyzer')
    def test_analyze_property_success(self, mock_analyzer_class, client, sample_analysis_request):
        """Test successful property analysis."""
        mock_analyzer = Mock()
        mock_analyzer_class.return_value = mock_analyzer
        
        # Mock analysis result
        mock_analysis = Mock()
        mock_analysis.property_id = "test_123"
        mock_analysis.overall_condition_score = 75
        mock_analysis.quality_score = 80
        mock_analysis.market_positioning = "above_average"
        mock_analysis.value_indicators = ["modern kitchen"]
        mock_analysis.concerns = ["minor wear"]
        mock_analysis.recommendations = ["fresh paint"]
        mock_analysis.renovation_priority = []
        mock_analysis.image_analysis = []
        mock_analysis.text_analysis = None
        mock_analysis.analysis_timestamp = datetime.utcnow()
        
        mock_analyzer.analyze_property.return_value = mock_analysis
        
        response = client.post("/api/v1/analysis/comprehensive", json=sample_analysis_request)
        
        assert response.status_code == 200
        data = response.json()
        assert data["success"] is True
        assert data["property_id"] == "test_123"
        assert data["overall_condition_score"] == 75
        assert data["quality_score"] == 80
        assert data["market_positioning"] == "above_average"
    
    @patch('src.api.routes.analysis.ImageAnalyzer')
    def test_analyze_images_success(self, mock_analyzer_class, client):
        """Test successful image analysis."""
        mock_analyzer = Mock()
        mock_analyzer_class.return_value = mock_analyzer
        
        # Mock image analysis result
        mock_result = Mock()
        mock_result.property_id = "test_123"
        mock_result.image_url = "image.jpg"
        mock_result.condition_score = 80
        mock_result.quality_score = 85
        mock_result.features_detected = ["modern kitchen"]
        mock_result.room_types = ["kitchen"]
        mock_result.condition_issues = []
        mock_result.upgrades_needed = []
        mock_result.estimated_age = "5 years"
        mock_result.overall_impression = "Good"
        mock_result.confidence_score = 0.8
        mock_result.analysis_timestamp = datetime.utcnow()
        
        mock_analyzer.analyze_property_images.return_value = [mock_result]
        mock_analyzer.get_property_image_summary.return_value = {
            "total_images_analyzed": 1,
            "average_condition_score": 80
        }
        
        image_request = {
            "property_id": "test_123",
            "image_urls": ["http://example.com/image1.jpg"]
        }
        
        response = client.post("/api/v1/analysis/images", json=image_request)
        
        assert response.status_code == 200
        data = response.json()
        assert data["success"] is True
        assert data["property_id"] == "test_123"
        assert data["total_images_analyzed"] == 1
        assert len(data["analysis_results"]) == 1
    
    @patch('src.api.routes.analysis.TextAnalyzer')
    def test_analyze_text_success(self, mock_analyzer_class, client):
        """Test successful text analysis."""
        mock_analyzer = Mock()
        mock_analyzer_class.return_value = mock_analyzer
        
        # Mock text analysis result
        mock_result = Mock()
        mock_result.property_id = "test_123"
        mock_result.key_features = ["3 bedrooms", "2 bathrooms"]
        mock_result.amenities = ["pool", "garage"]
        mock_result.property_highlights = ["modern kitchen"]
        mock_result.potential_concerns = []
        mock_result.sentiment_score = 0.5
        mock_result.quality_indicators = ["well maintained"]
        mock_result.renovation_mentions = []
        mock_result.location_benefits = ["good schools"]
        mock_result.market_positioning = "family home"
        mock_result.confidence_score = 0.8
        mock_result.analysis_timestamp = datetime.utcnow()
        
        mock_analyzer.analyze_property_description.return_value = mock_result
        
        text_request = {
            "property_id": "test_123",
            "description": "Beautiful 3-bedroom house with pool and garage"
        }
        
        response = client.post("/api/v1/analysis/text", json=text_request)
        
        assert response.status_code == 200
        data = response.json()
        assert data["success"] is True
        assert data["property_id"] == "test_123"
        assert data["sentiment_score"] == 0.5
        assert "3 bedrooms" in data["key_features"]
        assert "pool" in data["amenities"]
    
    def test_extract_keywords(self, client):
        """Test keyword extraction."""
        request_data = {
            "text": "Beautiful 3-bedroom house with modern kitchen and pool",
            "category": "all"
        }
        
        response = client.post("/api/v1/analysis/keywords", data=request_data)
        
        assert response.status_code == 200
        data = response.json()
        assert data["success"] is True
        assert "keywords" in data
        assert "keyword_count" in data
        assert isinstance(data["keywords"], list)
    
    def test_calculate_text_quality(self, client):
        """Test text quality calculation."""
        request_data = {
            "description": "Beautiful, spacious 3-bedroom home with modern kitchen featuring granite countertops and stainless steel appliances. This well-maintained property offers excellent curb appeal and is located in a desirable neighborhood with top-rated schools."
        }
        
        response = client.post("/api/v1/analysis/quality-score", data=request_data)
        
        assert response.status_code == 200
        data = response.json()
        assert data["success"] is True
        assert "quality_score" in data
        assert "quality_level" in data
        assert data["quality_score"] > 70  # Should be high quality
    
    @patch('src.api.routes.analysis.PropertyAnalyzer')
    def test_get_analysis_status(self, mock_analyzer_class, client):
        """Test getting analysis status."""
        mock_analyzer = Mock()
        mock_analyzer_class.return_value = mock_analyzer
        
        # Mock analysis summary
        mock_analyzer.get_property_analysis_summary.return_value = {
            "property_id": "test_123",
            "overall_condition_score": 75,
            "analysis_timestamp": "2023-01-01T12:00:00"
        }
        
        mock_analyzer.get_property_image_summary.return_value = {
            "total_images_analyzed": 2,
            "analysis_summary": {"analysis_timestamp": "2023-01-01T12:00:00"}
        }
        
        response = client.get("/api/v1/analysis/analysis-status/test_123")
        
        assert response.status_code == 200
        data = response.json()
        assert data["success"] is True
        assert "status" in data
        assert data["status"]["property_id"] == "test_123"
        assert data["status"]["comprehensive_analysis"] is True
        assert data["status"]["image_analysis"] is True
        assert data["status"]["total_images_analyzed"] == 2


class TestAPIErrorHandling:
    """Test API error handling."""
    
    @pytest.fixture
    def client(self):
        """Create test client."""
        return TestClient(app)
    
    def test_404_error(self, client):
        """Test 404 error handling."""
        response = client.get("/api/v1/nonexistent/endpoint")
        
        assert response.status_code == 404
    
    def test_method_not_allowed(self, client):
        """Test method not allowed error."""
        response = client.put("/health")
        
        assert response.status_code == 405
    
    def test_invalid_json(self, client):
        """Test invalid JSON handling."""
        response = client.post(
            "/api/v1/properties/search",
            data="invalid json",
            headers={"Content-Type": "application/json"}
        )
        
        assert response.status_code == 422
    
    def test_missing_required_fields(self, client):
        """Test missing required fields."""
        incomplete_request = {
            "location": "New York, NY"
            # Missing other required fields
        }
        
        response = client.post("/api/v1/properties/search", json=incomplete_request)
        
        assert response.status_code == 422


class TestAPIPerformance:
    """Test API performance and limits."""
    
    @pytest.fixture
    def client(self):
        """Create test client."""
        return TestClient(app)
    
    def test_request_timeout_handling(self, client):
        """Test request timeout handling."""
        # This would test timeout scenarios
        # For now, just verify the endpoint exists
        response = client.get("/health")
        assert response.status_code == 200
    
    def test_large_payload_handling(self, client):
        """Test handling of large payloads."""
        # Create a large description
        large_description = "Beautiful house " * 1000
        
        request = {
            "property_id": "test_123",
            "description": large_description
        }
        
        response = client.post("/api/v1/analysis/quality-score", data=request)
        
        # Should either succeed or fail gracefully
        assert response.status_code in [200, 413, 422]
