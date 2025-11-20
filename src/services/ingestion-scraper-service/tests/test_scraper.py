"""
Unit tests for scraper service
"""
import pytest
from unittest.mock import MagicMock, AsyncMock, patch
from scrapers.yad2_scraper import Yad2Scraper
from scrapers.madlan_scraper import MadlanScraper


@pytest.mark.asyncio
async def test_yad2_scraper_initialization():
    """Test that Yad2Scraper initializes correctly"""
    scraper = Yad2Scraper()
    assert scraper.name == "Yad2"
    assert scraper.base_url == "https://www.yad2.co.il/realestate/forsale"


@pytest.mark.asyncio
async def test_madlan_scraper_initialization():
    """Test that MadlanScraper initializes correctly"""
    scraper = MadlanScraper()
    assert scraper.name == "Madlan"
    assert scraper.base_url == "https://www.madlan.co.il/listings"


@pytest.mark.asyncio
async def test_yad2_extract_listing():
    """Test listing extraction from Yad2 card"""
    scraper = Yad2Scraper()
    
    # Mock card element
    mock_card = MagicMock()
    
    # Mock sub-elements
    mock_title = AsyncMock()
    mock_title.inner_text = AsyncMock(return_value="Beautiful Apartment in Tel Aviv")
    
    mock_price = AsyncMock()
    mock_price.inner_text = AsyncMock(return_value="2,500,000 ₪")
    
    mock_location = AsyncMock()
    mock_location.inner_text = AsyncMock(return_value="Tel Aviv")
    
    mock_link = AsyncMock()
    mock_link.get_attribute = AsyncMock(return_value="/item/123456")
    
    mock_card.query_selector = AsyncMock(side_effect=lambda selector: {
        ".title": mock_title,
        ".price": mock_price,
        ".subtitle": mock_location,
        "a": mock_link
    }.get(selector))
    
    mock_card.inner_html = AsyncMock(return_value="<div>Mock HTML</div>")
    
    result = await scraper._extract_listing(mock_card)
    
    assert result is not None
    assert result["title"] == "Beautiful Apartment in Tel Aviv"
    assert result["price"] == "2,500,000 ₪"
    assert result["location"] == "Tel Aviv"
    assert "yad2.co.il" in result["url"]


def test_deduplication_service():
    """Test deduplication service"""
    from deduplication import DeduplicationService
    
    # This test would require Redis mock or test instance
    # For now, we'll just test initialization
    service = DeduplicationService()
    assert service.key_prefix == "listing:seen:"
    assert service.ttl_seconds > 0
