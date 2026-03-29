"""Sales recommendation engine using AI insights."""

import logging
from typing import Dict, List, Optional, Any
from dataclasses import dataclass
from datetime import datetime
import json
import boto3
from botocore.exceptions import ClientError

from ..config import settings

logger = logging.getLogger(__name__)


@dataclass
class SalesRecommendation:
    """Comprehensive sales recommendation for a property."""
    property_id: str
    recommended_price_range: Dict[str, float]
    optimal_listing_price: float
    pricing_strategy: str
    best_time_to_sell: str
    expected_days_on_market: int
    target_buyer_profile: Dict[str, Any]
    key_selling_points: List[str]
    recommended_improvements: List[Dict[str, Any]]
    marketing_channels: List[str]
    negotiation_tips: List[str]
    market_positioning: str
    confidence_score: float
    reasoning: str
    recommendation_timestamp: datetime
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for serialization."""
        return {
            'property_id': self.property_id,
            'recommended_price_range': self.recommended_price_range,
            'optimal_listing_price': self.optimal_listing_price,
            'pricing_strategy': self.pricing_strategy,
            'best_time_to_sell': self.best_time_to_sell,
            'expected_days_on_market': self.expected_days_on_market,
            'target_buyer_profile': self.target_buyer_profile,
            'key_selling_points': self.key_selling_points,
            'recommended_improvements': self.recommended_improvements,
            'marketing_channels': self.marketing_channels,
            'negotiation_tips': self.negotiation_tips,
            'market_positioning': self.market_positioning,
            'confidence_score': self.confidence_score,
            'reasoning': self.reasoning,
            'recommendation_timestamp': self.recommendation_timestamp.isoformat()
        }


class SalesRecommendationEngine:
    """AI-powered sales recommendation engine."""
    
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
    
    async def generate_sales_recommendation(
        self,
        property_data: Dict[str, Any],
        valuation_result: Dict[str, Any],
        analysis_data: Optional[Dict[str, Any]] = None,
        market_data: Optional[Dict[str, Any]] = None
    ) -> Optional[SalesRecommendation]:
        """Generate comprehensive sales recommendation."""
        try:
            property_id = property_data.get('property_id', 'unknown')
            
            # Generate AI-powered recommendation
            ai_recommendation = await self._generate_ai_recommendation(
                property_data,
                valuation_result,
                analysis_data,
                market_data
            )
            
            # Parse and structure the recommendation
            recommendation = self._parse_ai_recommendation(
                property_id,
                ai_recommendation,
                property_data,
                valuation_result
            )
            
            # Save recommendation
            await self._save_recommendation(recommendation)
            
            return recommendation
            
        except Exception as e:
            logger.error(f"Error generating sales recommendation: {str(e)}")
            return None
    
    async def _generate_ai_recommendation(
        self,
        property_data: Dict[str, Any],
        valuation_result: Dict[str, Any],
        analysis_data: Optional[Dict[str, Any]],
        market_data: Optional[Dict[str, Any]]
    ) -> Dict[str, Any]:
        """Generate recommendation using AWS Bedrock."""
        try:
            # Construct the prompt
            prompt = self._construct_sales_prompt(
                property_data,
                valuation_result,
                analysis_data,
                market_data
            )
            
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
            
            return result
            
        except ClientError as e:
            logger.error(f"Bedrock API error: {str(e)}")
            raise
        except Exception as e:
            logger.error(f"Error generating AI recommendation: {str(e)}")
            raise
    
    def _construct_sales_prompt(
        self,
        property_data: Dict[str, Any],
        valuation_result: Dict[str, Any],
        analysis_data: Optional[Dict[str, Any]],
        market_data: Optional[Dict[str, Any]]
    ) -> str:
        """Construct the prompt for sales recommendations."""
        
        # Format property information
        property_info = f"""
        Property Details:
        - Address: {property_data.get('address', 'N/A')}
        - City: {property_data.get('city', 'N/A')}
        - State: {property_data.get('state', 'N/A')}
        - ZIP Code: {property_data.get('zip_code', 'N/A')}
        - Bedrooms: {property_data.get('beds', 'N/A')}
        - Bathrooms: {property_data.get('baths', 'N/A')}
        - Square Feet: {property_data.get('sqft', 'N/A')}
        - Lot Size: {property_data.get('lot_size', 'N/A')}
        - Year Built: {property_data.get('year_built', 'N/A')}
        - Property Type: {property_data.get('property_type', 'N/A')}
        - Description: {property_data.get('description', 'N/A')}
        """
        
        # Format valuation information
        valuation_info = f"""
        Valuation Analysis:
        - Estimated Value: ${valuation_result.get('estimated_value', 0):,.0f}
        - Confidence Score: {valuation_result.get('confidence_score', 0):.2f}
        - Value Range: ${valuation_result.get('value_range', {}).get('low', 0):,.0f} - ${valuation_result.get('value_range', {}).get('high', 0):,.0f}
        - Market Position: {valuation_result.get('market_position', 'N/A')}
        - Key Factors: {', '.join(valuation_result.get('key_factors', []))}
        """
        
        # Format analysis information
        analysis_info = ""
        if analysis_data:
            analysis_info = f"""
        Property Analysis:
        - Overall Condition Score: {analysis_data.get('overall_condition_score', 0):.1f}
        - Quality Score: {analysis_data.get('quality_score', 0):.1f}
        - Market Positioning: {analysis_data.get('market_positioning', 'N/A')}
        - Value Indicators: {', '.join(analysis_data.get('value_indicators', []))}
        - Concerns: {', '.join(analysis_data.get('concerns', []))}
        - Renovation Priorities: {len(analysis_data.get('renovation_priority', []))} items identified
        """
        
        # Format market information
        market_info = ""
        if market_data:
            market_info = f"""
        Market Conditions:
        - Median Price in Area: ${market_data.get('median_price', 0):,.0f}
        - Average Price per Sqft: ${market_data.get('average_price_per_sqft', 0):,.0f}
        - Price Trend: {market_data.get('price_trend', 'N/A')} ({market_data.get('trend_percentage', 0):.1f}%)
        - Days on Market: {market_data.get('days_on_market', 0)}
        - Market Temperature: {market_data.get('market_temperature', 'N/A')}
        - Inventory Level: {market_data.get('inventory_level', 'N/A')}
        """
        
        return f"""
        You are an expert real estate sales strategist with deep knowledge of market dynamics, buyer psychology, and optimal sales strategies. 
        Analyze the following property information and provide comprehensive sales recommendations.

        {property_info}

        {valuation_info}

        {analysis_info}

        {market_info}

        Based on this comprehensive analysis, provide detailed sales recommendations in the following JSON format:

        {{
            "recommended_price_range": {{
                "minimum": 0,
                "optimal": 0,
                "maximum": 0
            }},
            "pricing_strategy": "one of: competitive/premium/value_based/market_penetration",
            "best_time_to_sell": "specific timing recommendation",
            "expected_days_on_market": 0,
            "target_buyer_profile": {{
                "demographics": ["list of target demographics"],
                "motivations": ["list of buyer motivations"],
                "preferences": ["list of buyer preferences"]
            }},
            "key_selling_points": ["list of main selling points"],
            "recommended_improvements": [
                {{
                    "improvement": "description",
                    "priority": "high/medium/low",
                    "estimated_cost": 0,
                    "expected_roi": 0,
                    "timeline": "estimated timeline"
                }}
            ],
            "marketing_channels": ["recommended marketing channels"],
            "negotiation_tips": ["specific negotiation advice"],
            "market_positioning": "how to position the property in market",
            "confidence_score": 0.0,
            "reasoning": "detailed explanation of recommendations"
        }}

        Consider:
        1. Current market conditions and trends
        2. Property strengths and weaknesses
        3. Target buyer demographics and preferences
        4. Seasonal market patterns
        5. Competitive landscape
        6. Return on investment for improvements
        7. Optimal pricing strategy for maximum value
        8. Marketing channels most likely to reach target buyers
        9. Negotiation strategies based on property and market position

        Be specific, actionable, and provide clear reasoning for each recommendation.
        """
    
    def _parse_ai_recommendation(
        self,
        property_id: str,
        ai_response: Dict[str, Any],
        property_data: Dict[str, Any],
        valuation_result: Dict[str, Any]
    ) -> SalesRecommendation:
        """Parse AI response into structured recommendation."""
        try:
            # Extract content from response
            content = ai_response.get('content', [])
            if not content:
                raise ValueError("No content in AI response")
            
            # Get the text content
            text_content = content[0].get('text', '')
            
            # Try to parse JSON from the response
            try:
                recommendation_data = json.loads(text_content)
            except json.JSONDecodeError:
                # Fallback if JSON parsing fails
                recommendation_data = self._extract_fallback_recommendation(text_content)
            
            # Extract price range
            price_range = recommendation_data.get('recommended_price_range', {})
            if not price_range:
                # Use valuation result as fallback
                estimated_value = valuation_result.get('estimated_value', 0)
                price_range = {
                    'minimum': estimated_value * 0.95,
                    'optimal': estimated_value,
                    'maximum': estimated_value * 1.05
                }
            
            return SalesRecommendation(
                property_id=property_id,
                recommended_price_range=price_range,
                optimal_listing_price=price_range.get('optimal', valuation_result.get('estimated_value', 0)),
                pricing_strategy=recommendation_data.get('pricing_strategy', 'competitive'),
                best_time_to_sell=recommendation_data.get('best_time_to_sell', 'Current market conditions are favorable'),
                expected_days_on_market=recommendation_data.get('expected_days_on_market', 45),
                target_buyer_profile=recommendation_data.get('target_buyer_profile', {}),
                key_selling_points=recommendation_data.get('key_selling_points', []),
                recommended_improvements=recommendation_data.get('recommended_improvements', []),
                marketing_channels=recommendation_data.get('marketing_channels', []),
                negotiation_tips=recommendation_data.get('negotiation_tips', []),
                market_positioning=recommendation_data.get('market_positioning', 'Position as quality property in target market'),
                confidence_score=recommendation_data.get('confidence_score', 0.7),
                reasoning=recommendation_data.get('reasoning', 'Based on comprehensive market and property analysis'),
                recommendation_timestamp=datetime.utcnow()
            )
            
        except Exception as e:
            logger.error(f"Error parsing AI recommendation: {str(e)}")
            # Return a basic recommendation
            return self._create_basic_recommendation(property_id, property_data, valuation_result)
    
    def _extract_fallback_recommendation(self, text: str) -> Dict[str, Any]:
        """Extract recommendation data when JSON parsing fails."""
        # This is a fallback method to extract key information
        recommendation = {
            'recommended_price_range': {},
            'pricing_strategy': 'competitive',
            'best_time_to_sell': 'Current market conditions',
            'expected_days_on_market': 45,
            'target_buyer_profile': {
                'demographics': ['General buyers'],
                'motivations': ['Home ownership'],
                'preferences': ['Good value']
            },
            'key_selling_points': [],
            'recommended_improvements': [],
            'marketing_channels': ['Online listings', 'Real estate agents'],
            'negotiation_tips': ['Be prepared to negotiate'],
            'market_positioning': 'Competitively priced quality property',
            'confidence_score': 0.5,
            'reasoning': 'Based on available data analysis'
        }
        
        # Simple keyword extraction
        text_lower = text.lower()
        
        # Extract pricing strategy
        if 'premium' in text_lower:
            recommendation['pricing_strategy'] = 'premium'
        elif 'value' in text_lower:
            recommendation['pricing_strategy'] = 'value_based'
        
        # Extract key selling points
        selling_keywords = ['feature', 'benefit', 'advantage', 'highlight']
        for keyword in selling_keywords:
            if keyword in text_lower:
                recommendation['key_selling_points'].append(f'Property {keyword}')
        
        return recommendation
    
    def _create_basic_recommendation(
        self,
        property_id: str,
        property_data: Dict[str, Any],
        valuation_result: Dict[str, Any]
    ) -> SalesRecommendation:
        """Create a basic recommendation when AI parsing fails."""
        estimated_value = valuation_result.get('estimated_value', 0)
        
        return SalesRecommendation(
            property_id=property_id,
            recommended_price_range={
                'minimum': estimated_value * 0.95,
                'optimal': estimated_value,
                'maximum': estimated_value * 1.05
            },
            optimal_listing_price=estimated_value,
            pricing_strategy='competitive',
            best_time_to_sell='Current market conditions appear favorable',
            expected_days_on_market=45,
            target_buyer_profile={
                'demographics': ['General home buyers'],
                'motivations': ['Looking for value and quality'],
                'preferences': ['Well-maintained properties']
            },
            key_selling_points=[f'{property_data.get("beds", "N/A")} bedrooms', f'{property_data.get("baths", "N/A")} bathrooms'],
            recommended_improvements=[],
            marketing_channels=['Online real estate platforms', 'Local real estate agents'],
            negotiation_tips=['Be prepared for market negotiations', 'Know your bottom line'],
            market_positioning='Competitively priced quality property',
            confidence_score=0.6,
            reasoning='Based on property valuation and market analysis',
            recommendation_timestamp=datetime.utcnow()
        )
    
    async def _save_recommendation(self, recommendation: SalesRecommendation):
        """Save recommendation to S3."""
        try:
            # Save to S3
            s3_key = f"{settings.s3_processed_data_prefix}sales_recommendations/{recommendation.property_id}/{recommendation.recommendation_timestamp.strftime('%Y%m%d_%H%M%S')}.json"
            
            self.s3_client.put_object(
                Bucket=settings.s3_bucket_name,
                Key=s3_key,
                Body=json.dumps(recommendation.to_dict(), default=str),
                ContentType='application/json'
            )
            
            logger.info(f"Saved sales recommendation to S3: {s3_key}")
            
        except Exception as e:
            logger.error(f"Failed to save sales recommendation: {str(e)}")
    
    async def get_property_recommendation(self, property_id: str) -> Optional[SalesRecommendation]:
        """Get the most recent sales recommendation for a property."""
        try:
            # List recommendation files for this property
            prefix = f"{settings.s3_processed_data_prefix}sales_recommendations/{property_id}/"
            
            response = self.s3_client.list_objects_v2(
                Bucket=settings.s3_bucket_name,
                Prefix=prefix
            )
            
            if 'Contents' not in response:
                return None
            
            # Get the most recent recommendation
            most_recent = max(response['Contents'], key=lambda x: x['LastModified'])
            
            # Load the recommendation
            response = self.s3_client.get_object(
                Bucket=settings.s3_bucket_name,
                Key=most_recent['Key']
            )
            
            data = json.loads(response['Body'].read())
            
            return SalesRecommendation(
                property_id=data['property_id'],
                recommended_price_range=data['recommended_price_range'],
                optimal_listing_price=data['optimal_listing_price'],
                pricing_strategy=data['pricing_strategy'],
                best_time_to_sell=data['best_time_to_sell'],
                expected_days_on_market=data['expected_days_on_market'],
                target_buyer_profile=data['target_buyer_profile'],
                key_selling_points=data['key_selling_points'],
                recommended_improvements=data['recommended_improvements'],
                marketing_channels=data['marketing_channels'],
                negotiation_tips=data['negotiation_tips'],
                market_positioning=data['market_positioning'],
                confidence_score=data['confidence_score'],
                reasoning=data['reasoning'],
                recommendation_timestamp=datetime.fromisoformat(data['recommendation_timestamp'])
            )
            
        except Exception as e:
            logger.error(f"Error getting property recommendation: {str(e)}")
            return None
    
    def calculate_improvement_roi(self, improvements: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """Calculate ROI for recommended improvements."""
        roi_improvements = []
        
        for improvement in improvements:
            cost = improvement.get('estimated_cost', 0)
            roi_percent = improvement.get('expected_roi', 0)
            
            if cost > 0:
                roi_value = cost * (roi_percent / 100)
                payback_period = cost / (roi_value / 12) if roi_value > 0 else float('inf')
                
                roi_improvements.append({
                    **improvement,
                    'roi_value': roi_value,
                    'payback_period_months': payback_period,
                    'net_gain': roi_value - cost
                })
        
        # Sort by ROI value
        roi_improvements.sort(key=lambda x: x.get('roi_value', 0), reverse=True)
        
        return roi_improvements
    
    def generate_marketing_plan(self, recommendation: SalesRecommendation) -> Dict[str, Any]:
        """Generate a detailed marketing plan based on recommendation."""
        marketing_plan = {
            'property_id': recommendation.property_id,
            'target_price': recommendation.optimal_listing_price,
            'marketing_channels': {},
            'timeline': {},
            'target_audience': recommendation.target_buyer_profile,
            'key_messages': recommendation.key_selling_points,
            'success_metrics': {},
            'expected_roi': 0.0,
            'plan_duration_weeks': 8
        }
        
        # Channel-specific strategies
        for channel in recommendation.marketing_channels:
            if 'online' in channel.lower():
                marketing_plan['marketing_channels'][channel] = {
                    'strategy': 'High-quality photos, virtual tours, detailed descriptions',
                    'budget_percentage': 40,
                    'timeline': 'Immediate launch'
                }
            elif 'social' in channel.lower():
                marketing_plan['marketing_channels'][channel] = {
                    'strategy': 'Targeted ads, community engagement',
                    'budget_percentage': 20,
                    'timeline': 'Week 1-2'
                }
            elif 'agent' in channel.lower():
                marketing_plan['marketing_channels'][channel] = {
                    'strategy': 'Professional network, open houses',
                    'budget_percentage': 30,
                    'timeline': 'Week 1-4'
                }
        
        # Timeline based on expected days on market
        dom = recommendation.expected_days_on_market
        marketing_plan['timeline'] = {
            'week_1': 'Launch marketing, professional photos, listing activation',
            'week_2_3': 'Open houses, targeted advertising',
            'week_4_6': 'Price adjustment if needed, increased marketing',
            'week_7+': 'Extended marketing campaigns, negotiation phase'
        }
        
        return marketing_plan
