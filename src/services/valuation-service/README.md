# Valuation Service

## Overview
ML-based property valuation service using **classical ML only** (NO LLM). Predicts 10-year value increase and rental yield.

## Features
- **Linear Regression**: Fair market value prediction
- **Time Series Forecasting**: City-level trend projection (Prophet-ready)
- **Rental Yield Calculation**: Monthly rent and annual yield
- **Investment Scoring**: Deterministic scoring (Excellent/Good/Fair/Risky/Poor)
- **FastAPI REST API**: Synchronous prediction endpoint
- **Health checks**: Model readiness validation

## Technology Stack
- **Python 3.11+**
- **FastAPI**: REST API framework
- **Scikit-learn**: Linear Regression models
- **Prophet**: Time series forecasting (optional)
- **Pandas/NumPy**: Data processing

## Configuration
Environment variables (see `.env.example`):
```bash
MODEL_PATH=/app/models/valuation_model.pkl
KAFKA_BROKER=localhost:9092
```

## Running Locally

### Install Dependencies
```bash
pip install -r requirements.txt
```

### Run Service
```bash
uvicorn main:app --host 0.0.0.0 --port 8000
```

### Run Tests
```bash
pytest tests/
```

## Docker

### Build Image
```bash
docker build -t valuation-service .
```

### Run Container
```bash
docker run -p 8000:8000 valuation-service
```

## API Endpoints

### Predict Valuation
```bash
POST /valuation/predict
Content-Type: application/json

{
  "price_ils": 2500000,
  "city": "Tel Aviv",
  "address": "Rothschild 45",
  "size_sqm": 90,
  "rooms": 3,
  "floor": 4,
  "year_built": 2015
}
```

**Response:**
```json
{
  "current_value_ils": 2600000,
  "predicted_10y_value_ils": 3800000,
  "predicted_10y_increase_percent": 46.2,
  "estimated_monthly_rent_ils": 9500,
  "annual_rental_yield_percent": 4.38,
  "investment_score": "Good",
  "confidence_score": 0.85,
  "valuation_factors": {
    "city_trend_10y_percent": 45.0,
    "price_vs_fair_value": 96.2
  }
}
```

### Health Check
```bash
GET /health
```

### Readiness Check
```bash
GET /ready
```

## ML Models

### Linear Regression Model
- **Features**: `[size_sqm, rooms, floor, age, city_index]`
- **Target**: Fair market value (ILS)
- **Training**: Baseline model included (production: train on historical data)

### Time Series Forecasting
- **Method**: City-level growth rates
- **Data**: Historical appreciation per city
- **Production**: Use Prophet for seasonal patterns

### Investment Scoring
Deterministic formula:
```
combined_score = (growth_percent * 0.6) + (yield_percent * 10 * 0.4)

Excellent: >= 50
Good: >= 35
Fair: >= 20
Risky: >= 10
Poor: < 10
```

## Model Training (Future)

```python
from models.linear_regression_model import LinearRegressionValuator

# Load historical data
X_train, y_train = load_historical_data()

# Train model
model = LinearRegressionValuator()
model.train(X_train, y_train)

# Save for production
model.save_model("valuation_model.pkl")
```

## Code Quality
- Type hints for all functions
- Pydantic input/output validation
- Comprehensive unit tests
- Error handling for missing data

## Monitoring
- Prediction response times
- Model confidence scores
- Input feature distributions
