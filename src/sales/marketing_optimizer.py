"""Marketing optimization for property sales."""

import logging
from typing import Dict, List, Optional, Any
from dataclasses import dataclass
from datetime import datetime
from enum import Enum

from ..config import settings

logger = logging.getLogger(__name__)


class MarketingChannel(Enum):
    """Available marketing channels."""
    ONLINE_LISTINGS = "online_listings"
    SOCIAL_MEDIA = "social_media"
    EMAIL_MARKETING = "email_marketing"
    REAL_ESTATE_AGENTS = "real_estate_agents"
    OPEN_HOUSES = "open_houses"
    PRINT_ADVERTISING = "print_advertising"
    VIDEO_TOURS = "video_tours"
    VIRTUAL_STAGING = "virtual_staging"
    TARGETED_ADS = "targeted_ads"
    LOCAL_EVENTS = "local_events"


@dataclass
class MarketingRecommendation:
    """Marketing recommendation for a property."""
    channel: MarketingChannel
    priority: str  # high, medium, low
    estimated_cost: float
    expected_reach: int
    conversion_rate: float
    timeline: str
    description: str
    key_actions: List[str]
    budget_percentage: float
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for serialization."""
        return {
            'channel': self.channel.value,
            'priority': self.priority,
            'estimated_cost': self.estimated_cost,
            'expected_reach': self.expected_reach,
            'conversion_rate': self.conversion_rate,
            'timeline': self.timeline,
            'description': self.description,
            'key_actions': self.key_actions,
            'budget_percentage': self.budget_percentage
        }


@dataclass
class MarketingPlan:
    """Comprehensive marketing plan."""
    property_id: str
    total_budget: float
    recommendations: List[MarketingRecommendation]
    timeline: Dict[str, str]
    target_audience: Dict[str, Any]
    key_messages: List[str]
    success_metrics: Dict[str, Any]
    expected_roi: float
    plan_duration_weeks: int
    created_timestamp: datetime
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for serialization."""
        return {
            'property_id': self.property_id,
            'total_budget': self.total_budget,
            'recommendations': [rec.to_dict() for rec in self.recommendations],
            'timeline': self.timeline,
            'target_audience': self.target_audience,
            'key_messages': self.key_messages,
            'success_metrics': self.success_metrics,
            'expected_roi': self.expected_roi,
            'plan_duration_weeks': self.plan_duration_weeks,
            'created_timestamp': self.created_timestamp.isoformat()
        }


class MarketingOptimizer:
    """Optimizes marketing strategies for property sales."""
    
    def __init__(self):
        self.channel_metrics = {
            MarketingChannel.ONLINE_LISTINGS: {
                'base_cost': 500,
                'base_reach': 5000,
                'conversion_rate': 0.02,
                'effectiveness': 0.9
            },
            MarketingChannel.SOCIAL_MEDIA: {
                'base_cost': 300,
                'base_reach': 10000,
                'conversion_rate': 0.015,
                'effectiveness': 0.7
            },
            MarketingChannel.EMAIL_MARKETING: {
                'base_cost': 200,
                'base_reach': 2000,
                'conversion_rate': 0.025,
                'effectiveness': 0.6
            },
            MarketingChannel.REAL_ESTATE_AGENTS: {
                'base_cost': 3000,  # Commission portion
                'base_reach': 500,
                'conversion_rate': 0.08,
                'effectiveness': 0.85
            },
            MarketingChannel.OPEN_HOUSES: {
                'base_cost': 150,
                'base_reach': 50,
                'conversion_rate': 0.12,
                'effectiveness': 0.5
            },
            MarketingChannel.VIDEO_TOURS: {
                'base_cost': 800,
                'base_reach': 3000,
                'conversion_rate': 0.03,
                'effectiveness': 0.8
            },
            MarketingChannel.TARGETED_ADS: {
                'base_cost': 600,
                'base_reach': 8000,
                'conversion_rate': 0.018,
                'effectiveness': 0.75
            }
        }
    
    def create_marketing_plan(
        self,
        property_data: Dict[str, Any],
        target_buyer_profile: Dict[str, Any],
        budget: float = 5000,
        time_constraint: Optional[int] = None  # weeks
    ) -> MarketingPlan:
        """Create optimized marketing plan."""
        
        property_id = property_data.get('property_id', 'unknown')
        
        # Analyze property characteristics
        property_profile = self._analyze_property_profile(property_data)
        
        # Generate channel recommendations
        recommendations = self._generate_channel_recommendations(
            property_profile,
            target_buyer_profile,
            budget
        )
        
        # Create timeline
        timeline = self._create_timeline(recommendations, time_constraint)
        
        # Define success metrics
        success_metrics = self._define_success_metrics(property_data, recommendations)
        
        # Calculate expected ROI
        expected_roi = self._calculate_expected_roi(recommendations)
        
        return MarketingPlan(
            property_id=property_id,
            total_budget=budget,
            recommendations=recommendations,
            timeline=timeline,
            target_audience=target_buyer_profile,
            key_messages=self._generate_key_messages(property_data, target_buyer_profile),
            success_metrics=success_metrics,
            expected_roi=expected_roi,
            plan_duration_weeks=time_constraint or 8,
            created_timestamp=datetime.utcnow()
        )
    
    def _analyze_property_profile(self, property_data: Dict[str, Any]) -> Dict[str, Any]:
        """Analyze property characteristics for marketing optimization."""
        
        profile = {
            'property_type': property_data.get('property_type', 'unknown').lower(),
            'price_range': self._categorize_price(property_data.get('price', 0)),
            'size_category': self._categorize_size(property_data.get('sqft', 0)),
            'condition_level': self._categorize_condition(property_data.get('condition_score', 50)),
            'location_type': property_data.get('location_type', 'suburban'),  # Would be determined from analysis
            'special_features': self._extract_special_features(property_data)
        }
        
        return profile
    
    def _categorize_price(self, price: float) -> str:
        """Categorize property price."""
        if price < 200000:
            return 'budget'
        elif price < 400000:
            return 'mid_range'
        elif price < 750000:
            return 'upper_mid_range'
        elif price < 1500000:
            return 'luxury'
        else:
            return 'ultra_luxury'
    
    def _categorize_size(self, sqft: int) -> str:
        """Categorize property size."""
        if sqft < 1000:
            return 'small'
        elif sqft < 2000:
            return 'medium'
        elif sqft < 3500:
            return 'large'
        else:
            return 'estate'
    
    def _categorize_condition(self, condition_score: float) -> str:
        """Categorize property condition."""
        if condition_score >= 85:
            return 'excellent'
        elif condition_score >= 70:
            return 'good'
        elif condition_score >= 50:
            return 'fair'
        else:
            return 'needs_work'
    
    def _extract_special_features(self, property_data: Dict[str, Any]) -> List[str]:
        """Extract special features for marketing."""
        features = []
        
        # Common high-value features
        feature_keywords = {
            'pool': ['pool', 'swimming'],
            'garage': ['garage', 'parking'],
            'modern': ['modern', 'updated', 'renovated', 'new'],
            'luxury': ['granite', 'hardwood', 'stainless', 'premium', 'high-end'],
            'outdoor': ['garden', 'yard', 'patio', 'deck', 'balcony'],
            'views': ['view', 'waterfront', 'mountain', 'city'],
            'smart': ['smart', 'automated', 'energy']
        }
        
        description = (property_data.get('description', '') + ' ' + 
                      property_data.get('features', '')).lower()
        
        for feature, keywords in feature_keywords.items():
            if any(keyword in description for keyword in keywords):
                features.append(feature)
        
        return features
    
    def _generate_channel_recommendations(
        self,
        property_profile: Dict[str, Any],
        target_buyer_profile: Dict[str, Any],
        budget: float
    ) -> List[MarketingRecommendation]:
        """Generate optimized channel recommendations."""
        
        # Score each channel based on property and buyer profile
        channel_scores = self._score_channels(property_profile, target_buyer_profile)
        
        # Sort channels by score
        sorted_channels = sorted(channel_scores.items(), key=lambda x: x[1], reverse=True)
        
        # Allocate budget to top channels
        remaining_budget = budget
        recommendations = []
        
        for channel, score in sorted_channels:
            if remaining_budget <= 0:
                break
            
            # Determine if channel should be included
            if score >= 0.3:  # Minimum score threshold
                recommendation = self._create_channel_recommendation(
                    channel,
                    score,
                    property_profile,
                    target_buyer_profile,
                    remaining_budget
                )
                
                if recommendation:
                    recommendations.append(recommendation)
                    remaining_budget -= recommendation.estimated_cost
        
        # Sort recommendations by priority
        priority_order = {'high': 3, 'medium': 2, 'low': 1}
        recommendations.sort(
            key=lambda x: priority_order.get(x.priority, 0),
            reverse=True
        )
        
        return recommendations
    
    def _score_channels(
        self,
        property_profile: Dict[str, Any],
        target_buyer_profile: Dict[str, Any]
    ) -> Dict[MarketingChannel, float]:
        """Score each marketing channel based on fit."""
        
        scores = {}
        
        for channel in MarketingChannel:
            score = 0.0
            
            # Base effectiveness
            base_score = self.channel_metrics.get(channel, {}).get('effectiveness', 0.5)
            score += base_score * 0.4
            
            # Property type fit
            score += self._calculate_property_fit(channel, property_profile) * 0.3
            
            # Buyer profile fit
            score += self._calculate_buyer_fit(channel, target_buyer_profile) * 0.3
            
            scores[channel] = min(1.0, score)
        
        return scores
    
    def _calculate_property_fit(self, channel: MarketingChannel, property_profile: Dict[str, Any]) -> float:
        """Calculate how well a channel fits the property."""
        
        fit_score = 0.0
        
        # Price range considerations
        price_range = property_profile.get('price_range', 'mid_range')
        
        if channel == MarketingChannel.VIDEO_TOURS:
            # Video tours are great for luxury properties
            if price_range in ['luxury', 'ultra_luxury']:
                fit_score += 0.4
            elif price_range in ['upper_mid_range']:
                fit_score += 0.2
        
        elif channel == MarketingChannel.PRINT_ADVERTISING:
            # Print ads work better for luxury and estate properties
            if price_range in ['luxury', 'ultra_luxury']:
                fit_score += 0.3
        
        elif channel == MarketingChannel.TARGETED_ADS:
            # Targeted ads work well for all price ranges
            fit_score += 0.3
        
        # Property type considerations
        property_type = property_profile.get('property_type', '')
        
        if channel == MarketingChannel.OPEN_HOUSES:
            if property_type in ['house', 'single family']:
                fit_score += 0.4
            elif property_type in ['condo', 'apartment']:
                fit_score += 0.2
        
        # Special features
        special_features = property_profile.get('special_features', [])
        
        if channel == MarketingChannel.VIDEO_TOURS and any(feature in special_features for feature in ['views', 'luxury', 'modern']):
            fit_score += 0.3
        
        if channel == MarketingChannel.VIRTUAL_STAGING and property_profile.get('condition_level') == 'needs_work':
            fit_score += 0.4
        
        return min(1.0, fit_score)
    
    def _calculate_buyer_fit(self, channel: MarketingChannel, target_buyer_profile: Dict[str, Any]) -> float:
        """Calculate how well a channel fits the target buyer."""
        
        fit_score = 0.0
        
        demographics = target_buyer_profile.get('demographics', [])
        motivations = target_buyer_profile.get('motivations', [])
        
        # Age-based targeting
        if 'young_professionals' in demographics or 'millennials' in demographics:
            if channel in [MarketingChannel.SOCIAL_MEDIA, MarketingChannel.TARGETED_ADS]:
                fit_score += 0.4
            elif channel == MarketingChannel.EMAIL_MARKETING:
                fit_score += 0.2
        
        elif 'families' in demographics or 'baby_boomers' in demographics:
            if channel in [MarketingChannel.REAL_ESTATE_AGENTS, MarketingChannel.OPEN_HOUSES]:
                fit_score += 0.4
            elif channel == MarketingChannel.EMAIL_MARKETING:
                fit_score += 0.3
        
        # Motivation-based targeting
        if 'investment' in motivations:
            if channel in [MarketingChannel.EMAIL_MARKETING, MarketingChannel.TARGETED_ADS]:
                fit_score += 0.3
        
        if 'lifestyle_upgrade' in motivations:
            if channel in [MarketingChannel.VIDEO_TOURS, MarketingChannel.SOCIAL_MEDIA]:
                fit_score += 0.3
        
        return min(1.0, fit_score)
    
    def _create_channel_recommendation(
        self,
        channel: MarketingChannel,
        score: float,
        property_profile: Dict[str, Any],
        target_buyer_profile: Dict[str, Any],
        available_budget: float
    ) -> Optional[MarketingRecommendation]:
        """Create a specific channel recommendation."""
        
        channel_data = self.channel_metrics.get(channel, {})
        
        # Adjust cost based on property profile
        base_cost = channel_data.get('base_cost', 500)
        
        # Luxury properties get higher marketing budgets
        if property_profile.get('price_range') in ['luxury', 'ultra_luxury']:
            base_cost *= 1.5
        elif property_profile.get('price_range') == 'budget':
            base_cost *= 0.7
        
        # Check if within budget
        if base_cost > available_budget:
            return None
        
        # Determine priority
        if score >= 0.8:
            priority = 'high'
        elif score >= 0.6:
            priority = 'medium'
        else:
            priority = 'low'
        
        # Calculate reach and conversion
        base_reach = channel_data.get('base_reach', 5000)
        conversion_rate = channel_data.get('conversion_rate', 0.02)
        
        # Adjust based on score
        adjusted_reach = int(base_reach * (0.5 + score))
        adjusted_conversion = conversion_rate * (0.8 + score * 0.4)
        
        # Generate description and actions
        description, key_actions = self._generate_channel_details(channel, property_profile, target_buyer_profile)
        
        # Calculate budget percentage
        budget_percentage = (base_cost / available_budget) * 100
        
        return MarketingRecommendation(
            channel=channel,
            priority=priority,
            estimated_cost=base_cost,
            expected_reach=adjusted_reach,
            conversion_rate=adjusted_conversion,
            timeline=self._get_channel_timeline(channel),
            description=description,
            key_actions=key_actions,
            budget_percentage=budget_percentage
        )
    
    def _generate_channel_details(
        self,
        channel: MarketingChannel,
        property_profile: Dict[str, Any],
        target_buyer_profile: Dict[str, Any]
    ) -> tuple[str, List[str]]:
        """Generate description and key actions for a channel."""
        
        channel_details = {
            MarketingChannel.ONLINE_LISTINGS: (
                "Premium listings on major real estate platforms with enhanced features",
                ["Professional photography", "Detailed property descriptions", "Virtual tour integration", "Featured placement"]
            ),
            MarketingChannel.SOCIAL_MEDIA: (
                "Targeted social media campaigns to reach potential buyers",
                ["Create visual content", "Targeted ad campaigns", "Community engagement", "Influencer partnerships"]
            ),
            MarketingChannel.EMAIL_MARKETING: (
                "Email campaigns to qualified buyer lists",
                ["Build targeted email list", "Create compelling email content", "A/B test subject lines", "Track engagement metrics"]
            ),
            MarketingChannel.REAL_ESTATE_AGENTS: (
                "Partnership with local real estate agents for broader reach",
                ["Identify top-performing agents", "Provide marketing materials", "Offer competitive commission", "Regular communication"]
            ),
            MarketingChannel.OPEN_HOUSES: (
                "Strategically scheduled open houses to maximize exposure",
                ["Weekend scheduling", "Professional staging", "Refreshments and materials", "Follow-up with attendees"]
            ),
            MarketingChannel.VIDEO_TOURS: (
                "Professional video walkthroughs showcasing property features",
                ["Hire professional videographer", "Script and storyboard", "Highlight key features", "Optimize for online platforms"]
            ),
            MarketingChannel.TARGETED_ADS: (
                "Paid advertising campaigns targeting specific buyer demographics",
                ["Define target audience", "Create compelling ad creative", "Set budget and bidding", "Monitor and optimize"]
            )
        }
        
        return channel_details.get(channel, ("Standard marketing approach", ["Basic marketing activities"]))
    
    def _get_channel_timeline(self, channel: MarketingChannel) -> str:
        """Get recommended timeline for a channel."""
        
        timelines = {
            MarketingChannel.ONLINE_LISTINGS: "Week 1-8 (Continuous)",
            MarketingChannel.SOCIAL_MEDIA: "Week 1-6 (Peak activity weeks 1-3)",
            MarketingChannel.EMAIL_MARKETING: "Week 1-4 (Bi-weekly campaigns)",
            MarketingChannel.REAL_ESTATE_AGENTS: "Week 1-8 (Ongoing relationship)",
            MarketingChannel.OPEN_HOUSES: "Week 2, 4, 6 (Bi-weekly events)",
            MarketingChannel.VIDEO_TOURS: "Week 1 (One-time production)",
            MarketingChannel.TARGETED_ADS: "Week 1-6 (Continuous optimization)"
        }
        
        return timelines.get(channel, "Week 1-4")
    
    def _create_timeline(self, recommendations: List[MarketingRecommendation], time_constraint: Optional[int]) -> Dict[str, str]:
        """Create marketing timeline."""
        
        weeks = time_constraint or 8
        
        timeline = {}
        for week in range(1, weeks + 1):
            activities = []
            
            for rec in recommendations:
                timeline_range = rec.timeline
                # Simple parsing of timeline ranges
                if f"Week {week}" in timeline_range:
                    activities.append(f"{rec.channel.value} marketing")
                elif "Continuous" in timeline_range:
                    activities.append(f"{rec.channel.value} marketing")
                elif "One-time" in timeline_range:
                    if week == 1:
                        activities.append(f"{rec.channel.value} marketing")
                elif "Bi-weekly" in timeline_range:
                    if week % 2 == 1:
                        activities.append(f"{rec.channel.value} marketing")
                elif "Peak activity" in timeline_range:
                    if week <= 3:
                        activities.append(f"{rec.channel.value} marketing")
            
            timeline[f"Week {week}"] = "; ".join(activities) if activities else "Monitor and optimize"
        
        return timeline
    
    def _define_success_metrics(self, property_data: Dict[str, Any], recommendations: List[MarketingRecommendation]) -> Dict[str, Any]:
        """Define success metrics for the marketing plan."""
        
        total_reach = sum(rec.expected_reach for rec in recommendations)
        total_cost = sum(rec.estimated_cost for rec in recommendations)
        avg_conversion = sum(rec.conversion_rate for rec in recommendations) / len(recommendations)
        
        expected_leads = int(total_reach * avg_conversion)
        expected_showings = int(expected_leads * 0.3)  # 30% of leads convert to showings
        expected_offers = int(expected_showings * 0.2)  # 20% of showings result in offers
        
        return {
            'total_reach': total_reach,
            'expected_leads': expected_leads,
            'expected_showings': expected_showings,
            'expected_offers': expected_offers,
            'cost_per_lead': total_cost / expected_leads if expected_leads > 0 else 0,
            'cost_per_showing': total_cost / expected_showings if expected_showings > 0 else 0,
            'conversion_rate': avg_conversion,
            'target_days_on_market': property_data.get('target_dom', 45)
        }
    
    def _calculate_expected_roi(self, recommendations: List[MarketingRecommendation]) -> float:
        """Calculate expected ROI for marketing plan."""
        
        total_cost = sum(rec.estimated_cost for rec in recommendations)
        
        if total_cost == 0:
            return 0.0
        
        # Estimate value generated
        estimated_value = 0
        
        for rec in recommendations:
            channel_value = rec.expected_reach * rec.conversion_rate * 1000  # $1000 per conversion estimate
            estimated_value += channel_value
        
        roi = (estimated_value - total_cost) / total_cost
        
        return max(0, roi)  # ROI can't be negative in this context
    
    def _generate_key_messages(self, property_data: Dict[str, Any], target_buyer_profile: Dict[str, Any]) -> List[str]:
        """Generate key marketing messages."""
        
        messages = []
        
        # Property-specific messages
        beds = property_data.get('beds', 0)
        baths = property_data.get('baths', 0)
        sqft = property_data.get('sqft', 0)
        
        if beds >= 4:
            messages.append(f"Spacious {beds}-bedroom family home")
        elif beds == 3:
            messages.append(f"Perfect 3-bedroom family layout")
        
        if baths >= 2.5:
            messages.append(f"Modern {baths}-bathroom design")
        
        if sqft > 2000:
            messages.append(f"Generous {sqft} sq ft of living space")
        
        # Location-based messages
        if 'schools' in target_buyer_profile.get('preferences', []):
            messages.append("Excellent school district")
        
        if 'commute' in target_buyer_profile.get('preferences', []):
            messages.append("Convenient commute options")
        
        # Value proposition
        price = property_data.get('price', 0)
        if price > 0:
            messages.append(f"Competitively priced at ${price:,.0f}")
        
        return messages[:5]  # Limit to top 5 messages
