# Ingestion Scraper Service

## Overview
Microservice responsible for scraping real estate listings from Israeli websites (Yad2, Madlan).

## Features
- **Multi-source scraping**: Yad2 and Madlan support
- **Deduplication**: Redis-based URL deduplication
- **Event publishing**: Publishes raw listings to Kafka (`listings.raw` topic)
- **Resilience**: Retry logic with exponential backoff
- **Health checks**: `/health` and `/ready` endpoints
- **Structured logging**: JSON-formatted logs for observability

## Technology Stack
- **Python 3.11+**
- **Playwright**: Browser automation for scraping
- **Kafka**: Event streaming
- **Redis**: Deduplication cache
- **Pydantic**: Data validation

## Configuration
Environment variables (see `.env.example`):
```bash
KAFKA_BROKER=localhost:9092
REDIS_HOST=localhost
REDIS_PORT=6379
```

## Running Locally

### Install Dependencies
```bash
pip install -r requirements.txt
playwright install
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
docker build -t ingestion-scraper-service .
```

### Run Container
```bash
docker run -e KAFKA_BROKER=kafka:9092 -e REDIS_HOST=redis ingestion-scraper-service
```

## API Endpoints

### Health Check
```bash
GET /health
```
Returns service health status and dependency states.

### Readiness Check
```bash
GET /ready
```
Returns whether service is ready to accept traffic.

## Architecture

### Data Flow
1. Scraper fetches listings from Yad2/Madlan
2. Deduplication service checks Redis cache
3. New listings are validated with Pydantic
4. Published to Kafka topic `listings.raw`
5. Marked as seen in Redis

### Error Handling
- Retry logic with exponential backoff for Kafka failures
- Graceful degradation if Redis is unavailable
- Structured error logging for debugging

## Code Quality
- **Type hints**: All functions have type annotations
- **Linting**: Enforced with Ruff
- **Formatting**: Black code formatter
- **Type checking**: Mypy static analysis

## Monitoring
- Structured JSON logs with correlation IDs
- Health metrics exposed via endpoints
- Kafka delivery confirmations logged

## Development

### Code Style
```bash
# Format code
black .

# Lint
ruff check .

# Type check
mypy .
```

### Adding New Scrapers
1. Create new scraper class in `scrapers/`
2. Inherit from base scraper interface
3. Implement `scrape()` method
4. Add to `main.py` scrapers list
