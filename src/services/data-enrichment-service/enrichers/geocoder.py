"""
Geocoding Service
Adds latitude/longitude coordinates to listings
"""
from typing import Dict, Any
import logging
from geopy.geocoders import Nominatim
from geopy.exc import GeocoderTimedOut, GeocoderServiceError

logger = logging.getLogger(__name__)


class GeocodingService:
    def __init__(self):
        self.geolocator = Nominatim(user_agent="realestate-intel")
    
    def add_coordinates(self, listing: Dict[str, Any]) -> Dict[str, Any]:
        """Add lat/lon coordinates to listing"""
        address = listing.get("address", "")
        city = listing.get("city", "")
        
        if not address and not city:
            logger.warning("No address or city for geocoding")
            listing["coordinates"] = {"lat": None, "lon": None}
            return listing
        
        # Construct search query (add Israel for better results)
        search_query = f"{address}, {city}, Israel" if address else f"{city}, Israel"
        
        try:
            location = self.geolocator.geocode(search_query, timeout=10)
            
            if location:
                listing["coordinates"] = {
                    "lat": location.latitude,
                    "lon": location.longitude
                }
                logger.info(f"Geocoded: {search_query} -> ({location.latitude}, {location.longitude})")
            else:
                logger.warning(f"No geocoding result for: {search_query}")
                listing["coordinates"] = {"lat": None, "lon": None}
        
        except (GeocoderTimedOut, GeocoderServiceError) as e:
            logger.error(f"Geocoding error: {e}")
            listing["coordinates"] = {"lat": None, "lon": None}
        
        return listing
