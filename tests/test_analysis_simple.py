"""Simple analysis tests that don't require full configuration."""

import pytest
from unittest.mock import Mock, patch
from datetime import datetime


class TestImageAnalyzerSimple:
    """Simple test for ImageAnalyzer without full config."""
    
    def test_image_analyzer_mock(self):
        """Test ImageAnalyzer with mocked dependencies."""
        # Mock the dependencies
        with patch('src.analysis.image_analyzer.boto3.client') as mock_boto3:
            # Create mock clients
            mock_bedrock = Mock()
            mock_s3 = Mock()
            
            def client_factory(service, **kwargs):
                if service == 'bedrock-runtime':
                    return mock_bedrock
                elif service == 's3':
                    return mock_s3
                else:
                    return Mock()
            
            mock_boto3.side_effect = client_factory
            
            # Now import and test
            from src.analysis.image_analyzer import ImageAnalyzer
            
            analyzer = ImageAnalyzer()
            
            # Test basic initialization
            assert analyzer.model_id is not None
            assert analyzer.bedrock_client is not None
            assert analyzer.s3_client is not None
    
    def test_image_analysis_result_creation(self):
        """Test ImageAnalysisResult dataclass creation."""
        from src.analysis.image_analyzer import ImageAnalysisResult
        
        result = ImageAnalysisResult(
            property_id="test_123",
            image_url="http://example.com/image.jpg",
            condition_score=80,
            quality_score=85,
            features_detected=["modern kitchen"],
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
    
    def test_encode_image_base64(self):
        """Test base64 encoding of image data."""
        with patch('src.analysis.image_analyzer.boto3.client'):
            from src.analysis.image_analyzer import ImageAnalyzer
            
            analyzer = ImageAnalyzer()
            image_data = b"test image data"
            encoded = analyzer._encode_image_base64(image_data)
            
            assert isinstance(encoded, str)
            assert len(encoded) > 0
            # Should be valid base64
            import base64
            decoded = base64.b64decode(encoded)
            assert decoded == image_data


class TestTextAnalyzerSimple:
    """Simple test for TextAnalyzer without full config."""
    
    def test_text_analyzer_mock(self):
        """Test TextAnalyzer with mocked dependencies."""
        with patch('src.analysis.text_analyzer.boto3.client') as mock_boto3:
            mock_bedrock = Mock()
            mock_s3 = Mock()
            
            def client_factory(service, **kwargs):
                if service == 'bedrock-runtime':
                    return mock_bedrock
                elif service == 's3':
                    return mock_s3
                else:
                    return Mock()
            
            mock_boto3.side_effect = client_factory
            
            from src.analysis.text_analyzer import TextAnalyzer
            
            analyzer = TextAnalyzer()
            
            assert analyzer.model_id is not None
            assert analyzer.bedrock_client is not None
            assert analyzer.s3_client is not None
    
    def test_text_analysis_result_creation(self):
        """Test TextAnalysisResult dataclass creation."""
        from src.analysis.text_analyzer import TextAnalysisResult
        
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
    
    def test_extract_keywords_from_text(self):
        """Test keyword extraction."""
        with patch('src.analysis.text_analyzer.boto3.client'):
            from src.analysis.text_analyzer import TextAnalyzer
            
            analyzer = TextAnalyzer()
            
            text = "Beautiful 3-bedroom house with 2 bathrooms and 2000 sqft"
            keywords = analyzer.extract_keywords_from_text(text)
            
            assert isinstance(keywords, list)
            # Should extract some keywords
            assert len(keywords) > 0
    
    def test_calculate_text_quality_score(self):
        """Test text quality score calculation."""
        with patch('src.analysis.text_analyzer.boto3.client'):
            from src.analysis.text_analyzer import TextAnalyzer
            
            analyzer = TextAnalyzer()
            
            # High quality description
            high_quality = "Beautiful, spacious 3-bedroom home with modern kitchen featuring granite countertops and stainless steel appliances. This well-maintained property offers excellent curb appeal and is located in a desirable neighborhood with top-rated schools."
            
            score = analyzer.calculate_text_quality_score(high_quality)
            assert isinstance(score, float)
            assert 0 <= score <= 100
            assert score > 50  # Should be high quality
            
            # Low quality description
            low_quality = "house for sale"
            score_low = analyzer.calculate_text_quality_score(low_quality)
            assert score_low < 50  # Should be low quality


class TestPropertyAnalyzerSimple:
    """Simple test for PropertyAnalyzer without full config."""
    
    def test_property_analyzer_mock(self):
        """Test PropertyAnalyzer with mocked dependencies."""
        with patch('src.analysis.property_analyzer.ImageAnalyzer') as mock_image_analyzer:
            with patch('src.analysis.property_analyzer.TextAnalyzer') as mock_text_analyzer:
                
                mock_image_analyzer.return_value = Mock()
                mock_text_analyzer.return_value = Mock()
                
                from src.analysis.property_analyzer import PropertyAnalyzer
                
                analyzer = PropertyAnalyzer()
                
                assert analyzer.image_analyzer is not None
                assert analyzer.text_analyzer is not None
    
    def test_property_analysis_result_creation(self):
        """Test PropertyAnalysisResult dataclass creation."""
        from src.analysis.property_analyzer import PropertyAnalysisResult
        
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
