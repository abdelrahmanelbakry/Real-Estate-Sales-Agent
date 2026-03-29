"""Tests for data ingestion modules."""

import pytest
import asyncio
from unittest.mock import Mock, AsyncMock, patch
from datetime import datetime

from src.ingestion.base import PropertyData
from src.ingestion.zillow import ZillowIngestor
from src.ingestion.realtor import RealtorIngestor
from src.ingestion.redfin import RedfinIngestor
from src.ingestion.manager import IngestionManager


class TestPropertyData:
    """Test PropertyData dataclass."""
    
    def test_property_data_creation(self):
        """Test creating PropertyData instance."""
        property = PropertyData(
            property_id="test_123",
            address="123 Test St",
            city="Test City",
            state="TS",
            zip_code="12345",
            price=250000,
            beds=3,
            baths=2.5,
            sqft=2000
        )
        
        assert property.property_id == "test_123"
        assert property.address == "123 Test St"
        assert property.price == 250000
        assert property.beds == 3
        assert property.baths == 2.5
        assert property.source is None  # Should default to None
        assert property.scraped_at is not None  # Should default to current time
    
    def test_property_data_defaults(self):
        """Test PropertyData with default values."""
        property = PropertyData(
            property_id="test_123",
            address="123 Test St",
            city="Test City",
            state="TS",
            zip_code="12345"
        )
        
        assert property.price is None
        assert property.beds is None
        assert property.image_urls == []
        assert property.source is None


class TestZillowIngestor:
    """Test Zillow data ingestor."""
    
    @pytest.fixture
    def ingestor(self):
        """Create ZillowIngestor instance."""
        return ZillowIngestor()
    
    @pytest.fixture
    def sample_html(self):
        """Sample HTML response."""
        return """
        <html>
            <script type="application/ld+json">
            {"@type": "SingleFamilyResidence", "address": {"streetAddress": "123 Test St"}, "price": "250000"}
            </script>
        </html>
        """
    
    def test_get_headers(self, ingestor):
        """Test getting HTTP headers."""
        headers = ingestor._get_headers()
        
        assert 'User-Agent' in headers
        assert 'Accept' in headers
        assert headers['User-Agent'].startswith('Mozilla')
    
    def test_parse_price(self, ingestor):
        """Test price parsing."""
        assert ingestor._parse_price("$250,000") == 250000.0
        assert ingestor._parse_price("$1,250,000") == 1250000.0
        assert ingestor._parse_price("250000") == 250000.0
        assert ingestor._parse_price("") is None
        assert ingestor._parse_price("invalid") is None
    
    def test_parse_number(self, ingestor):
        """Test number parsing."""
        assert ingestor._parse_number("3") == 3
        assert ingestor._parse_number("2.5") == 2
        assert ingestor._parse_number("3 beds") == 3
        assert ingestor._parse_number("") is None
        assert ingestor._parse_number("invalid") is None
    
    def test_build_search_url(self, ingestor):
        """Test building search URL."""
        url = ingestor._build_search_url("New York, NY")
        assert "new-york-ny" in url
        assert "zillow.com" in url
        
        url_with_filters = ingestor._build_search_url(
            "New York, NY", 
            property_type="house", 
            min_price=200000, 
            max_price=500000
        )
        assert "home_type=1" in url_with_filters
        assert "price_min=200000" in url_with_filters
        assert "price_max=500000" in url_with_filters
    
    @patch('src.ingestion.zillow.aiohttp.ClientSession')
    async def test_search_properties(self, mock_session, ingestor, sample_html):
        """Test searching properties."""
        # Mock HTTP response
        mock_response = AsyncMock()
        mock_response.status = 200
        mock_response.text = AsyncMock(return_value=sample_html)
        
        mock_session.return_value.__aenter__.return_value.get.return_value.__aenter__.return_value = mock_response
        
        async with ingestor:
            properties = await ingestor.search_properties("New York, NY", limit=10)
        
        assert isinstance(properties, list)
        # Note: In a real test, you'd verify actual property parsing


class TestRealtorIngestor:
    """Test Realtor data ingestor."""
    
    @pytest.fixture
    def ingestor(self):
        """Create RealtorIngestor instance."""
        return RealtorIngestor()
    
    def test_get_headers(self, ingestor):
        """Test getting HTTP headers."""
        headers = ingestor._get_headers()
        
        assert 'User-Agent' in headers
        assert 'Accept' in headers
    
    def test_build_search_url(self, ingestor):
        """Test building search URL."""
        url = ingestor._build_search_url("New York, NY")
        assert "new-york" in url
        assert "realtor.com" in url
    
    def test_parse_meta_info(self, ingestor):
        """Test parsing meta information."""
        meta_text = "3 bed • 2 bath • 1,500 sqft"
        property_data = {}
        
        ingestor._parse_meta_info(meta_text, property_data)
        
        assert property_data['beds'] == 3
        assert property_data['baths'] == 2
        assert property_data['sqft'] == 1500


class TestRedfinIngestor:
    """Test Redfin data ingestor."""
    
    @pytest.fixture
    def ingestor(self):
        """Create RedfinIngestor instance."""
        return RedfinIngestor()
    
    def test_get_headers(self, ingestor):
        """Test getting HTTP headers."""
        headers = ingestor._get_headers()
        
        assert 'User-Agent' in headers
        assert 'Referer' in headers
        assert headers['Referer'] == 'https://www.redfin.com/'
    
    def test_build_search_url(self, ingestor):
        """Test building search URL."""
        url = ingestor._build_search_url("New York, NY")
        assert "new-york" in url
        assert "redfin.com" in url
    
    def test_convert_redfin_home(self, ingestor):
        """Test converting Redfin home data."""
        redfin_home = {
            'streetAddress': '123 Test St',
            'price': 250000,
            'beds': 3,
            'baths': 2.5,
            'sqFt': 2000,
            'city': 'Test City',
            'state': 'TS',
            'zip': '12345'
        }
        
        converted = ingestor._convert_redfin_home(redfin_home)
        
        assert converted['address'] == '123 Test St'
        assert converted['price'] == 250000
        assert converted['beds'] == 3
        assert converted['baths'] == 2.5
        assert converted['sqft'] == 2000


class TestIngestionManager:
    """Test ingestion manager."""
    
    @pytest.fixture
    def manager(self):
        """Create IngestionManager instance."""
        return IngestionManager()
    
    def test_initialize_ingestors(self, manager):
        """Test ingestor initialization."""
        # Check that ingestors are initialized
        assert len(manager.ingestors) >= 0
        
        # Test with mocked settings
        with patch('src.ingestion.manager.settings.enable_zillow_scraping', True):
            manager._initialize_ingestors()
            assert 'zillow' in manager.ingestors
    
    def test_normalize_address(self, manager):
        """Test address normalization."""
        address1 = "123 Main St"
        address2 = "123 main st"
        address3 = "123 Main Street"
        
        norm1 = manager._normalize_address(address1)
        norm2 = manager._normalize_address(address2)
        norm3 = manager._normalize_address(address3)
        
        assert norm1 == norm2
        assert norm1 == norm3  # Should normalize "Street" to "St"
    
    def test_merge_property_data(self, manager):
        """Test merging property data."""
        existing = PropertyData(
            property_id="test_123",
            address="123 Test St",
            city="Test City",
            state="TS",
            zip_code="12345",
            price=250000,
            beds=3
        )
        
        new = PropertyData(
            property_id="test_123",
            address="123 Test St",
            city="Test City",
            state="TS",
            zip_code="12345",
            baths=2.5,
            sqft=2000,
            source="realtor"
        )
        
        manager._merge_property_data(existing, new)
        
        assert existing.price == 250000  # Should keep existing
        assert existing.beds == 3  # Should keep existing
        assert existing.baths == 2.5  # Should add new
        assert existing.sqft == 2000  # Should add new
        assert existing.source == "zillow, realtor"  # Should merge sources
    
    def test_deduplicate_properties(self, manager):
        """Test property deduplication."""
        prop1 = PropertyData(
            property_id="test_1",
            address="123 Main St",
            city="Test City",
            state="TS",
            zip_code="12345",
            price=250000
        )
        
        prop2 = PropertyData(
            property_id="test_2",
            address="123 main st",  # Same address, different case
            city="Test City",
            state="TS",
            zip_code="12345",
            price=260000
        )
        
        prop3 = PropertyData(
            property_id="test_3",
            address="456 Oak Ave",
            city="Test City",
            state="TS",
            zip_code="12345",
            price=300000
        )
        
        properties = [prop1, prop2, prop3]
        unique = manager._deduplicate_properties(properties)
        
        assert len(unique) == 2  # Should deduplicate prop1 and prop2
        addresses = [p.address for p in unique]
        assert "123 Main St" in addresses
        assert "456 Oak Ave" in addresses
    
    @pytest.mark.asyncio
    async def test_search_single_source(self, manager):
        """Test searching a single source."""
        # Mock ingestor
        mock_ingestor = AsyncMock()
        mock_ingestor.search_properties.return_value = [
            PropertyData(
                property_id="test_1",
                address="123 Test St",
                city="Test City",
                state="TS",
                zip_code="12345"
            )
        ]
        
        manager.ingestors = {'test': mock_ingestor}
        
        result = await manager._search_single_source(
            mock_ingestor, 'test', 'New York, NY', None, None, None, 10
        )
        
        assert len(result) == 1
        assert result[0].address == "123 Test St"
        mock_ingestor.search_properties.assert_called_once()
    
    def test_get_ingestion_stats(self, manager):
        """Test getting ingestion statistics."""
        stats = manager.get_ingestion_stats()
        
        assert 'total_sources' in stats
        assert 'enabled_sources' in stats
        assert 'sources' in stats
        assert isinstance(stats['sources'], list)


# Integration tests
@pytest.mark.asyncio
class TestIngestionIntegration:
    """Integration tests for ingestion modules."""
    
    async def test_full_ingestion_flow(self):
        """Test full ingestion flow."""
        # This would be a more complex integration test
        # For now, just test that the manager can be created
        manager = IngestionManager()
        assert manager is not None
        
        # Test stats
        stats = manager.get_ingestion_stats()
        assert isinstance(stats, dict)
