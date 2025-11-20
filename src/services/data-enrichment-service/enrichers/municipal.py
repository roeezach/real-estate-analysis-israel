"""
Municipal Data Service
Fetches municipal context like Arnona (property tax) zones, infrastructure, etc.
"""
from typing import Dict, Any
import logging

logger = logging.getLogger(__name__)


class MunicipalDataService:
    def __init__(self):
        # In production, this would connect to Gov.il APIs or municipal databases
        self.tax_zones = self._load_tax_zones()
    
    def _load_tax_zones(self) -> Dict[str, str]:
        """Load tax zone data"""
        # Placeholder data - in production, load from DB or API
        return {
            "Tel Aviv": "Zone A - High",
            "Jerusalem": "Zone B - Medium",
            "Haifa": "Zone B - Medium",
            "Beer Sheva": "Zone C - Low"
        }
    
    def add_context(self, listing: Dict[str, Any]) -> Dict[str, Any]:
        """Add municipal context to listing"""
        city = listing.get("city", "")
        coords = listing.get("coordinates", {})
        
        # Add tax zone
        tax_zone = self.tax_zones.get(city, "Unknown")
        listing["municipal_data"] = {
            "tax_zone": tax_zone,
            "city": city
        }
        
        # In production, add more data:
        # - Proximity to public transport
        # - School zones
        # - Development plans
        # - Noise levels
        
        if coords.get("lat") and coords.get("lon"):
            # Placeholder for proximity calculations
            listing["municipal_data"]["transport_proximity"] = self._calculate_transport_proximity(coords)
        
        return listing
    
    def _calculate_transport_proximity(self, coords: Dict[str, float]) -> str:
        """Calculate proximity to public transport"""
        # Placeholder - in production, query transport API
        return "Medium (800m to nearest station)"
