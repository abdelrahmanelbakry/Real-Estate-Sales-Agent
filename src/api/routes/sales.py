"""Sales recommendation API routes."""

from fastapi import APIRouter, HTTPException, BackgroundTasks
from pydantic import BaseModel, Field
from typing import List, Optional, Dict, Any
import logging
from datetime import datetime

from ...sales.recommendation_engine import SalesRecommendationEngine
from ...sales.pricing_strategy import PricingStrategy
from ...sales.marketing_optimizer import MarketingOptimizer
from ...config import settings

logger = logging.getLogger(__name__)
router = APIRouter()

# Pydantic models for request/response
class SalesRecommendationRequest(BaseModel):
    """Request model for sales recommendations."""
    property_id: str = Field(..., description="Unique property identifier")
    property_data: Dict[str, Any] = Field(..., description="Property details")
    valuation_result: Dict[str, Any] = Field(..., description="Valuation analysis results")
    analysis_data: Optional[Dict[str, Any]] = Field(None, description="Property analysis results")
    market_data: Optional[Dict[str, Any]] = Field(None, description="Market analysis results")
    urgent_sale: bool = Field(False, description="Whether this is an urgent sale")

class SalesRecommendationResponse(BaseModel):
    """Response model for sales recommendations."""
    success: bool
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
    recommendation_timestamp: str
    message: Optional[str] = None

class PricingStrategyRequest(BaseModel):
    """Request model for pricing strategy analysis."""
    property_id: str = Field(..., description="Unique property identifier")
    property_data: Dict[str, Any] = Field(..., description="Property details")
    valuation_result: Dict[str, Any] = Field(..., description="Valuation analysis results")
    market_data: Optional[Dict[str, Any]] = Field(None, description="Market analysis results")
    comparable_properties: Optional[List[Dict[str, Any]]] = Field(None, description="Comparable properties")

class PricingStrategyResponse(BaseModel):
    """Response model for pricing strategy analysis."""
    success: bool
    property_id: str
    recommended_strategy: str
    optimal_price: float
    price_range: Dict[str, float]
    market_positioning: str
    competitive_analysis: Dict[str, Any]
    price_elasticity: float
    time_to_sell_estimate: int
    confidence_score: float
    reasoning: str
    analysis_timestamp: str
    message: Optional[str] = None

class MarketingPlanRequest(BaseModel):
    """Request model for marketing plan creation."""
    property_id: str = Field(..., description="Unique property identifier")
    property_data: Dict[str, Any] = Field(..., description="Property details")
    target_buyer_profile: Dict[str, Any] = Field(..., description="Target buyer profile")
    budget: float = Field(5000, ge=100, description="Marketing budget")
    time_constraint: Optional[int] = Field(None, ge=1, le=52, description="Time constraint in weeks")

class MarketingPlanResponse(BaseModel):
    """Response model for marketing plan."""
    success: bool
    property_id: str
    total_budget: float
    recommendations: List[Dict[str, Any]]
    timeline: Dict[str, str]
    target_audience: Dict[str, Any]
    key_messages: List[str]
    success_metrics: Dict[str, Any]
    expected_roi: float
    plan_duration_weeks: int
    created_timestamp: str
    message: Optional[str] = None

# Initialize components
sales_engine = SalesRecommendationEngine()
pricing_analyzer = PricingStrategy()
marketing_optimizer = MarketingOptimizer()

@router.post("/recommendations", response_model=SalesRecommendationResponse)
async def get_sales_recommendations(request: SalesRecommendationRequest):
    """Generate comprehensive sales recommendations."""
    try:
        logger.info(f"Generating sales recommendations for property {request.property_id}")
        
        # Add urgent sale flag to property data if needed
        property_data = request.property_data.copy()
        property_data['urgent_sale'] = request.urgent_sale
        
        # Generate sales recommendation
        recommendation = await sales_engine.generate_sales_recommendation(
            property_data=property_data,
            valuation_result=request.valuation_result,
            analysis_data=request.analysis_data,
            market_data=request.market_data
        )
        
        if not recommendation:
            raise HTTPException(
                status_code=500,
                detail="Failed to generate sales recommendations"
            )
        
        return SalesRecommendationResponse(
            success=True,
            property_id=recommendation.property_id,
            recommended_price_range=recommendation.recommended_price_range,
            optimal_listing_price=recommendation.optimal_listing_price,
            pricing_strategy=recommendation.pricing_strategy,
            best_time_to_sell=recommendation.best_time_to_sell,
            expected_days_on_market=recommendation.expected_days_on_market,
            target_buyer_profile=recommendation.target_buyer_profile,
            key_selling_points=recommendation.key_selling_points,
            recommended_improvements=recommendation.recommended_improvements,
            marketing_channels=recommendation.marketing_channels,
            negotiation_tips=recommendation.negotiation_tips,
            market_positioning=recommendation.market_positioning,
            confidence_score=recommendation.confidence_score,
            reasoning=recommendation.reasoning,
            recommendation_timestamp=recommendation.recommendation_timestamp.isoformat(),
            message="Sales recommendations generated successfully"
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error generating sales recommendations: {str(e)}")
        raise HTTPException(
            status_code=500,
            detail=f"Failed to generate sales recommendations: {str(e)}"
        )

@router.post("/pricing-strategy", response_model=PricingStrategyResponse)
async def analyze_pricing_strategy(request: PricingStrategyRequest):
    """Analyze optimal pricing strategy."""
    try:
        logger.info(f"Analyzing pricing strategy for property {request.property_id}")
        
        # Perform pricing analysis
        pricing_analysis = pricing_analyzer.analyze_pricing_strategy(
            property_data=request.property_data,
            valuation_result=request.valuation_result,
            market_data=request.market_data,
            comparable_properties=request.comparable_properties
        )
        
        return PricingStrategyResponse(
            success=True,
            property_id=pricing_analysis.property_id,
            recommended_strategy=pricing_analysis.recommended_strategy.value,
            optimal_price=pricing_analysis.optimal_price,
            price_range=pricing_analysis.price_range,
            market_positioning=pricing_analysis.market_positioning,
            competitive_analysis=pricing_analysis.competitive_analysis,
            price_elasticity=pricing_analysis.price_elasticity,
            time_to_sell_estimate=pricing_analysis.time_to_sell_estimate,
            confidence_score=pricing_analysis.confidence_score,
            reasoning=pricing_analysis.reasoning,
            analysis_timestamp=pricing_analysis.analysis_timestamp.isoformat(),
            message="Pricing strategy analysis completed"
        )
        
    except Exception as e:
        logger.error(f"Error analyzing pricing strategy: {str(e)}")
        raise HTTPException(
            status_code=500,
            detail=f"Failed to analyze pricing strategy: {str(e)}"
        )

@router.post("/marketing-plan", response_model=MarketingPlanResponse)
async def create_marketing_plan(request: MarketingPlanRequest):
    """Create optimized marketing plan."""
    try:
        logger.info(f"Creating marketing plan for property {request.property_id}")
        
        # Generate marketing plan
        marketing_plan = marketing_optimizer.create_marketing_plan(
            property_data=request.property_data,
            target_buyer_profile=request.target_buyer_profile,
            budget=request.budget,
            time_constraint=request.time_constraint
        )
        
        return MarketingPlanResponse(
            success=True,
            property_id=marketing_plan.property_id,
            total_budget=marketing_plan.total_budget,
            recommendations=[rec.to_dict() for rec in marketing_plan.recommendations],
            timeline=marketing_plan.timeline,
            target_audience=marketing_plan.target_audience,
            key_messages=marketing_plan.key_messages,
            success_metrics=marketing_plan.success_metrics,
            expected_roi=marketing_plan.expected_roi,
            plan_duration_weeks=marketing_plan.plan_duration_weeks,
            created_timestamp=marketing_plan.created_timestamp.isoformat(),
            message="Marketing plan created successfully"
        )
        
    except Exception as e:
        logger.error(f"Error creating marketing plan: {str(e)}")
        raise HTTPException(
            status_code=500,
            detail=f"Failed to create marketing plan: {str(e)}"
        )

@router.get("/recommendations/{property_id}")
async def get_property_recommendations(property_id: str):
    """Get existing sales recommendations for a property."""
    try:
        recommendation = await sales_engine.get_property_recommendation(property_id)
        
        if not recommendation:
            raise HTTPException(
                status_code=404,
                detail=f"No recommendations found for property {property_id}"
            )
        
        return {
            "success": True,
            "recommendation": recommendation.to_dict()
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting property recommendations: {str(e)}")
        raise HTTPException(
            status_code=500,
            detail=f"Failed to get recommendations: {str(e)}"
        )

@router.post("/price-scenarios")
async def simulate_price_scenarios(
    base_price: float = Field(..., gt=0, description="Base property price"),
    price_elasticity: float = Field(0.5, ge=0, le=1, description="Price elasticity"),
    scenarios: Optional[List[float]] = Field([-10, -5, 0, 5, 10], description="Price change scenarios in percent")
):
    """Simulate different pricing scenarios."""
    try:
        scenarios_result = pricing_analyzer.simulate_price_scenarios(
            base_price=base_price,
            price_elasticity=price_elasticity,
            scenarios=scenarios
        )
        
        return {
            "success": True,
            "base_price": base_price,
            "price_elasticity": price_elasticity,
            "scenarios": scenarios_result
        }
        
    except Exception as e:
        logger.error(f"Error simulating price scenarios: {str(e)}")
        raise HTTPException(
            status_code=500,
            detail=f"Failed to simulate scenarios: {str(e)}"
        )

@router.post("/improvement-roi")
async def calculate_improvement_roi(improvements: List[Dict[str, Any]]):
    """Calculate ROI for recommended improvements."""
    try:
        roi_improvements = sales_engine.calculate_improvement_roi(improvements)
        
        return {
            "success": True,
            "improvements": roi_improvements,
            "total_investment": sum(imp.get('estimated_cost', 0) for imp in improvements),
            "total_roi_value": sum(imp.get('roi_value', 0) for imp in roi_improvements)
        }
        
    except Exception as e:
        logger.error(f"Error calculating improvement ROI: {str(e)}")
        raise HTTPException(
            status_code=500,
            detail=f"Failed to calculate ROI: {str(e)}"
        )

@router.post("/marketing-plan/{property_id}")
async def generate_marketing_plan_details(property_id: str, recommendation: SalesRecommendationRequest):
    """Generate detailed marketing plan from sales recommendation."""
    try:
        # First get the sales recommendation
        sales_rec = await sales_engine.generate_sales_recommendation(
            property_data=recommendation.property_data,
            valuation_result=recommendation.valuation_result,
            analysis_data=recommendation.analysis_data,
            market_data=recommendation.market_data
        )
        
        if not sales_rec:
            raise HTTPException(
                status_code=404,
                detail="Could not generate sales recommendation"
            )
        
        # Generate marketing plan
        marketing_plan = marketing_optimizer.generate_marketing_plan(
            recommendation.property_data,
            sales_rec.target_buyer_profile,
            budget=5000,  # Default budget
            time_constraint=8   # Default 8 weeks
        )
        
        return {
            "success": True,
            "property_id": property_id,
            "marketing_plan": marketing_plan.to_dict(),
            "sales_recommendation": sales_rec.to_dict()
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error generating marketing plan details: {str(e)}")
        raise HTTPException(
            status_code=500,
            detail=f"Failed to generate marketing plan: {str(e)}"
        )

@router.get("/pricing-strategies")
async def get_pricing_strategies():
    """Get available pricing strategies and their descriptions."""
    try:
        strategies = {
            "competitive": {
                "name": "Competitive Pricing",
                "description": "Price property competitively based on market analysis",
                "best_for": "Standard properties in stable markets",
                "risk_level": "Medium"
            },
            "premium": {
                "name": "Premium Pricing",
                "description": "Price above market to emphasize quality and features",
                "best_for": "High-end properties with unique features",
                "risk_level": "High"
            },
            "value_based": {
                "name": "Value-Based Pricing",
                "description": "Price based on perceived value to buyers",
                "best_for": "Properties with clear value propositions",
                "risk_level": "Medium"
            },
            "market_penetration": {
                "name": "Market Penetration",
                "description": "Price below market to attract quick offers",
                "best_for": "Urgent sales or competitive markets",
                "risk_level": "Low"
            },
            "time_sensitive": {
                "name": "Time-Sensitive Pricing",
                "description": "Aggressive pricing to meet time constraints",
                "best_for": "Properties with urgent sale requirements",
                "risk_level": "High"
            }
        }
        
        return {
            "success": True,
            "strategies": strategies
        }
        
    except Exception as e:
        logger.error(f"Error getting pricing strategies: {str(e)}")
        raise HTTPException(
            status_code=500,
            detail=f"Failed to get pricing strategies: {str(e)}"
        )
