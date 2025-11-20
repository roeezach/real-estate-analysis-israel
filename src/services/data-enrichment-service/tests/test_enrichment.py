"""
Unit tests for data enrichment service
"""
import pytest
from enrichers.normalizer import ListingNormalizer
from enrichers.geocoder import GeocodingService


def test_price_extraction():
    """Test price extraction from various formats"""
    normalizer = ListingNormalizer()
    
    assert normalizer._extract_price("2,500,000 ₪") == 2500000.0
    assert normalizer._extract_price("1,200,000") == 1200000.0
    assert normalizer._extract_price("N/A") == 0.0


def test_city_extraction():
    """Test city extraction from location strings"""
    normalizer = ListingNormalizer()
    
    assert "Tel Aviv" in normalizer._extract_city("Tel Aviv, Center")
    assert "Jerusalem" in normalizer._extract_city("Old City, Jerusalem")


def test_normalize_listing():
    """Test full normalization"""
    normalizer = ListingNormalizer()
    
    raw_listing = {
        "source": "Yad2",
        "data": {
            "url": "https://yad2.co.il/item/123",
            "title": "Beautiful Apartment",
            "price": "2,500,000 ₪",
            "location": "Tel Aviv, Center"
        }
    }
    
    result = normalizer.normalize(raw_listing)
    
    assert result["source"] == "Yad2"
    assert result["price_ils"] == 2500000.0
    assert result["city"] == "Tel Aviv"
    assert result["title"] == "Beautiful Apartment"


def test_geocoding_service():
    """Test geocoding initialization"""
    geocoder = GeocodingService()
    assert geocoder.geolocator is not None


def test_add_coordinates_no_address():
    """Test geocoding with missing address"""
    geocoder = GeocodingService()
    
    listing = {"city": "", "address": ""}
    result = geocoder.add_coordinates(listing)
    
    assert "coordinates" in result
    assert result["coordinates"]["lat"] is None
