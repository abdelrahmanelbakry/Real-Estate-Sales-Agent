"""API endpoints for real estate valuation and sales assistance."""

from .main import app
from .routes import property, valuation, sales, analysis

__all__ = ['app']
