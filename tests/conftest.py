"""
Pytest configuration for RealEstateIntel tests
"""
import pytest
import asyncio
from typing import Generator


@pytest.fixture(scope="session")
def event_loop() -> Generator:
    """Create an event loop for async tests"""
    loop = asyncio.get_event_loop_policy().new_event_loop()
    yield loop
    loop.close()


@pytest.fixture
def sample_listing_data():
    """Sample listing data for tests"""
    return {
        "url": "https://www.yad2.co.il/item/123456",
        "data": {
            "title": "Beautiful 3BR Apartment in Tel Aviv",
            "price": "2,500,000 ₪",
            "location": "Rothschild 45, Tel Aviv",
            "rooms": "3",
            "size": "90"
        },
        "source": "Yad2",
        "scraped_at": "2024-01-01T00:00:00Z"
    }


@pytest.fixture
def sample_enriched_listing():
    """Sample enriched listing for tests"""
    return {
        "source": "Yad2",
        "url": "https://www.yad2.co.il/item/123456",
        "title": "Beautiful 3BR Apartment in Tel Aviv",
        "price_ils": 2500000,
        "address": "Rothschild 45, Tel Aviv",
        "city": "Tel Aviv",
        "coordinates": {"lat": 32.0661, "lon": 34.7748},
        "municipal_data": {
            "tax_zone": "A",
            "arnona_annual": 10000
        },
        "enriched_at": "2024-01-01T00:00:00Z"
    }


@pytest.fixture
def sample_valuation_request():
    """Sample valuation request for tests"""
    return {
        "price_ils": 2500000,
        "city": "Tel Aviv",
        "address": "Rothschild 45",
        "size_sqm": 90,
        "rooms": 3,
        "floor": 4,
        "year_built": 2015
    }


@pytest.fixture
def sample_valuation_response():
    """Sample valuation response for tests"""
    return {
        "current_value_ils": 2600000,
        "predicted_10y_value_ils": 3800000,
        "predicted_10y_increase_percent": 46.2,
        "estimated_monthly_rent_ils": 9500,
        "annual_rental_yield_percent": 4.38,
        "investment_score": "Good",
        "confidence_score": 0.85,
        "valuation_factors": {
            "city_trend_10y_percent": 45.0,
            "price_vs_fair_value": 96.2
        }
    }
