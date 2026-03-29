"""Main FastAPI application."""

from fastapi import FastAPI, HTTPException, Depends
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.gzip import GZipMiddleware
from fastapi.responses import JSONResponse
import logging
import time
from contextlib import asynccontextmanager

from ..config import settings
from .routes import property, valuation, sales, analysis

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Manage application lifecycle."""
    # Startup
    logger.info("Starting Real Estate Valuation API")
    
    # Initialize components here if needed
    # await initialize_models()
    # await connect_to_databases()
    
    yield
    
    # Shutdown
    logger.info("Shutting down Real Estate Valuation API")


# Create FastAPI app
app = FastAPI(
    title="Real Estate Valuation API",
    description="AI-powered real estate valuation and sales assistance API",
    version="1.0.0",
    lifespan=lifespan
)

# Add middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Configure appropriately for production
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.add_middleware(GZipMiddleware, minimum_size=1000)


# Request timing middleware
@app.middleware("http")
async def add_process_time_header(request, call_next):
    """Add processing time header to responses."""
    start_time = time.time()
    response = await call_next(request)
    process_time = time.time() - start_time
    response.headers["X-Process-Time"] = str(process_time)
    return response


# Health check endpoint
@app.get("/health")
async def health_check():
    """Health check endpoint."""
    return {
        "status": "healthy",
        "timestamp": time.time(),
        "version": "1.0.0"
    }


# API info endpoint
@app.get("/")
async def api_info():
    """API information endpoint."""
    return {
        "name": "Real Estate Valuation API",
        "version": "1.0.0",
        "description": "AI-powered real estate valuation and sales assistance",
        "endpoints": {
            "properties": "/api/v1/properties",
            "valuation": "/api/v1/valuation",
            "sales": "/api/v1/sales",
            "analysis": "/api/v1/analysis"
        }
    }


# Include routers
app.include_router(
    property.router,
    prefix="/api/v1/properties",
    tags=["properties"]
)

app.include_router(
    valuation.router,
    prefix="/api/v1/valuation",
    tags=["valuation"]
)

app.include_router(
    sales.router,
    prefix="/api/v1/sales",
    tags=["sales"]
)

app.include_router(
    analysis.router,
    prefix="/api/v1/analysis",
    tags=["analysis"]
)


# Global exception handler
@app.exception_handler(Exception)
async def global_exception_handler(request, exc):
    """Global exception handler."""
    logger.error(f"Unhandled exception: {str(exc)}")
    return JSONResponse(
        status_code=500,
        content={
            "error": "Internal server error",
            "message": "An unexpected error occurred",
            "request_id": id(request)
        }
    )


@app.exception_handler(HTTPException)
async def http_exception_handler(request, exc):
    """HTTP exception handler."""
    return JSONResponse(
        status_code=exc.status_code,
        content={
            "error": exc.detail,
            "status_code": exc.status_code
        }
    )


if __name__ == "__main__":
    import uvicorn
    
    uvicorn.run(
        "main:app",
        host=settings.api_host,
        port=settings.api_port,
        reload=settings.api_debug,
        log_level="info"
    )
