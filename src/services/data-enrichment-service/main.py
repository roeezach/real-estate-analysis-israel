"""
Data Enrichment Service
Consumes listings.raw from Kafka, cleans and normalizes data,
adds geocoding and municipal context, publishes to listings.normalized
"""
import json
import logging
import os
from kafka import KafkaConsumer, KafkaProducer
from enrichers.normalizer import ListingNormalizer
from enrichers.geocoder import GeocodingService
from enrichers.municipal import MunicipalDataService

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class EnrichmentService:
    def __init__(self):
        kafka_broker = os.getenv("KAFKA_BROKER", "localhost:9092")
        
        self.consumer = KafkaConsumer(
            "listings.raw",
            bootstrap_servers=[kafka_broker],
            value_deserializer=lambda m: json.loads(m.decode("utf-8")),
            group_id="enrichment-service"
        )
        
        self.producer = KafkaProducer(
            bootstrap_servers=[kafka_broker],
            value_serializer=lambda v: json.dumps(v).encode("utf-8")
        )
        
        self.normalizer = ListingNormalizer()
        self.geocoder = GeocodingService()
        self.municipal = MunicipalDataService()
    
    def process(self):
        """Process incoming raw listings"""
        logger.info("Starting enrichment service...")
        
        for message in self.consumer:
            try:
                raw_listing = message.value
                logger.info(f"Processing listing from {raw_listing.get('source')}")
                
                # Step 1: Normalize
                normalized = self.normalizer.normalize(raw_listing)
                
                # Step 2: Geocode
                geocoded = self.geocoder.add_coordinates(normalized)
                
                # Step 3: Add municipal data
                enriched = self.municipal.add_context(geocoded)
                
                # Publish to listings.normalized
                self.producer.send("listings.normalized", value=enriched)
                logger.info(f"Enriched listing: {enriched.get('address', 'N/A')}")
                
            except Exception as e:
                logger.error(f"Error processing listing: {e}")
        
        self.producer.flush()
    
    def close(self):
        self.consumer.close()
        self.producer.close()


def main():
    service = EnrichmentService()
    try:
        service.process()
    except KeyboardInterrupt:
        logger.info("Shutting down...")
    finally:
        service.close()


if __name__ == "__main__":
    main()
