"""Base class for real estate data ingestion."""

import asyncio
import logging
from abc import ABC, abstractmethod
from typing import Dict, List, Optional, Any
from dataclasses import dataclass
from datetime import datetime
import aiohttp
import boto3
from botocore.exceptions import ClientError

from ..config import settings

logger = logging.getLogger(__name__)


@dataclass
class PropertyData:
    """Data structure for property information."""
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
    image_urls: List[str] = None
    source: Optional[str] = None
    listing_url: Optional[str] = None
    latitude: Optional[float] = None
    longitude: Optional[float] = None
    scraped_at: datetime = None
    
    def __post_init__(self):
        if self.image_urls is None:
            self.image_urls = []
        if self.scraped_at is None:
            self.scraped_at = datetime.utcnow()


class BaseDataIngestor(ABC):
    """Abstract base class for real estate data ingestion."""
    
    def __init__(self):
        self.session = None
        self.s3_client = None
        self.settings = settings
        self.request_delay = settings.request_delay_seconds
        
    async def __aenter__(self):
        """Async context manager entry."""
        self.session = aiohttp.ClientSession(
            timeout=aiohttp.ClientTimeout(total=30),
            headers=self._get_headers()
        )
        self.s3_client = boto3.client(
            's3',
            aws_access_key_id=settings.aws_access_key_id,
            aws_secret_access_key=settings.aws_secret_access_key,
            region_name=settings.aws_default_region
        )
        return self
    
    async def __aexit__(self, exc_type, exc_val, exc_tb):
        """Async context manager exit."""
        if self.session:
            await self.session.close()
    
    @abstractmethod
    def _get_headers(self) -> Dict[str, str]:
        """Get HTTP headers for requests."""
        pass
    
    @abstractmethod
    async def search_properties(
        self, 
        location: str, 
        property_type: Optional[str] = None,
        min_price: Optional[float] = None,
        max_price: Optional[float] = None,
        limit: int = 100
    ) -> List[PropertyData]:
        """Search for properties in a given location."""
        pass
    
    @abstractmethod
    async def get_property_details(self, property_id: str) -> Optional[PropertyData]:
        """Get detailed information for a specific property."""
        pass
    
    async def _download_images(self, property_data: PropertyData) -> List[str]:
        """Download property images and store in S3."""
        if not property_data.image_urls:
            return []
        
        s3_urls = []
        for i, image_url in enumerate(property_data.image_urls):
            try:
                async with self.session.get(image_url) as response:
                    if response.status == 200:
                        image_data = await response.read()
                        
                        # Generate S3 key
                        s3_key = f"{settings.s3_images_prefix}{property_data.property_id}/image_{i}.jpg"
                        
                        # Upload to S3
                        self.s3_client.put_object(
                            Bucket=settings.s3_bucket_name,
                            Key=s3_key,
                            Body=image_data,
                            ContentType='image/jpeg'
                        )
                        
                        s3_url = f"s3://{settings.s3_bucket_name}/{s3_key}"
                        s3_urls.append(s3_url)
                        
                        logger.info(f"Downloaded image for property {property_data.property_id}: {s3_url}")
                    
                    await asyncio.sleep(self.request_delay)
                    
            except Exception as e:
                logger.error(f"Failed to download image {image_url}: {str(e)}")
                continue
        
        return s3_urls
    
    async def _save_to_s3(self, data: Dict[str, Any], key: str) -> bool:
        """Save data to S3."""
        try:
            import json
            self.s3_client.put_object(
                Bucket=settings.s3_bucket_name,
                Key=key,
                Body=json.dumps(data, default=str),
                ContentType='application/json'
            )
            return True
        except ClientError as e:
            logger.error(f"Failed to save data to S3: {str(e)}")
            return False
    
    def _generate_property_id(self, address: str, source: str) -> str:
        """Generate unique property ID."""
        import hashlib
        normalized = f"{address.lower().strip()}_{source}"
        return hashlib.md5(normalized.encode()).hexdigest()
    
    async def _rate_limit(self):
        """Apply rate limiting."""
        await asyncio.sleep(self.request_delay)
