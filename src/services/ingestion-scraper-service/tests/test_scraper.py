"""
Unit tests for scraper service
"""
import pytest
from unittest.mock import MagicMock, AsyncMock, patch
from scrapers.yad2_scraper import Yad2Scraper
from scrapers.madlan_scraper import MadlanScraper
from deduplication import DeduplicationService
from main import IngestionService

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


@pytest.mark.asyncio
async def test_extract_listing_error_handling():
    """Test error handling during extraction"""
    scraper = Yad2Scraper()
    mock_card = MagicMock()
    # Make query_selector raise an exception
    mock_card.query_selector = AsyncMock(side_effect=Exception("Element not found"))
    
    result = await scraper._extract_listing(mock_card)
    assert result is None


def test_deduplication_service():
    """Test deduplication logic with mocked Redis"""
    with patch('redis.Redis') as mock_redis_cls:
        mock_redis = mock_redis_cls.return_value
        service = DeduplicationService()
        
        # Test is_duplicate (false)
        mock_redis.exists.return_value = 0
        assert service.is_duplicate("http://example.com/1") is False
        mock_redis.exists.assert_called_with("listing:seen:http://example.com/1")
        
        # Test is_duplicate (true)
        mock_redis.exists.return_value = 1
        assert service.is_duplicate("http://example.com/2") is True
        
        # Test mark_seen
        service.mark_seen("http://example.com/1")
        mock_redis.setex.assert_called_with(
            "listing:seen:http://example.com/1",
            service.ttl_seconds,
            1
        )


@pytest.mark.asyncio
async def test_kafka_producer_integration():
    """Test Kafka producer integration"""
    with patch('kafka.KafkaProducer') as mock_producer_cls:
        mock_producer = mock_producer_cls.return_value
        
        # Mock Redis to avoid connection errors
        with patch('redis.Redis'):
            service = IngestionService()
            
            test_listing = {
                "url": "http://example.com/1",
                "title": "Test Listing",
                "price": "1000000"
            }
            
            await service.publish_listing(test_listing)
            
            # Verify producer called
            mock_producer.send.assert_called_once()
            args = mock_producer.send.call_args
            assert args[0][0] == "listings.raw"
            assert args[0][1]["url"] == "http://example.com/1"
