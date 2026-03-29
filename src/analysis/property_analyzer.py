"""Comprehensive property analysis combining image and text analysis."""

import logging
from typing import Dict, List, Optional, Any
from dataclasses import dataclass
from datetime import datetime
import asyncio

from .image_analyzer import ImageAnalyzer, ImageAnalysisResult
from .text_analyzer import TextAnalyzer, TextAnalysisResult
from ..config import settings

logger = logging.getLogger(__name__)


@dataclass
class PropertyAnalysisResult:
    """Comprehensive property analysis result."""
    property_id: str
    overall_condition_score: float
    quality_score: float
    market_positioning: str
    value_indicators: List[str]
    concerns: List[str]
    recommendations: List[str]
    renovation_priority: List[Dict[str, Any]]
    image_analysis: List[ImageAnalysisResult]
    text_analysis: Optional[TextAnalysisResult]
    analysis_timestamp: datetime
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for serialization."""
        return {
            'property_id': self.property_id,
            'overall_condition_score': self.overall_condition_score,
            'quality_score': self.quality_score,
            'market_positioning': self.market_positioning,
            'value_indicators': self.value_indicators,
            'concerns': self.concerns,
            'recommendations': self.recommendations,
            'renovation_priority': self.renovation_priority,
            'image_analysis': [img.to_dict() for img in self.image_analysis],
            'text_analysis': self.text_analysis.to_dict() if self.text_analysis else None,
            'analysis_timestamp': self.analysis_timestamp.isoformat()
        }


class PropertyAnalyzer:
    """Combines image and text analysis for comprehensive property insights."""
    
    def __init__(self):
        self.image_analyzer = ImageAnalyzer()
        self.text_analyzer = TextAnalyzer()
        self.s3_client = None
    
    async def analyze_property(
        self, 
        property_id: str, 
        image_urls: List[str], 
        description: Optional[str] = None
    ) -> Optional[PropertyAnalysisResult]:
        """Perform comprehensive property analysis."""
        try:
            logger.info(f"Starting comprehensive analysis for property {property_id}")
            
            # Analyze images
            image_analysis = await self.image_analyzer.analyze_property_images(property_id, image_urls)
            
            # Analyze text if provided
            text_analysis = None
            if description:
                text_analysis = await self.text_analyzer.analyze_property_description(property_id, description)
            
            # Combine analyses
            combined_result = self._combine_analyses(property_id, image_analysis, text_analysis)
            
            # Save comprehensive analysis
            await self._save_analysis_result(combined_result)
            
            return combined_result
            
        except Exception as e:
            logger.error(f"Error in comprehensive property analysis: {str(e)}")
            return None
    
    def _combine_analyses(
        self, 
        property_id: str, 
        image_analysis: List[ImageAnalysisResult], 
        text_analysis: Optional[TextAnalysisResult]
    ) -> PropertyAnalysisResult:
        """Combine image and text analyses into comprehensive result."""
        
        # Calculate overall condition score
        overall_condition = self._calculate_overall_condition(image_analysis, text_analysis)
        
        # Calculate quality score
        quality_score = self._calculate_quality_score(image_analysis, text_analysis)
        
        # Determine market positioning
        market_positioning = self._determine_market_positioning(overall_condition, quality_score, image_analysis, text_analysis)
        
        # Extract value indicators
        value_indicators = self._extract_value_indicators(image_analysis, text_analysis)
        
        # Identify concerns
        concerns = self._identify_concerns(image_analysis, text_analysis)
        
        # Generate recommendations
        recommendations = self._generate_recommendations(overall_condition, quality_score, concerns, image_analysis, text_analysis)
        
        # Prioritize renovations
        renovation_priority = self._prioritize_renovations(image_analysis, text_analysis)
        
        return PropertyAnalysisResult(
            property_id=property_id,
            overall_condition_score=overall_condition,
            quality_score=quality_score,
            market_positioning=market_positioning,
            value_indicators=value_indicators,
            concerns=concerns,
            recommendations=recommendations,
            renovation_priority=renovation_priority,
            image_analysis=image_analysis,
            text_analysis=text_analysis,
            analysis_timestamp=datetime.utcnow()
        )
    
    def _calculate_overall_condition(
        self, 
        image_analysis: List[ImageAnalysisResult], 
        text_analysis: Optional[TextAnalysisResult]
    ) -> float:
        """Calculate overall property condition score."""
        if not image_analysis and not text_analysis:
            return 50.0
        
        # Weight image analysis more heavily (70%) than text analysis (30%)
        image_score = 0.0
        if image_analysis:
            image_scores = [img.condition_score for img in image_analysis]
            image_score = sum(image_scores) / len(image_scores)
        
        text_score = 0.0
        if text_analysis:
            # Convert text quality indicators to condition score
            text_score = self._convert_text_quality_to_condition(text_analysis)
        
        # Weighted average
        if image_score > 0 and text_score > 0:
            overall = (image_score * 0.7) + (text_score * 0.3)
        elif image_score > 0:
            overall = image_score
        elif text_score > 0:
            overall = text_score
        else:
            overall = 50.0
        
        return round(overall, 1)
    
    def _convert_text_quality_to_condition(self, text_analysis: TextAnalysisResult) -> float:
        """Convert text quality indicators to condition score."""
        if not text_analysis:
            return 50.0
        
        score = 50.0  # Base score
        
        # Adjust based on quality indicators
        quality_indicators = text_analysis.quality_indicators or []
        
        if 'renovated' in quality_indicators:
            score += 15
        if 'modern' in quality_indicators:
            score += 10
        if 'well_maintained' in quality_indicators:
            score += 15
        if 'new' in quality_indicators:
            score += 20
        
        # Adjust based on sentiment
        if text_analysis.sentiment_score > 0.3:
            score += 10
        elif text_analysis.sentiment_score < -0.3:
            score -= 15
        
        # Adjust based on concerns
        if text_analysis.potential_concerns:
            score -= len(text_analysis.potential_concerns) * 5
        
        return max(0.0, min(100.0, score))
    
    def _calculate_quality_score(
        self, 
        image_analysis: List[ImageAnalysisResult], 
        text_analysis: Optional[TextAnalysisResult]
    ) -> float:
        """Calculate overall property quality score."""
        if not image_analysis and not text_analysis:
            return 50.0
        
        # Weight image analysis more heavily (60%) than text analysis (40%)
        image_score = 0.0
        if image_analysis:
            image_scores = [img.quality_score for img in image_analysis]
            image_score = sum(image_scores) / len(image_scores)
        
        text_score = 0.0
        if text_analysis:
            # Convert text analysis to quality score
            text_score = text_analysis.confidence_score * 50  # Scale confidence to 0-50
        
        # Weighted average
        if image_score > 0 and text_score > 0:
            overall = (image_score * 0.6) + (text_score * 0.4)
        elif image_score > 0:
            overall = image_score
        elif text_score > 0:
            overall = text_score
        else:
            overall = 50.0
        
        return round(overall, 1)
    
    def _determine_market_positioning(
        self, 
        overall_condition: float, 
        quality_score: float,
        image_analysis: List[ImageAnalysisResult], 
        text_analysis: Optional[TextAnalysisResult]
    ) -> str:
        """Determine market positioning based on analysis."""
        
        # Calculate average scores
        avg_score = (overall_condition + quality_score) / 2
        
        if avg_score >= 85:
            return "premium"
        elif avg_score >= 75:
            return "above_average"
        elif avg_score >= 65:
            return "average"
        elif avg_score >= 50:
            return "below_average"
        else:
            return "budget_friendly"
    
    def _extract_value_indicators(
        self, 
        image_analysis: List[ImageAnalysisResult], 
        text_analysis: Optional[TextAnalysisResult]
    ) -> List[str]:
        """Extract value indicators from analyses."""
        indicators = []
        
        # From image analysis
        if image_analysis:
            for img in image_analysis:
                indicators.extend(img.features_detected)
        
        # From text analysis
        if text_analysis:
            indicators.extend(text_analysis.key_features)
            indicators.extend(text_analysis.amenities)
            indicators.extend(text_analysis.property_highlights)
        
        # Remove duplicates and return
        return list(set(indicators))
    
    def _identify_concerns(
        self, 
        image_analysis: List[ImageAnalysisResult], 
        text_analysis: Optional[TextAnalysisResult]
    ) -> List[str]:
        """Identify potential concerns from analyses."""
        concerns = []
        
        # From image analysis
        if image_analysis:
            for img in image_analysis:
                concerns.extend(img.condition_issues)
        
        # From text analysis
        if text_analysis:
            concerns.extend(text_analysis.potential_concerns)
        
        # Remove duplicates and return
        return list(set(concerns))
    
    def _generate_recommendations(
        self, 
        overall_condition: float, 
        quality_score: float,
        concerns: List[str],
        image_analysis: List[ImageAnalysisResult], 
        text_analysis: Optional[TextAnalysisResult]
    ) -> List[str]:
        """Generate actionable recommendations."""
        recommendations = []
        
        # Based on condition score
        if overall_condition < 60:
            recommendations.append("Significant updates and repairs needed before listing")
        elif overall_condition < 75:
            recommendations.append("Consider cosmetic updates to improve market appeal")
        elif overall_condition < 85:
            recommendations.append("Minor improvements could increase property value")
        else:
            recommendations.append("Property is in excellent condition for market")
        
        # Based on quality score
        if quality_score < 60:
            recommendations.append("Invest in modernizing key areas like kitchen and bathrooms")
        elif quality_score < 75:
            recommendations.append("Focus on upgrades that provide good ROI")
        
        # Based on specific concerns
        concern_categories = {
            'outdated': ["kitchen", "bathroom", "flooring", "fixtures"],
            'worn': ["cosmetic updates", "refinishing", "replacement"],
            'damaged': ["immediate repairs", "professional inspection"],
            'clutter': ["decluttering", "staging", "storage solutions"]
        }
        
        for concern in concerns:
            for category, recs in concern_categories.items():
                if category in concern.lower():
                    recommendations.extend(recs)
        
        # Based on image analysis
        if image_analysis:
            avg_condition = sum(img.condition_score for img in image_analysis) / len(image_analysis)
            if avg_condition < 70:
                recommendations.append("Professional photography recommended after improvements")
        
        # Based on text analysis
        if text_analysis and text_analysis.sentiment_score < -0.2:
            recommendations.append("Rewrite property description to highlight positive features")
        
        # Remove duplicates and limit
        unique_recommendations = list(set(recommendations))
        return unique_recommendations[:8]  # Limit to top 8 recommendations
    
    def _prioritize_renovations(
        self, 
        image_analysis: List[ImageAnalysisResult], 
        text_analysis: Optional[TextAnalysisResult]
    ) -> List[Dict[str, Any]]:
        """Prioritize renovations based on impact and cost."""
        renovations = []
        
        # From image analysis
        if image_analysis:
            for img in image_analysis:
                for upgrade in img.upgrades_needed:
                    renovations.append({
                        'upgrade': upgrade,
                        'source': 'image_analysis',
                        'priority': self._calculate_upgrade_priority(upgrade, img.condition_score),
                        'estimated_cost': self._estimate_upgrade_cost(upgrade),
                        'roi_potential': self._estimate_upgrade_roi(upgrade)
                    })
        
        # From text analysis
        if text_analysis:
            for renovation in text_analysis.renovation_mentions:
                renovations.append({
                    'upgrade': renovation,
                    'source': 'text_analysis',
                    'priority': 'medium',
                    'estimated_cost': 5000,
                    'roi_potential': 0.8
                })
        
        # Sort by priority and ROI
        renovations.sort(key=lambda x: (x['priority'], x['roi_potential']), reverse=True)
        
        return renovations[:10]  # Limit to top 10 renovations
    
    def _calculate_upgrade_priority(self, upgrade: str, condition_score: float) -> str:
        """Calculate priority level for an upgrade."""
        high_priority_upgrades = ['roof', 'foundation', 'structural', 'hvac', 'electrical']
        medium_priority_upgrades = ['kitchen', 'bathroom', 'windows', 'insulation']
        
        if any(priority_word in upgrade.lower() for priority_word in high_priority_upgrades):
            return 'high'
        elif any(priority_word in upgrade.lower() for priority_word in medium_priority_upgrades):
            return 'medium'
        elif condition_score < 60:
            return 'medium'
        else:
            return 'low'
    
    def _estimate_upgrade_cost(self, upgrade: str) -> int:
        """Estimate cost for an upgrade."""
        cost_estimates = {
            'roof': 15000,
            'kitchen': 25000,
            'bathroom': 15000,
            'windows': 10000,
            'hvac': 8000,
            'flooring': 8000,
            'paint': 5000,
            'landscaping': 3000
        }
        
        for key, cost in cost_estimates.items():
            if key in upgrade.lower():
                return cost
        
        return 7500  # Default estimate
    
    def _estimate_upgrade_roi(self, upgrade: str) -> float:
        """Estimate ROI potential for an upgrade."""
        roi_estimates = {
            'kitchen': 0.8,
            'bathroom': 0.9,
            'roof': 0.7,
            'windows': 0.75,
            'hvac': 0.6,
            'flooring': 0.85,
            'paint': 1.2,
            'landscaping': 1.0
        }
        
        for key, roi in roi_estimates.items():
            if key in upgrade.lower():
                return roi
        
        return 0.7  # Default ROI
    
    async def _save_analysis_result(self, result: PropertyAnalysisResult):
        """Save comprehensive analysis result to S3."""
        try:
            import boto3
            
            if not self.s3_client:
                self.s3_client = boto3.client(
                    's3',
                    aws_access_key_id=settings.aws_access_key_id,
                    aws_secret_access_key=settings.aws_secret_access_key,
                    region_name=settings.aws_default_region
                )
            
            # Save to S3
            s3_key = f"{settings.s3_processed_data_prefix}comprehensive_analysis/{result.property_id}.json"
            
            self.s3_client.put_object(
                Bucket=settings.s3_bucket_name,
                Key=s3_key,
                Body=result.to_dict(),
                ContentType='application/json'
            )
            
            logger.info(f"Saved comprehensive analysis to S3: {s3_key}")
            
        except Exception as e:
            logger.error(f"Failed to save analysis result: {str(e)}")
    
    async def get_property_analysis_summary(self, property_id: str) -> Optional[Dict[str, Any]]:
        """Get comprehensive analysis summary for a property."""
        try:
            import boto3
            
            if not self.s3_client:
                self.s3_client = boto3.client(
                    's3',
                    aws_access_key_id=settings.aws_access_key_id,
                    aws_secret_access_key=settings.aws_secret_access_key,
                    region_name=settings.aws_default_region
                )
            
            # Get analysis result
            s3_key = f"{settings.s3_processed_data_prefix}comprehensive_analysis/{property_id}.json"
            
            response = self.s3_client.get_object(
                Bucket=settings.s3_bucket_name,
                Key=s3_key
            )
            
            analysis_data = response['Body'].read()
            import json
            return json.loads(analysis_data)
            
        except Exception as e:
            logger.error(f"Error getting analysis summary: {str(e)}")
            return None
