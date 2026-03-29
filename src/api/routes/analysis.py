"""Property analysis API routes."""

from fastapi import APIRouter, HTTPException, UploadFile, File, Form
from pydantic import BaseModel, Field
from typing import List, Optional, Dict, Any
import logging
from datetime import datetime
import base64

from ...analysis.property_analyzer import PropertyAnalyzer
from ...analysis.image_analyzer import ImageAnalyzer
from ...analysis.text_analyzer import TextAnalyzer
from ...config import settings

logger = logging.getLogger(__name__)
router = APIRouter()

# Pydantic models for request/response
class PropertyAnalysisRequest(BaseModel):
    """Request model for property analysis."""
    property_id: str = Field(..., description="Unique property identifier")
    image_urls: List[str] = Field(default_factory=list, description="Property image URLs")
    description: Optional[str] = Field(None, description="Property description")
    property_data: Optional[Dict[str, Any]] = Field(None, description="Additional property data")

class PropertyAnalysisResponse(BaseModel):
    """Response model for property analysis."""
    success: bool
    property_id: str
    overall_condition_score: float
    quality_score: float
    market_positioning: str
    value_indicators: List[str]
    concerns: List[str]
    recommendations: List[str]
    renovation_priority: List[Dict[str, Any]]
    total_images_analyzed: int
    has_text_analysis: bool
    analysis_timestamp: str
    message: Optional[str] = None

class ImageAnalysisRequest(BaseModel):
    """Request model for image analysis."""
    property_id: str = Field(..., description="Unique property identifier")
    image_urls: List[str] = Field(..., description="List of image URLs to analyze")

class ImageAnalysisResponse(BaseModel):
    """Response model for image analysis."""
    success: bool
    property_id: str
    analysis_results: List[Dict[str, Any]]
    summary: Optional[Dict[str, Any]]
    total_images_analyzed: int
    message: Optional[str] = None

class TextAnalysisRequest(BaseModel):
    """Request model for text analysis."""
    property_id: str = Field(..., description="Unique property identifier")
    description: str = Field(..., description="Property description to analyze")

class TextAnalysisResponse(BaseModel):
    """Response model for text analysis."""
    success: bool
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
    analysis_timestamp: str
    message: Optional[str] = None

# Initialize components
property_analyzer = PropertyAnalyzer()
image_analyzer = ImageAnalyzer()
text_analyzer = TextAnalyzer()

@router.post("/comprehensive", response_model=PropertyAnalysisResponse)
async def analyze_property(request: PropertyAnalysisRequest):
    """Perform comprehensive property analysis."""
    try:
        logger.info(f"Starting comprehensive analysis for property {request.property_id}")
        
        # Perform comprehensive analysis
        analysis_result = await property_analyzer.analyze_property(
            property_id=request.property_id,
            image_urls=request.image_urls,
            description=request.description
        )
        
        if not analysis_result:
            raise HTTPException(
                status_code=500,
                detail="Failed to perform property analysis"
            )
        
        return PropertyAnalysisResponse(
            success=True,
            property_id=analysis_result.property_id,
            overall_condition_score=analysis_result.overall_condition_score,
            quality_score=analysis_result.quality_score,
            market_positioning=analysis_result.market_positioning,
            value_indicators=analysis_result.value_indicators,
            concerns=analysis_result.concerns,
            recommendations=analysis_result.recommendations,
            renovation_priority=analysis_result.renovation_priority,
            total_images_analyzed=len(analysis_result.image_analysis),
            has_text_analysis=analysis_result.text_analysis is not None,
            analysis_timestamp=analysis_result.analysis_timestamp.isoformat(),
            message="Comprehensive analysis completed successfully"
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error in comprehensive property analysis: {str(e)}")
        raise HTTPException(
            status_code=500,
            detail=f"Property analysis failed: {str(e)}"
        )

@router.post("/images", response_model=ImageAnalysisResponse)
async def analyze_images(request: ImageAnalysisRequest):
    """Analyze property images."""
    try:
        logger.info(f"Analyzing {len(request.image_urls)} images for property {request.property_id}")
        
        # Analyze images
        analysis_results = await image_analyzer.analyze_property_images(
            property_id=request.property_id,
            image_urls=request.image_urls
        )
        
        # Get summary
        summary = await image_analyzer.get_property_image_summary(request.property_id)
        
        return ImageAnalysisResponse(
            success=True,
            property_id=request.property_id,
            analysis_results=[result.to_dict() for result in analysis_results],
            summary=summary,
            total_images_analyzed=len(analysis_results),
            message=f"Successfully analyzed {len(analysis_results)} images"
        )
        
    except Exception as e:
        logger.error(f"Error in image analysis: {str(e)}")
        raise HTTPException(
            status_code=500,
            detail=f"Image analysis failed: {str(e)}"
        )

@router.post("/text", response_model=TextAnalysisResponse)
async def analyze_text(request: TextAnalysisRequest):
    """Analyze property description text."""
    try:
        logger.info(f"Analyzing text for property {request.property_id}")
        
        # Analyze text
        analysis_result = await text_analyzer.analyze_property_description(
            property_id=request.property_id,
            description=request.description
        )
        
        if not analysis_result:
            raise HTTPException(
                status_code=500,
                detail="Failed to analyze property description"
            )
        
        return TextAnalysisResponse(
            success=True,
            property_id=analysis_result.property_id,
            key_features=analysis_result.key_features,
            amenities=analysis_result.amenities,
            property_highlights=analysis_result.property_highlights,
            potential_concerns=analysis_result.potential_concerns,
            sentiment_score=analysis_result.sentiment_score,
            quality_indicators=analysis_result.quality_indicators,
            renovation_mentions=analysis_result.renovation_mentions,
            location_benefits=analysis_result.location_benefits,
            market_positioning=analysis_result.market_positioning,
            confidence_score=analysis_result.confidence_score,
            analysis_timestamp=analysis_result.analysis_timestamp.isoformat(),
            message="Text analysis completed successfully"
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error in text analysis: {str(e)}")
        raise HTTPException(
            status_code=500,
            detail=f"Text analysis failed: {str(e)}"
        )

@router.post("/upload-images")
async def upload_and_analyze_images(
    property_id: str = Form(...),
    files: List[UploadFile] = File(...)
):
    """Upload and analyze property images."""
    try:
        logger.info(f"Uploading and analyzing {len(files)} images for property {property_id}")
        
        # Upload images to S3 and get URLs
        image_urls = []
        for file in files:
            # Read file content
            content = await file.read()
            
            # Upload to S3 (simplified - in production would use proper S3 upload)
            # For now, return base64 encoded URLs
            encoded_content = base64.b64encode(content).decode('utf-8')
            image_urls.append(f"data:image/jpeg;base64,{encoded_content}")
        
        # Analyze images
        analysis_results = await image_analyzer.analyze_property_images(
            property_id=property_id,
            image_urls=image_urls
        )
        
        return {
            "success": True,
            "property_id": property_id,
            "uploaded_images": len(files),
            "analysis_results": [result.to_dict() for result in analysis_results],
            "message": f"Successfully uploaded and analyzed {len(files)} images"
        }
        
    except Exception as e:
        logger.error(f"Error uploading and analyzing images: {str(e)}")
        raise HTTPException(
            status_code=500,
            detail=f"Failed to upload and analyze images: {str(e)}"
        )

@router.get("/summary/{property_id}")
async def get_analysis_summary(property_id: str):
    """Get comprehensive analysis summary for a property."""
    try:
        summary = await property_analyzer.get_property_analysis_summary(property_id)
        
        if not summary:
            raise HTTPException(
                status_code=404,
                detail=f"No analysis found for property {property_id}"
            )
        
        return {
            "success": True,
            "property_id": property_id,
            "summary": summary
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting analysis summary: {str(e)}")
        raise HTTPException(
            status_code=500,
            detail=f"Failed to get analysis summary: {str(e)}"
        )

@router.get("/images/{property_id}")
async def get_image_analysis(property_id: str):
    """Get image analysis summary for a property."""
    try:
        summary = await image_analyzer.get_property_image_summary(property_id)
        
        if not summary:
            raise HTTPException(
                status_code=404,
                detail=f"No image analysis found for property {property_id}"
            )
        
        return {
            "success": True,
            "property_id": property_id,
            "image_summary": summary
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting image analysis: {str(e)}")
        raise HTTPException(
            status_code=500,
            detail=f"Failed to get image analysis: {str(e)}"
        )

@router.post("/batch-text")
async def analyze_multiple_descriptions(
    property_descriptions: Dict[str, str]
):
    """Analyze multiple property descriptions."""
    try:
        logger.info(f"Analyzing {len(property_descriptions)} property descriptions")
        
        # Analyze all descriptions
        results = await text_analyzer.analyze_multiple_descriptions(property_descriptions)
        
        return {
            "success": True,
            "total_analyzed": len(results),
            "results": {
                prop_id: result.to_dict() 
                for prop_id, result in results.items()
            },
            "message": f"Successfully analyzed {len(results)} property descriptions"
        }
        
    except Exception as e:
        logger.error(f"Error in batch text analysis: {str(e)}")
        raise HTTPException(
            status_code=500,
            detail=f"Batch text analysis failed: {str(e)}"
        )

@router.post("/keywords")
async def extract_keywords(
    text: str = Form(...),
    category: str = Form(default="all", description="Keyword category: all, features, amenities, quality, location, concerns")
):
    """Extract keywords from property text."""
    try:
        keywords = text_analyzer.extract_keywords_from_text(text, category)
        
        return {
            "success": True,
            "text_length": len(text),
            "category": category,
            "keywords": keywords,
            "keyword_count": len(keywords)
        }
        
    except Exception as e:
        logger.error(f"Error extracting keywords: {str(e)}")
        raise HTTPException(
            status_code=500,
            detail=f"Keyword extraction failed: {str(e)}"
        )

@router.post("/quality-score")
async def calculate_text_quality(
    description: str = Form(...)
):
    """Calculate quality score for property description."""
    try:
        quality_score = text_analyzer.calculate_text_quality_score(description)
        
        return {
            "success": True,
            "description_length": len(description),
            "quality_score": quality_score,
            "quality_level": _get_quality_level(quality_score)
        }
        
    except Exception as e:
        logger.error(f"Error calculating quality score: {str(e)}")
        raise HTTPException(
            status_code=500,
            detail=f"Quality score calculation failed: {str(e)}"
        )

@router.get("/analysis-status/{property_id}")
async def get_analysis_status(property_id: str):
    """Get analysis status for a property."""
    try:
        # Check if comprehensive analysis exists
        comprehensive_summary = await property_analyzer.get_property_analysis_summary(property_id)
        
        # Check if image analysis exists
        image_summary = await image_analyzer.get_property_image_summary(property_id)
        
        status = {
            "property_id": property_id,
            "comprehensive_analysis": comprehensive_summary is not None,
            "image_analysis": image_summary is not None,
            "total_images_analyzed": image_summary.get('total_images_analyzed', 0) if image_summary else 0,
            "last_updated": None
        }
        
        if comprehensive_summary:
            status["last_updated"] = comprehensive_summary.get('analysis_timestamp')
        elif image_summary:
            status["last_updated"] = image_summary.get('analysis_summary', {}).get('analysis_timestamp')
        
        return {
            "success": True,
            "status": status
        }
        
    except Exception as e:
        logger.error(f"Error getting analysis status: {str(e)}")
        raise HTTPException(
            status_code=500,
            detail=f"Failed to get analysis status: {str(e)}"
        )

def _get_quality_level(score: float) -> str:
    """Get quality level description from score."""
    if score >= 90:
        return "Excellent"
    elif score >= 80:
        return "Very Good"
    elif score >= 70:
        return "Good"
    elif score >= 60:
        return "Fair"
    else:
        return "Poor"
