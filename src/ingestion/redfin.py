"""Redfin data ingestion module."""

import asyncio
import logging
from typing import Dict, List, Optional
from urllib.parse import urljoin, quote
import re
import json
from bs4 import BeautifulSoup

from .base import BaseDataIngestor, PropertyData

logger = logging.getLogger(__name__)


class RedfinIngestor(BaseDataIngestor):
    """Redfin real estate data ingestion."""
    
    BASE_URL = "https://www.redfin.com"
    
    def _get_headers(self) -> Dict[str, str]:
        """Get Redfin-specific headers."""
        return {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36',
            'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8',
            'Accept-Language': 'en-US,en;q=0.5',
            'Accept-Encoding': 'gzip, deflate, br',
            'Connection': 'keep-alive',
            'Upgrade-Insecure-Requests': '1',
            'Referer': 'https://www.redfin.com/',
        }
    
    async def search_properties(
        self, 
        location: str, 
        property_type: Optional[str] = None,
        min_price: Optional[float] = None,
        max_price: Optional[float] = None,
        limit: int = 100
    ) -> List[PropertyData]:
        """Search for properties on Redfin."""
        properties = []
        
        try:
            search_url = self._build_search_url(location, property_type, min_price, max_price)
            
            async with self.session.get(search_url) as response:
                if response.status != 200:
                    logger.error(f"Failed to fetch Redfin search results: {response.status}")
                    return properties
                
                html = await response.text()
                soup = BeautifulSoup(html, 'html.parser')
                
                # Extract property data
                property_data = self._extract_property_data(soup)
                
                for prop_data in property_data[:limit]:
                    property_obj = self._parse_property_data(prop_data, location)
                    if property_obj:
                        properties.append(property_obj)
                
                await self._rate_limit()
                
        except Exception as e:
            logger.error(f"Error searching Redfin properties: {str(e)}")
        
        return properties
    
    async def get_property_details(self, property_id: str) -> Optional[PropertyData]:
        """Get detailed information for a specific Redfin property."""
        try:
            property_url = f"{self.BASE_URL}/property/{property_id}"
            
            async with self.session.get(property_url) as response:
                if response.status != 200:
                    logger.error(f"Failed to fetch Redfin property details: {response.status}")
                    return None
                
                html = await response.text()
                soup = BeautifulSoup(html, 'html.parser')
                
                # Extract detailed property information
                property_data = self._extract_detailed_property_data(soup)
                
                if property_data:
                    return self._parse_property_data(property_data)
                
                await self._rate_limit()
                
        except Exception as e:
            logger.error(f"Error getting Redfin property details: {str(e)}")
        
        return None
    
    def _build_search_url(
        self, 
        location: str, 
        property_type: Optional[str] = None,
        min_price: Optional[float] = None,
        max_price: Optional[float] = None
    ) -> str:
        """Build Redfin search URL."""
        # Format location for Redfin URL
        encoded_location = quote(location.replace(' ', '-').replace(',', ''))
        url = f"{self.BASE_URL}/city/{encoded_location}/filter/include=active"
        
        params = []
        
        if property_type:
            type_map = {
                'house': 'house',
                'apartment': 'apartment',
                'condo': 'condo',
                'townhouse': 'townhouse'
            }
            if property_type.lower() in type_map:
                params.append(f"property-type={type_map[property_type.lower()]}")
        
        if min_price:
            params.append(f"min-price={int(min_price)}")
        
        if max_price:
            params.append(f"max-price={int(max_price)}")
        
        if params:
            url += "?" + "&".join(params)
        
        return url
    
    def _extract_property_data(self, soup: BeautifulSoup) -> List[Dict]:
        """Extract property data from Redfin page."""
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
        
        # Look for Redfin's specific data structure
        redfin_data = self._extract_redfin_data(soup)
        if redfin_data:
            properties.extend(redfin_data)
        
        # Fallback to HTML parsing
        if not properties:
            properties = self._parse_html_properties(soup)
        
        return properties
    
    def _extract_redfin_data(self, soup: BeautifulSoup) -> List[Dict]:
        """Extract Redfin's specific data structure."""
        properties = []
        
        try:
            # Look for Redfin's data script
            script_tags = soup.find_all('script')
            for script in script_tags:
                if script.string and 'window.redfin' in script.string:
                    # Extract JSON data from JavaScript
                    import re
                    json_match = re.search(r'redfin\.data\s*=\s*({.*?});', script.string, re.DOTALL)
                    if json_match:
                        try:
                            data = json.loads(json_match.group(1))
                            
                            # Extract home listings
                            homes = data.get('homes', [])
                            for home in homes:
                                properties.append(self._convert_redfin_home(home))
                                
                        except json.JSONDecodeError:
                            continue
                            
        except Exception as e:
            logger.error(f"Error extracting Redfin data: {str(e)}")
        
        return properties
    
    def _convert_redfin_home(self, home: Dict) -> Dict:
        """Convert Redfin home data to standard format."""
        converted = {}
        
        # Basic information
        converted['address'] = home.get('streetAddress', '')
        converted['price'] = home.get('price', 0)
        converted['beds'] = home.get('beds', 0)
        converted['baths'] = home.get('baths', 0)
        converted['sqft'] = home.get('sqFt', 0)
        converted['lot_size'] = home.get('lotSize', 0)
        converted['year_built'] = home.get('yearBuilt', 0)
        converted['property_type'] = home.get('propertyType', '')
        
        # Location
        converted['city'] = home.get('city', '')
        converted['state'] = home.get('state', '')
        converted['zip_code'] = home.get('zip', '')
        converted['latitude'] = home.get('latitude')
        converted['longitude'] = home.get('longitude')
        
        # Images
        photos = home.get('photos', [])
        converted['images'] = [photo.get('url') for photo in photos if photo.get('url')]
        
        # URL
        property_id = home.get('propertyId', '')
        if property_id:
            converted['url'] = f"{self.BASE_URL}/property/{property_id}"
        
        # Description
        converted['description'] = home.get('description', '')
        
        return converted
    
    def _parse_html_properties(self, soup: BeautifulSoup) -> List[Dict]:
        """Parse properties from HTML structure."""
        properties = []
        
        # Look for home cards
        home_cards = soup.find_all('div', class_='HomeCard')
        
        for card in home_cards:
            try:
                property_data = {}
                
                # Extract price
                price_elem = card.find('span', class_='homecardV2Price')
                if price_elem:
                    price_text = price_elem.get_text(strip=True)
                    property_data['price'] = self._parse_price(price_text)
                
                # Extract address
                address_elem = card.find('div', class_='homecardV2Address')
                if address_elem:
                    property_data['address'] = address_elem.get_text(strip=True)
                
                # Extract beds/baths/sqft
                stats_elem = card.find('div', class_='homecardV2Stats')
                if stats_elem:
                    self._parse_stats(stats_elem.get_text(strip=True), property_data)
                
                # Extract image
                img_elem = card.find('img')
                if img_elem:
                    property_data['image'] = img_elem.get('src') or img_elem.get('data-src')
                
                # Extract URL
                link_elem = card.find('a')
                if link_elem:
                    href = link_elem.get('href', '')
                    if href:
                        property_data['url'] = urljoin(self.BASE_URL, href)
                
                properties.append(property_data)
                
            except Exception as e:
                logger.error(f"Error parsing Redfin home card: {str(e)}")
                continue
        
        return properties
    
    def _parse_stats(self, stats_text: str, property_data: Dict):
        """Parse stats information (beds, baths, sqft)."""
        # Example format: "3 bed • 2 bath • 1,500 sqft"
        parts = stats_text.split('•')
        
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
            
            # Extract Redfin's specific data
            redfin_data = self._extract_redfin_data(soup)
            if redfin_data:
                property_data.update(redfin_data[0] if redfin_data else {})
            
            # Extract additional details from HTML
            details_section = soup.find('div', class_='home-details')
            if details_section:
                self._parse_details_section(details_section, property_data)
            
            # Extract images
            if not property_data.get('images'):
                images = []
                gallery = soup.find('div', class_='photo-gallery')
                if gallery:
                    img_elements = gallery.find_all('img')
                    for img in img_elements:
                        src = img.get('src') or img.get('data-src')
                        if src:
                            images.append(src)
                
                property_data['images'] = images
            
            return property_data
            
        except Exception as e:
            logger.error(f"Error extracting detailed Redfin property data: {str(e)}")
            return None
    
    def _parse_details_section(self, section, property_data: Dict):
        """Parse details section of property page."""
        try:
            detail_rows = section.find_all('div', class_='detail-row')
            
            for row in detail_rows:
                label = row.find('div', class_='detail-label')
                value = row.find('div', class_='detail-value')
                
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
            logger.error(f"Error parsing Redfin details section: {str(e)}")
    
    def _parse_property_data(self, data: Dict, location: str = "") -> Optional[PropertyData]:
        """Parse property data into PropertyData object."""
        try:
            address = data.get('address', '')
            if not address:
                return None
            
            property_id = self._generate_property_id(address, 'redfin')
            
            return PropertyData(
                property_id=property_id,
                address=address,
                city=data.get('city', data.get('address', {}).get('addressLocality', '')),
                state=data.get('state', data.get('address', {}).get('addressRegion', '')),
                zip_code=data.get('zip_code', data.get('address', {}).get('postalCode', '')),
                price=self._parse_price(str(data.get('price', '0'))),
                beds=self._parse_number(str(data.get('beds', '0'))),
                baths=self._parse_number(str(data.get('baths', '0'))),
                sqft=self._parse_number(str(data.get('sqft', '0'))),
                lot_size=self._parse_number(str(data.get('lot_size', '0'))),
                year_built=self._parse_number(str(data.get('year_built', '0'))),
                property_type=data.get('property_type', ''),
                description=data.get('description', ''),
                image_urls=data.get('images', [data.get('image')] if data.get('image') else []),
                source='redfin',
                listing_url=data.get('url', ''),
                latitude=data.get('latitude'),
                longitude=data.get('longitude')
            )
            
        except Exception as e:
            logger.error(f"Error parsing Redfin property data: {str(e)}")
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
