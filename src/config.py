"""Configuration management for the real estate pipeline."""

import os
from typing import List, Optional
from pydantic_settings import BaseSettings
from pydantic import Field


class Settings(BaseSettings):
    """Application settings."""
    
    # AWS Configuration
    aws_access_key_id: str = Field(..., env="AWS_ACCESS_KEY_ID")
    aws_secret_access_key: str = Field(..., env="AWS_SECRET_ACCESS_KEY")
    aws_default_region: str = Field(default="us-east-1", env="AWS_DEFAULT_REGION")
    
    # Bedrock Configuration
    bedrock_region: str = Field(default="us-east-1", env="BEDROCK_REGION")
    bedrock_image_analysis_model: str = Field(
        default="anthropic.claude-3-sonnet-20240229-v1:0",
        env="BEDROCK_IMAGE_ANALYSIS_MODEL"
    )
    bedrock_text_analysis_model: str = Field(
        default="anthropic.claude-3-sonnet-20240229-v1:0",
        env="BEDROCK_TEXT_ANALYSIS_MODEL"
    )
    
    # S3 Configuration
    s3_bucket_name: str = Field(..., env="S3_BUCKET_NAME")
    s3_raw_data_prefix: str = Field(default="raw-data/", env="S3_RAW_DATA_PREFIX")
    s3_processed_data_prefix: str = Field(default="processed-data/", env="S3_PROCESSED_DATA_PREFIX")
    s3_images_prefix: str = Field(default="images/", env="S3_IMAGES_PREFIX")
    
    # DynamoDB Configuration
    dynamodb_properties_table: str = Field(default="real-estate-properties", env="DYNAMODB_PROPERTIES_TABLE")
    dynamodb_valuations_table: str = Field(default="property-valuations", env="DYNAMODB_VALUATIONS_TABLE")
    dynamodb_market_data_table: str = Field(default="market-data", env="DYNAMODB_MARKET_DATA_TABLE")
    
    # API Configuration
    api_host: str = Field(default="0.0.0.0", env="API_HOST")
    api_port: int = Field(default=8000, env="API_PORT")
    api_debug: bool = Field(default=False, env="API_DEBUG")
    
    # Redis Configuration
    redis_host: str = Field(default="localhost", env="REDIS_HOST")
    redis_port: int = Field(default=6379, env="REDIS_PORT")
    redis_db: int = Field(default=0, env="REDIS_DB")
    
    # External APIs
    zillow_api_key: Optional[str] = Field(default=None, env="ZILLOW_API_KEY")
    realtor_api_key: Optional[str] = Field(default=None, env="REALTOR_API_KEY")
    google_maps_api_key: Optional[str] = Field(default=None, env="GOOGLE_MAPS_API_KEY")
    
    # Data Sources
    enable_zillow_scraping: bool = Field(default=True, env="ENABLE_ZILLOW_SCRAPING")
    enable_realtor_scraping: bool = Field(default=True, env="ENABLE_REALTOR_SCRAPING")
    enable_redfin_scraping: bool = Field(default=True, env="ENABLE_REDFIN_SCRAPING")
    
    # Processing Configuration
    max_concurrent_requests: int = Field(default=10, env="MAX_CONCURRENT_REQUESTS")
    request_delay_seconds: float = Field(default=1.0, env="REQUEST_DELAY_SECONDS")
    image_processing_timeout: int = Field(default=30, env="IMAGE_PROCESSING_TIMEOUT")
    
    # Monitoring
    cloudwatch_log_group: str = Field(default="real-estate-pipeline", env="CLOUDWATCH_LOG_GROUP")
    enable_metrics: bool = Field(default=True, env="ENABLE_METRICS")
    
    class Config:
        env_file = ".env"
        case_sensitive = False


# Global settings instance
settings = Settings()
