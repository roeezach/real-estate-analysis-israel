"""
Valuation Tool (MCP)
Calls the Valuation Service API to get ML predictions
This is a "tool" that the agent can use
"""
import logging
import os
from typing import Dict, Any
import httpx

logger = logging.getLogger(__name__)


class ValuationTool:
    def __init__(self):
        """Initialize valuation tool"""
        self.valuation_service_url = os.getenv(
            "VALUATION_SERVICE_URL",
            "http://localhost:8000"
        )
    
    async def get_valuation(self, property_data: Dict[str, Any]) -> Dict[str, Any]:
        """
        Call Valuation Service to get ML-based property valuation
        This is a DETERMINISTIC call to ML service - NO LLM involved
        """
        logger.info("Calling Valuation Service...")
        
        # Prepare request payload
        payload = {
            "price_ils": property_data.get("price_ils"),
            "city": property_data.get("city"),
            "address": property_data.get("address"),
            "size_sqm": property_data.get("size_sqm"),
            "rooms": property_data.get("rooms"),
            "floor": property_data.get("floor"),
            "year_built": property_data.get("year_built"),
            "coordinates": property_data.get("coordinates"),
            "municipal_data": property_data.get("municipal_data")
        }
        
        try:
            async with httpx.AsyncClient(timeout=30.0) as client:
                response = await client.post(
                    f"{self.valuation_service_url}/valuation/predict",
                    json=payload
                )
                response.raise_for_status()
                
                valuation = response.json()
                logger.info(f"Valuation received: {valuation.get('investment_score')}")
                
                return valuation
        
        except httpx.HTTPError as e:
            logger.error(f"Valuation service error: {e}")
            # Return fallback valuation
            return self._fallback_valuation()
    
    def _fallback_valuation(self) -> Dict[str, Any]:
        """Fallback valuation if service is unavailable"""
        logger.warning("Using fallback valuation")
        return {
            "current_value_ils": 0,
            "predicted_10y_value_ils": 0,
            "predicted_10y_increase_percent": 0,
            "estimated_monthly_rent_ils": 0,
            "annual_rental_yield_percent": 0,
            "investment_score": "Unknown",
            "confidence_score": 0.0,
            "valuation_factors": {}
        }
