"""
Unit tests for valuation service
"""
import pytest
from fastapi.testclient import TestClient
from main import app, _calculate_investment_score, _calculate_confidence
from models.linear_regression_model import LinearRegressionValuator
from models.time_series_model import TimeSeriesForecaster
from data_pipeline import DataPipeline

client = TestClient(app)


def test_health_endpoint():
    """Test health check endpoint"""
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json()["status"] == "healthy"


def test_readiness_endpoint():
    """Test readiness check endpoint"""
    response = client.get("/ready")
    assert response.status_code == 200


def test_valuation_predict():
    """Test valuation prediction endpoint"""
    payload = {
        "price_ils": 2500000,
        "city": "Tel Aviv",
        "address": "Rothschild 45",
        "size_sqm": 90,
        "rooms": 3,
        "floor": 4,
        "year_built": 2015
    }
    
    response = client.post("/valuation/predict", json=payload)
    assert response.status_code == 200
    
    result = response.json()
    assert "current_value_ils" in result
    assert "predicted_10y_value_ils" in result
    assert "investment_score" in result
    assert result["investment_score"] in ["Excellent", "Good", "Fair", "Risky", "Poor"]


def test_investment_score_calculation():
    """Test investment scoring logic"""
    # Excellent scenario
    score = _calculate_investment_score(increase_percent=60, annual_yield=5)
    assert score == "Excellent"
    
    # Good scenario
    score = _calculate_investment_score(increase_percent=40, annual_yield=4)
    assert score == "Good"
    
    # Poor scenario
    score = _calculate_investment_score(increase_percent=5, annual_yield=2)
    assert score == "Poor"


def test_confidence_calculation():
    """Test confidence score calculation"""
    # Full features
    features = {
        "size_sqm": 100,
        "rooms": 4,
        "year_built": 2020,
        "coordinates": {"lat": 32.0, "lon": 34.0},
        "municipal_data": {}
    }
    confidence = _calculate_confidence(features)
    assert confidence == 1.0
    
    # Minimal features
    features = {}
    confidence = _calculate_confidence(features)
    assert confidence == 0.5


def test_linear_regression_model():
    """Test Linear Regression valuator"""
    model = LinearRegressionValuator()
    
    features = {
        "size_sqm": 100,
        "rooms": 4,
        "floor": 3,
        "year_built": 2015,
        "city": "Tel Aviv"
    }
    
    fair_value = model.predict_fair_value(features)
    assert fair_value > 0
    assert fair_value < 50_000_000
    
    monthly_rent = model.predict_monthly_rent(features)
    assert monthly_rent > 0
    assert monthly_rent < 100_000


def test_time_series_forecaster():
    """Test time series forecasting"""
    forecaster = TimeSeriesForecaster()
    
    growth = forecaster.forecast_city_trend("Tel Aviv", years=10)
    assert growth > 0
    assert growth < 2.0  # Should be less than 200% growth
    
    # Test default city
    growth_default = forecaster.forecast_city_trend("Unknown City", years=10)
    assert growth_default > 0


def test_data_pipeline():
    """Test data cleaning pipeline"""
    pipeline = DataPipeline()
    
    # Test with complete data
    raw_data = {
        "price_ils": 2500000,
        "city": "Tel Aviv",
        "size_sqm": 100,
        "rooms": 4,
        "floor": 5,
        "year_built": 2018
    }
    
    prepared = pipeline.prepare_features(raw_data)
    assert prepared["size_sqm"] == 100
    assert prepared["rooms"] == 4
    
    # Test with missing data (should use defaults)
    raw_data_minimal = {"price_ils": 2000000}
    prepared = pipeline.prepare_features(raw_data_minimal)
    assert prepared["size_sqm"] == 80.0  # Default
    assert prepared["rooms"] == 3  # Default


def test_data_pipeline_edge_cases():
    """Test data pipeline with invalid inputs"""
    pipeline = DataPipeline()
    
    # Invalid size
    assert pipeline._clean_size(-10) == 20.0
    assert pipeline._clean_size(1000) == 500.0
    
    # Invalid rooms
    assert pipeline._clean_rooms(0) == 1
    assert pipeline._clean_rooms(20) == 10
    
    # Invalid year
    assert pipeline._clean_year(1800) == 1900
    assert pipeline._clean_year(3000) == 2024
