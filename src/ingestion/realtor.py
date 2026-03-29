"""Realtor.com data ingestion module."""

import asyncio
import logging
from typing import Dict, List, Optional
from urllib.parse import urljoin, quote
import re
import json
from bs4 import BeautifulSoup

from .base import BaseDataIngestor, PropertyData

logger = logging.getLogger(__name__)


class RealtorIngestor(BaseDataIngestor):
    """Realtor.com real estate data ingestion."""
    
    BASE_URL = "https://www.realtor.com"
    API_BASE = "https://api.realtor.com"
    
    def _get_headers(self) -> Dict[str, str]:
        """Get Realtor.com-specific headers."""
        headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36',
            'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8',
            'Accept-Language': 'en-US,en;q=0.5',
            'Accept-Encoding': 'gzip, deflate, br',
            'Connection': 'keep-alive',
            'Upgrade-Insecure-Requests': '1',
        }
        
        # Add API key if available
        if self.settings.realtor_api_key:
            headers['Authorization'] = f'Bearer {self.settings.realtor_api_key}'
        
        return headers
    
    async def search_properties(
        self, 
        location: str, 
        property_type: Optional[str] = None,
        min_price: Optional[float] = None,
        max_price: Optional[float] = None,
        limit: int = 100
    ) -> List[PropertyData]:
        """Search for properties on Realtor.com."""
        properties = []
        
        # Try API first if key is available
        if self.settings.realtor_api_key:
            properties = await self._search_via_api(location, property_type, min_price, max_price, limit)
        
        # Fallback to web scraping
        if not properties:
            properties = await self._search_via_web(location, property_type, min_price, max_price, limit)
        
        return properties
    
    async def _search_via_api(
        self, 
        location: str, 
        property_type: Optional[str] = None,
        min_price: Optional[float] = None,
        max_price: Optional[float] = None,
        limit: int = 100
    ) -> List[PropertyData]:
        """Search using Realtor.com API."""
        properties = []
        
        try:
            # Build API request
            api_url = f"{self.API_BASE}/api/v1/properties/search"
            params = {
                'location': location,
                'limit': min(limit, 50)  # API limit
            }
            
            if property_type:
                params['property_type'] = property_type
            
            if min_price:
                params['price_min'] = min_price
            
            if max_price:
                params['price_max'] = max_price
            
            async with self.session.get(api_url, params=params) as response:
                if response.status != 200:
                    logger.error(f"Realtor API error: {response.status}")
                    return properties
                
                data = await response.json()
                
                for prop_data in data.get('properties', []):
                    property_obj = self._parse_api_property_data(prop_data)
                    if property_obj:
                        properties.append(property_obj)
                
                await self._rate_limit()
                
        except Exception as e:
            logger.error(f"Error searching Realtor API: {str(e)}")
        
        return properties
    
    async def _search_via_web(
        self, 
        location: str, 
        property_type: Optional[str] = None,
        min_price: Optional[float] = None,
        max_price: Optional[float] = None,
        limit: int = 100
    ) -> List[PropertyData]:
        """Search using web scraping."""
        properties = []
        
        try:
            search_url = self._build_search_url(location, property_type, min_price, max_price)
            
            async with self.session.get(search_url) as response:
                if response.status != 200:
                    logger.error(f"Failed to fetch Realtor search results: {response.status}")
                    return properties
                
                html = await response.text()
                soup = BeautifulSoup(html, 'html.parser')
                
                # Extract property data
                property_data = self._extract_property_data(soup)
                
                for prop_data in property_data[:limit]:
                    property_obj = self._parse_web_property_data(prop_data, location)
                    if property_obj:
                        properties.append(property_obj)
                
                await self._rate_limit()
                
        except Exception as e:
            logger.error(f"Error searching Realtor web: {str(e)}")
        
        return properties
    
    async def get_property_details(self, property_id: str) -> Optional[PropertyData]:
        """Get detailed information for a specific Realtor property."""
        try:
            # Try API first
            if self.settings.realtor_api_key:
                property_obj = await self._get_details_via_api(property_id)
                if property_obj:
                    return property_obj
            
            # Fallback to web scraping
            return await self._get_details_via_web(property_id)
            
        except Exception as e:
            logger.error(f"Error getting Realtor property details: {str(e)}")
            return None
    
    async def _get_details_via_api(self, property_id: str) -> Optional[PropertyData]:
        """Get property details via API."""
        try:
            api_url = f"{self.API_BASE}/api/v1/properties/{property_id}"
            
            async with self.session.get(api_url) as response:
                if response.status != 200:
                    return None
                
                data = await response.json()
                return self._parse_api_property_data(data)
                
        except Exception as e:
            logger.error(f"Error getting API property details: {str(e)}")
            return None
    
    async def _get_details_via_web(self, property_id: str) -> Optional[PropertyData]:
        """Get property details via web scraping."""
        try:
            property_url = f"{self.BASE_URL}/realestateandhomes/detail/{property_id}"
            
            async with self.session.get(property_url) as response:
                if response.status != 200:
                    return None
                
                html = await response.text()
                soup = BeautifulSoup(html, 'html.parser')
                
                property_data = self._extract_detailed_property_data(soup)
                if property_data:
                    return self._parse_web_property_data(property_data)
                
        except Exception as e:
            logger.error(f"Error getting web property details: {str(e)}")
            return None
    
    def _build_search_url(
        self, 
        location: str, 
        property_type: Optional[str] = None,
        min_price: Optional[float] = None,
        max_price: Optional[float] = None
    ) -> str:
        """Build Realtor.com search URL."""
        encoded_location = quote(location.replace(' ', '-').replace(',', ''))
        url = f"{self.BASE_URL}/realestateandhomes/search/{encoded_location}"
        
        params = []
        
        if property_type:
            type_map = {
                'house': 'single-family',
                'apartment': 'apartment',
                'condo': 'condo',
                'townhouse': 'townhouse'
            }
            if property_type.lower() in type_map:
                params.append(f"type={type_map[property_type.lower()]}")
        
        if min_price:
            params.append(f"price_min={int(min_price)}")
        
        if max_price:
            params.append(f"price_max={int(max_price)}")
        
        if params:
            url += "?" + "&".join(params)
        
        return url
    
    def _extract_property_data(self, soup: BeautifulSoup) -> List[Dict]:
        """Extract property data from Realtor.com page."""
        properties = []
        
        # Look for JSON-LD structured data
        script_tags = soup.find_all('script', type='application/ld+json')
        
        for script in script_tags:
            try:
                data = json.loads(script.string)
                
                if isinstance(data, list):
                    for item in data:
                        if item.get('@type') in ['ListItem', 'SingleFamilyResidence']:
                            properties.append(item)
                elif isinstance(data, dict) and data.get('@type') in ['SingleFamilyResidence', 'ApartmentComplex']:
                    properties.append(data)
                    
            except (json.JSONDecodeError, AttributeError):
                continue
        
        # Fallback to HTML parsing
        if not properties:
            properties = self._parse_html_properties(soup)
        
        return properties
    
    def _parse_html_properties(self, soup: BeautifulSoup) -> List[Dict]:
        """Parse properties from HTML structure."""
        properties = []
        
        # Look for property cards
        property_cards = soup.find_all('div', {'data-testid': 'property-card'})
        
        for card in property_cards:
            try:
                property_data = {}
                
                # Extract price
                price_elem = card.find('div', {'data-testid': 'card-price'})
                if price_elem:
                    price_text = price_elem.get_text(strip=True)
                    property_data['price'] = self._parse_price(price_text)
                
                # Extract address
                address_elem = card.find('div', {'data-testid': 'card-address'})
                if address_elem:
                    property_data['address'] = address_elem.get_text(strip=True)
                
                # Extract beds/baths/sqft
                meta_elem = card.find('div', {'data-testid': 'card-meta'})
                if meta_elem:
                    meta_text = meta_elem.get_text(strip=True)
                    self._parse_meta_info(meta_text, property_data)
                
                # Extract image
                img_elem = card.find('img')
                if img_elem:
                    property_data['image'] = img_elem.get('src') or img_elem.get('data-src')
                
                # Extract URL
                link_elem = card.find('a')
                if link_elem:
                    property_data['url'] = urljoin(self.BASE_URL, link_elem.get('href', ''))
                
                properties.append(property_data)
                
            except Exception as e:
                logger.error(f"Error parsing Realtor property card: {str(e)}")
                continue
        
        return properties
    
    def _parse_meta_info(self, meta_text: str, property_data: Dict):
        """Parse meta information (beds, baths, sqft)."""
        # Example format: "3 bed • 2 bath • 1,500 sqft"
        parts = meta_text.split('•')
        
        for part in parts:
            part = part.strip().lower()
            if 'bed' in part:
                property_data['beds'] = self._parse_number(part)
            elif 'bath' in part:
                property_data['baths'] = self._parse_number(part)
            elif 'sqft' in part:
                property_data['sqft'] = self._parse_number(part)
    
    def _extract_detailed_property_data(self, soup: BeautifulSoup) -> Optional[Dict]:
        """Extract detailed property information."""
        try:
            property_data = {}
            
            # Extract structured data
            script_tags = soup.find_all('script', type='application/ld+json')
            for script in script_tags:
                try:
                    data = json.loads(script.string)
                    if isinstance(data, dict) and data.get('@type') in ['SingleFamilyResidence', 'ApartmentComplex']:
                        property_data.update(data)
                        break
                except json.JSONDecodeError:
                    continue
            
            # Extract additional details
            details_section = soup.find('div', {'data-testid': 'property-details'})
            if details_section:
                self._parse_details_section(details_section, property_data)
            
            # Extract images
            images = []
            gallery = soup.find('div', {'data-testid': 'photo-gallery'})
            if gallery:
                img_elements = gallery.find_all('img')
                for img in img_elements:
                    src = img.get('src') or img.get('data-src')
                    if src:
                        images.append(src)
            
            property_data['images'] = images
            
            return property_data
            
        except Exception as e:
            logger.error(f"Error extracting detailed Realtor property data: {str(e)}")
            return None
    
    def _parse_details_section(self, section, property_data: Dict):
        """Parse details section of property page."""
        try:
            detail_items = section.find_all('div', class_='property-detail-item')
            
            for item in detail_items:
                label = item.find('span', class_='detail-label')
                value = item.find('span', class_='detail-value')
                
                if label and value:
                    label_text = label.get_text(strip=True).lower()
                    value_text = value.get_text(strip=True)
                    
                    if 'year built' in label_text:
                        property_data['year_built'] = self._parse_number(value_text)
                    elif 'lot size' in label_text:
                        property_data['lot_size'] = self._parse_number(value_text)
                    elif 'property type' in label_text:
                        property_data['property_type'] = value_text
                        
        except Exception as e:
            logger.error(f"Error parsing details section: {str(e)}")
    
    def _parse_api_property_data(self, data: Dict) -> Optional[PropertyData]:
        """Parse API response data into PropertyData object."""
        try:
            address = data.get('address', {}).get('full', '')
            if not address:
                return None
            
            property_id = data.get('property_id', '') or self._generate_property_id(address, 'realtor')
            
            return PropertyData(
                property_id=property_id,
                address=address,
                city=data.get('address', {}).get('city', ''),
                state=data.get('address', {}).get('state', ''),
                zip_code=data.get('address', {}).get('postal_code', ''),
                price=data.get('price'),
                beds=data.get('beds'),
                baths=data.get('baths'),
                sqft=data.get('sqft'),
                lot_size=data.get('lot_size'),
                year_built=data.get('year_built'),
                property_type=data.get('property_type', ''),
                description=data.get('description', ''),
                image_urls=data.get('photos', []),
                source='realtor',
                listing_url=data.get('href', ''),
                latitude=data.get('location', {}).get('lat'),
                longitude=data.get('location', {}).get('lng')
            )
            
        except Exception as e:
            logger.error(f"Error parsing API property data: {str(e)}")
            return None
    
    def _parse_web_property_data(self, data: Dict, location: str = "") -> Optional[PropertyData]:
        """Parse web-scraped data into PropertyData object."""
        try:
            address = data.get('address', '')
            if not address:
                return None
            
            property_id = self._generate_property_id(address, 'realtor')
            
            return PropertyData(
                property_id=property_id,
                address=address,
                city=data.get('address', {}).get('addressLocality', ''),
                state=data.get('address', {}).get('addressRegion', ''),
                zip_code=data.get('address', {}).get('postalCode', ''),
                price=self._parse_price(data.get('price', data.get('offers', {}).get('price', '0'))),
                beds=self._parse_number(data.get('numberOfRooms', data.get('beds', '0'))),
                baths=self._parse_number(data.get('numberOfBathrooms', data.get('baths', '0'))),
                sqft=self._parse_number(data.get('floorSize', {}).get('value', data.get('sqft', '0'))),
                lot_size=self._parse_number(data.get('lotSize', {}).get('value', data.get('lot_size', '0'))),
                year_built=self._parse_number(data.get('yearBuilt', data.get('year_built', '0'))),
                property_type=data.get('typeOfProperty', data.get('property_type', '')),
                description=data.get('description', ''),
                image_urls=data.get('images', [data.get('image')] if data.get('image') else []),
                source='realtor',
                listing_url=data.get('url', ''),
                latitude=float(data.get('geo', {}).get('latitude', 0)) if data.get('geo', {}).get('latitude') else None,
                longitude=float(data.get('geo', {}).get('longitude', 0)) if data.get('geo', {}).get('longitude') else None
            )
            
        except Exception as e:
            logger.error(f"Error parsing web property data: {str(e)}")
            return None
    
    def _parse_price(self, price_str: str) -> Optional[float]:
        """Parse price string to float."""
        if not price_str:
            return None
        
        # Remove currency symbols and commas
        cleaned = re.sub(r'[$,]', '', price_str)
        
        # Extract numeric value
        match = re.search(r'[\d,]+\.?\d*', cleaned)
        if match:
            try:
                return float(match.group())
            except ValueError:
                pass
        
        return None
    
    def _parse_number(self, num_str: str) -> Optional[int]:
        """Parse number string to int."""
        if not num_str:
            return None
        
        # Remove non-numeric characters except decimal point
        cleaned = re.sub(r'[^\d.]', '', num_str)
        
        if cleaned:
            try:
                return int(float(cleaned))
            except ValueError:
                pass
        
        return None
