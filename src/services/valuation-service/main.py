"""
Valuation Service API & Worker
Classical ML-based property valuation (NO LLM)
Provides predictions for 10-year value increase, rental yield, and investment score
Consumes normalized listings and saves valuations to database
"""
import logging
import asyncio
from typing import Dict, Any, Optional
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field
from contextlib import asynccontextmanager

from models.linear_regression_model import LinearRegressionValuator
from models.time_series_model import TimeSeriesForecaster
from data_pipeline import DataPipeline
from src.services.shared.messaging_abstraction import MessagingConsumer
from src.services.shared.database_abstraction import DatabaseConnection, initialize_sqlite_schema, DatabaseBackend

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Global resources
resources = {}

@asynccontextmanager
async def lifespan(app: FastAPI):
    """Lifecycle manager for startup and shutdown"""
    # Startup
    logger.info("Starting Valuation Service")
    
    # Initialize Database
    db = DatabaseConnection()
    await db.connect()
    if db.backend == DatabaseBackend.SQLITE:
        await initialize_sqlite_schema(db)
    resources["db"] = db
    
    # Initialize Messaging Consumer
    consumer = MessagingConsumer("listings-normalized")
    resources["consumer"] = consumer
    
    # Start consumer task
    consumer_task = asyncio.create_task(consumer.receive_messages(process_listing_event))
    resources["consumer_task"] = consumer_task
    
    yield
    
    # Shutdown
    logger.info("Shutting down Valuation Service")
    await consumer.stop()
    await db.close()
    if "consumer_task" in resources:
        resources["consumer_task"].cancel()
        try:
            await resources["consumer_task"]
        except asyncio.CancelledError:
            pass


app = FastAPI(title="RealEstateIntel Valuation Service", version="1.0.0", lifespan=lifespan)

# Initialize models
lr_valuator = LinearRegressionValuator()
ts_forecaster = TimeSeriesForecaster()
data_pipeline = DataPipeline()


class PropertyFeatures(BaseModel):
    """Input features for property valuation"""
    price_ils: float = Field(..., description="Current listing price in ILS")
    city: str = Field(..., description="City name")
    address: str = Field(..., description="Full address")
    coordinates: Optional[Dict[str, float]] = Field(None, description="Lat/Lon coordinates")
    size_sqm: Optional[float] = Field(None, description="Property size in square meters")
    rooms: Optional[int] = Field(None, description="Number of rooms")
    floor: Optional[int] = Field(None, description="Floor number")
    year_built: Optional[int] = Field(None, description="Year of construction")
    municipal_data: Optional[Dict[str, Any]] = Field(None, description="Municipal context")
    url: Optional[str] = Field(None, description="Source URL")
    source: Optional[str] = Field(None, description="Source name")


class ValuationResult(BaseModel):
    """Valuation output"""
    current_value_ils: float
    predicted_10y_value_ils: float
    predicted_10y_increase_percent: float
    estimated_monthly_rent_ils: float
    annual_rental_yield_percent: float
    investment_score: str  # "Excellent", "Good", "Fair", "Risky", "Poor"
    confidence_score: float
    valuation_factors: Dict[str, Any]


@app.get("/health")
async def health_check():
    """Health check endpoint"""
    db_status = "healthy" if resources.get("db") else "unhealthy"
    return {"status": "healthy", "service": "valuation", "database": db_status}


@app.get("/ready")
async def readiness_check():
    """Readiness check - verify models are loaded"""
    try:
        if lr_valuator.model is None:
            return {"status": "not_ready", "reason": "Linear Regression model not loaded"}
        return {"status": "ready"}
    except Exception as e:
        return {"status": "not_ready", "reason": str(e)}


async def process_listing_event(message: Dict[str, Any]):
    """
    Process incoming listing event from queue
    """
    try:
        logger.info(f"Processing listing event: {message.get('url')}")
        
        # Convert message to features
        features = PropertyFeatures(**message)
        
        # Generate valuation
        valuation = await predict_valuation(features)
        
        # Save to database
        await save_valuation(features, valuation)
        
    except Exception as e:
        logger.error(f"Failed to process listing event: {e}", exc_info=True)


async def save_valuation(features: PropertyFeatures, valuation: ValuationResult):
    """Save valuation result to database"""
    db: DatabaseConnection = resources.get("db")
    if not db:
        logger.error("Database not initialized")
        return

    try:
        async with db.transaction():
            # Insert property
            if db.backend == DatabaseBackend.POSTGRESQL:
                # Postgres upsert
                await db.execute("""
                    INSERT INTO properties (url, source, title, price_ils, address, city, size_sqm, rooms, floor, year_built)
                    VALUES ($1, $2, $3, $4, $5, $6, $7, $8, $9, $10)
                    ON CONFLICT (url) DO UPDATE SET
                        price_ils = EXCLUDED.price_ils,
                        updated_at = CURRENT_TIMESTAMP
                    RETURNING id
                """, features.url, features.source, f"{features.rooms} rooms in {features.city}", 
                   features.price_ils, features.address, features.city, features.size_sqm, 
                   features.rooms, features.floor, features.year_built)
                
                # Get ID (need to fetch it properly)
                row = await db.fetchrow("SELECT id FROM properties WHERE url = $1", features.url)
                property_id = row["id"]
                
            else: # SQLite
                # SQLite upsert
                await db.execute("""
                    INSERT INTO properties (url, source, title, price_ils, address, city, size_sqm, rooms, floor, year_built)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    ON CONFLICT(url) DO UPDATE SET
                        price_ils = excluded.price_ils,
                        updated_at = CURRENT_TIMESTAMP
                """, features.url, features.source, f"{features.rooms} rooms in {features.city}", 
                   features.price_ils, features.address, features.city, features.size_sqm, 
                   features.rooms, features.floor, features.year_built)
                
                # Get ID
                row = await db.fetchrow("SELECT id FROM properties WHERE url = ?", features.url)
                property_id = row["id"]

            # Insert valuation
            if db.backend == DatabaseBackend.POSTGRESQL:
                await db.execute("""
                    INSERT INTO valuations (property_id, current_value_ils, predicted_10y_value_ils, 
                                          predicted_10y_increase_percent, estimated_monthly_rent_ils, 
                                          annual_rental_yield_percent, investment_score, confidence_score)
                    VALUES ($1, $2, $3, $4, $5, $6, $7, $8)
                """, property_id, valuation.current_value_ils, valuation.predicted_10y_value_ils,
                   valuation.predicted_10y_increase_percent, valuation.estimated_monthly_rent_ils,
                   valuation.annual_rental_yield_percent, valuation.investment_score, valuation.confidence_score)
            else: # SQLite
                await db.execute("""
                    INSERT INTO valuations (property_id, current_value_ils, predicted_10y_value_ils, 
                                          predicted_10y_increase_percent, estimated_monthly_rent_ils, 
                                          annual_rental_yield_percent, investment_score, confidence_score)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """, property_id, valuation.current_value_ils, valuation.predicted_10y_value_ils,
                   valuation.predicted_10y_increase_percent, valuation.estimated_monthly_rent_ils,
                   valuation.annual_rental_yield_percent, valuation.investment_score, valuation.confidence_score)
                   
        logger.info(f"Saved valuation for property {property_id}")
        
    except Exception as e:
        logger.error(f"Failed to save valuation: {e}", exc_info=True)


@app.post("/valuation/predict", response_model=ValuationResult)
async def predict_valuation(features: PropertyFeatures) -> ValuationResult:
    """
    Predict property valuation using classical ML
    NO LLM is used - purely deterministic calculations
    """
    try:
        logger.info(f"Valuation request for {features.city}, {features.address}")
        
        # Step 1: Prepare features
        prepared_features = data_pipeline.prepare_features(features.dict())
        
        # Step 2: Linear Regression for fair value estimation
        fair_value = lr_valuator.predict_fair_value(prepared_features)
        
        # Step 3: Time Series forecasting for 10-year projection
        city_trend = ts_forecaster.forecast_city_trend(features.city, years=10)
        predicted_10y_value = fair_value * (1 + city_trend)
        
        # Step 4: Calculate rental yield
        estimated_rent = lr_valuator.predict_monthly_rent(prepared_features)
        annual_yield = (estimated_rent * 12 / fair_value) * 100
        
        # Step 5: Investment scoring (deterministic rules)
        increase_percent = ((predicted_10y_value - fair_value) / fair_value) * 100
        investment_score = _calculate_investment_score(increase_percent, annual_yield)
        
        # Step 6: Confidence based on data quality
        confidence = _calculate_confidence(prepared_features)
        
        return ValuationResult(
            current_value_ils=round(fair_value, 2),
            predicted_10y_value_ils=round(predicted_10y_value, 2),
            predicted_10y_increase_percent=round(increase_percent, 2),
            estimated_monthly_rent_ils=round(estimated_rent, 2),
            annual_rental_yield_percent=round(annual_yield, 2),
            investment_score=investment_score,
            confidence_score=round(confidence, 2),
            valuation_factors={
                "city_trend_10y_percent": round(city_trend * 100, 2),
                "price_vs_fair_value": round((features.price_ils / fair_value) * 100, 2),
                "size_sqm": features.size_sqm,
                "rooms": features.rooms
            }
        )
    
    except Exception as e:
        logger.error(f"Valuation error: {e}")
        raise HTTPException(status_code=500, detail=f"Valuation failed: {str(e)}")


def _calculate_investment_score(increase_percent: float, annual_yield: float) -> str:
    """
    Deterministic investment scoring based on thresholds
    NO LLM - pure logic
    """
    # Combined score: 60% growth + 40% yield
    combined_score = (increase_percent * 0.6) + (annual_yield * 10 * 0.4)
    
    if combined_score >= 50:
        return "Excellent"
    elif combined_score >= 35:
        return "Good"
    elif combined_score >= 20:
        return "Fair"
    elif combined_score >= 10:
        return "Risky"
    else:
        return "Poor"


def _calculate_confidence(features: Dict[str, Any]) -> float:
    """Calculate confidence score based on feature completeness"""
    score = 0.5  # Base score
    
    if features.get("size_sqm"):
        score += 0.1
    if features.get("rooms"):
        score += 0.1
    if features.get("year_built"):
        score += 0.1
    if features.get("coordinates"):
        score += 0.1
    if features.get("municipal_data"):
        score += 0.1
    
    return min(score, 1.0)


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
