"""Data ingestion modules for real estate sources."""

from .base import BaseDataIngestor
from .zillow import ZillowIngestor
from .realtor import RealtorIngestor
from .redfin import RedfinIngestor
from .manager import IngestionManager

__all__ = [
    'BaseDataIngestor',
    'ZillowIngestor', 
    'RealtorIngestor',
    'RedfinIngestor',
    'IngestionManager'
]
