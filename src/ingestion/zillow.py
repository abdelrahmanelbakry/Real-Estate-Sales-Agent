"""Zillow data ingestion module."""

import asyncio
import logging
from typing import Dict, List, Optional
from urllib.parse import urljoin, quote
import re
from bs4 import BeautifulSoup

from .base import BaseDataIngestor, PropertyData

logger = logging.getLogger(__name__)


class ZillowIngestor(BaseDataIngestor):
    """Zillow real estate data ingestion."""
    
    BASE_URL = "https://www.zillow.com"
    
    def _get_headers(self) -> Dict[str, str]:
        """Get Zillow-specific headers."""
        return {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36',
            'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8',
            'Accept-Language': 'en-US,en;q=0.5',
            'Accept-Encoding': 'gzip, deflate, br',
            'Connection': 'keep-alive',
            'Upgrade-Insecure-Requests': '1',
        }
    
    async def search_properties(
        self, 
        location: str, 
        property_type: Optional[str] = None,
        min_price: Optional[float] = None,
        max_price: Optional[float] = None,
        limit: int = 100
    ) -> List[PropertyData]:
        """Search for properties on Zillow."""
        properties = []
        
        # Build search URL
        search_url = self._build_search_url(location, property_type, min_price, max_price)
        
        try:
            async with self.session.get(search_url) as response:
                if response.status != 200:
                    logger.error(f"Failed to fetch Zillow search results: {response.status}")
                    return properties
                
                html = await response.text()
                soup = BeautifulSoup(html, 'html.parser')
                
                # Extract property data from script tags
                property_data = self._extract_property_data(soup)
                
                for prop_data in property_data[:limit]:
                    property_obj = self._parse_property_data(prop_data, location)
                    if property_obj:
                        properties.append(property_obj)
                
                await self._rate_limit()
                
        except Exception as e:
            logger.error(f"Error searching Zillow properties: {str(e)}")
        
        return properties
    
    async def get_property_details(self, property_id: str) -> Optional[PropertyData]:
        """Get detailed information for a specific Zillow property."""
        try:
            property_url = f"{self.BASE_URL}/homedetails/{property_id}_zpid"
            
            async with self.session.get(property_url) as response:
                if response.status != 200:
                    logger.error(f"Failed to fetch Zillow property details: {response.status}")
                    return None
                
                html = await response.text()
                soup = BeautifulSoup(html, 'html.parser')
                
                # Extract detailed property information
                property_data = self._extract_detailed_property_data(soup)
                
                if property_data:
                    return self._parse_property_data(property_data)
                
                await self._rate_limit()
                
        except Exception as e:
            logger.error(f"Error getting Zillow property details: {str(e)}")
        
        return None
    
    def _build_search_url(
        self, 
        location: str, 
        property_type: Optional[str] = None,
        min_price: Optional[float] = None,
        max_price: Optional[float] = None
    ) -> str:
        """Build Zillow search URL."""
        encoded_location = quote(location)
        url = f"{self.BASE_URL}/homes/{encoded_location}_rb/"
        
        params = []
        
        if property_type:
            type_map = {
                'house': '1',
                'apartment': '2', 
                'condo': '3',
                'townhouse': '4'
            }
            if property_type.lower() in type_map:
                params.append(f"home_type={type_map[property_type.lower()]}")
        
        if min_price:
            params.append(f"price_min={int(min_price)}")
        
        if max_price:
            params.append(f"price_max={int(max_price)}")
        
        if params:
            url += "?" + "&".join(params)
        
        return url
    
    def _extract_property_data(self, soup: BeautifulSoup) -> List[Dict]:
        """Extract property data from Zillow page."""
        properties = []
        
        # Look for script tags containing property data
        script_tags = soup.find_all('script', type='application/ld+json')
        
        for script in script_tags:
            try:
                import json
                data = json.loads(script.string)
                
                if isinstance(data, list):
                    for item in data:
                        if item.get('@type') == 'ListItem':
                            properties.append(item)
                elif isinstance(data, dict) and data.get('@type') == 'RealEstateListing':
                    properties.append(data)
                    
            except (json.JSONDecodeError, AttributeError):
                continue
        
        # Fallback to HTML parsing if JSON data not found
        if not properties:
            properties = self._parse_html_properties(soup)
        
        return properties
    
    def _parse_html_properties(self, soup: BeautifulSoup) -> List[Dict]:
        """Parse properties from HTML structure."""
        properties = []
        
        # Look for property cards
        property_cards = soup.find_all('article', class_='property-card')
        
        for card in property_cards:
            try:
                property_data = {}
                
                # Extract basic information
                price_elem = card.find('span', class_='property-price')
                if price_elem:
                    price_text = price_elem.get_text(strip=True)
                    property_data['price'] = self._parse_price(price_text)
                
                address_elem = card.find('address')
                if address_elem:
                    property_data['address'] = address_elem.get_text(strip=True)
                
                beds_elem = card.find('span', class_='property-beds')
                if beds_elem:
                    property_data['beds'] = self._parse_number(beds_elem.get_text(strip=True))
                
                baths_elem = card.find('span', class_='property-baths')
                if baths_elem:
                    property_data['baths'] = self._parse_number(baths_elem.get_text(strip=True))
                
                sqft_elem = card.find('span', class_='property-sqft')
                if sqft_elem:
                    property_data['sqft'] = self._parse_number(sqft_elem.get_text(strip=True))
                
                # Extract image URL
                img_elem = card.find('img')
                if img_elem:
                    property_data['image'] = img_elem.get('src') or img_elem.get('data-src')
                
                # Extract listing URL
                link_elem = card.find('a')
                if link_elem:
                    property_data['url'] = urljoin(self.BASE_URL, link_elem.get('href', ''))
                
                properties.append(property_data)
                
            except Exception as e:
                logger.error(f"Error parsing property card: {str(e)}")
                continue
        
        return properties
    
    def _extract_detailed_property_data(self, soup: BeautifulSoup) -> Optional[Dict]:
        """Extract detailed property information from property page."""
        try:
            property_data = {}
            
            # Extract structured data
            script_tags = soup.find_all('script', type='application/ld+json')
            for script in script_tags:
                try:
                    import json
                    data = json.loads(script.string)
                    if isinstance(data, dict) and data.get('@type') == 'Residence':
                        property_data.update(data)
                        break
                except json.JSONDecodeError:
                    continue
            
            # Extract additional details from HTML
            details_section = soup.find('div', class_='home-details')
            if details_section:
                # Parse various property details
                fact_groups = details_section.find_all('div', class_='home-fact-group')
                for group in fact_groups:
                    self._parse_fact_group(group, property_data)
            
            # Extract images
            images = []
            gallery = soup.find('div', class_='media-stream')
            if gallery:
                img_elements = gallery.find_all('img')
                for img in img_elements:
                    src = img.get('src') or img.get('data-src')
                    if src:
                        images.append(src)
            
            property_data['images'] = images
            
            return property_data
            
        except Exception as e:
            logger.error(f"Error extracting detailed property data: {str(e)}")
            return None
    
    def _parse_fact_group(self, group, property_data: Dict):
        """Parse a fact group from property details."""
        try:
            label = group.find('span', class_='home-fact-label')
            value = group.find('span', class_='home-fact-value')
            
            if label and value:
                label_text = label.get_text(strip=True).lower()
                value_text = value.get_text(strip=True)
                
                if 'bedrooms' in label_text:
                    property_data['beds'] = self._parse_number(value_text)
                elif 'bathrooms' in label_text:
                    property_data['baths'] = self._parse_number(value_text)
                elif 'sqft' in label_text:
                    property_data['sqft'] = self._parse_number(value_text)
                elif 'year built' in label_text:
                    property_data['year_built'] = self._parse_number(value_text)
                elif 'lot' in label_text:
                    property_data['lot_size'] = self._parse_number(value_text)
                    
        except Exception as e:
            logger.error(f"Error parsing fact group: {str(e)}")
    
    def _parse_property_data(self, data: Dict, location: str = "") -> Optional[PropertyData]:
        """Parse property data into PropertyData object."""
        try:
            address = data.get('address', {}).get('streetAddress') or data.get('address', '')
            if not address:
                return None
            
            property_id = self._generate_property_id(address, 'zillow')
            
            return PropertyData(
                property_id=property_id,
                address=address,
                city=data.get('address', {}).get('addressLocality', ''),
                state=data.get('address', {}).get('addressRegion', ''),
                zip_code=data.get('address', {}).get('postalCode', ''),
                price=self._parse_price(data.get('offers', {}).get('price', data.get('price', '0'))),
                beds=self._parse_number(data.get('numberOfRooms', data.get('beds', '0'))),
                baths=self._parse_number(data.get('numberOfBathrooms', data.get('baths', '0'))),
                sqft=self._parse_number(data.get('floorSize', {}).get('value', data.get('sqft', '0'))),
                lot_size=self._parse_number(data.get('lotSize', {}).get('value', data.get('lot_size', '0'))),
                year_built=self._parse_number(data.get('yearBuilt', data.get('year_built', '0'))),
                property_type=data.get('typeOfProperty', data.get('property_type', '')),
                description=data.get('description', ''),
                image_urls=data.get('images', [data.get('image')] if data.get('image') else []),
                source='zillow',
                listing_url=data.get('url', ''),
                latitude=float(data.get('geo', {}).get('latitude', 0)) if data.get('geo', {}).get('latitude') else None,
                longitude=float(data.get('geo', {}).get('longitude', 0)) if data.get('geo', {}).get('longitude') else None
            )
            
        except Exception as e:
            logger.error(f"Error parsing property data: {str(e)}")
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
