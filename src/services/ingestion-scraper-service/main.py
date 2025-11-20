"""
Enhanced Ingestion Service with Code Quality & Resilience
- Type hints for all functions
- Pydantic models for validation
- Structured logging (JSON)
- Health checks with dependency validation
- Error handling with retry logic
"""
import logging
import json
import asyncio
from typing import List, Dict, Any, Optional
from datetime import datetime
from pydantic import BaseModel, Field, validator
import os
from kafka import KafkaProducer
from kafka.errors import KafkaError

from scrapers.yad2_scraper import Yad2Scraper
from scrapers.madlan_scraper import MadlanScraper
from deduplication import DeduplicationService


# Configure structured logging (JSON format)
class JSONFormatter(logging.Formatter):
    def format(self, record: logging.LogRecord) -> str:
        log_data = {
            "timestamp": datetime.utcnow().isoformat(),
            "level": record.levelname,
            "service": "ingestion-scraper-service",
            "message": record.getMessage(),
            "module": record.module,
            "function": record.funcName,
        }
        if hasattr(record, 'correlation_id'):
            log_data['correlation_id'] = record.correlation_id
        return json.dumps(log_data)


logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)
handler = logging.StreamHandler()
handler.setFormatter(JSONFormatter())
logger.handlers = [handler]


# Pydantic models for data validation
class ListingData(BaseModel):
    """Validated listing data model"""
    url: str = Field(..., description="Listing URL")
    title: str = Field(..., min_length=1, max_length=500)
    price: Optional[str] = Field(None, description="Price string")
    location: Optional[str] = Field(None, description="Location string")
    source: str = Field(..., description="Source website (Yad2/Madlan)")
    scraped_at: str = Field(default_factory=lambda: datetime.utcnow().isoformat())
    
    @validator('url')
    def validate_url(cls, v: str) -> str:
        if not v.startswith('http'):
            raise ValueError('URL must start with http/https')
        return v


class HealthCheckResponse(BaseModel):
    """Health check response model"""
    status: str
    service: str
    timestamp: str
    dependencies: Dict[str, str]


class IngestionService:
    """
    Ingestion service for scraping real estate listings.
    
    Implements:
    - Structured logging
    - Health checks
    - Error handling with retries
    - Kafka producer with error recovery
    """
    
    def __init__(self) -> None:
        """Initialize ingestion service with all dependencies"""
        self.kafka_broker: str = os.getenv("KAFKA_BROKER", "localhost:9092")
        self.topic: str = "listings.raw"
        
        # Initialize dependencies with error handling
        try:
            self.producer = KafkaProducer(
                bootstrap_servers=self.kafka_broker,
                value_serializer=lambda v: json.dumps(v).encode('utf-8'),
                retries=3,
                max_in_flight_requests_per_connection=1
            )
            logger.info("Kafka producer initialized", extra={"broker": self.kafka_broker})
        except Exception as e:
            logger.error(f"Failed to initialize Kafka producer: {e}")
            self.producer = None
        
        try:
            self.dedup_service = DeduplicationService()
            logger.info("Deduplication service initialized")
        except Exception as e:
            logger.error(f"Failed to initialize deduplication service: {e}")
            self.dedup_service = None
        
        self.scrapers = [Yad2Scraper(), MadlanScraper()]
    
    async def scrape_all(self, max_pages: int = 1) -> int:
        """
        Scrape all configured sources.
        
        Args:
            max_pages: Maximum pages to scrape per source
            
        Returns:
            Total number of listings scraped
        """
        total_scraped = 0
        
        for scraper in self.scrapers:
            try:
                logger.info(f"Starting scraper: {scraper.name}")
                listings = await scraper.scrape(max_pages=max_pages)
                
                for listing in listings:
                    if await self._process_listing(listing, scraper.name):
                        total_scraped += 1
                
                logger.info(
                    f"Scraper completed: {scraper.name}",
                    extra={"count": len(listings)}
                )
            except Exception as e:
                logger.error(
                    f"Scraper failed: {scraper.name}",
                    extra={"error": str(e)},
                    exc_info=True
                )
        
        return total_scraped
    
    async def _process_listing(
        self,
        listing: Dict[str, Any],
        source: str
    ) -> bool:
        """
        Process a single listing with validation and deduplication.
        
        Args:
            listing: Raw listing data
            source: Source name (Yad2/Madlan)
            
        Returns:
            True if listing was processed successfully
        """
        try:
            # Check for duplicates
            if self.dedup_service and self.dedup_service.is_duplicate(listing.get("url", "")):
                logger.debug(f"Duplicate listing skipped: {listing.get('url')}")
                return False
            
            # Validate with Pydantic
            validated_listing = ListingData(
                **listing,
                source=source
            )
            
            # Publish to Kafka
            await self.publish_listing(validated_listing.dict())
            
            # Mark as seen
            if self.dedup_service:
                self.dedup_service.mark_seen(listing.get("url", ""))
            
            return True
            
        except Exception as e:
            logger.error(
                f"Failed to process listing",
                extra={"url": listing.get("url"), "error": str(e)}
            )
            return False
    
    async def publish_listing(self, listing: Dict[str, Any]) -> None:
        """
        Publish listing to Kafka with retry logic.
        
        Args:
            listing: Validated listing data
        """
        if not self.producer:
            logger.error("Kafka producer not available")
            return
        
        retries = 3
        for attempt in range(retries):
            try:
                future = self.producer.send(self.topic, value=listing)
                # Wait for confirmation
                future.get(timeout=10)
                logger.info(
                    "Listing published to Kafka",
                    extra={"url": listing.get("url"), "topic": self.topic}
                )
                return
            except KafkaError as e:
                logger.warning(
                    f"Kafka publish attempt {attempt + 1} failed",
                    extra={"error": str(e)}
                )
                if attempt < retries - 1:
                    await asyncio.sleep(2 ** attempt)  # Exponential backoff
                else:
                    logger.error("Failed to publish to Kafka after retries")
    
    def health_check(self) -> HealthCheckResponse:
        """
        Comprehensive health check with dependency validation.
        
        Returns:
            Health check response with status of all dependencies
        """
        dependencies = {}
        
        # Check Kafka
        if self.producer:
            try:
                # Try to get metadata
                self.producer.bootstrap_connected()
                dependencies["kafka"] = "healthy"
            except:
                dependencies["kafka"] = "unhealthy"
        else:
            dependencies["kafka"] = "not_initialized"
        
        # Check Redis (deduplication)
        if self.dedup_service:
            try:
                # Try a simple operation
                self.dedup_service.is_duplicate("health_check")
                dependencies["redis"] = "healthy"
            except:
                dependencies["redis"] = "unhealthy"
        else:
            dependencies["redis"] = "not_initialized"
        
        # Overall status
        all_healthy = all(v == "healthy" for v in dependencies.values())
        status = "healthy" if all_healthy else "degraded"
        
        return HealthCheckResponse(
            status=status,
            service="ingestion-scraper-service",
            timestamp=datetime.utcnow().isoformat(),
            dependencies=dependencies
        )


async def main() -> None:
    """Main entry point"""
    logger.info("Starting ingestion service")
    
    service = IngestionService()
    
    # Run health check
    health = service.health_check()
    logger.info(f"Health check: {health.dict()}")
    
    # Start scraping
    total = await service.scrape_all(max_pages=1)
    logger.info(f"Scraping completed. Total listings: {total}")


if __name__ == "__main__":
    asyncio.run(main())
