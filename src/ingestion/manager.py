"""Ingestion manager for coordinating multiple data sources."""

import asyncio
import logging
from typing import Dict, List, Optional, Set
from datetime import datetime
import json

from .base import BaseDataIngestor, PropertyData
from .zillow import ZillowIngestor
from .realtor import RealtorIngestor
from .redfin import RedfinIngestor
from ..config import settings

logger = logging.getLogger(__name__)


class IngestionManager:
    """Manages data ingestion from multiple real estate sources."""
    
    def __init__(self):
        self.ingestors: Dict[str, BaseDataIngestor] = {}
        self._initialize_ingestors()
    
    def _initialize_ingestors(self):
        """Initialize enabled data ingestors."""
        if settings.enable_zillow_scraping:
            self.ingestors['zillow'] = ZillowIngestor()
        
        if settings.enable_realtor_scraping:
            self.ingestors['realtor'] = RealtorIngestor()
        
        if settings.enable_redfin_scraping:
            self.ingestors['redfin'] = RedfinIngestor()
        
        logger.info(f"Initialized {len(self.ingestors)} ingestors: {list(self.ingestors.keys())}")
    
    async def search_all_sources(
        self, 
        location: str, 
        property_type: Optional[str] = None,
        min_price: Optional[float] = None,
        max_price: Optional[float] = None,
        limit_per_source: int = 50
    ) -> List[PropertyData]:
        """Search for properties across all enabled sources."""
        tasks = []
        
        for source_name, ingestor in self.ingestors.items():
            task = self._search_single_source(
                ingestor, source_name, location, property_type, min_price, max_price, limit_per_source
            )
            tasks.append(task)
        
        # Run all searches concurrently
        results = await asyncio.gather(*tasks, return_exceptions=True)
        
        # Collect and deduplicate properties
        all_properties = []
        for result in results:
            if isinstance(result, Exception):
                logger.error(f"Search failed: {str(result)}")
                continue
            all_properties.extend(result)
        
        # Deduplicate by address
        unique_properties = self._deduplicate_properties(all_properties)
        
        logger.info(f"Found {len(unique_properties)} unique properties from {len(self.ingestors)} sources")
        return unique_properties
    
    async def _search_single_source(
        self,
        ingestor: BaseDataIngestor,
        source_name: str,
        location: str,
        property_type: Optional[str],
        min_price: Optional[float],
        max_price: Optional[float],
        limit: int
    ) -> List[PropertyData]:
        """Search a single data source."""
        try:
            async with ingestor:
                properties = await ingestor.search_properties(
                    location=location,
                    property_type=property_type,
                    min_price=min_price,
                    max_price=max_price,
                    limit=limit
                )
                
                logger.info(f"Found {len(properties)} properties from {source_name}")
                return properties
                
        except Exception as e:
            logger.error(f"Error searching {source_name}: {str(e)}")
            return []
    
    async def get_property_details(self, property_id: str, source: str) -> Optional[PropertyData]:
        """Get detailed information for a specific property."""
        if source not in self.ingestors:
            logger.error(f"Unknown source: {source}")
            return None
        
        ingestor = self.ingestors[source]
        
        try:
            async with ingestor:
                property_data = await ingestor.get_property_details(property_id)
                
                if property_data:
                    # Download and store images
                    s3_urls = await ingestor._download_images(property_data)
                    property_data.image_urls = s3_urls
                    
                    # Save to S3
                    await self._save_property_data(property_data)
                
                return property_data
                
        except Exception as e:
            logger.error(f"Error getting property details from {source}: {str(e)}")
            return None
    
    def _deduplicate_properties(self, properties: List[PropertyData]) -> List[PropertyData]:
        """Remove duplicate properties based on address."""
        seen_addresses: Set[str] = set()
        unique_properties: List[PropertyData] = []
        
        for prop in properties:
            # Create normalized address key
            address_key = self._normalize_address(prop.address)
            
            if address_key not in seen_addresses:
                seen_addresses.add(address_key)
                unique_properties.append(prop)
            else:
                # Update existing property with additional data
                existing_prop = next(p for p in unique_properties if self._normalize_address(p.address) == address_key)
                self._merge_property_data(existing_prop, prop)
        
        return unique_properties
    
    def _normalize_address(self, address: str) -> str:
        """Normalize address for deduplication."""
        if not address:
            return ""
        
        # Convert to lowercase and remove extra whitespace
        normalized = " ".join(address.lower().split())
        
        # Remove common variations
        normalized = normalized.replace(' street', ' st')
        normalized = normalized.replace(' avenue', ' ave')
        normalized = normalized.replace(' boulevard', ' blvd')
        normalized = normalized.replace(' lane', ' ln')
        normalized = normalized.replace(' drive', ' dr')
        
        return normalized
    
    def _merge_property_data(self, existing: PropertyData, new: PropertyData):
        """Merge data from two property objects."""
        # Keep the most complete data
        if not existing.price and new.price:
            existing.price = new.price
        
        if not existing.beds and new.beds:
            existing.beds = new.beds
        
        if not existing.baths and new.baths:
            existing.baths = new.baths
        
        if not existing.sqft and new.sqft:
            existing.sqft = new.sqft
        
        if not existing.lot_size and new.lot_size:
            existing.lot_size = new.lot_size
        
        if not existing.year_built and new.year_built:
            existing.year_built = new.year_built
        
        if not existing.property_type and new.property_type:
            existing.property_type = new.property_type
        
        if not existing.description and new.description:
            existing.description = new.description
        
        # Combine image URLs
        existing.image_urls.extend([url for url in new.image_urls if url not in existing.image_urls])
        
        # Keep the most recent listing URL
        if new.listing_url and new.source != existing.source:
            existing.listing_url = new.listing_url
        
        # Add source to track where data came from
        if new.source and new.source not in existing.source:
            existing.source = f"{existing.source}, {new.source}"
    
    async def _save_property_data(self, property_data: PropertyData):
        """Save property data to S3."""
        try:
            # Convert to dictionary for JSON serialization
            data_dict = {
                'property_id': property_data.property_id,
                'address': property_data.address,
                'city': property_data.city,
                'state': property_data.state,
                'zip_code': property_data.zip_code,
                'price': property_data.price,
                'beds': property_data.beds,
                'baths': property_data.baths,
                'sqft': property_data.sqft,
                'lot_size': property_data.lot_size,
                'year_built': property_data.year_built,
                'property_type': property_data.property_type,
                'description': property_data.description,
                'image_urls': property_data.image_urls,
                'source': property_data.source,
                'listing_url': property_data.listing_url,
                'latitude': property_data.latitude,
                'longitude': property_data.longitude,
                'scraped_at': property_data.scraped_at.isoformat() if property_data.scraped_at else None
            }
            
            # Save to S3
            s3_key = f"{settings.s3_processed_data_prefix}properties/{property_data.property_id}.json"
            
            import boto3
            s3_client = boto3.client(
                's3',
                aws_access_key_id=settings.aws_access_key_id,
                aws_secret_access_key=settings.aws_secret_access_key,
                region_name=settings.aws_default_region
            )
            
            s3_client.put_object(
                Bucket=settings.s3_bucket_name,
                Key=s3_key,
                Body=json.dumps(data_dict, default=str),
                ContentType='application/json'
            )
            
            logger.info(f"Saved property data to S3: {s3_key}")
            
        except Exception as e:
            logger.error(f"Failed to save property data: {str(e)}")
    
    async def batch_ingest(
        self,
        locations: List[str],
        property_type: Optional[str] = None,
        min_price: Optional[float] = None,
        max_price: Optional[float] = None,
        limit_per_location: int = 50
    ) -> Dict[str, List[PropertyData]]:
        """Ingest properties from multiple locations."""
        results = {}
        
        for location in locations:
            logger.info(f"Starting ingestion for location: {location}")
            
            properties = await self.search_all_sources(
                location=location,
                property_type=property_type,
                min_price=min_price,
                max_price=max_price,
                limit_per_source=limit_per_location
            )
            
            results[location] = properties
            
            # Save batch results
            await self._save_batch_results(location, properties)
            
            # Add delay between locations to be respectful
            await asyncio.sleep(2)
        
        return results
    
    async def _save_batch_results(self, location: str, properties: List[PropertyData]):
        """Save batch ingestion results."""
        try:
            batch_data = {
                'location': location,
                'ingestion_time': datetime.utcnow().isoformat(),
                'property_count': len(properties),
                'properties': [
                    {
                        'property_id': prop.property_id,
                        'address': prop.address,
                        'price': prop.price,
                        'source': prop.source,
                        'scraped_at': prop.scraped_at.isoformat() if prop.scraped_at else None
                    }
                    for prop in properties
                ]
            }
            
            # Save to S3
            timestamp = datetime.utcnow().strftime('%Y%m%d_%H%M%S')
            s3_key = f"{settings.s3_processed_data_prefix}batches/{location}_{timestamp}.json"
            
            import boto3
            s3_client = boto3.client(
                's3',
                aws_access_key_id=settings.aws_access_key_id,
                aws_secret_access_key=settings.aws_secret_access_key,
                region_name=settings.aws_default_region
            )
            
            s3_client.put_object(
                Bucket=settings.s3_bucket_name,
                Key=s3_key,
                Body=json.dumps(batch_data, default=str),
                ContentType='application/json'
            )
            
            logger.info(f"Saved batch results to S3: {s3_key}")
            
        except Exception as e:
            logger.error(f"Failed to save batch results: {str(e)}")
    
    def get_ingestion_stats(self) -> Dict[str, int]:
        """Get statistics about available ingestors."""
        return {
            'total_sources': len(self.ingestors),
            'enabled_sources': len(self.ingestors),
            'sources': list(self.ingestors.keys())
        }
