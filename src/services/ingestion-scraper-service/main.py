"""
Ingestion Scraper Service
Scrapes real estate listings from Yad2, Madlan, and other Israeli sources.
Publishes raw listing data to Kafka topic: listings.raw
"""
import asyncio
import json
import logging
import os
from typing import Dict, Any
from datetime import datetime

from kafka import KafkaProducer
from scrapers.yad2_scraper import Yad2Scraper
from scrapers.madlan_scraper import MadlanScraper
from deduplication import DeduplicationService

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class IngestionService:
    def __init__(self):
        kafka_broker = os.getenv("KAFKA_BROKER", "localhost:9092")
        self.producer = KafkaProducer(
            bootstrap_servers=[kafka_broker],
            value_serializer=lambda v: json.dumps(v).encode("utf-8")
        )
        self.topic = "listings.raw"
        self.dedup = DeduplicationService()
        
        self.scrapers = [
            Yad2Scraper(),
            MadlanScraper(),
        ]
    
    async def scrape_all(self):
        """Run all scrapers and publish to Kafka"""
        logger.info("Starting ingestion service...")
        
        for scraper in self.scrapers:
            try:
                logger.info(f"Running {scraper.name}...")
                listings = await scraper.scrape()
                
                for listing in listings:
                    # Check deduplication
                    if self.dedup.is_duplicate(listing["url"]):
                        logger.debug(f"Skipping duplicate: {listing['url']}")
                        continue
                    
                    # Publish to Kafka
                    message = {
                        "source": scraper.name,
                        "timestamp": datetime.utcnow().isoformat(),
                        "data": listing
                    }
                    
                    self.producer.send(self.topic, value=message)
                    logger.info(f"Published listing: {listing.get('title', 'N/A')}")
                    
                    # Mark as seen
                    self.dedup.mark_seen(listing["url"])
                
            except Exception as e:
                logger.error(f"Error in {scraper.name}: {e}")
        
        self.producer.flush()
        logger.info("Ingestion complete.")
    
    def close(self):
        self.producer.close()


async def main():
    service = IngestionService()
    try:
        await service.scrape_all()
    finally:
        service.close()


if __name__ == "__main__":
    asyncio.run(main())
