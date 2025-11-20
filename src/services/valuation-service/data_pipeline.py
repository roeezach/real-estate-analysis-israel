"""
Data Pipeline for Feature Engineering
Prepares raw property data for ML models
"""
import logging
from typing import Dict, Any

logger = logging.getLogger(__name__)


class DataPipeline:
    def prepare_features(self, raw_data: Dict[str, Any]) -> Dict[str, Any]:
        """
        Clean and prepare features for ML models
        """
        prepared = {}
        
        # Basic fields
        prepared["price_ils"] = raw_data.get("price_ils", 0)
        prepared["city"] = raw_data.get("city", "Unknown")
        prepared["address"] = raw_data.get("address", "")
        
        # Numerical features with defaults
        prepared["size_sqm"] = self._clean_size(raw_data.get("size_sqm"))
        prepared["rooms"] = self._clean_rooms(raw_data.get("rooms"))
        prepared["floor"] = self._clean_floor(raw_data.get("floor"))
        prepared["year_built"] = self._clean_year(raw_data.get("year_built"))
        
        # Coordinates
        prepared["coordinates"] = raw_data.get("coordinates")
        
        # Municipal data
        prepared["municipal_data"] = raw_data.get("municipal_data")
        
        logger.debug(f"Prepared features: {prepared}")
        return prepared
    
    def _clean_size(self, size_sqm: Any) -> float:
        """Clean and validate size in square meters"""
        try:
            size = float(size_sqm) if size_sqm else 80.0
            # Reasonable bounds for Israeli apartments
            return max(20.0, min(size, 500.0))
        except (ValueError, TypeError):
            return 80.0  # Default
    
    def _clean_rooms(self, rooms: Any) -> int:
        """Clean and validate room count"""
        try:
            room_count = int(rooms) if rooms else 3
            return max(1, min(room_count, 10))
        except (ValueError, TypeError):
            return 3  # Default
    
    def _clean_floor(self, floor: Any) -> int:
        """Clean and validate floor number"""
        try:
            floor_num = int(floor) if floor else 2
            return max(0, min(floor_num, 50))
        except (ValueError, TypeError):
            return 2  # Default
    
    def _clean_year(self, year_built: Any) -> int:
        """Clean and validate construction year"""
        try:
            year = int(year_built) if year_built else 2010
            return max(1900, min(year, 2024))
        except (ValueError, TypeError):
            return 2010  # Default
