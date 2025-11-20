# Data Enrichment Service

## Overview
Microservice that consumes raw listings, normalizes data, adds geocoding and municipal context.

## Features
- **Data normalization**: Price extraction, address cleaning, city identification
- **Geocoding**: Adds lat/lon coordinates using Nominatim
- **Municipal data**: Tax zones, transport proximity, school zones
- **Dead Letter Queue**: Failed messages sent to DLQ for retry
- **Health checks**: Dependency validation
- **Structured logging**: JSON logs with correlation IDs

## Technology Stack
- **Python 3.11+**
- **Kafka**: Event streaming (consumer & producer)
- **Pandas**: Data manipulation
- **Geopy**: Geocoding service
- **Pydantic**: Data validation

## Configuration
Environment variables (see `.env.example`):
```bash
KAFKA_BROKER=localhost:9092
```

## Running Locally

### Install Dependencies
```bash
pip install -r requirements.txt
```

### Run Service
```bash
python main.py
```

### Run Tests
```bash
pytest tests/
```

## Docker

### Build Image
```bash
docker build -t data-enrichment-service .
```

### Run Container
```bash
docker run -e KAFKA_BROKER=kafka:9092 data-enrichment-service
```

## Kafka Topics

### Input
- `listings.raw`: Raw listings from ingestion service

### Output
- `listings.normalized`: Enriched listings with geocoding and municipal data
- `listings.dlq`: Dead Letter Queue for failed messages

## Data Pipeline

### Processing Steps
1. **Consume** raw listing from `listings.raw`
2. **Normalize** price and address data
3. **Geocode** address to coordinates
4. **Enrich** with municipal data (tax zones, transport)
5. **Validate** output with Pydantic
6. **Publish** to `listings.normalized`

### Error Handling
- Manual Kafka offset commits (at-least-once delivery)
- Failed messages sent to Dead Letter Queue
- Graceful error logging
- No data loss on processing failures

## Data Model

### Input (`RawListing`)
```python
{
    "url": "https://...",
    "data": {...},
    "source": "Yad2",
    "scraped_at": "2024-01-01T00:00:00Z"
}
```

### Output (`EnrichedListing`)
```python
{
    "source": "Yad2",
    "url": "https://...",
    "title": "...",
    "price_ils": 2500000,
    "address": "Rothschild 45, Tel Aviv",
    "city": "Tel Aviv",
    "coordinates": {"lat": 32.0, "lon": 34.0},
    "municipal_data": {...},
    "enriched_at": "2024-01-01T00:00:00Z"
}
```

## Supported Cities
- Tel Aviv, Haifa, Jerusalem
- Beer Sheva, Rishon LeZion, Petah Tikva
- Kfar Saba, Ra'anana
- Extensible for additional cities

## Code Quality
- Type hints on all functions
- Pydantic validation
- Ruff linting
- Black formatting

## Monitoring
- JSON structured logs
- Health check endpoints
- Processing success/failure metrics
