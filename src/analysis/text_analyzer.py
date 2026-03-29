"""Text analysis using AWS Bedrock."""

import logging
from typing import Dict, List, Optional, Any
from dataclasses import dataclass
from datetime import datetime
import json
import re
import boto3
from botocore.exceptions import ClientError

from ..config import settings

logger = logging.getLogger(__name__)


@dataclass
class TextAnalysisResult:
    """Result of text analysis."""
    property_id: str
    key_features: List[str]
    amenities: List[str]
    property_highlights: List[str]
    potential_concerns: List[str]
    sentiment_score: float
    quality_indicators: List[str]
    renovation_mentions: List[str]
    location_benefits: List[str]
    market_positioning: str
    confidence_score: float
    analysis_timestamp: datetime
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for serialization."""
        return {
            'property_id': self.property_id,
            'key_features': self.key_features,
            'amenities': self.amenities,
            'property_highlights': self.property_highlights,
            'potential_concerns': self.potential_concerns,
            'sentiment_score': self.sentiment_score,
            'quality_indicators': self.quality_indicators,
            'renovation_mentions': self.renovation_mentions,
            'location_benefits': self.location_benefits,
            'market_positioning': self.market_positioning,
            'confidence_score': self.confidence_score,
            'analysis_timestamp': self.analysis_timestamp.isoformat()
        }


class TextAnalyzer:
    """Analyzes property description text using AWS Bedrock."""
    
    def __init__(self):
        self.bedrock_client = boto3.client(
            'bedrock-runtime',
            aws_access_key_id=settings.aws_access_key_id,
            aws_secret_access_key=settings.aws_secret_access_key,
            region_name=settings.bedrock_region
        )
        self.model_id = settings.bedrock_text_analysis_model
        self.s3_client = boto3.client(
            's3',
            aws_access_key_id=settings.aws_access_key_id,
            aws_secret_access_key=settings.aws_secret_access_key,
            region_name=settings.aws_default_region
        )
    
    async def analyze_property_description(self, property_id: str, description: str) -> Optional[TextAnalysisResult]:
        """Analyze property description text."""
        try:
            logger.info(f"Analyzing text for property {property_id}")
            
            # Construct the prompt
            prompt = self._construct_text_analysis_prompt(description)
            
            # Prepare the request payload
            payload = {
                "anthropic_version": "bedrock-2023-05-31",
                "max_tokens": 2000,
                "messages": [
                    {
                        "role": "user",
                        "content": [
                            {
                                "type": "text",
                                "text": prompt
                            }
                        ]
                    }
                ]
            }
            
            # Invoke Bedrock
            response = self.bedrock_client.invoke_model(
                modelId=self.model_id,
                body=json.dumps(payload)
            )
            
            # Parse response
            response_body = response['body'].read()
            result = json.loads(response_body)
            
            return self._parse_analysis_result(property_id, result)
            
        except ClientError as e:
            logger.error(f"Bedrock API error: {str(e)}")
            raise
        except Exception as e:
            logger.error(f"Error analyzing text: {str(e)}")
            return None
    
    async def analyze_multiple_descriptions(self, property_descriptions: Dict[str, str]) -> Dict[str, TextAnalysisResult]:
        """Analyze multiple property descriptions."""
        results = {}
        
        for property_id, description in property_descriptions.items():
            try:
                logger.info(f"Analyzing text for property {property_id}")
                
                analysis = await self.analyze_property_description(property_id, description)
                if analysis:
                    results[property_id] = analysis
                
            except Exception as e:
                logger.error(f"Error analyzing property {property_id}: {str(e)}")
                continue
        
        return results
    
    def _construct_text_analysis_prompt(self, description: str) -> str:
        """Construct the prompt for text analysis."""
        return f"""
        Analyze this real estate property description and provide detailed insights about the property's features, amenities, and characteristics.
        
        Property Description:
        {description}
        
        Please provide your analysis in the following JSON format:
        {{
            "key_features": ["list of key property features"],
            "amenities": ["list of amenities and facilities"],
            "property_highlights": ["list of standout features"],
            "potential_concerns": ["list of potential issues or concerns"],
            "sentiment_score": -1.0 to 1.0,
            "quality_indicators": ["list of quality indicators"],
            "renovation_mentions": ["list of renovation or update mentions"],
            "location_benefits": ["list of location-related benefits"],
            "market_positioning": "how to position this property in market",
            "confidence_score": 0-100
        }}
        
        Focus on:
        1. Key property features (bedrooms, bathrooms, square footage, lot size)
        2. Amenities and facilities (pool, garage, kitchen appliances, HVAC)
        3. Property highlights and unique selling points
        4. Any potential concerns or red flags in the description
        5. Overall sentiment and tone of the description
        6. Quality indicators (well-maintained, updated, modern, etc.)
        7. Recent renovations or updates mentioned
        8. Location benefits mentioned (schools, shopping, transportation, etc.)
        9. Market positioning guidance
        
        For sentiment_score, use -1.0 for very negative, 0 for neutral, and 1.0 for very positive.
        For confidence_score, rate how confident you are in your analysis from 0-100.
        Be specific and provide actionable insights for potential buyers.
        """
    
    def _parse_analysis_result(
        self, 
        property_id: str, 
        result: Dict[str, Any]
    ) -> TextAnalysisResult:
        """Parse the analysis result from Bedrock response."""
        try:
            # Extract content from response
            content = result.get('content', [])
            if not content:
                raise ValueError("No content in AI response")
            
            # Get the text content
            text_content = content[0].get('text', '')
            
            # Try to parse JSON from the response
            try:
                analysis_data = json.loads(text_content)
            except json.JSONDecodeError:
                # Fallback if JSON parsing fails
                analysis_data = self._extract_fallback_analysis(text_content)
            
            return TextAnalysisResult(
                property_id=property_id,
                key_features=analysis_data.get('key_features', []),
                amenities=analysis_data.get('amenities', []),
                property_highlights=analysis_data.get('property_highlights', []),
                potential_concerns=analysis_data.get('potential_concerns', []),
                sentiment_score=analysis_data.get('sentiment_score', 0.0),
                quality_indicators=analysis_data.get('quality_indicators', []),
                renovation_mentions=analysis_data.get('renovation_mentions', []),
                location_benefits=analysis_data.get('location_benefits', []),
                market_positioning=analysis_data.get('market_positioning', 'Standard property'),
                confidence_score=analysis_data.get('confidence_score', 0.7),
                analysis_timestamp=datetime.utcnow()
            )
            
        except Exception as e:
            logger.error(f"Error parsing text analysis result: {str(e)}")
            # Return a basic result
            return TextAnalysisResult(
                property_id=property_id,
                key_features=[],
                amenities=[],
                property_highlights=[],
                potential_concerns=[],
                sentiment_score=0.0,
                quality_indicators=[],
                renovation_mentions=[],
                location_benefits=[],
                market_positioning="Unable to analyze description",
                confidence_score=0.0,
                analysis_timestamp=datetime.utcnow()
            )
    
    def _extract_fallback_analysis(self, text: str) -> Dict[str, Any]:
        """Extract analysis data when JSON parsing fails."""
        # This is a fallback method to extract key information
        analysis = {
            'key_features': [],
            'amenities': [],
            'property_highlights': [],
            'potential_concerns': [],
            'sentiment_score': 0.0,
            'quality_indicators': [],
            'renovation_mentions': [],
            'location_benefits': [],
            'market_positioning': 'Standard property',
            'confidence_score': 0.5
        }
        
        text_lower = text.lower()
        
        # Extract key features
        feature_patterns = {
            'bedrooms': r'(\d+)\s*bed',
            'bathrooms': r'(\d+(?:\.\d+)?)\s*bath',
            'square_feet': r'(\d+(?:,\d+)*)\s*(?:sq\s*ft|sqft)',
            'year_built': r'(?:built|year)\s*(?:in\s*)?(\d{4})',
            'garage': r'(\d+)\s*car\s*garage',
            'stories': r'(\d+)\s*story',
            'lot_size': r'(\d+(?:,\d+)*)\s*acre'
        }
        
        for feature, pattern in feature_patterns.items():
            match = re.search(pattern, text_lower)
            if match:
                if feature == 'year_built':
                    analysis['key_features'].append(f"Built in {match.group(1)}")
                elif feature == 'square_feet':
                    sqft = match.group(1).replace(',', '')
                    analysis['key_features'].append(f"{sqft} sq ft")
                else:
                    analysis['key_features'].append(f"{match.group(1)} {feature}")
        
        # Extract amenities
        amenity_keywords = {
            'pool': ['pool', 'swimming'],
            'garage': ['garage', 'parking'],
            'kitchen': ['kitchen', 'granite', 'stainless steel', 'appliances'],
            'hvac': ['hvac', 'air conditioning', 'central air'],
            'fireplace': ['fireplace', 'wood burning'],
            'basement': ['basement', 'finished basement'],
            'deck': ['deck', 'patio', 'balcony'],
            'laundry': ['laundry', 'washer', 'dryer'],
            'storage': ['storage', 'closet', 'attic']
        }
        
        for amenity, keywords in amenity_keywords.items():
            if any(keyword in text_lower for keyword in keywords):
                analysis['amenities'].append(amenity)
        
        # Extract quality indicators
        quality_keywords = {
            'renovated': ['renovated', 'updated', 'modernized', 'remodeled'],
            'well_maintained': ['well maintained', 'cared for', 'immaculate'],
            'new': ['new', 'like new', 'never lived in'],
            'modern': ['modern', 'contemporary', 'updated'],
            'upgraded': ['upgraded', 'improved', 'enhanced']
        }
        
        for quality, keywords in quality_keywords.items():
            if any(keyword in text_lower for keyword in keywords):
                analysis['quality_indicators'].append(quality)
        
        # Extract renovation mentions
        renovation_keywords = ['renovated', 'remodeled', 'updated', 'new kitchen', 'new bath', 'new roof']
        for keyword in renovation_keywords:
            if keyword in text_lower:
                analysis['renovation_mentions'].append(keyword)
        
        # Extract location benefits
        location_keywords = {
            'schools': ['school', 'schools', 'education'],
            'shopping': ['shopping', 'stores', 'retail'],
            'transportation': ['transportation', 'transit', 'highway', 'freeway'],
            'parks': ['park', 'recreation', 'green space']
        }
        
        for location, keywords in location_keywords.items():
            if any(keyword in text_lower for keyword in keywords):
                analysis['location_benefits'].append(location)
        
        # Extract potential concerns
        concern_keywords = {
            'needs_work': ['needs work', 'needs tlc', 'fixer upper', 'as is'],
            'old': ['old', 'outdated', 'original'],
            'small': ['small', 'cozy', 'compact'],
            'issues': ['leak', 'damage', 'problem', 'issue']
        }
        
        for concern, keywords in concern_keywords.items():
            if any(keyword in text_lower for keyword in keywords):
                analysis['potential_concerns'].append(concern)
        
        # Calculate sentiment
        positive_words = ['beautiful', 'gorgeous', 'stunning', 'excellent', 'perfect', 'amazing', 'wonderful']
        negative_words = ['needs', 'requires', 'issues', 'problems', 'damaged', 'old', 'outdated']
        
        positive_count = sum(1 for word in positive_words if word in text_lower)
        negative_count = sum(1 for word in negative_words if word in text_lower)
        
        if positive_count > negative_count:
            analysis['sentiment_score'] = 0.5
        elif negative_count > positive_count:
            analysis['sentiment_score'] = -0.5
        else:
            analysis['sentiment_score'] = 0.0
        
        # Extract highlights
        highlight_keywords = ['stunning', 'beautiful', 'gorgeous', 'custom', 'gourmet', 'luxury', 'premium']
        for keyword in highlight_keywords:
            if keyword in text_lower:
                analysis['property_highlights'].append(keyword)
        
        return analysis
    
    def extract_keywords_from_text(self, text: str, category: str = "all") -> List[str]:
        """Extract keywords from property text."""
        text_lower = text.lower()
        
        keyword_categories = {
            "features": {
                "bedrooms": r'(\d+)\s*bed',
                "bathrooms": r'(\d+(?:\.\d+)?)\s*bath',
                "square_feet": r'(\d+(?:,\d+)*)\s*(?:sq\s*ft|sqft)',
                "year_built": r'(?:built|year)\s*(?:in\s*)?(\d{4})',
                "garage": r'(\d+)\s*car\s*garage'
            },
            "amenities": {
                "pool": r'\bpool\b',
                "garage": r'\bgarage\b',
                "kitchen": r'\bkitchen\b',
                "fireplace": r'\bfireplace\b',
                "basement": r'\bbasement\b',
                "deck": r'\bdeck\b|\bpatio\b'
            },
            "quality": {
                "renovated": r'\brenovated\b|\bremodeled\b|\bupdated\b',
                "modern": r'\bmodern\b|\bcontemporary\b|\bnew\b',
                "well_maintained": r'\bwell maintained\b|\bcared for\b'
            },
            "location": {
                "schools": r'\bschool\b|\beducation\b',
                "shopping": r'\bshopping\b|\bstores\b|\bretail\b',
                "transportation": r'\btransportation\b|\btransit\b|\bhighway\b'
            },
            "concerns": {
                "needs_work": r'\bneeds work\b|\bneeds tlc\b|\bfixer upper\b',
                "old": r'\bold\b|\boutdated\b',
                "issues": r'\bleak\b|\bdamage\b|\bproblem\b'
            }
        }
        
        if category == "all":
            # Extract from all categories
            all_keywords = []
            for cat_patterns in keyword_categories.values():
                for pattern in cat_patterns.values():
                    matches = re.findall(pattern, text_lower)
                    all_keywords.extend(matches)
            return list(set(all_keywords))
        
        elif category in keyword_categories:
            # Extract from specific category
            keywords = []
            for pattern in keyword_categories[category].values():
                matches = re.findall(pattern, text_lower)
                keywords.extend(matches)
            return list(set(keywords))
        
        return []
    
    def calculate_text_quality_score(self, description: str) -> float:
        """Calculate quality score for property description."""
        if not description:
            return 0.0
        
        score = 0.0
        text_lower = description.lower()
        
        # Length score (0-30 points)
        length = len(description)
        if length >= 200:
            score += 30
        elif length >= 100:
            score += 20
        elif length >= 50:
            score += 10
        else:
            score += 5
        
        # Detail score (0-30 points)
        detail_keywords = ['bedroom', 'bathroom', 'kitchen', 'living room', 'dining room', 'garage', 'basement', 'yard', 'pool']
        detail_count = sum(1 for keyword in detail_keywords if keyword in text_lower)
        score += min(detail_count * 5, 30)
        
        # Quality indicators score (0-20 points)
        quality_keywords = ['renovated', 'updated', 'modern', 'well maintained', 'custom', 'upgraded']
        quality_count = sum(1 for keyword in quality_keywords if keyword in text_lower)
        score += min(quality_count * 4, 20)
        
        # Amenities score (0-20 points)
        amenity_keywords = ['stainless steel', 'granite', 'hardwood', 'central air', 'fireplace', 'deck', 'patio']
        amenity_count = sum(1 for keyword in amenity_keywords if keyword in text_lower)
        score += min(amenity_count * 3, 20)
        
        # Professional language score (0-10 points)
        professional_keywords = ['beautiful', 'gorgeous', 'stunning', 'excellent', 'perfect', 'immaculate']
        professional_count = sum(1 for keyword in professional_keywords if keyword in text_lower)
        score += min(professional_count * 2, 10)
        
        # Grammar and structure (0-10 points)
        if '.' in description and description[0].isupper():
            score += 5
        
        # Check for complete sentences
        sentences = description.split('.')
        if len(sentences) > 3:
            score += 5
        
        return min(score, 100.0)
