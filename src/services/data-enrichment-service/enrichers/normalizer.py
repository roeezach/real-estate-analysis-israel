"""
Listing Normalizer
Cleans and standardizes raw listing data from different sources
"""
import re
from typing import Dict, Any
from datetime import datetime


class ListingNormalizer:
    def normalize(self, raw_listing: Dict[str, Any]) -> Dict[str, Any]:
        """Normalize raw listing data"""
        data = raw_listing.get("data", {})
        source = raw_listing.get("source", "unknown")
        
        # Extract and clean price
        price_raw = data.get("price", "")
        price = self._extract_price(price_raw)
        
        # Extract and clean address
        location = data.get("location", "")
        address = self._normalize_address(location)
        
        # Extract title
        title = data.get("title", "").strip()
        
        normalized = {
            "source": source,
            "url": data.get("url", ""),
            "title": title,
            "price_ils": price,
            "address": address,
            "city": self._extract_city(location),
            "raw_data": data,
            "processed_at": datetime.utcnow().isoformat()
        }
        
        return normalized
    
    def _extract_price(self, price_str: str) -> float:
        """Extract numeric price from string"""
        if not price_str:
            return 0.0
        
        # Remove currency symbols and commas
        price_clean = re.sub(r'[₪,\s]', '', price_str)
        
        try:
            return float(price_clean)
        except ValueError:
            return 0.0
    
    def _normalize_address(self, location: str) -> str:
        """Normalize address string"""
        if not location:
            return ""
        
        # Basic cleanup
        address = location.strip()
        address = re.sub(r'\s+', ' ', address)
        
        return address
    
    def _extract_city(self, location: str) -> str:
        """Extract city from location string"""
        if not location:
            return ""
        
        # Common Israeli cities
        cities = [
            "תל אביב", "Tel Aviv", "ירושלים", "Jerusalem", 
            "חיפה", "Haifa", "באר שבע", "Beer Sheva",
            "ראשון לציון", "Rishon LeZion", "פתח תקווה", "Petah Tikva",
            "כפר סבא", "Kfar Saba", "רעננה", "Ra'anana"
        ]
        
        location_lower = location.lower()
        
        for city in cities:
            if city.lower() in location_lower:
                return city
        
        # Fallback: return first part before comma
        parts = location.split(",")
        return parts[0].strip() if parts else ""
