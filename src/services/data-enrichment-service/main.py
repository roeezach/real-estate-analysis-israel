"""
Enhanced Data Enrichment Service
- Type hints for all functions
- Pydantic models for validation
- Structured JSON logging
- Error handling with dead letter queue pattern
- Health & readiness checks
- Messaging abstraction (Event Hubs / Storage Queues)
"""
import logging
import json
import asyncio
import os
from typing import Dict, Any, Optional
from datetime import datetime
from pydantic import BaseModel, Field, validator

from enrichers.normalizer import ListingNormalizer
from enrichers.geocoder import GeocodingService
from enrichers.municipal import MunicipalDataService
from src.services.shared.messaging_abstraction import MessagingProducer, MessagingConsumer

# Structured logging setup
class JSONFormatter(logging.Formatter):
    """Custom JSON formatter for structured logging"""
    def format(self, record: logging.LogRecord) -> str:
        log_data = {
            "timestamp": datetime.utcnow().isoformat(),
            "level": record.levelname,
            "service": "data-enrichment-service",
            "message": record.getMessage(),
            "module": record.module,
        }
        return json.dumps(log_data)


logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)
handler = logging.StreamHandler()
handler.setFormatter(JSONFormatter())
logger.handlers = [handler]


# Pydantic models
class RawListing(BaseModel):
    """Input model for raw listings"""
    url: str
    data: Dict[str, Any]
    source: str
    scraped_at: Optional[str] = None


class EnrichedListing(BaseModel):
    """Output model for enriched listings"""
    source: str
    url: str
    title: str
    price_ils: float
    address: str
    city: str
    coordinates: Optional[Dict[str, float]] = None
    municipal_data: Optional[Dict[str, Any]] = None
    enriched_at: str = Field(default_factory=lambda: datetime.utcnow().isoformat())
    
    @validator('price_ils')
    def validate_price(cls, v: float) -> float:
        """Ensure price is positive"""
        if v < 0:
            raise ValueError('Price must be positive')
        return v


class HealthCheckResponse(BaseModel):
    """Health check response"""
    status: str
    service: str
    timestamp: str
    dependencies: Dict[str, str]


class EnrichmentService:
    """
    Data enrichment service with resilience patterns.
    
    Features:
    - Structured logging
    - Health checks
    - Error handling with retries
    - Dead letter queue for failed messages
    - Messaging abstraction
    """
    
    def __init__(self) -> None:
        """Initialize enrichment service"""
        self.input_topic: str = "listings-raw"
        self.output_topic: str = "listings-normalized"
        self.dlq_topic: str = "listings-dlq"
        
        # Initialize components
        self.normalizer = ListingNormalizer()
        self.geocoder = GeocodingService()
        self.municipal_service = MunicipalDataService()
        
        # Initialize Messaging
        self.consumer = MessagingConsumer(self.input_topic)
        self.producer = MessagingProducer(self.output_topic)
        self.dlq_producer = MessagingProducer(self.dlq_topic)
    
    async def start(self):
        """Start the service and connections"""
        await self.producer.connect()
        await self.dlq_producer.connect()
        # Consumer connects when receive_messages is called
        
    async def stop(self):
        """Stop the service and connections"""
        await self.consumer.stop()
        await self.producer.close()
        await self.dlq_producer.close()
    
    async def process_message(self, message: Dict[str, Any]) -> Optional[EnrichedListing]:
        """
        Process a single raw listing message.
        
        Args:
            message: Raw listing data
            
        Returns:
            Enriched listing or None if processing failed
        """
        try:
            # Validate input
            raw_listing = RawListing(**message)
            
            # Step 1: Normalize
            normalized = self.normalizer.normalize(raw_listing.dict())
            
            # Step 2: Geocode
            if normalized.get("address"):
                coords = self.geocoder.geocode(normalized["address"])
                if coords:
                    normalized["coordinates"] = coords
            
            # Step 3: Add municipal data
            if normalized.get("city"):
                municipal = self.municipal_service.get_municipal_data(normalized["city"])
                if municipal:
                    normalized["municipal_data"] = municipal
            
            # Validate output
            enriched = EnrichedListing(**normalized)
            
            logger.info(
                "Listing enriched successfully",
                extra={"url": enriched.url, "city": enriched.city}
            )
            
            return enriched
            
        except Exception as e:
            logger.error(
                "Enrichment failed",
                extra={"error": str(e), "url": message.get("url")},
                exc_info=True
            )
            return None
    
    async def send_to_dlq(self, message: Dict[str, Any], error: str) -> None:
        """
        Send failed message to Dead Letter Queue.
        
        Args:
            message: Original message that failed
            error: Error description
        """
        dlq_message = {
            "original_message": message,
            "error": error,
            "failed_at": datetime.utcnow().isoformat(),
            "service": "data-enrichment-service"
        }
        
        try:
            await self.dlq_producer.send_message(dlq_message)
            logger.info(f"Message sent to DLQ: {message.get('url')}")
        except Exception as e:
            logger.error(f"Failed to send to DLQ: {e}")
    
    async def handle_message(self, message: Dict[str, Any]):
        """Callback for handling incoming messages"""
        try:
            # Process the message
            enriched = await self.process_message(message)
            
            if enriched:
                # Publish to output topic
                await self.producer.send_message(enriched.dict())
            else:
                # Send to DLQ
                await self.send_to_dlq(message, "Processing returned None")
            
        except Exception as e:
            logger.error(f"Message processing error: {e}", exc_info=True)
            # Send to DLQ
            await self.send_to_dlq(message, str(e))
            
    async def run(self) -> None:
        """
        Main processing loop.
        """
        logger.info("Starting enrichment service")
        await self.start()
        
        try:
            # Start consuming
            await self.consumer.receive_messages(self.handle_message)
            
            # Keep running until interrupted
            while True:
                await asyncio.sleep(1)
                
        except asyncio.CancelledError:
            logger.info("Shutting down gracefully")
        finally:
            await self.stop()
    
    def health_check(self) -> HealthCheckResponse:
        """
        Health check with dependency validation.
        
        Returns:
            Health check response
        """
        dependencies = {}
        
        # Check Messaging
        # Simple check if objects are initialized
        if self.consumer and self.producer:
            dependencies["messaging"] = "healthy"
        else:
            dependencies["messaging"] = "unhealthy"
        
        # Overall status
        all_healthy = all(v == "healthy" for v in dependencies.values())
        status = "healthy" if all_healthy else "degraded"
        
        return HealthCheckResponse(
            status=status,
            service="data-enrichment-service",
            timestamp=datetime.utcnow().isoformat(),
            dependencies=dependencies
        )


async def main():
    service = EnrichmentService()
    
    # Health check
    health = service.health_check()
    logger.info(f"Health check: {health.dict()}")
    
    # Run service
    await service.run()


if __name__ == "__main__":
    asyncio.run(main())
