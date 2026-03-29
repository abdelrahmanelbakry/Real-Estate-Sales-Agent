"""Image analysis using AWS Bedrock."""

import logging
from typing import Dict, List, Optional, Any
from dataclasses import dataclass
from datetime import datetime
import json
import asyncio
import boto3
from botocore.exceptions import ClientError

from ..config import settings

logger = logging.getLogger(__name__)


@dataclass
class ImageAnalysisResult:
    """Result of image analysis."""
    property_id: str
    image_url: str
    condition_score: float
    quality_score: float
    features_detected: List[str]
    room_types: List[str]
    condition_issues: List[str]
    upgrades_needed: List[str]
    estimated_age: Optional[str]
    overall_impression: str
    confidence_score: float
    analysis_timestamp: datetime
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for serialization."""
        return {
            'property_id': self.property_id,
            'image_url': self.image_url,
            'condition_score': self.condition_score,
            'quality_score': self.quality_score,
            'features_detected': self.features_detected,
            'room_types': self.room_types,
            'condition_issues': self.condition_issues,
            'upgrades_needed': self.upgrades_needed,
            'estimated_age': self.estimated_age,
            'overall_impression': self.overall_impression,
            'confidence_score': self.confidence_score,
            'analysis_timestamp': self.analysis_timestamp.isoformat()
        }


class ImageAnalyzer:
    """Analyzes property images using AWS Bedrock."""
    
    def __init__(self):
        self.bedrock_client = boto3.client(
            'bedrock-runtime',
            aws_access_key_id=settings.aws_access_key_id,
            aws_secret_access_key=settings.aws_secret_access_key,
            region_name=settings.bedrock_region
        )
        self.model_id = settings.bedrock_image_analysis_model
        self.s3_client = boto3.client(
            's3',
            aws_access_key_id=settings.aws_access_key_id,
            aws_secret_access_key=settings.aws_secret_access_key,
            region_name=settings.aws_default_region
        )
    
    async def analyze_property_images(self, property_id: str, image_urls: List[str]) -> List[ImageAnalysisResult]:
        """Analyze multiple property images."""
        results = []
        
        for i, image_url in enumerate(image_urls):
            try:
                logger.info(f"Analyzing image {i+1}/{len(image_urls)} for property {property_id}")
                
                analysis = await self._analyze_single_image(property_id, image_url)
                if analysis:
                    results.append(analysis)
                
                # Add delay to respect rate limits
                await asyncio.sleep(0.5)
                
            except Exception as e:
                logger.error(f"Error analyzing image {image_url}: {str(e)}")
                continue
        
        return results
    
    async def _analyze_single_image(self, property_id: str, image_url: str) -> Optional[ImageAnalysisResult]:
        """Analyze a single property image."""
        try:
            # Get image data
            image_data = await self._get_image_data(image_url)
            if not image_data:
                return None
            
            # Construct the prompt
            prompt = self._construct_image_analysis_prompt()
            
            # Prepare the request payload
            payload = {
                "anthropic_version": "bedrock-2023-05-31",
                "max_tokens": 1500,
                "messages": [
                    {
                        "role": "user",
                        "content": [
                            {
                                "type": "image",
                                "source": {
                                    "type": "base64",
                                    "media_type": "image/jpeg",
                                    "data": image_data
                                }
                            },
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
            
            return self._parse_analysis_result(property_id, image_url, result)
            
        except ClientError as e:
            logger.error(f"Bedrock API error: {str(e)}")
            raise
        except Exception as e:
            logger.error(f"Error analyzing image: {str(e)}")
            return None
    
    async def _get_image_data(self, image_url: str) -> Optional[str]:
        """Get image data from URL or S3."""
        try:
            # Check if it's an S3 URL
            if image_url.startswith('s3://'):
                # Extract bucket and key
                parts = image_url.replace('s3://', '').split('/', 1)
                bucket = parts[0]
                key = parts[1]
                
                # Get object from S3
                response = self.s3_client.get_object(Bucket=bucket, Key=key)
                image_data = response['Body'].read()
                
                return self._encode_image_base64(image_data)
            
            else:
                # Download from HTTP URL
                import aiohttp
                async with aiohttp.ClientSession() as session:
                    async with session.get(image_url) as response:
                        if response.status == 200:
                            image_data = await response.read()
                            return self._encode_image_base64(image_data)
            
            return None
            
        except Exception as e:
            logger.error(f"Error getting image data from {image_url}: {str(e)}")
            return None
    
    def _encode_image_base64(self, image_data: bytes) -> str:
        """Encode image data to base64."""
        import base64
        return base64.b64encode(image_data).decode('utf-8')
    
    def _construct_image_analysis_prompt(self) -> str:
        """Construct the prompt for image analysis."""
        return """
        Analyze this real estate property image and provide detailed insights about the property's condition, features, and characteristics.
        
        Please provide your analysis in the following JSON format:
        {
            "condition_score": 0-100,
            "quality_score": 0-100,
            "features_detected": ["list of features"],
            "room_types": ["list of visible rooms"],
            "condition_issues": ["list of issues"],
            "upgrades_needed": ["list of recommended upgrades"],
            "estimated_age": "estimated age of visible elements",
            "overall_impression": "brief overall impression",
            "confidence_score": 0-100
        }
        
        Focus on:
        1. Overall property condition (walls, floors, ceilings)
        2. Quality of finishes and fixtures
        3. Visible room types and layouts
        4. Any maintenance issues or concerns
        5. Modern vs. outdated features
        6. Curb appeal and exterior condition
        7. Kitchen and bathroom quality if visible
        8. Flooring condition and type
        9. Lighting and natural light
        10. Storage space and organization
        
        Rate the condition and quality on a scale of 0-100, where 100 is excellent, mint condition.
        Be specific about what you see and provide actionable insights for potential buyers.
        """
    
    def _parse_analysis_result(
        self, 
        property_id: str, 
        image_url: str, 
        result: Dict[str, Any]
    ) -> ImageAnalysisResult:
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
            
            return ImageAnalysisResult(
                property_id=property_id,
                image_url=image_url,
                condition_score=analysis_data.get('condition_score', 50),
                quality_score=analysis_data.get('quality_score', 50),
                features_detected=analysis_data.get('features_detected', []),
                room_types=analysis_data.get('room_types', []),
                condition_issues=analysis_data.get('condition_issues', []),
                upgrades_needed=analysis_data.get('upgrades_needed', []),
                estimated_age=analysis_data.get('estimated_age'),
                overall_impression=analysis_data.get('overall_impression', 'Standard property'),
                confidence_score=analysis_data.get('confidence_score', 0.7),
                analysis_timestamp=datetime.utcnow()
            )
            
        except Exception as e:
            logger.error(f"Error parsing image analysis result: {str(e)}")
            # Return a basic result
            return ImageAnalysisResult(
                property_id=property_id,
                image_url=image_url,
                condition_score=50.0,
                quality_score=50.0,
                features_detected=[],
                room_types=[],
                condition_issues=[],
                upgrades_needed=[],
                estimated_age=None,
                overall_impression="Unable to analyze image",
                confidence_score=0.0,
                analysis_timestamp=datetime.utcnow()
            )
    
    def _extract_fallback_analysis(self, text: str) -> Dict[str, Any]:
        """Extract analysis data when JSON parsing fails."""
        # This is a fallback method to extract key information
        analysis = {
            'condition_score': 50,
            'quality_score': 50,
            'features_detected': [],
            'room_types': [],
            'condition_issues': [],
            'upgrades_needed': [],
            'estimated_age': None,
            'overall_impression': 'Analysis completed',
            'confidence_score': 0.5
        }
        
        # Simple keyword extraction
        text_lower = text.lower()
        
        # Extract condition indicators
        if 'good condition' in text_lower or 'well maintained' in text_lower:
            analysis['condition_score'] = 75
            analysis['quality_score'] = 70
        elif 'excellent' in text_lower or 'like new' in text_lower:
            analysis['condition_score'] = 90
            analysis['quality_score'] = 85
        elif 'needs work' in text_lower or 'poor condition' in text_lower:
            analysis['condition_score'] = 30
            analysis['quality_score'] = 35
        
        # Extract features
        feature_keywords = {
            'kitchen': ['kitchen', 'cooking', 'cabinets'],
            'bathroom': ['bathroom', 'bath', 'shower'],
            'bedroom': ['bedroom', 'bed', 'sleeping'],
            'living room': ['living room', 'family room', 'lounge'],
            'hardwood floors': ['hardwood', 'wood floors'],
            'granite': ['granite', 'countertop'],
            'modern': ['modern', 'updated', 'renovated'],
            'spacious': ['spacious', 'large', 'roomy']
        }
        
        for feature, keywords in feature_keywords.items():
            if any(keyword in text_lower for keyword in keywords):
                analysis['features_detected'].append(feature)
        
        # Extract room types
        room_keywords = {
            'kitchen': ['kitchen'],
            'bathroom': ['bathroom', 'bath'],
            'bedroom': ['bedroom'],
            'living room': ['living room', 'family room'],
            'dining room': ['dining room'],
            'garage': ['garage'],
            'basement': ['basement']
        }
        
        for room, keywords in room_keywords.items():
            if any(keyword in text_lower for keyword in keywords):
                analysis['room_types'].append(room)
        
        # Extract condition issues
        issue_keywords = {
            'outdated': ['outdated', 'old', 'dated'],
            'worn': ['worn', 'damaged', 'scratched'],
            'stains': ['stain', 'stained', 'marks'],
            'clutter': ['clutter', 'messy', 'disorganized']
        }
        
        for issue, keywords in issue_keywords.items():
            if any(keyword in text_lower for keyword in keywords):
                analysis['condition_issues'].append(issue)
        
        return analysis
    
    async def get_property_image_summary(self, property_id: str) -> Optional[Dict[str, Any]]:
        """Get summary of all image analyses for a property."""
        try:
            # List image analysis files for this property
            prefix = f"{settings.s3_processed_data_prefix}image_analysis/{property_id}/"
            
            response = self.s3_client.list_objects_v2(
                Bucket=settings.s3_bucket_name,
                Prefix=prefix
            )
            
            if 'Contents' not in response:
                return None
            
            # Get all analysis results
            analyses = []
            for obj in response['Contents']:
                try:
                    response = self.s3_client.get_object(
                        Bucket=settings.s3_bucket_name,
                        Key=obj['Key']
                    )
                    analysis_data = json.loads(response['Body'].read())
                    analyses.append(analysis_data)
                except Exception as e:
                    logger.error(f"Error loading image analysis: {str(e)}")
                    continue
            
            if not analyses:
                return None
            
            # Calculate summary
            return self._calculate_image_summary(analyses)
            
        except Exception as e:
            logger.error(f"Error getting image summary: {str(e)}")
            return None
    
    def _calculate_image_summary(self, analyses: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Calculate summary statistics from multiple image analyses."""
        if not analyses:
            return {}
        
        # Calculate averages
        avg_condition = sum(a.get('condition_score', 0) for a in analyses) / len(analyses)
        avg_quality = sum(a.get('quality_score', 0) for a in analyses) / len(analyses)
        avg_confidence = sum(a.get('confidence_score', 0) for a in analyses) / len(analyses)
        
        # Aggregate features
        all_features = []
        all_room_types = []
        all_issues = []
        all_upgrades = []
        
        for analysis in analyses:
            all_features.extend(analysis.get('features_detected', []))
            all_room_types.extend(analysis.get('room_types', []))
            all_issues.extend(analysis.get('condition_issues', []))
            all_upgrades.extend(analysis.get('upgrades_needed', []))
        
        # Get unique items
        unique_features = list(set(all_features))
        unique_room_types = list(set(all_room_types))
        unique_issues = list(set(all_issues))
        unique_upgrades = list(set(all_upgrades))
        
        return {
            'total_images_analyzed': len(analyses),
            'average_condition_score': round(avg_condition, 1),
            'average_quality_score': round(avg_quality, 1),
            'average_confidence_score': round(avg_confidence, 2),
            'all_features_detected': unique_features,
            'all_room_types': unique_room_types,
            'common_issues': unique_issues,
            'recommended_upgrades': unique_upgrades,
            'analysis_summary': {
                'overall_condition': 'Good' if avg_condition >= 70 else 'Needs Improvement',
                'overall_quality': 'Good' if avg_quality >= 70 else 'Needs Improvement',
                'most_common_features': self._get_most_common_items(all_features),
                'priority_maintenance': unique_issues[:3]  # Top 3 issues
            }
        }
    
    def _get_most_common_items(self, items: List[str]) -> List[str]:
        """Get most common items from a list."""
        if not items:
            return []
        
        # Count occurrences
        counts = {}
        for item in items:
            counts[item] = counts.get(item, 0) + 1
        
        # Sort by count and return top items
        sorted_items = sorted(counts.items(), key=lambda x: x[1], reverse=True)
        return [item for item, count in sorted_items[:5]]
