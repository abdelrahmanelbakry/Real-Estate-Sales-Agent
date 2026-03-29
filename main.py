"""Main entry point for the Real Estate AI Valuation Pipeline."""

import asyncio
import logging
from contextlib import asynccontextmanager
import uvicorn
from fastapi import FastAPI

from src.api.main import app
from src.config import settings

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('real_estate_pipeline.log'),
        logging.StreamHandler()
    ]
)

logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan manager."""
    # Startup
    logger.info("Starting Real Estate AI Valuation Pipeline")
    logger.info(f"API running on {settings.api_host}:{settings.api_port}")
    logger.info(f"Debug mode: {settings.api_debug}")
    
    # Initialize components
    try:
        # Initialize valuation models
        from src.valuation.models import PropertyValuator
        valuator = PropertyValuator()
        
        # Load latest models if available
        await valuator.load_latest_models()
        logger.info("Valuation models loaded successfully")
        
    except Exception as e:
        logger.warning(f"Could not load valuation models: {str(e)}")
    
    yield
    
    # Shutdown
    logger.info("Shutting down Real Estate AI Valuation Pipeline")


def create_app():
    """Create and configure the FastAPI application."""
    # Update app with lifespan
    app.router.lifespan_context = lifespan
    
    return app


if __name__ == "__main__":
    # Create the application
    application = create_app()
    
    # Run the server
    uvicorn.run(
        application,
        host=settings.api_host,
        port=settings.api_port,
        reload=settings.api_debug,
        log_level="info",
        access_log=True
    )
