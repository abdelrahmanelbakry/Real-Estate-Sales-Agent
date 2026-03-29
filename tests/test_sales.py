"""Tests for sales modules."""

import pytest
from unittest.mock import Mock, AsyncMock, patch, MagicMock
from datetime import datetime
import json

from src.sales.recommendation_engine import SalesRecommendationEngine, SalesRecommendation
from src.sales.pricing_strategy import PricingStrategy, PricingAnalysis, PricingStrategy as PricingStrategyEnum
from src.sales.marketing_optimizer import MarketingOptimizer, MarketingPlan, MarketingRecommendation, MarketingChannel


class TestSalesRecommendationEngine:
    """Test SalesRecommendationEngine class."""
    
    @pytest.fixture
    def engine(self):
        """Create SalesRecommendationEngine instance."""
        return SalesRecommendationEngine()
    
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
            'price': 250000,
            'year_built': 2000
        }
    
    @pytest.fixture
    def sample_valuation_result(self):
        """Sample valuation result."""
        return {
            'estimated_value': 250000,
            'confidence_score': 0.85,
            'value_range': {'low': 230000, 'high': 270000},
            'market_position': 'average',
            'key_factors': ['Good location', 'Well maintained'],
            'adjustments': {'location_premium': 0.05}
        }
    
    def test_engine_initialization(self, engine):
        """Test engine initialization."""
        assert engine.model_id is not None
        assert engine.bedrock_client is not None
        assert engine.s3_client is not None
    
    def test_construct_sales_prompt(self, engine, sample_property_data, sample_valuation_result):
        """Test sales prompt construction."""
        prompt = engine._construct_sales_prompt(
            sample_property_data,
            sample_valuation_result,
            None,
            None
        )
        
        assert isinstance(prompt, str)
        assert len(prompt) > 0
        assert sample_property_data['address'] in prompt
        assert str(sample_valuation_result['estimated_value']) in prompt
        assert "recommended_price_range" in prompt
        assert "pricing_strategy" in prompt
        assert "target_buyer_profile" in prompt
    
    def test_parse_ai_recommendation(self, engine, sample_property_data, sample_valuation_result):
        """Test parsing AI recommendation."""
        property_id = "test_123"
        
        # Mock AI response
        ai_response = {
            'content': [
                {
                    'text': json.dumps({
                        "recommended_price_range": {
                            "minimum": 240000,
                            "optimal": 250000,
                            "maximum": 260000
                        },
                        "pricing_strategy": "competitive",
                        "best_time_to_sell": "Current market conditions",
                        "expected_days_on_market": 45,
                        "target_buyer_profile": {
                            "demographics": ["families"],
                            "motivations": ["home ownership"],
                            "preferences": ["good schools"]
                        },
                        "key_selling_points": ["Spacious layout", "Modern kitchen"],
                        "recommended_improvements": [
                            {
                                "improvement": "Fresh paint",
                                "priority": "low",
                                "estimated_cost": 2000,
                                "expected_roi": 1.2,
                                "timeline": "1 week"
                            }
                        ],
                        "marketing_channels": ["online_listings", "social_media"],
                        "negotiation_tips": ["Be prepared to negotiate"],
                        "market_positioning": "Competitive pricing",
                        "confidence_score": 0.85,
                        "reasoning": "Based on market analysis"
                    })
                }
            ]
        }
        
        recommendation = engine._parse_ai_recommendation(
            property_id,
            ai_response,
            sample_property_data,
            sample_valuation_result
        )
        
        assert isinstance(recommendation, SalesRecommendation)
        assert recommendation.property_id == property_id
        assert recommendation.optimal_listing_price == 250000
        assert recommendation.pricing_strategy == "competitive"
        assert recommendation.expected_days_on_market == 45
        assert recommendation.confidence_score == 0.85
        assert len(recommendation.key_selling_points) == 2
        assert len(recommendation.recommended_improvements) == 1
    
    def test_extract_fallback_recommendation(self, engine):
        """Test fallback recommendation extraction."""
        text = "This property is in excellent condition with modern features. Premium pricing recommended."
        
        recommendation = engine._extract_fallback_recommendation(text)
        
        assert isinstance(recommendation, dict)
        assert 'recommended_price_range' in recommendation
        assert 'pricing_strategy' in recommendation
        assert 'confidence_score' in recommendation
        
        # Should detect premium pricing
        assert recommendation['pricing_strategy'] == 'premium'
    
    def test_create_basic_recommendation(self, engine, sample_property_data, sample_valuation_result):
        """Test creating basic recommendation."""
        recommendation = engine._create_basic_recommendation(
            "test_123",
            sample_property_data,
            sample_valuation_result
        )
        
        assert isinstance(recommendation, SalesRecommendation)
        assert recommendation.property_id == "test_123"
        assert recommendation.optimal_listing_price == sample_valuation_result['estimated_value']
        assert recommendation.pricing_strategy == "competitive"
        assert recommendation.confidence_score == 0.6
    
    @pytest.mark.asyncio
    async def test_generate_sales_recommendation(self, engine, sample_property_data, sample_valuation_result):
        """Test generating sales recommendation."""
        with patch.object(engine, '_generate_ai_recommendation') as mock_ai:
            mock_ai.return_value = {
                'content': [
                    {
                        'text': json.dumps({
                            "recommended_price_range": {
                                "minimum": 240000,
                                "optimal": 250000,
                                "maximum": 260000
                            },
                            "pricing_strategy": "competitive",
                            "best_time_to_sell": "Current market",
                            "expected_days_on_market": 45,
                            "target_buyer_profile": {
                                "demographics": ["families"],
                                "motivations": ["home ownership"],
                                "preferences": ["good schools"]
                            },
                            "key_selling_points": ["Spacious"],
                            "recommended_improvements": [],
                            "marketing_channels": ["online_listings"],
                            "negotiation_tips": ["Be flexible"],
                            "market_positioning": "Competitive",
                            "confidence_score": 0.8,
                            "reasoning": "Market analysis"
                        })
                    }
                ]
            }
            
            with patch.object(engine, '_save_recommendation') as mock_save:
                recommendation = await engine.generate_sales_recommendation(
                    sample_property_data,
                    sample_valuation_result
                )
                
                assert isinstance(recommendation, SalesRecommendation)
                assert recommendation.property_id == sample_property_data['property_id']
                assert recommendation.optimal_listing_price == 250000
                assert recommendation.pricing_strategy == "competitive"
                
                mock_ai.assert_called_once()
                mock_save.assert_called_once()
    
    def test_calculate_improvement_roi(self, engine):
        """Test calculating improvement ROI."""
        improvements = [
            {
                'improvement': 'Kitchen remodel',
                'estimated_cost': 25000,
                'expected_roi': 0.8
            },
            {
                'improvement': 'Bathroom update',
                'estimated_cost': 10000,
                'expected_roi': 1.2
            }
        ]
        
        roi_improvements = engine.calculate_improvement_roi(improvements)
        
        assert isinstance(roi_improvements, list)
        assert len(roi_improvements) == 2
        
        # Check ROI calculations
        for imp in roi_improvements:
            assert 'roi_value' in imp
            assert 'payback_period_months' in imp
            assert 'net_gain' in imp
            assert imp['roi_value'] > 0
        
        # Should be sorted by ROI value
        assert roi_improvements[0]['roi_value'] >= roi_improvements[1]['roi_value']
    
    def test_generate_marketing_plan(self, engine):
        """Test generating marketing plan."""
        recommendation = SalesRecommendation(
            property_id="test_123",
            recommended_price_range={'minimum': 240000, 'optimal': 250000, 'maximum': 260000},
            optimal_listing_price=250000,
            pricing_strategy="competitive",
            best_time_to_sell="Current market",
            expected_days_on_market=45,
            target_buyer_profile={
                'demographics': ['families'],
                'motivations': ['home ownership'],
                'preferences': ['good schools']
            },
            key_selling_points=["Spacious layout"],
            recommended_improvements=[],
            marketing_channels=["online_listings", "social_media"],
            negotiation_tips=["Be flexible"],
            market_positioning="Competitive",
            confidence_score=0.8,
            reasoning="Market analysis",
            recommendation_timestamp=datetime.utcnow()
        )
        
        marketing_plan = engine.generate_marketing_plan(recommendation)
        
        assert isinstance(marketing_plan, dict)
        assert 'property_id' in marketing_plan
        assert 'target_price' in marketing_plan
        assert 'marketing_channels' in marketing_plan
        assert 'timeline' in marketing_plan
        assert 'target_audience' in marketing_plan
        assert 'key_messages' in marketing_plan
        assert 'success_metrics' in marketing_plan
        assert 'expected_roi' in marketing_plan
        assert 'plan_duration_weeks' in marketing_plan
    
    @pytest.mark.asyncio
    async def test_get_property_recommendation(self, engine):
        """Test getting property recommendation."""
        with patch.object(engine.s3_client, 'list_objects_v2') as mock_list:
            mock_list.return_value = {
                'Contents': [
                    {
                        'Key': 'sales_recommendations/test_123/20230101_120000.json',
                        'LastModified': datetime.utcnow()
                    }
                ]
            }
            
            with patch.object(engine.s3_client, 'get_object') as mock_get:
                mock_get.return_value.read.return_value = json.dumps({
                    'property_id': 'test_123',
                    'optimal_listing_price': 250000,
                    'pricing_strategy': 'competitive',
                    'confidence_score': 0.8,
                    'recommendation_timestamp': '2023-01-01T12:00:00'
                })
                
                recommendation = await engine.get_property_recommendation("test_123")
                
                assert recommendation is not None
                assert recommendation.property_id == "test_123"
                assert recommendation.optimal_listing_price == 250000


class TestPricingStrategy:
    """Test PricingStrategy class."""
    
    @pytest.fixture
    def pricing_analyzer(self):
        """Create PricingStrategy instance."""
        return PricingStrategy()
    
    @pytest.fixture
    def sample_property_data(self):
        """Sample property data."""
        return {
            'property_id': 'test_123',
            'beds': 3,
            'baths': 2.5,
            'sqft': 2000,
            'lot_size': 5000,
            'year_built': 2000,
            'property_type': 'house',
            'price': 250000,
            'condition_score': 75,
            'quality_score': 80
        }
    
    @pytest.fixture
    def sample_valuation_result(self):
        """Sample valuation result."""
        return {
            'estimated_value': 250000,
            'confidence_score': 0.85,
            'value_range': {'low': 230000, 'high': 270000}
        }
    
    @pytest.fixture
    def sample_market_data(self):
        """Sample market data."""
        return {
            'median_price': 240000,
            'average_price_per_sqft': 120,
            'price_trend': 'increasing',
            'trend_percentage': 5.0,
            'days_on_market': 45,
            'market_temperature': 'warm',
            'inventory_level': 'medium'
        }
    
    def test_analyze_pricing_strategy(self, pricing_analyzer, sample_property_data, sample_valuation_result, sample_market_data):
        """Test pricing strategy analysis."""
        analysis = pricing_analyzer.analyze_pricing_strategy(
            sample_property_data,
            sample_valuation_result,
            sample_market_data
        )
        
        assert isinstance(analysis, PricingAnalysis)
        assert analysis.property_id == sample_property_data['property_id']
        assert analysis.optimal_price > 0
        assert isinstance(analysis.recommended_strategy, PricingStrategyEnum)
        assert 'minimum' in analysis.price_range
        assert 'optimal' in analysis.price_range
        assert 'maximum' in analysis.price_range
        assert analysis.price_range['maximum'] > analysis.price_range['minimum']
        assert 0 <= analysis.price_elasticity <= 1
        assert analysis.time_to_sell_estimate > 0
        assert 0 <= analysis.confidence_score <= 1
    
    def test_calculate_market_multiplier(self, pricing_analyzer, sample_market_data):
        """Test market multiplier calculation."""
        multiplier = pricing_analyzer._calculate_market_multiplier(sample_market_data)
        
        assert isinstance(multiplier, float)
        assert multiplier > 0
        
        # Test with hot market
        hot_market = sample_market_data.copy()
        hot_market['market_temperature'] = 'hot'
        hot_market['price_trend'] = 'increasing'
        hot_market['inventory_level'] = 'low'
        
        hot_multiplier = pricing_analyzer._calculate_market_multiplier(hot_market)
        assert hot_multiplier > multiplier  # Should be higher for hot market
    
    def test_calculate_seasonal_multiplier(self, pricing_analyzer):
        """Test seasonal multiplier calculation."""
        # Test different seasons
        with patch('src.sales.pricing_strategy.datetime') as mock_datetime:
            # Spring (March)
            mock_datetime.now.return_value.month = 3
            spring_multiplier = pricing_analyzer._calculate_seasonal_multiplier()
            assert spring_multiplier > 1.0
            
            # Winter (December)
            mock_datetime.now.return_value.month = 12
            winter_multiplier = pricing_analyzer._calculate_seasonal_multiplier()
            assert winter_multiplier < 1.0
    
    def test_calculate_property_multiplier(self, pricing_analyzer, sample_property_data, sample_valuation_result):
        """Test property multiplier calculation."""
        multiplier = pricing_analyzer._calculate_property_multiplier(
            sample_property_data,
            sample_valuation_result
        )
        
        assert isinstance(multiplier, float)
        assert multiplier > 0
        
        # Test with excellent condition
        excellent_valuation = sample_valuation_result.copy()
        excellent_valuation['overall_condition_score'] = 90
        excellent_valuation['quality_score'] = 90
        
        excellent_multiplier = pricing_analyzer._calculate_property_multiplier(
            sample_property_data,
            excellent_valuation
        )
        assert excellent_multiplier > multiplier  # Should be higher for excellent condition
    
    def test_analyze_competition(self, pricing_analyzer):
        """Test competitive analysis."""
        comparable_properties = [
            {'price': 240000, 'days_on_market': 30},
            {'price': 260000, 'days_on_market': 60},
            {'price': 250000, 'days_on_market': 45},
            {'price': 255000, 'days_on_market': 40}
        ]
        
        competition = pricing_analyzer._analyze_competition(
            {'price': 250000},
            comparable_properties
        )
        
        assert 'total_comparables' in competition
        assert competition['total_comparables'] == 4
        assert 'average_price' in competition
        assert competition['average_price'] == 251250  # (240000 + 260000 + 250000 + 255000) / 4
        assert 'price_range' in competition
        assert 'competition_level' in competition
    
    def test_determine_pricing_strategy(self, pricing_analyzer):
        """Test pricing strategy determination."""
        # Premium strategy
        strategy = pricing_analyzer._determine_pricing_strategy(
            {'condition_score': 90},
            {'quality_score': 90},
            {'market_temperature': 'hot'},
            300000,
            {'competition_level': 'low'}
        )
        assert strategy == PricingStrategyEnum.PREMIUM
        
        # Market penetration strategy
        strategy = pricing_analyzer._determine_pricing_strategy(
            {'condition_score': 40},
            {'quality_score': 45},
            {'market_temperature': 'cold'},
            200000,
            {'competition_level': 'high'}
        )
        assert strategy == PricingStrategyEnum.MARKET_PENETRATION
        
        # Time-sensitive strategy
        strategy = pricing_analyzer._determine_pricing_strategy(
            {'urgent_sale': True},
            {'quality_score': 70},
            {},
            250000,
            {'competition_level': 'medium'}
        )
        assert strategy == PricingStrategyEnum.TIME_SENSITIVE
    
    def test_calculate_price_range(self, pricing_analyzer):
        """Test price range calculation."""
        base_price = 250000
        
        # Premium strategy
        premium_range = pricing_analyzer._calculate_price_range(
            base_price,
            PricingStrategyEnum.PREMIUM
        )
        assert premium_range['minimum'] < base_price
        assert premium_range['maximum'] > base_price * 1.05  # Premium should have wider range
        
        # Market penetration strategy
        penetration_range = pricing_analyzer._calculate_price_range(
            base_price,
            PricingStrategyEnum.MARKET_PENETRATION
        )
        assert penetration_range['minimum'] < base_price * 0.95  # Lower minimum for penetration
        
        # Time-sensitive strategy
        time_sensitive_range = pricing_analyzer._calculate_price_range(
            base_price,
            PricingStrategyEnum.TIME_SENSITIVE
        )
        assert time_sensitive_range['minimum'] < base_price * 0.95  # Aggressive pricing
    
    def test_estimate_time_to_sell(self, pricing_analyzer):
        """Test time to sell estimation."""
        base_time = 45
        
        # Premium strategy
        premium_time = pricing_analyzer._estimate_time_to_sell(
            PricingStrategyEnum.PREMIUM,
            {'days_on_market': 45},
            {'competition_level': 'medium'}
        )
        assert premium_time > base_time  # Premium takes longer
        
        # Market penetration strategy
        penetration_time = pricing_analyzer._estimate_time_to_sell(
            PricingStrategyEnum.MARKET_PENETRATION,
            {'days_on_market': 45},
            {'competition_level': 'medium'}
        )
        assert penetration_time < base_time  # Penetration is faster
    
    def test_simulate_price_scenarios(self, pricing_analyzer):
        """Test price scenario simulation."""
        base_price = 250000
        price_elasticity = 0.5
        
        scenarios = pricing_analyzer.simulate_price_scenarios(
            base_price,
            price_elasticity,
            [-10, -5, 0, 5, 10]
        )
        
        assert isinstance(scenarios, dict)
        assert len(scenarios) == 5
        
        for scenario_name, scenario_data in scenarios.items():
            assert 'price' in scenario_data
            assert 'demand_change' in scenario_data
            assert 'time_to_sell_multiplier' in scenario_data
            assert 'expected_days_adjustment' in scenario_data
            
            # Check calculations
            if '-10%' in scenario_name:
                assert scenario_data['price'] < base_price
                assert scenario_data['demand_change'] > 0  # Lower price increases demand
            elif '+10%' in scenario_name:
                assert scenario_data['price'] > base_price
                assert scenario_data['demand_change'] < 0  # Higher price decreases demand


class TestMarketingOptimizer:
    """Test MarketingOptimizer class."""
    
    @pytest.fixture
    def optimizer(self):
        """Create MarketingOptimizer instance."""
        return MarketingOptimizer()
    
    @pytest.fixture
    def sample_property_data(self):
        """Sample property data."""
        return {
            'property_id': 'test_123',
            'property_type': 'house',
            'price': 250000,
            'sqft': 2000,
            'beds': 3,
            'baths': 2.5,
            'description': 'Beautiful 3-bedroom house with modern kitchen',
            'condition_score': 80
        }
    
    @pytest.fixture
    def sample_buyer_profile(self):
        """Sample buyer profile."""
        return {
            'demographics': ['families', 'young_professionals'],
            'motivations': ['home ownership', 'lifestyle_upgrade'],
            'preferences': ['good schools', 'modern amenities']
        }
    
    def test_optimizer_initialization(self, optimizer):
        """Test optimizer initialization."""
        assert len(optimizer.channel_metrics) > 0
        assert MarketingChannel.ONLINE_LISTINGS in optimizer.channel_metrics
        assert MarketingChannel.SOCIAL_MEDIA in optimizer.channel_metrics
    
    def test_categorize_price(self, optimizer):
        """Test price categorization."""
        assert optimizer._categorize_price(150000) == 'budget'
        assert optimizer._categorize_price(300000) == 'mid_range'
        assert optimizer._categorize_price(500000) == 'upper_mid_range'
        assert optimizer._categorize_price(1000000) == 'luxury'
        assert optimizer._categorize_price(2000000) == 'ultra_luxury'
    
    def test_categorize_size(self, optimizer):
        """Test size categorization."""
        assert optimizer._categorize_size(800) == 'small'
        assert optimizer._categorize_size(1500) == 'medium'
        assert optimizer._categorize_size(3000) == 'large'
        assert optimizer._categorize_size(4000) == 'estate'
    
    def test_categorize_condition(self, optimizer):
        """Test condition categorization."""
        assert optimizer._categorize_condition(90) == 'excellent'
        assert optimizer._categorize_condition(75) == 'good'
        assert optimizer._categorize_condition(60) == 'fair'
        assert optimizer._categorize_condition(30) == 'needs_work'
    
    def test_extract_special_features(self, optimizer):
        """Test special features extraction."""
        property_data = {
            'description': 'Beautiful home with pool, modern kitchen, and hardwood floors',
            'features': 'granite countertops, stainless steel appliances'
        }
        
        features = optimizer._extract_special_features(property_data)
        
        assert isinstance(features, list)
        assert 'pool' in features
        assert 'modern' in features
        assert 'luxury' in features  # Should detect from granite/stainless
    
    def test_score_channels(self, optimizer, sample_property_data, sample_buyer_profile):
        """Test channel scoring."""
        property_profile = optimizer._analyze_property_profile(sample_property_data)
        
        scores = optimizer._score_channels(property_profile, sample_buyer_profile)
        
        assert isinstance(scores, dict)
        assert len(scores) == len(MarketingChannel)
        
        for channel, score in scores.items():
            assert isinstance(channel, MarketingChannel)
            assert 0 <= score <= 1
    
    def test_calculate_property_fit(self, optimizer):
        """Test property fit calculation."""
        # Luxury property with video tour potential
        luxury_profile = {
            'price_range': 'luxury',
            'property_type': 'house',
            'special_features': ['views', 'modern']
        }
        
        video_tour_fit = optimizer._calculate_property_fit(
            MarketingChannel.VIDEO_TOURS,
            luxury_profile
        )
        assert video_tour_fit > 0.5  # Should be high fit for luxury
        
        # Budget property
        budget_profile = {
            'price_range': 'budget',
            'property_type': 'apartment'
        }
        
        print_ad_fit = optimizer._calculate_property_fit(
            MarketingChannel.PRINT_ADVERTISING,
            budget_profile
        )
        assert print_ad_fit < 0.5  # Should be low fit for budget
    
    def test_calculate_buyer_fit(self, optimizer, sample_buyer_profile):
        """Test buyer fit calculation."""
        # Young professionals
        young_prof_fit = optimizer._calculate_buyer_fit(
            MarketingChannel.SOCIAL_MEDIA,
            sample_buyer_profile
        )
        assert young_prof_fit > 0.3  # Should be good fit for young professionals
        
        # Families
        family_fit = optimizer._calculate_buyer_fit(
            MarketingChannel.OPEN_HOUSES,
            sample_buyer_profile
        )
        assert family_fit > 0.3  # Should be good fit for families
    
    def test_create_channel_recommendation(self, optimizer):
        """Test creating channel recommendation."""
        property_profile = {
            'price_range': 'mid_range',
            'property_type': 'house'
        }
        
        recommendation = optimizer._create_channel_recommendation(
            MarketingChannel.ONLINE_LISTINGS,
            0.8,
            property_profile,
            {'demographics': ['families']},
            5000
        )
        
        assert isinstance(recommendation, MarketingRecommendation)
        assert recommendation.channel == MarketingChannel.ONLINE_LISTINGS
        assert recommendation.priority == 'high'
        assert recommendation.estimated_cost > 0
        assert recommendation.expected_reach > 0
        assert 0 <= recommendation.conversion_rate <= 1
        assert recommendation.budget_percentage > 0
    
    def test_create_marketing_plan(self, optimizer, sample_property_data, sample_buyer_profile):
        """Test creating marketing plan."""
        plan = optimizer.create_marketing_plan(
            sample_property_data,
            sample_buyer_profile,
            budget=5000,
            time_constraint=8
        )
        
        assert isinstance(plan, MarketingPlan)
        assert plan.property_id == sample_property_data['property_id']
        assert plan.total_budget == 5000
        assert len(plan.recommendations) > 0
        assert len(plan.timeline) == 8  # Should have 8 weeks
        assert plan.target_audience == sample_buyer_profile
        assert len(plan.key_messages) > 0
        assert len(plan.success_metrics) > 0
        assert plan.expected_roi >= 0
        assert plan.plan_duration_weeks == 8
    
    def test_generate_channel_details(self, optimizer):
        """Test generating channel details."""
        property_profile = {'price_range': 'mid_range'}
        buyer_profile = {'demographics': ['families']}
        
        for channel in MarketingChannel:
            description, actions = optimizer._generate_channel_details(
                channel,
                property_profile,
                buyer_profile
            )
            
            assert isinstance(description, str)
            assert len(description) > 0
            assert isinstance(actions, list)
            assert len(actions) > 0
    
    def test_get_channel_timeline(self, optimizer):
        """Test getting channel timeline."""
        for channel in MarketingChannel:
            timeline = optimizer._get_channel_timeline(channel)
            assert isinstance(timeline, str)
            assert len(timeline) > 0
            assert 'Week' in timeline
    
    def test_define_success_metrics(self, optimizer):
        """Test defining success metrics."""
        recommendations = [
            MarketingRecommendation(
                channel=MarketingChannel.ONLINE_LISTINGS,
                priority='high',
                estimated_cost=1000,
                expected_reach=5000,
                conversion_rate=0.02,
                timeline='Week 1-8',
                description='Online listings',
                key_actions=['Professional photos'],
                budget_percentage=20
            ),
            MarketingRecommendation(
                channel=MarketingChannel.SOCIAL_MEDIA,
                priority='medium',
                estimated_cost=500,
                expected_reach=10000,
                conversion_rate=0.015,
                timeline='Week 1-6',
                description='Social media',
                key_actions=['Targeted ads'],
                budget_percentage=10
            )
        ]
        
        metrics = optimizer._define_success_metrics(
            {'target_dom': 45},
            recommendations
        )
        
        assert 'total_reach' in metrics
        assert 'expected_leads' in metrics
        assert 'expected_showings' in metrics
        assert 'expected_offers' in metrics
        assert 'cost_per_lead' in metrics
        assert 'conversion_rate' in metrics
        
        # Check calculations
        assert metrics['total_reach'] == 15000  # 5000 + 10000
        assert metrics['expected_leads'] == 175  # (5000 * 0.02) + (10000 * 0.015)
    
    def test_calculate_expected_roi(self, optimizer):
        """Test calculating expected ROI."""
        recommendations = [
            MarketingRecommendation(
                channel=MarketingChannel.ONLINE_LISTINGS,
                priority='high',
                estimated_cost=1000,
                expected_reach=5000,
                conversion_rate=0.02,
                timeline='Week 1-8',
                description='Online listings',
                key_actions=['Professional photos'],
                budget_percentage=20
            )
        ]
        
        roi = optimizer._calculate_expected_roi(recommendations)
        
        assert isinstance(roi, float)
        assert roi >= 0
    
    def test_generate_key_messages(self, optimizer, sample_property_data, sample_buyer_profile):
        """Test generating key marketing messages."""
        messages = optimizer._generate_key_messages(sample_property_data, sample_buyer_profile)
        
        assert isinstance(messages, list)
        assert len(messages) > 0
        assert len(messages) <= 5  # Should limit to 5 messages
        
        # Should include property-specific messages
        assert any('3-bedroom' in msg for msg in messages)
        assert any('$250,000' in msg for msg in messages)


class TestSalesDataclasses:
    """Test sales dataclasses."""
    
    def test_sales_recommendation_creation(self):
        """Test SalesRecommendation creation."""
        recommendation = SalesRecommendation(
            property_id="test_123",
            recommended_price_range={'minimum': 240000, 'optimal': 250000, 'maximum': 260000},
            optimal_listing_price=250000,
            pricing_strategy="competitive",
            best_time_to_sell="Current market",
            expected_days_on_market=45,
            target_buyer_profile={'demographics': ['families']},
            key_selling_points=["Spacious layout"],
            recommended_improvements=[],
            marketing_channels=["online_listings"],
            negotiation_tips=["Be flexible"],
            market_positioning="Competitive",
            confidence_score=0.8,
            reasoning="Market analysis",
            recommendation_timestamp=datetime.utcnow()
        )
        
        assert recommendation.property_id == "test_123"
        assert recommendation.optimal_listing_price == 250000
        assert recommendation.pricing_strategy == "competitive"
        assert recommendation.confidence_score == 0.8
    
    def test_pricing_analysis_creation(self):
        """Test PricingAnalysis creation."""
        analysis = PricingAnalysis(
            property_id="test_123",
            recommended_strategy=PricingStrategyEnum.COMPETITIVE,
            optimal_price=250000,
            price_range={'minimum': 240000, 'maximum': 260000},
            market_positioning="average",
            competitive_analysis={'total_comparables': 5},
            price_elasticity=0.5,
            time_to_sell_estimate=45,
            confidence_score=0.8,
            reasoning="Market analysis",
            analysis_timestamp=datetime.utcnow()
        )
        
        assert analysis.property_id == "test_123"
        assert analysis.recommended_strategy == PricingStrategyEnum.COMPETITIVE
        assert analysis.optimal_price == 250000
        assert analysis.confidence_score == 0.8
    
    def test_marketing_recommendation_creation(self):
        """Test MarketingRecommendation creation."""
        recommendation = MarketingRecommendation(
            channel=MarketingChannel.ONLINE_LISTINGS,
            priority="high",
            estimated_cost=1000,
            expected_reach=5000,
            conversion_rate=0.02,
            timeline="Week 1-8",
            description="Premium online listings",
            key_actions=["Professional photos"],
            budget_percentage=20
        )
        
        assert recommendation.channel == MarketingChannel.ONLINE_LISTINGS
        assert recommendation.priority == "high"
        assert recommendation.estimated_cost == 1000
        assert recommendation.expected_reach == 5000
        assert recommendation.conversion_rate == 0.02
    
    def test_marketing_plan_creation(self):
        """Test MarketingPlan creation."""
        plan = MarketingPlan(
            property_id="test_123",
            total_budget=5000,
            recommendations=[],
            timeline={'Week 1': 'Launch'},
            target_audience={'demographics': ['families']},
            key_messages=['Spacious layout'],
            success_metrics={'expected_leads': 50},
            expected_roi=1.2,
            plan_duration_weeks=8,
            created_timestamp=datetime.utcnow()
        )
        
        assert plan.property_id == "test_123"
        assert plan.total_budget == 5000
        assert plan.expected_roi == 1.2
        assert plan.plan_duration_weeks == 8
