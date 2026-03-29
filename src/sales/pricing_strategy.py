"""Pricing strategy optimization for property sales."""

import logging
import numpy as np
import pandas as pd
from typing import Dict, List, Optional, Any, Tuple
from dataclasses import dataclass
from datetime import datetime, timedelta
from enum import Enum

from ..config import settings

logger = logging.getLogger(__name__)


class PricingStrategy(Enum):
    """Pricing strategy types."""
    COMPETITIVE = "competitive"
    PREMIUM = "premium"
    VALUE_BASED = "value_based"
    MARKET_PENETRATION = "market_penetration"
    TIME_SENSITIVE = "time_sensitive"


@dataclass
class PricingAnalysis:
    """Results of pricing analysis."""
    property_id: str
    recommended_strategy: PricingStrategy
    optimal_price: float
    price_range: Dict[str, float]
    market_positioning: str
    competitive_analysis: Dict[str, Any]
    price_elasticity: float
    time_to_sell_estimate: int
    confidence_score: float
    reasoning: str
    analysis_timestamp: datetime
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for serialization."""
        return {
            'property_id': self.property_id,
            'recommended_strategy': self.recommended_strategy.value,
            'optimal_price': self.optimal_price,
            'price_range': self.price_range,
            'market_positioning': self.market_positioning,
            'competitive_analysis': self.competitive_analysis,
            'price_elasticity': self.price_elasticity,
            'time_to_sell_estimate': self.time_to_sell_estimate,
            'confidence_score': self.confidence_score,
            'reasoning': self.reasoning,
            'analysis_timestamp': self.analysis_timestamp.isoformat()
        }


class PricingStrategy:
    """Advanced pricing strategy optimizer."""
    
    def __init__(self):
        self.market_multipliers = {
            'hot': 1.05,      # 5% premium in hot markets
            'warm': 1.02,     # 2% premium in warm markets
            'cold': 0.95,     # 5% discount in cold markets
        }
        
        self.seasonal_adjustments = {
            'spring': 1.03,   # 3% premium in spring
            'summer': 1.01,   # 1% premium in summer
            'fall': 1.00,     # No adjustment in fall
            'winter': 0.98    # 2% discount in winter
        }
    
    def analyze_pricing_strategy(
        self,
        property_data: Dict[str, Any],
        valuation_result: Dict[str, Any],
        market_data: Optional[Dict[str, Any]] = None,
        comparable_properties: Optional[List[Dict[str, Any]]] = None
    ) -> PricingAnalysis:
        """Analyze and recommend optimal pricing strategy."""
        
        property_id = property_data.get('property_id', 'unknown')
        
        # Determine base price from valuation
        base_price = valuation_result.get('estimated_value', 0)
        
        # Analyze market conditions
        market_multiplier = self._calculate_market_multiplier(market_data)
        
        # Analyze seasonal factors
        seasonal_multiplier = self._calculate_seasonal_multiplier()
        
        # Analyze property-specific factors
        property_multiplier = self._calculate_property_multiplier(property_data, valuation_result)
        
        # Analyze competitive landscape
        competitive_analysis = self._analyze_competition(property_data, comparable_properties)
        
        # Calculate optimal price
        optimal_price = base_price * market_multiplier * seasonal_multiplier * property_multiplier
        
        # Determine pricing strategy
        recommended_strategy = self._determine_pricing_strategy(
            property_data,
            valuation_result,
            market_data,
            optimal_price,
            competitive_analysis
        )
        
        # Calculate price range
        price_range = self._calculate_price_range(optimal_price, recommended_strategy)
        
        # Estimate time to sell
        time_to_sell = self._estimate_time_to_sell(
            recommended_strategy,
            market_data,
            competitive_analysis
        )
        
        # Calculate price elasticity
        price_elasticity = self._calculate_price_elasticity(competitive_analysis, market_data)
        
        # Generate reasoning
        reasoning = self._generate_reasoning(
            recommended_strategy,
            optimal_price,
            market_multiplier,
            seasonal_multiplier,
            property_multiplier,
            competitive_analysis
        )
        
        return PricingAnalysis(
            property_id=property_id,
            recommended_strategy=recommended_strategy,
            optimal_price=optimal_price,
            price_range=price_range,
            market_positioning=self._determine_market_positioning(optimal_price, competitive_analysis),
            competitive_analysis=competitive_analysis,
            price_elasticity=price_elasticity,
            time_to_sell_estimate=time_to_sell,
            confidence_score=self._calculate_confidence_score(property_data, market_data, comparable_properties),
            reasoning=reasoning,
            analysis_timestamp=datetime.utcnow()
        )
    
    def _calculate_market_multiplier(self, market_data: Optional[Dict[str, Any]]) -> float:
        """Calculate market condition multiplier."""
        if not market_data:
            return 1.0
        
        market_temperature = market_data.get('market_temperature', 'warm').lower()
        price_trend = market_data.get('price_trend', 'stable').lower()
        
        # Base multiplier from market temperature
        multiplier = self.market_multipliers.get(market_temperature, 1.0)
        
        # Adjust for price trend
        if price_trend == 'increasing':
            multiplier *= 1.02  # 2% additional premium for rising markets
        elif price_trend == 'decreasing':
            multiplier *= 0.98  # 2% discount for falling markets
        
        # Adjust for inventory level
        inventory_level = market_data.get('inventory_level', 'medium').lower()
        if inventory_level == 'low':
            multiplier *= 1.03  # 3% premium for low inventory
        elif inventory_level == 'high':
            multiplier *= 0.97  # 3% discount for high inventory
        
        return multiplier
    
    def _calculate_seasonal_multiplier(self) -> float:
        """Calculate seasonal adjustment multiplier."""
        current_month = datetime.now().month
        
        if current_month in [3, 4, 5]:  # Spring
            return self.seasonal_adjustments['spring']
        elif current_month in [6, 7, 8]:  # Summer
            return self.seasonal_adjustments['summer']
        elif current_month in [9, 10, 11]:  # Fall
            return self.seasonal_adjustments['fall']
        else:  # Winter
            return self.seasonal_adjustments['winter']
    
    def _calculate_property_multiplier(self, property_data: Dict[str, Any], valuation_result: Dict[str, Any]) -> float:
        """Calculate property-specific multiplier."""
        multiplier = 1.0
        
        # Condition-based adjustment
        condition_score = valuation_result.get('overall_condition_score', 50)
        if condition_score > 85:
            multiplier *= 1.05  # 5% premium for excellent condition
        elif condition_score < 40:
            multiplier *= 0.95  # 5% discount for poor condition
        
        # Quality-based adjustment
        quality_score = valuation_result.get('quality_score', 50)
        if quality_score > 85:
            multiplier *= 1.03  # 3% premium for high quality
        
        # Feature-based adjustments
        beds = property_data.get('beds', 0)
        baths = property_data.get('baths', 0)
        sqft = property_data.get('sqft', 0)
        
        # Bedroom premium (for 3+ bedrooms)
        if beds >= 4:
            multiplier *= 1.02  # 2% premium for 4+ bedrooms
        
        # Bathroom premium (for 2.5+ bathrooms)
        if baths >= 2.5:
            multiplier *= 1.02  # 2% premium for 2.5+ bathrooms
        
        # Size premium (for larger properties)
        if sqft > 2500:
            multiplier *= 1.01  # 1% premium for larger homes
        elif sqft < 1000:
            multiplier *= 0.98  # 2% discount for smaller homes
        
        # Age adjustment
        year_built = property_data.get('year_built', 2000)
        property_age = datetime.now().year - year_built
        
        if property_age < 5:
            multiplier *= 1.03  # 3% premium for new construction
        elif property_age > 30:
            multiplier *= 0.97  # 3% discount for older homes
        
        return multiplier
    
    def _analyze_competition(self, property_data: Dict[str, Any], comparable_properties: Optional[List[Dict[str, Any]]]) -> Dict[str, Any]:
        """Analyze competitive landscape."""
        if not comparable_properties:
            return {
                'total_comparables': 0,
                'average_price': 0,
                'price_range': {'low': 0, 'high': 0},
                'average_days_on_market': 0,
                'competition_level': 'low'
            }
        
        # Extract comparable prices
        comp_prices = [comp.get('price', 0) for comp in comparable_properties if comp.get('price')]
        comp_days = [comp.get('days_on_market', 0) for comp in comparable_properties if comp.get('days_on_market')]
        
        if not comp_prices:
            return {
                'total_comparables': len(comparable_properties),
                'average_price': 0,
                'price_range': {'low': 0, 'high': 0},
                'average_days_on_market': 0,
                'competition_level': 'low'
            }
        
        # Calculate statistics
        avg_price = np.mean(comp_prices)
        median_price = np.median(comp_prices)
        price_std = np.std(comp_prices)
        
        # Determine competition level
        subject_price = property_data.get('price', 0)
        if subject_price > 0:
            price_position = (subject_price - avg_price) / price_std if price_std > 0 else 0
            
            if price_position > 1:
                competition_level = 'high'  # Priced above market
            elif price_position < -1:
                competition_level = 'low'   # Priced below market
            else:
                competition_level = 'medium'  # Priced within market
        else:
            competition_level = 'medium'
        
        return {
            'total_comparables': len(comparable_properties),
            'average_price': avg_price,
            'median_price': median_price,
            'price_range': {'low': min(comp_prices), 'high': max(comp_prices)},
            'price_std': price_std,
            'average_days_on_market': np.mean(comp_days) if comp_days else 0,
            'competition_level': competition_level
        }
    
    def _determine_pricing_strategy(
        self,
        property_data: Dict[str, Any],
        valuation_result: Dict[str, Any],
        market_data: Optional[Dict[str, Any]],
        optimal_price: float,
        competitive_analysis: Dict[str, Any]
    ) -> PricingStrategy:
        """Determine the optimal pricing strategy."""
        
        # Market-based strategy selection
        if market_data:
            market_temp = market_data.get('market_temperature', 'warm').lower()
            price_trend = market_data.get('price_trend', 'stable').lower()
            
            if market_temp == 'hot' and price_trend == 'increasing':
                return PricingStrategy.PREMIUM
            elif market_temp == 'cold' and price_trend == 'decreasing':
                return PricingStrategy.MARKET_PENETRATION
        
        # Competition-based strategy selection
        competition_level = competitive_analysis.get('competition_level', 'medium')
        
        if competition_level == 'high':
            return PricingStrategy.VALUE_BASED
        elif competition_level == 'low':
            return PricingStrategy.PREMIUM
        
        # Property-based strategy selection
        condition_score = valuation_result.get('overall_condition_score', 50)
        quality_score = valuation_result.get('quality_score', 50)
        
        if condition_score > 85 and quality_score > 85:
            return PricingStrategy.PREMIUM
        elif condition_score < 50 or quality_score < 50:
            return PricingStrategy.VALUE_BASED
        
        # Time sensitivity
        if property_data.get('urgent_sale', False):
            return PricingStrategy.TIME_SENSITIVE
        
        # Default to competitive
        return PricingStrategy.COMPETITIVE
    
    def _calculate_price_range(self, optimal_price: float, strategy: PricingStrategy) -> Dict[str, float]:
        """Calculate price range based on strategy."""
        
        if strategy == PricingStrategy.PREMIUM:
            # Wider range for premium pricing
            return {
                'minimum': optimal_price * 0.95,
                'optimal': optimal_price,
                'maximum': optimal_price * 1.10
            }
        elif strategy == PricingStrategy.MARKET_PENETRATION:
            # Lower range for market penetration
            return {
                'minimum': optimal_price * 0.92,
                'optimal': optimal_price,
                'maximum': optimal_price * 1.03
            }
        elif strategy == PricingStrategy.TIME_SENSITIVE:
            # Aggressive pricing for time-sensitive sales
            return {
                'minimum': optimal_price * 0.90,
                'optimal': optimal_price,
                'maximum': optimal_price * 1.02
            }
        else:  # COMPETITIVE or VALUE_BASED
            # Standard range
            return {
                'minimum': optimal_price * 0.94,
                'optimal': optimal_price,
                'maximum': optimal_price * 1.06
            }
    
    def _estimate_time_to_sell(
        self,
        strategy: PricingStrategy,
        market_data: Optional[Dict[str, Any]],
        competitive_analysis: Dict[str, Any]
    ) -> int:
        """Estimate time to sell based on strategy and market conditions."""
        
        # Base time from market data
        base_time = market_data.get('days_on_market', 45) if market_data else 45
        
        # Strategy adjustments
        strategy_multipliers = {
            PricingStrategy.PREMIUM: 1.3,           # 30% longer for premium pricing
            PricingStrategy.MARKET_PENETRATION: 0.7, # 30% faster for penetration pricing
            PricingStrategy.TIME_SENSITIVE: 0.5,   # 50% faster for time-sensitive
            PricingStrategy.VALUE_BASED: 0.9,       # 10% faster for value-based
            PricingStrategy.COMPETITIVE: 1.0        # No adjustment for competitive
        }
        
        strategy_multiplier = strategy_multipliers.get(strategy, 1.0)
        
        # Competition adjustments
        competition_level = competitive_analysis.get('competition_level', 'medium')
        if competition_level == 'high':
            competition_multiplier = 1.2  # 20% longer with high competition
        elif competition_level == 'low':
            competition_multiplier = 0.8  # 20% faster with low competition
        else:
            competition_multiplier = 1.0
        
        # Calculate final estimate
        estimated_time = base_time * strategy_multiplier * competition_multiplier
        
        return max(7, int(estimated_time))  # Minimum 7 days
    
    def _calculate_price_elasticity(self, competitive_analysis: Dict[str, Any], market_data: Optional[Dict[str, Any]]) -> float:
        """Calculate price elasticity (sensitivity to price changes)."""
        
        # Base elasticity from market conditions
        if market_data:
            market_temp = market_data.get('market_temperature', 'warm').lower()
            if market_temp == 'hot':
                base_elasticity = 0.3  # Low elasticity in hot markets
            elif market_temp == 'cold':
                base_elasticity = 0.8  # High elasticity in cold markets
            else:
                base_elasticity = 0.5  # Moderate elasticity
        else:
            base_elasticity = 0.5
        
        # Adjust based on competition
        competition_level = competitive_analysis.get('competition_level', 'medium')
        if competition_level == 'high':
            base_elasticity += 0.2  # Higher elasticity with more competition
        elif competition_level == 'low':
            base_elasticity -= 0.2  # Lower elasticity with less competition
        
        return max(0.1, min(1.0, base_elasticity))
    
    def _determine_market_positioning(self, optimal_price: float, competitive_analysis: Dict[str, Any]) -> str:
        """Determine market positioning relative to competition."""
        
        avg_competitor_price = competitive_analysis.get('average_price', 0)
        
        if avg_competitor_price == 0:
            return 'market_average'
        
        price_ratio = optimal_price / avg_competitor_price
        
        if price_ratio > 1.10:
            return 'premium_position'
        elif price_ratio > 1.05:
            return 'above_average'
        elif price_ratio < 0.95:
            return 'value_position'
        elif price_ratio < 0.90:
            return 'below_market'
        else:
            return 'market_average'
    
    def _calculate_confidence_score(
        self,
        property_data: Dict[str, Any],
        market_data: Optional[Dict[str, Any]],
        comparable_properties: Optional[List[Dict[str, Any]]]
    ) -> float:
        """Calculate confidence score for pricing analysis."""
        
        score = 0.5  # Base score
        
        # Data completeness
        if property_data.get('beds') and property_data.get('baths') and property_data.get('sqft'):
            score += 0.2
        
        # Market data availability
        if market_data:
            score += 0.15
        
        # Comparable properties
        if comparable_properties and len(comparable_properties) >= 5:
            score += 0.15
        elif comparable_properties and len(comparable_properties) >= 3:
            score += 0.1
        
        return min(1.0, score)
    
    def _generate_reasoning(
        self,
        strategy: PricingStrategy,
        optimal_price: float,
        market_multiplier: float,
        seasonal_multiplier: float,
        property_multiplier: float,
        competitive_analysis: Dict[str, Any]
    ) -> str:
        """Generate reasoning for pricing recommendation."""
        
        reasoning_parts = []
        
        # Strategy reasoning
        strategy_reasons = {
            PricingStrategy.PREMIUM: "Premium pricing selected due to superior property features and strong market conditions",
            PricingStrategy.COMPETITIVE: "Competitive pricing chosen to align with market standards",
            PricingStrategy.VALUE_BASED: "Value-based pricing to attract price-sensitive buyers",
            PricingStrategy.MARKET_PENETRATION: "Market penetration strategy to achieve quick sale",
            PricingStrategy.TIME_SENSITIVE: "Time-sensitive pricing to meet urgent sale requirements"
        }
        
        reasoning_parts.append(strategy_reasons.get(strategy, "Competitive pricing based on market analysis"))
        
        # Market adjustments
        if market_multiplier != 1.0:
            if market_multiplier > 1.0:
                reasoning_parts.append(f"Market conditions support {(market_multiplier - 1) * 100:.1f}% premium pricing")
            else:
                reasoning_parts.append(f"Market conditions require {(1 - market_multiplier) * 100:.1f}% pricing adjustment")
        
        # Property adjustments
        if property_multiplier != 1.0:
            if property_multiplier > 1.0:
                reasoning_parts.append(f"Property quality and features justify {(property_multiplier - 1) * 100:.1f}% premium")
            else:
                reasoning_parts.append(f"Property condition requires {(1 - property_multiplier) * 100:.1f}% adjustment")
        
        # Competition context
        total_comps = competitive_analysis.get('total_comparables', 0)
        if total_comps > 0:
            reasoning_parts.append(f"Analysis based on {total_comps} comparable properties in the area")
        
        return " | ".join(reasoning_parts)
    
    def simulate_price_scenarios(
        self,
        base_price: float,
        price_elasticity: float,
        scenarios: List[float] = None
    ) -> Dict[str, Dict[str, float]]:
        """Simulate different pricing scenarios."""
        
        if scenarios is None:
            scenarios = [-10, -5, 0, 5, 10]  # Percentage changes
        
        results = {}
        
        for change_pct in scenarios:
            scenario_price = base_price * (1 + change_pct / 100)
            
            # Estimate demand change based on elasticity
            demand_change = -price_elasticity * (change_pct / 100)
            
            # Estimate time to sell change
            time_change = 1 - demand_change  # Inverse relationship with demand
            
            results[f"{change_pct:+d}%"] = {
                'price': scenario_price,
                'demand_change': demand_change,
                'time_to_sell_multiplier': time_change,
                'expected_days_adjustment': int(45 * time_change)  # Base 45 days
            }
        
        return results
