"""Property valuation API routes."""

from fastapi import APIRouter, HTTPException, BackgroundTasks
from pydantic import BaseModel, Field
from typing import List, Optional, Dict, Any
import logging
from datetime import datetime

from ...valuation.models import PropertyValuator
from ...valuation.market_analyzer import MarketAnalyzer
from ...valuation.comparable_analyzer import ComparableAnalyzer
from ...config import settings

logger = logging.getLogger(__name__)
router = APIRouter()

# Pydantic models for request/response
class ValuationRequest(BaseModel):
    """Request model for property valuation."""
    property_id: str = Field(..., description="Unique property identifier")
    address: str = Field(..., description="Property address")
    city: str = Field(..., description="City")
    state: str = Field(..., description="State")
    zip_code: str = Field(..., description="ZIP code")
    beds: Optional[int] = Field(None, ge=0, description="Number of bedrooms")
    baths: Optional[float] = Field(None, ge=0, description="Number of bathrooms")
    sqft: Optional[int] = Field(None, ge=0, description="Square footage")
    year_built: Optional[int] = Field(None, ge=1800, le=2024, description="Year built")
    property_type: Optional[str] = Field(None, description="Property type")
    description: Optional[str] = Field(None, description="Property description")
    image_urls: List[str] = Field(default_factory=list, description="Property image URLs")
    latitude: Optional[float] = Field(None, ge=-90, le=90, description="Latitude")
    longitude: Optional[float] = Field(None, ge=-180, le=180, description="Longitude")

class ValuationResponse(BaseModel):
    """Response model for property valuation."""
    success: bool
    property_id: str
    estimated_value: float
    confidence_score: float
    value_range: Dict[str, float]
    comparable_properties: List[Dict[str, Any]]
    key_factors: List[str]
    adjustments: Dict[str, float]
    valuation_method: str
    valuation_timestamp: str
    message: Optional[str] = None

class MarketAnalysisRequest(BaseModel):
    """Request model for market analysis."""
    zip_code: str = Field(..., description="ZIP code to analyze")
    property_type: Optional[str] = Field(None, description="Property type filter")

class MarketAnalysisResponse(BaseModel):
    """Response model for market analysis."""
    success: bool
    zip_code: str
    median_price: float
    average_price_per_sqft: float
    price_trend: str
    trend_percentage: float
    days_on_market: int
    inventory_level: str
    market_temperature: str
    price_volatility: float
    forecast_trend: str
    confidence_score: float
    last_updated: str
    message: Optional[str] = None

class ComparableAnalysisRequest(BaseModel):
    """Request model for comparable property analysis."""
    subject_property: ValuationRequest
    max_distance: float = Field(5.0, ge=0.1, le=50.0, description="Maximum distance in miles")
    max_comparables: int = Field(10, ge=1, le=20, description="Maximum number of comparables")
    time_range_days: int = Field(180, ge=30, le=365, description="Time range in days")

class ComparableAnalysisResponse(BaseModel):
    """Response model for comparable property analysis."""
    success: bool
    comparable_properties: List[Dict[str, Any]]
    comparable_value: Dict[str, Any]
    adjustments_summary: Dict[str, Any]
    message: Optional[str] = None

# Initialize components
property_valuator = PropertyValuator()
market_analyzer = MarketAnalyzer()
comparable_analyzer = ComparableAnalyzer()

@router.post("/value", response_model=ValuationResponse)
async def value_property(request: ValuationRequest, background_tasks: BackgroundTasks):
    """Perform comprehensive property valuation."""
    try:
        logger.info(f"Starting valuation for property {request.property_id}")
        
        # Convert request to dictionary
        property_data = request.dict()
        
        # Load latest models if not already loaded
        if not any(model.is_trained for model in property_valuator.models.values()):
            background_tasks.add_task(property_valuator.load_latest_models)
        
        # Perform valuation
        valuation_result = await property_valuator.value_property(property_data)
        
        if not valuation_result:
            raise HTTPException(status_code=500, detail="Failed to generate valuation")
        
        return ValuationResponse(
            success=True,
            property_id=valuation_result.property_id,
            estimated_value=valuation_result.estimated_value,
            confidence_score=valuation_result.confidence_score,
            value_range=valuation_result.value_range,
            comparable_properties=valuation_result.comparable_properties,
            key_factors=valuation_result.key_factors,
            adjustments=valuation_result.adjustments,
            valuation_method=valuation_result.valuation_method,
            valuation_timestamp=valuation_result.valuation_timestamp.isoformat(),
            message="Valuation completed successfully"
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error in property valuation: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Valuation failed: {str(e)}")

@router.post("/market-analysis", response_model=MarketAnalysisResponse)
async def analyze_market(request: MarketAnalysisRequest):
    """Analyze market conditions for a specific area."""
    try:
        logger.info(f"Analyzing market for ZIP code {request.zip_code}")
        
        # Perform market analysis
        market_metrics = await market_analyzer.analyze_market(
            zip_code=request.zip_code,
            property_type=request.property_type
        )
        
        if not market_metrics:
            raise HTTPException(
                status_code=404, 
                detail=f"Market data not available for ZIP code {request.zip_code}"
            )
        
        return MarketAnalysisResponse(
            success=True,
            zip_code=market_metrics.zip_code,
            median_price=market_metrics.median_price,
            average_price_per_sqft=market_metrics.average_price_per_sqft,
            price_trend=market_metrics.price_trend,
            trend_percentage=market_metrics.trend_percentage,
            days_on_market=market_metrics.days_on_market,
            inventory_level=market_metrics.inventory_level,
            market_temperature=market_metrics.market_temperature,
            price_volatility=market_metrics.price_volatility,
            forecast_trend=market_metrics.forecast_trend,
            confidence_score=market_metrics.confidence_score,
            last_updated=market_metrics.last_updated.isoformat(),
            message="Market analysis completed successfully"
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error in market analysis: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Market analysis failed: {str(e)}")

@router.post("/comparable-analysis", response_model=ComparableAnalysisResponse)
async def analyze_comparables(request: ComparableAnalysisRequest):
    """Find and analyze comparable properties."""
    try:
        logger.info(f"Finding comparables for property {request.subject_property.property_id}")
        
        # Find comparable properties
        comparables = await comparable_analyzer.find_comparables(
            subject_property=request.subject_property.dict(),
            max_distance=request.max_distance,
            max_comparables=request.max_comparables,
            time_range_days=request.time_range_days
        )
        
        if not comparables:
            raise HTTPException(
                status_code=404,
                detail="No comparable properties found"
            )
        
        # Calculate comparable value
        comparable_value = comparable_analyzer.calculate_comparable_value(comparables)
        
        # Summarize adjustments
        adjustments_summary = comparable_analyzer._summarize_adjustments(comparables)
        
        return ComparableAnalysisResponse(
            success=True,
            comparable_properties=[comp.to_dict() for comp in comparables],
            comparable_value=comparable_value,
            adjustments_summary=adjustments_summary,
            message=f"Found {len(comparables)} comparable properties"
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error in comparable analysis: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Comparable analysis failed: {str(e)}")

@router.get("/market/{zip_code}")
async def get_market_metrics(zip_code: str):
    """Get existing market metrics for a ZIP code."""
    try:
        market_metrics = await market_analyzer.get_market_metrics(zip_code)
        
        if not market_metrics:
            raise HTTPException(
                status_code=404,
                detail=f"Market data not found for ZIP code {zip_code}"
            )
        
        return {
            "success": True,
            "market_metrics": market_metrics.to_dict()
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting market metrics: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Failed to get market metrics: {str(e)}")

@router.post("/market-comparison")
async def compare_markets(zip_codes: List[str]):
    """Compare market conditions across multiple ZIP codes."""
    try:
        if len(zip_codes) < 2:
            raise HTTPException(
                status_code=400,
                detail="At least 2 ZIP codes required for comparison"
            )
        
        comparison = await market_analyzer.get_market_comparison(zip_codes)
        
        if not comparison:
            raise HTTPException(
                status_code=404,
                detail="Market data not available for comparison"
            )
        
        return {
            "success": True,
            "comparison": {
                zip_code: metrics.to_dict() 
                for zip_code, metrics in comparison.items()
            },
            "summary": {
                "total_zip_codes": len(comparison),
                "zip_codes_analyzed": list(comparison.keys())
            }
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error in market comparison: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Market comparison failed: {str(e)}")

@router.get("/models/info")
async def get_model_info():
    """Get information about loaded valuation models."""
    try:
        model_info = property_valuator.get_model_info()
        
        return {
            "success": True,
            "models": model_info,
            "total_models": len(model_info)
        }
        
    except Exception as e:
        logger.error(f"Error getting model info: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Failed to get model info: {str(e)}")

@router.post("/models/train")
async def train_models(background_tasks: BackgroundTasks):
    """Train valuation models with available data."""
    try:
        task_id = f"train_models_{datetime.utcnow().strftime('%Y%m%d_%H%M%S')}"
        
        # Add background task for model training
        background_tasks.add_task(train_models_task, task_id)
        
        return {
            "success": True,
            "task_id": task_id,
            "message": "Model training task started"
        }
        
    except Exception as e:
        logger.error(f"Error starting model training: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Failed to start model training: {str(e)}")

@router.get("/seasonal-trends/{zip_code}")
async def get_seasonal_trends(zip_code: str):
    """Get seasonal market trends for a ZIP code."""
    try:
        seasonal_trends = await market_analyzer.analyze_seasonal_trends(zip_code)
        
        if 'error' in seasonal_trends:
            raise HTTPException(
                status_code=404,
                detail=seasonal_trends['error']
            )
        
        return {
            "success": True,
            "zip_code": zip_code,
            "seasonal_trends": seasonal_trends
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting seasonal trends: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Failed to get seasonal trends: {str(e)}")

# Background task functions
async def train_models_task(task_id: str):
    """Background task for training models."""
    try:
        logger.info(f"Starting model training task {task_id}")
        
        # This would typically load training data and train models
        # For now, it's a placeholder
        logger.info(f"Completed model training task {task_id}")
        
    except Exception as e:
        logger.error(f"Error in model training task {task_id}: {str(e)}")
