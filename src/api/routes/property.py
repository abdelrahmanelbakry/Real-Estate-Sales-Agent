"""Property management API routes."""

from fastapi import APIRouter, HTTPException, Depends, Query, BackgroundTasks
from pydantic import BaseModel, Field
from typing import List, Optional, Dict, Any
import logging
from datetime import datetime

from ...ingestion.manager import IngestionManager
from ...config import settings

logger = logging.getLogger(__name__)
router = APIRouter()

# Pydantic models for request/response
class PropertySearchRequest(BaseModel):
    """Request model for property search."""
    location: str = Field(..., description="Location to search (city, zip code, address)")
    property_type: Optional[str] = Field(None, description="Property type filter")
    min_price: Optional[float] = Field(None, ge=0, description="Minimum price")
    max_price: Optional[float] = Field(None, ge=0, description="Maximum price")
    limit: int = Field(50, ge=1, le=100, description="Maximum number of results")

class PropertyData(BaseModel):
    """Property data model."""
    property_id: str
    address: str
    city: str
    state: str
    zip_code: str
    price: Optional[float] = None
    beds: Optional[int] = None
    baths: Optional[float] = None
    sqft: Optional[int] = None
    lot_size: Optional[float] = None
    year_built: Optional[int] = None
    property_type: Optional[str] = None
    description: Optional[str] = None
    image_urls: List[str] = []
    source: Optional[str] = None
    listing_url: Optional[str] = None
    latitude: Optional[float] = None
    longitude: Optional[float] = None

class PropertyResponse(BaseModel):
    """Response model for property data."""
    success: bool
    count: int
    properties: List[PropertyData]
    message: Optional[str] = None

class IngestionTaskResponse(BaseModel):
    """Response model for ingestion tasks."""
    task_id: str
    status: str
    message: str

# Initialize ingestion manager
ingestion_manager = IngestionManager()

@router.post("/search", response_model=PropertyResponse)
async def search_properties(request: PropertySearchRequest):
    """Search for properties in a given location."""
    try:
        logger.info(f"Searching properties in {request.location}")
        
        # Search across all enabled sources
        properties = await ingestion_manager.search_all_sources(
            location=request.location,
            property_type=request.property_type,
            min_price=request.min_price,
            max_price=request.max_price,
            limit_per_source=request.limit
        )
        
        # Convert to response model
        property_models = []
        for prop in properties:
            property_models.append(PropertyData(
                property_id=prop.property_id,
                address=prop.address,
                city=prop.city,
                state=prop.state,
                zip_code=prop.zip_code,
                price=prop.price,
                beds=prop.beds,
                baths=prop.baths,
                sqft=prop.sqft,
                lot_size=prop.lot_size,
                year_built=prop.year_built,
                property_type=prop.property_type,
                description=prop.description,
                image_urls=prop.image_urls,
                source=prop.source,
                listing_url=prop.listing_url,
                latitude=prop.latitude,
                longitude=prop.longitude
            ))
        
        return PropertyResponse(
            success=True,
            count=len(property_models),
            properties=property_models,
            message=f"Found {len(property_models)} properties"
        )
        
    except Exception as e:
        logger.error(f"Error searching properties: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Failed to search properties: {str(e)}")

@router.get("/{property_id}")
async def get_property_details(property_id: str, source: str = Query(..., description="Data source (zillow, realtor, redfin)")):
    """Get detailed information for a specific property."""
    try:
        logger.info(f"Getting property details for {property_id} from {source}")
        
        property_data = await ingestion_manager.get_property_details(property_id, source)
        
        if not property_data:
            raise HTTPException(status_code=404, detail="Property not found")
        
        return PropertyData(
            property_id=property_data.property_id,
            address=property_data.address,
            city=property_data.city,
            state=property_data.state,
            zip_code=property_data.zip_code,
            price=property_data.price,
            beds=property_data.beds,
            baths=property_data.baths,
            sqft=property_data.sqft,
            lot_size=property_data.lot_size,
            year_built=property_data.year_built,
            property_type=property_data.property_type,
            description=property_data.description,
            image_urls=property_data.image_urls,
            source=property_data.source,
            listing_url=property_data.listing_url,
            latitude=property_data.latitude,
            longitude=property_data.longitude
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting property details: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Failed to get property details: {str(e)}")

@router.post("/ingest")
async def ingest_properties(
    background_tasks: BackgroundTasks,
    locations: List[str] = Query(..., description="List of locations to ingest"),
    property_type: Optional[str] = Query(None, description="Property type filter"),
    min_price: Optional[float] = Query(None, ge=0, description="Minimum price"),
    max_price: Optional[float] = Query(None, ge=0, description="Maximum price")
):
    """Start background ingestion task for multiple locations."""
    try:
        task_id = f"ingest_{datetime.utcnow().strftime('%Y%m%d_%H%M%S')}"
        
        # Add background task
        background_tasks.add_task(
            run_ingestion_task,
            task_id,
            locations,
            property_type,
            min_price,
            max_price
        )
        
        return IngestionTaskResponse(
            task_id=task_id,
            status="started",
            message=f"Ingestion task started for {len(locations)} locations"
        )
        
    except Exception as e:
        logger.error(f"Error starting ingestion task: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Failed to start ingestion: {str(e)}")

@router.get("/ingest/{task_id}/status")
async def get_ingestion_status(task_id: str):
    """Get status of an ingestion task."""
    try:
        # This would typically check a task queue or database
        # For now, return a mock response
        return {
            "task_id": task_id,
            "status": "completed",
            "progress": 100,
            "message": "Ingestion completed successfully"
        }
        
    except Exception as e:
        logger.error(f"Error getting ingestion status: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Failed to get status: {str(e)}")

@router.get("/sources")
async def get_available_sources():
    """Get list of available data sources and their status."""
    try:
        stats = ingestion_manager.get_ingestion_stats()
        
        return {
            "sources": [
                {
                    "name": "zillow",
                    "enabled": settings.enable_zillow_scraping,
                    "description": "Zillow real estate listings"
                },
                {
                    "name": "realtor",
                    "enabled": settings.enable_realtor_scraping,
                    "description": "Realtor.com property listings"
                },
                {
                    "name": "redfin",
                    "enabled": settings.enable_redfin_scraping,
                    "description": "Redfin property listings"
                }
            ],
            "total_enabled": stats['enabled_sources'],
            "total_available": stats['total_sources']
        }
        
    except Exception as e:
        logger.error(f"Error getting sources: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Failed to get sources: {str(e)}")

@router.post("/batch")
async def batch_ingest_properties(
    background_tasks: BackgroundTasks,
    request: PropertySearchRequest,
    limit_per_location: int = Query(50, ge=1, le=100, description="Limit per location")
):
    """Batch ingest properties from multiple locations."""
    try:
        # Split location string if it contains multiple locations
        locations = [loc.strip() for loc in request.location.split(',') if loc.strip()]
        
        task_id = f"batch_{datetime.utcnow().strftime('%Y%m%d_%H%M%S')}"
        
        # Add background task
        background_tasks.add_task(
            run_batch_ingestion,
            task_id,
            locations,
            request.property_type,
            request.min_price,
            request.max_price,
            limit_per_location
        )
        
        return IngestionTaskResponse(
            task_id=task_id,
            status="started",
            message=f"Batch ingestion started for {len(locations)} locations"
        )
        
    except Exception as e:
        logger.error(f"Error starting batch ingestion: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Failed to start batch ingestion: {str(e)}")

# Background task functions
async def run_ingestion_task(
    task_id: str,
    locations: List[str],
    property_type: Optional[str],
    min_price: Optional[float],
    max_price: Optional[float]
):
    """Run ingestion task in background."""
    try:
        logger.info(f"Starting ingestion task {task_id}")
        
        results = await ingestion_manager.batch_ingest(
            locations=locations,
            property_type=property_type,
            min_price=min_price,
            max_price=max_price,
            limit_per_location=50
        )
        
        total_properties = sum(len(props) for props in results.values())
        logger.info(f"Completed ingestion task {task_id}: {total_properties} properties ingested")
        
    except Exception as e:
        logger.error(f"Error in ingestion task {task_id}: {str(e)}")

async def run_batch_ingestion(
    task_id: str,
    locations: List[str],
    property_type: Optional[str],
    min_price: Optional[float],
    max_price: Optional[float],
    limit_per_location: int
):
    """Run batch ingestion task in background."""
    try:
        logger.info(f"Starting batch ingestion task {task_id}")
        
        results = await ingestion_manager.batch_ingest(
            locations=locations,
            property_type=property_type,
            min_price=min_price,
            max_price=max_price,
            limit_per_location=limit_per_location
        )
        
        total_properties = sum(len(props) for props in results.values())
        logger.info(f"Completed batch ingestion task {task_id}: {total_properties} properties ingested")
        
    except Exception as e:
        logger.error(f"Error in batch ingestion task {task_id}: {str(e)}")
