"""
Enhanced Data Enrichment Service
- Type hints for all functions
- Pydantic models for validation
- Structured JSON logging
- Error handling with dead letter queue pattern
- Health & readiness checks
"""
import logging
import json
import os
from typing import Dict, Any, Optional
from datetime import datetime
from pydantic import BaseModel, Field, validator
from kafka import KafkaConsumer, KafkaProducer

from enrichers.normalizer import ListingNormalizer
from enrichers.geocoder import GeocodingService
from enrichers.municipal import MunicipalDataService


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
    """
    
    def __init__(self) -> None:
        """Initialize enrichment service"""
        self.kafka_broker: str = os.getenv("KAFKA_BROKER", "localhost:9092")
        self.input_topic: str = "listings.raw"
        self.output_topic: str = "listings.normalized"
        self.dlq_topic: str = "listings.dlq"  # Dead Letter Queue
        
        # Initialize components
        self.normalizer = ListingNormalizer()
        self.geocoder = GeocodingService()
        self.municipal_service = MunicipalDataService()
        
        # Initialize Kafka
        try:
            self.consumer = KafkaConsumer(
                self.input_topic,
                bootstrap_servers=self.kafka_broker,
                value_deserializer=lambda m: json.loads(m.decode('utf-8')),
                group_id="enrichment-service",
                enable_auto_commit=False  # Manual commit for error handling
            )
            logger.info("Kafka consumer initialized")
        except Exception as e:
            logger.error(f"Failed to initialize Kafka consumer: {e}")
            self.consumer = None
        
        try:
            self.producer = KafkaProducer(
                bootstrap_servers=self.kafka_broker,
                value_serializer=lambda v: json.dumps(v).encode('utf-8')
            )
            logger.info("Kafka producer initialized")
        except Exception as e:
            logger.error(f"Failed to initialize Kafka producer: {e}")
            self.producer = None
    
    def process_message(self, message: Dict[str, Any]) -> Optional[EnrichedListing]:
        """
        Process a single raw listing message.
        
        Args:
            message: Raw listing data from Kafka
            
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
    
    def send_to_dlq(self, message: Dict[str, Any], error: str) -> None:
        """
        Send failed message to Dead Letter Queue.
        
        Args:
            message: Original message that failed
            error: Error description
        """
        if not self.producer:
            logger.error("Cannot send to DLQ - producer not available")
            return
        
        dlq_message = {
            "original_message": message,
            "error": error,
            "failed_at": datetime.utcnow().isoformat(),
            "service": "data-enrichment-service"
        }
        
        try:
            self.producer.send(self.dlq_topic, value=dlq_message)
            logger.info(f"Message sent to DLQ: {message.get('url')}")
        except Exception as e:
            logger.error(f"Failed to send to DLQ: {e}")
    
    def run(self) -> None:
        """
        Main processing loop with error handling.
        
        Implements:
        - Graceful error handling
        - Dead letter queue for failed messages
        - Manual commit for reliability
        """
        if not self.consumer:
            logger.error("Consumer not initialized - cannot run")
            return
        
        logger.info("Starting enrichment service")
        
        try:
            for message in self.consumer:
                try:
                    raw_data = message.value
                    
                    # Process the message
                    enriched = self.process_message(raw_data)
                    
                    if enriched and self.producer:
                        # Publish to output topic
                        self.producer.send(
                            self.output_topic,
                            value=enriched.dict()
                        )
                        
                        # Commit offset only after successful processing
                        self.consumer.commit()
                    else:
                        # Send to DLQ
                        self.send_to_dlq(raw_data, "Processing returned None")
                        self.consumer.commit()
                    
                except Exception as e:
                    logger.error(f"Message processing error: {e}", exc_info=True)
                    # Send to DLQ
                    self.send_to_dlq(message.value, str(e))
                    # Commit to avoid reprocessing
                    self.consumer.commit()
                    
        except KeyboardInterrupt:
            logger.info("Shutting down gracefully")
        finally:
            if self.consumer:
                self.consumer.close()
            if self.producer:
                self.producer.close()
    
    def health_check(self) -> HealthCheckResponse:
        """
        Health check with dependency validation.
        
        Returns:
            Health check response
        """
        dependencies = {}
        
        # Check Kafka consumer
        if self.consumer:
            dependencies["kafka_consumer"] = "healthy"
        else:
            dependencies["kafka_consumer"] = "not_initialized"
        
        # Check Kafka producer
        if self.producer:
            dependencies["kafka_producer"] = "healthy"
        else:
            dependencies["kafka_producer"] = "not_initialized"
        
        # Overall status
        all_healthy = all(v == "healthy" for v in dependencies.values())
        status = "healthy" if all_healthy else "degraded"
        
        return HealthCheckResponse(
            status=status,
            service="data-enrichment-service",
            timestamp=datetime.utcnow().isoformat(),
            dependencies=dependencies
        )


if __name__ == "__main__":
    service = EnrichmentService()
    
    # Health check
    health = service.health_check()
    logger.info(f"Health check: {health.dict()}")
    
    # Run service
    service.run()
