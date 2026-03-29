"""Tests for analysis modules."""

import pytest
from unittest.mock import Mock, AsyncMock, patch, MagicMock
from datetime import datetime
import json

from src.analysis.image_analyzer import ImageAnalyzer, ImageAnalysisResult
from src.analysis.text_analyzer import TextAnalyzer, TextAnalysisResult
from src.analysis.property_analyzer import PropertyAnalyzer, PropertyAnalysisResult


class TestImageAnalyzer:
    """Test ImageAnalyzer class."""
    
    @pytest.fixture
    def analyzer(self):
        """Create ImageAnalyzer instance."""
        return ImageAnalyzer()
    
    @pytest.fixture
    def sample_image_data(self):
        """Sample base64 encoded image data."""
        return "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mNkYPhfDwAChwGA60e6kgAAAABJRU5ErkJggg=="
    
    def test_analyzer_initialization(self, analyzer):
        """Test analyzer initialization."""
        assert analyzer.model_id is not None
        assert analyzer.bedrock_client is not None
        assert analyzer.s3_client is not None
    
    def test_encode_image_base64(self, analyzer):
        """Test base64 encoding of image data."""
        image_data = b"test image data"
        encoded = analyzer._encode_image_base64(image_data)
        
        assert isinstance(encoded, str)
        assert len(encoded) > 0
    
    @pytest.mark.asyncio
    async def test_get_image_data_http(self, analyzer, sample_image_data):
        """Test getting image data from HTTP URL."""
        with patch('src.analysis.image_analyzer.aiohttp.ClientSession') as mock_session:
            mock_response = AsyncMock()
            mock_response.status = 200
            mock_response.read = AsyncMock(return_value=b"image bytes")
            
            mock_session.return_value.__aenter__.return_value.get.return_value.__aenter__.return_value = mock_response
            
            result = await analyzer._get_image_data("http://example.com/image.jpg")
            
            assert result is not None
            assert isinstance(result, str)
    
    @pytest.mark.asyncio
    async def test_get_image_data_s3(self, analyzer):
        """Test getting image data from S3."""
        with patch.object(analyzer.s3_client, 'get_object') as mock_get_object:
            mock_response = Mock()
            mock_response.read.return_value = b"image bytes"
            mock_get_object.return_value = mock_response
            
            result = await analyzer._get_image_data("s3://bucket/path/image.jpg")
            
            assert result is not None
            assert isinstance(result, str)
            mock_get_object.assert_called_once()
    
    def test_construct_image_analysis_prompt(self, analyzer):
        """Test image analysis prompt construction."""
        prompt = analyzer._construct_image_analysis_prompt()
        
        assert isinstance(prompt, str)
        assert len(prompt) > 0
        assert "condition_score" in prompt
        assert "quality_score" in prompt
        assert "features_detected" in prompt
        assert "room_types" in prompt
    
    def test_parse_analysis_result(self, analyzer):
        """Test parsing AI analysis result."""
        property_id = "test_123"
        image_url = "http://example.com/image.jpg"
        
        # Mock AI response
        ai_result = {
            'content': [
                {
                    'text': json.dumps({
                        "condition_score": 75,
                        "quality_score": 80,
                        "features_detected": ["hardwood floors", "modern kitchen"],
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
        
        result = analyzer._parse_analysis_result(property_id, image_url, ai_result)
        
        assert isinstance(result, ImageAnalysisResult)
        assert result.property_id == property_id
        assert result.image_url == image_url
        assert result.condition_score == 75
        assert result.quality_score == 80
        assert "hardwood floors" in result.features_detected
        assert "kitchen" in result.room_types
        assert result.confidence_score == 0.85
    
    def test_parse_analysis_result_fallback(self, analyzer):
        """Test parsing analysis result with fallback extraction."""
        property_id = "test_123"
        image_url = "http://example.com/image.jpg"
        
        # Mock AI response with invalid JSON
        ai_result = {
            'content': [
                {
                    'text': "This property is in good condition with modern features and spacious rooms."
                }
            ]
        }
        
        result = analyzer._parse_analysis_result(property_id, image_url, ai_result)
        
        assert isinstance(result, ImageAnalysisResult)
        assert result.property_id == property_id
        assert result.image_url == image_url
        assert result.overall_impression == "Analysis completed"
    
    def test_extract_fallback_analysis(self, analyzer):
        """Test fallback analysis extraction."""
        text = "This property has a modern kitchen with granite countertops and hardwood floors. The condition is excellent and well maintained."
        
        analysis = analyzer._extract_fallback_analysis(text)
        
        assert isinstance(analysis, dict)
        assert 'condition_score' in analysis
        assert 'quality_score' in analysis
        assert 'features_detected' in analysis
        assert 'room_types' in analysis
        assert analysis['condition_score'] > 50  # Should detect "excellent condition"
        assert analysis['quality_score'] > 50  # Should detect "well maintained"
    
    def test_calculate_image_summary(self, analyzer):
        """Test calculating image analysis summary."""
        analyses = [
            ImageAnalysisResult(
                property_id="test_123",
                image_url="image1.jpg",
                condition_score=80,
                quality_score=85,
                features_detected=["kitchen", "hardwood"],
                room_types=["kitchen"],
                condition_issues=[],
                upgrades_needed=[],
                estimated_age="5 years",
                overall_impression="Good",
                confidence_score=0.8,
                analysis_timestamp=datetime.utcnow()
            ),
            ImageAnalysisResult(
                property_id="test_123",
                image_url="image2.jpg",
                condition_score=75,
                quality_score=80,
                features_detected=["bathroom", "modern"],
                room_types=["bathroom"],
                condition_issues=["minor wear"],
                upgrades_needed=["fresh paint"],
                estimated_age="5 years",
                overall_impression="Good",
                confidence_score=0.75,
                analysis_timestamp=datetime.utcnow()
            )
        ]
        
        summary = analyzer._calculate_image_summary(analyses)
        
        assert 'total_images_analyzed' in summary
        assert summary['total_images_analyzed'] == 2
        assert 'average_condition_score' in summary
        assert summary['average_condition_score'] == 77.5  # (80 + 75) / 2
        assert 'average_quality_score' in summary
        assert summary['average_quality_score'] == 82.5  # (85 + 80) / 2
        assert 'all_features_detected' in summary
        assert len(summary['all_features_detected']) == 4  # kitchen, hardwood, bathroom, modern
    
    @pytest.mark.asyncio
    async def test_analyze_property_images(self, analyzer):
        """Test analyzing property images."""
        with patch.object(analyzer, '_analyze_single_image') as mock_analyze:
            mock_result = ImageAnalysisResult(
                property_id="test_123",
                image_url="image.jpg",
                condition_score=80,
                quality_score=85,
                features_detected=[],
                room_types=[],
                condition_issues=[],
                upgrades_needed=[],
                estimated_age=None,
                overall_impression="Good",
                confidence_score=0.8,
                analysis_timestamp=datetime.utcnow()
            )
            mock_analyze.return_value = mock_result
            
            results = await analyzer.analyze_property_images("test_123", ["image1.jpg", "image2.jpg"])
            
            assert len(results) == 2
            assert all(isinstance(r, ImageAnalysisResult) for r in results)
            assert mock_analyze.call_count == 2
    
    @pytest.mark.asyncio
    async def test_get_property_image_summary(self, analyzer):
        """Test getting property image summary."""
        with patch.object(analyzer.s3_client, 'list_objects_v2') as mock_list:
            mock_list.return_value = {
                'Contents': [
                    {'Key': 'image_analysis/test_123/analysis1.json'},
                    {'Key': 'image_analysis/test_123/analysis2.json'}
                ]
            }
            
            with patch.object(analyzer.s3_client, 'get_object') as mock_get:
                mock_get.return_value.read.return_value = json.dumps({
                    'condition_score': 80,
                    'quality_score': 85,
                    'features_detected': ['kitchen'],
                    'room_types': ['kitchen'],
                    'condition_issues': [],
                    'upgrades_needed': [],
                    'estimated_age': None,
                    'overall_impression': 'Good',
                    'confidence_score': 0.8,
                    'analysis_timestamp': '2023-01-01T00:00:00'
                })
                
                summary = await analyzer.get_property_image_summary("test_123")
                
                assert summary is not None
                assert 'total_images_analyzed' in summary
                assert 'average_condition_score' in summary


class TestTextAnalyzer:
    """Test TextAnalyzer class."""
    
    @pytest.fixture
    def analyzer(self):
        """Create TextAnalyzer instance."""
        return TextAnalyzer()
    
    def test_analyzer_initialization(self, analyzer):
        """Test analyzer initialization."""
        assert analyzer.model_id is not None
        assert analyzer.bedrock_client is not None
        assert analyzer.s3_client is not None
    
    def test_construct_text_analysis_prompt(self, analyzer):
        """Test text analysis prompt construction."""
        description = "Beautiful 3-bedroom house with modern kitchen and hardwood floors."
        prompt = analyzer._construct_text_analysis_prompt(description)
        
        assert isinstance(prompt, str)
        assert len(prompt) > 0
        assert description in prompt
        assert "key_features" in prompt
        assert "amenities" in prompt
        assert "sentiment_score" in prompt
    
    def test_parse_analysis_result(self, analyzer):
        """Test parsing text analysis result."""
        property_id = "test_123"
        
        # Mock AI response
        ai_result = {
            'content': [
                {
                    'text': json.dumps({
                        "key_features": ["3 bedrooms", "2 bathrooms"],
                        "amenities": ["pool", "garage"],
                        "property_highlights": ["modern kitchen"],
                        "potential_concerns": ["old roof"],
                        "sentiment_score": 0.3,
                        "quality_indicators": ["well maintained"],
                        "renovation_mentions": ["new kitchen"],
                        "location_benefits": ["good schools"],
                        "market_positioning": "family home",
                        "confidence_score": 0.85
                    })
                }
            ]
        }
        
        result = analyzer._parse_analysis_result(property_id, ai_result)
        
        assert isinstance(result, TextAnalysisResult)
        assert result.property_id == property_id
        assert result.sentiment_score == 0.3
        assert "3 bedrooms" in result.key_features
        assert "pool" in result.amenities
        assert result.confidence_score == 0.85
    
    def test_extract_fallback_analysis(self, analyzer):
        """Test fallback text analysis extraction."""
        text = "This beautiful 3-bedroom house features a modern kitchen with granite countertops and hardwood floors. The property has been well maintained and recently renovated."
        
        analysis = analyzer._extract_fallback_analysis(text)
        
        assert isinstance(analysis, dict)
        assert 'key_features' in analysis
        assert 'amenities' in analysis
        assert 'quality_indicators' in analysis
        assert 'sentiment_score' in analysis
        
        # Should detect positive sentiment
        assert analysis['sentiment_score'] > 0
        assert 'beautiful' in text.lower()
    
    def test_extract_keywords_from_text(self, analyzer):
        """Test keyword extraction."""
        text = "This 3-bedroom house has 2 bathrooms and 2000 sqft. Built in 2000 with a modern kitchen and pool."
        
        # Test all categories
        keywords = analyzer.extract_keywords_from_text(text, "all")
        assert isinstance(keywords, list)
        assert len(keywords) > 0
        
        # Test specific category
        features = analyzer.extract_keywords_from_text(text, "features")
        assert isinstance(features, list)
        # Should extract bedroom count
        assert any('3' in str(f) for f in features)
    
    def test_calculate_text_quality_score(self, analyzer):
        """Test text quality score calculation."""
        # High quality description
        high_quality = "Beautiful, spacious 3-bedroom home with modern kitchen featuring granite countertops and stainless steel appliances. Hardwood floors throughout, central air conditioning, and a stunning backyard with pool. This well-maintained property offers excellent curb appeal and is located in a desirable neighborhood with top-rated schools."
        
        score = analyzer.calculate_text_quality_score(high_quality)
        assert score > 70  # Should be high quality
        
        # Low quality description
        low_quality = "house for sale"
        score = analyzer.calculate_text_quality_score(low_quality)
        assert score < 50  # Should be low quality
    
    @pytest.mark.asyncio
    async def test_analyze_property_description(self, analyzer):
        """Test analyzing property description."""
        with patch.object(analyzer.bedrock_client, 'invoke_model') as mock_invoke:
            mock_response = {
                'body': Mock()
            }
            mock_response['body'].read.return_value = json.dumps({
                'content': [
                    {
                        'text': json.dumps({
                            "key_features": ["3 bedrooms", "2 bathrooms"],
                            "amenities": ["pool"],
                            "property_highlights": ["modern kitchen"],
                            "potential_concerns": [],
                            "sentiment_score": 0.5,
                            "quality_indicators": ["well maintained"],
                            "renovation_mentions": [],
                            "location_benefits": ["good schools"],
                            "market_positioning": "family home",
                            "confidence_score": 0.8
                        })
                    }
                ]
            })
            mock_invoke.return_value = mock_response
            
            result = await analyzer.analyze_property_description("test_123", "Beautiful 3-bedroom house with pool.")
            
            assert isinstance(result, TextAnalysisResult)
            assert result.property_id == "test_123"
            assert result.sentiment_score == 0.5
            assert "3 bedrooms" in result.key_features
    
    @pytest.mark.asyncio
    async def test_analyze_multiple_descriptions(self, analyzer):
        """Test analyzing multiple property descriptions."""
        with patch.object(analyzer, 'analyze_property_description') as mock_analyze:
            mock_result = TextAnalysisResult(
                property_id="test_123",
                key_features=["3 bedrooms"],
                amenities=["pool"],
                property_highlights=["modern kitchen"],
                potential_concerns=[],
                sentiment_score=0.5,
                quality_indicators=["well maintained"],
                renovation_mentions=[],
                location_benefits=["good schools"],
                market_positioning="family home",
                confidence_score=0.8,
                analysis_timestamp=datetime.utcnow()
            )
            mock_analyze.return_value = mock_result
            
            descriptions = {
                "test_123": "Beautiful 3-bedroom house",
                "test_456": "Spacious 2-bedroom apartment"
            }
            
            results = await analyzer.analyze_multiple_descriptions(descriptions)
            
            assert len(results) == 2
            assert "test_123" in results
            assert "test_456" in results
            assert all(isinstance(r, TextAnalysisResult) for r in results.values())


class TestPropertyAnalyzer:
    """Test PropertyAnalyzer class."""
    
    @pytest.fixture
    def analyzer(self):
        """Create PropertyAnalyzer instance."""
        return PropertyAnalyzer()
    
    @pytest.fixture
    def sample_image_result(self):
        """Sample image analysis result."""
        return ImageAnalysisResult(
            property_id="test_123",
            image_url="image.jpg",
            condition_score=80,
            quality_score=85,
            features_detected=["modern kitchen", "hardwood floors"],
            room_types=["kitchen", "living room"],
            condition_issues=["minor wear"],
            upgrades_needed=["fresh paint"],
            estimated_age="5 years",
            overall_impression="Well-maintained",
            confidence_score=0.8,
            analysis_timestamp=datetime.utcnow()
        )
    
    @pytest.fixture
    def sample_text_result(self):
        """Sample text analysis result."""
        return TextAnalysisResult(
            property_id="test_123",
            key_features=["3 bedrooms", "2 bathrooms"],
            amenities=["pool", "garage"],
            property_highlights=["modern kitchen"],
            potential_concerns=["old roof"],
            sentiment_score=0.3,
            quality_indicators=["well maintained"],
            renovation_mentions=["new kitchen"],
            location_benefits=["good schools"],
            market_positioning="family home",
            confidence_score=0.85,
            analysis_timestamp=datetime.utcnow()
        )
    
    def test_analyzer_initialization(self, analyzer):
        """Test analyzer initialization."""
        assert analyzer.image_analyzer is not None
        assert analyzer.text_analyzer is not None
        assert analyzer.s3_client is None  # Should be lazy loaded
    
    def test_convert_text_quality_to_condition(self, analyzer):
        """Test converting text quality to condition score."""
        # High quality text analysis
        text_analysis = TextAnalysisResult(
            property_id="test_123",
            key_features=[],
            amenities=[],
            property_highlights=[],
            potential_concerns=[],
            sentiment_score=0.5,
            quality_indicators=["renovated", "modern", "well maintained"],
            renovation_mentions=[],
            location_benefits=[],
            market_positioning="premium",
            confidence_score=0.8,
            analysis_timestamp=datetime.utcnow()
        )
        
        condition_score = analyzer._convert_text_quality_to_condition(text_analysis)
        assert condition_score > 50  # Should be above base score
        
        # Low quality text analysis
        text_analysis_low = TextAnalysisResult(
            property_id="test_123",
            key_features=[],
            amenities=[],
            property_highlights=[],
            potential_concerns=["needs work", "old", "outdated"],
            sentiment_score=-0.3,
            quality_indicators=[],
            renovation_mentions=[],
            location_benefits=[],
            market_positioning="budget",
            confidence_score=0.6,
            analysis_timestamp=datetime.utcnow()
        )
        
        condition_score_low = analyzer._convert_text_quality_to_condition(text_analysis_low)
        assert condition_score_low < 50  # Should be below base score
    
    def test_calculate_overall_condition(self, analyzer, sample_image_result, sample_text_result):
        """Test calculating overall condition score."""
        # Test with both image and text analysis
        overall = analyzer._calculate_overall_condition(
            [sample_image_result], 
            sample_text_result
        )
        
        assert isinstance(overall, float)
        assert 0 <= overall <= 100
        
        # Test with only image analysis
        overall_image_only = analyzer._calculate_overall_condition(
            [sample_image_result], 
            None
        )
        
        assert overall_image_only == sample_image_result.condition_score
        
        # Test with only text analysis
        overall_text_only = analyzer._calculate_overall_condition(
            [], 
            sample_text_result
        )
        
        assert isinstance(overall_text_only, float)
        assert 0 <= overall_text_only <= 100
    
    def test_calculate_quality_score(self, analyzer, sample_image_result, sample_text_result):
        """Test calculating quality score."""
        # Test with both image and text analysis
        quality = analyzer._calculate_quality_score(
            [sample_image_result], 
            sample_text_result
        )
        
        assert isinstance(quality, float)
        assert 0 <= quality <= 100
        
        # Test with only image analysis
        quality_image_only = analyzer._calculate_quality_score(
            [sample_image_result], 
            None
        )
        
        assert quality_image_only == sample_image_result.quality_score
    
    def test_determine_market_positioning(self, analyzer):
        """Test determining market positioning."""
        # Premium positioning
        positioning = analyzer._determine_market_positioning(90, 85, [], None)
        assert positioning == "premium"
        
        # Average positioning
        positioning = analyzer._determine_market_positioning(70, 70, [], None)
        assert positioning == "average"
        
        # Budget positioning
        positioning = analyzer._determine_market_positioning(40, 45, [], None)
        assert positioning == "budget_friendly"
    
    def test_extract_value_indicators(self, analyzer, sample_image_result, sample_text_result):
        """Test extracting value indicators."""
        indicators = analyzer._extract_value_indicators([sample_image_result], sample_text_result)
        
        assert isinstance(indicators, list)
        assert len(indicators) > 0
        # Should include features from both analyses
        assert "modern kitchen" in indicators
        assert "3 bedrooms" in indicators
    
    def test_identify_concerns(self, analyzer, sample_image_result, sample_text_result):
        """Test identifying concerns."""
        concerns = analyzer._identify_concerns([sample_image_result], sample_text_result)
        
        assert isinstance(concerns, list)
        assert len(concerns) > 0
        # Should include concerns from both analyses
        assert "minor wear" in concerns
        assert "old roof" in concerns
    
    def test_generate_recommendations(self, analyzer):
        """Test generating recommendations."""
        recommendations = analyzer._generate_recommendations(
            overall_condition=60,
            quality_score=65,
            concerns=["old roof", "outdated kitchen"],
            image_analysis=[],
            text_analysis=None
        )
        
        assert isinstance(recommendations, list)
        assert len(recommendations) > 0
        # Should include recommendations based on condition and concerns
        assert any("updates" in rec.lower() for rec in recommendations)
    
    def test_prioritize_renovations(self, analyzer, sample_image_result, sample_text_result):
        """Test prioritizing renovations."""
        renovations = analyzer._prioritize_renovations([sample_image_result], sample_text_result)
        
        assert isinstance(renovations, list)
        assert len(renovations) > 0
        
        # Check renovation structure
        for renovation in renovations:
            assert 'upgrade' in renovation
            assert 'priority' in renovation
            assert 'estimated_cost' in renovation
            assert 'roi_potential' in renovation
            assert renovation['priority'] in ['high', 'medium', 'low']
    
    def test_calculate_upgrade_priority(self, analyzer):
        """Test calculating upgrade priority."""
        # High priority upgrades
        priority = analyzer._calculate_upgrade_priority("roof replacement", 40)
        assert priority == "high"
        
        # Medium priority upgrades
        priority = analyzer._calculate_upgrade_priority("kitchen remodel", 70)
        assert priority == "medium"
        
        # Low priority upgrades
        priority = analyzer._calculate_upgrade_priority("painting", 80)
        assert priority == "low"
    
    def test_estimate_upgrade_cost(self, analyzer):
        """Test estimating upgrade costs."""
        cost = analyzer._estimate_upgrade_cost("kitchen remodel")
        assert isinstance(cost, int)
        assert cost > 0
        
        cost_roof = analyzer._estimate_upgrade_cost("roof replacement")
        assert cost_roof > cost  # Roof should be more expensive
    
    def test_estimate_upgrade_roi(self, analyzer):
        """Test estimating upgrade ROI."""
        roi = analyzer._estimate_upgrade_roi("kitchen remodel")
        assert isinstance(roi, float)
        assert 0 <= roi <= 2  # ROI should be reasonable
    
    def test_get_most_common_items(self, analyzer):
        """Test getting most common items."""
        items = ["kitchen", "bathroom", "kitchen", "living room", "kitchen", "bedroom"]
        common = analyzer._get_most_common_items(items)
        
        assert isinstance(common, list)
        assert len(common) <= 5  # Should limit to top 5
        assert "kitchen" in common
        assert common[0] == "kitchen"  # Most common should be first
    
    @pytest.mark.asyncio
    async def test_analyze_property(self, analyzer, sample_image_result, sample_text_result):
        """Test comprehensive property analysis."""
        with patch.object(analyzer.image_analyzer, 'analyze_property_images') as mock_image_analyze:
            with patch.object(analyzer.text_analyzer, 'analyze_property_description') as mock_text_analyze:
                with patch.object(analyzer, '_save_analysis_result') as mock_save:
                    
                    mock_image_analyze.return_value = [sample_image_result]
                    mock_text_analyze.return_value = sample_text_result
                    
                    result = await analyzer.analyze_property(
                        property_id="test_123",
                        image_urls=["image1.jpg", "image2.jpg"],
                        description="Beautiful 3-bedroom house"
                    )
                    
                    assert isinstance(result, PropertyAnalysisResult)
                    assert result.property_id == "test_123"
                    assert result.overall_condition_score > 0
                    assert result.quality_score > 0
                    assert result.market_positioning is not None
                    assert isinstance(result.value_indicators, list)
                    assert isinstance(result.concerns, list)
                    assert isinstance(result.recommendations, list)
                    assert isinstance(result.renovation_priority, list)
                    assert len(result.image_analysis) == 1
                    assert result.text_analysis is not None
                    
                    mock_image_analyze.assert_called_once()
                    mock_text_analyze.assert_called_once()
                    mock_save.assert_called_once()
    
    @pytest.mark.asyncio
    async def test_get_property_analysis_summary(self, analyzer):
        """Test getting property analysis summary."""
        with patch.object(analyzer.s3_client, 'get_object') as mock_get:
            mock_get.return_value.read.return_value = json.dumps({
                'property_id': 'test_123',
                'overall_condition_score': 75,
                'quality_score': 80,
                'market_positioning': 'above_average',
                'value_indicators': ['modern kitchen'],
                'concerns': ['minor wear'],
                'recommendations': ['fresh paint'],
                'renovation_priority': [],
                'image_analysis': [],
                'text_analysis': None,
                'analysis_timestamp': '2023-01-01T00:00:00'
            })
            
            summary = await analyzer.get_property_analysis_summary("test_123")
            
            assert summary is not None
            assert summary['property_id'] == 'test_123'
            assert summary['overall_condition_score'] == 75


class TestAnalysisResultDataclasses:
    """Test analysis result dataclasses."""
    
    def test_image_analysis_result_creation(self):
        """Test ImageAnalysisResult creation."""
        result = ImageAnalysisResult(
            property_id="test_123",
            image_url="image.jpg",
            condition_score=80,
            quality_score=85,
            features_detected=["kitchen"],
            room_types=["kitchen"],
            condition_issues=[],
            upgrades_needed=[],
            estimated_age="5 years",
            overall_impression="Good",
            confidence_score=0.8,
            analysis_timestamp=datetime.utcnow()
        )
        
        assert result.property_id == "test_123"
        assert result.condition_score == 80
        assert result.quality_score == 85
        assert result.confidence_score == 0.8
    
    def test_text_analysis_result_creation(self):
        """Test TextAnalysisResult creation."""
        result = TextAnalysisResult(
            property_id="test_123",
            key_features=["3 bedrooms"],
            amenities=["pool"],
            property_highlights=["modern kitchen"],
            potential_concerns=[],
            sentiment_score=0.5,
            quality_indicators=["well maintained"],
            renovation_mentions=[],
            location_benefits=["good schools"],
            market_positioning="family home",
            confidence_score=0.8,
            analysis_timestamp=datetime.utcnow()
        )
        
        assert result.property_id == "test_123"
        assert result.sentiment_score == 0.5
        assert result.market_positioning == "family home"
        assert result.confidence_score == 0.8
    
    def test_property_analysis_result_creation(self):
        """Test PropertyAnalysisResult creation."""
        result = PropertyAnalysisResult(
            property_id="test_123",
            overall_condition_score=75,
            quality_score=80,
            market_positioning="above_average",
            value_indicators=["modern kitchen"],
            concerns=["minor wear"],
            recommendations=["fresh paint"],
            renovation_priority=[],
            image_analysis=[],
            text_analysis=None,
            analysis_timestamp=datetime.utcnow()
        )
        
        assert result.property_id == "test_123"
        assert result.overall_condition_score == 75
        assert result.quality_score == 80
        assert result.market_positioning == "above_average"
        assert isinstance(result.value_indicators, list)
        assert isinstance(result.concerns, list)
        assert isinstance(result.recommendations, list)
