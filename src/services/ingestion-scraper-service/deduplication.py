"""
Deduplication Service using Cache Abstraction
Prevents duplicate processing of the same listing URLs
Supports both Redis and in-memory caching
"""
import hashlib
import logging
from src.services.shared.cache_abstraction import CacheConnection

logger = logging.getLogger(__name__)


class DeduplicationService:
    def __init__(self):
        self.cache = CacheConnection()
        self.key_prefix = "listing:seen:"
        self.ttl_seconds = 60 * 60 * 24 * 7  # 7 days
        self._connected = False
        
    async def connect(self):
        """Connect to cache backend"""
        if not self._connected:
            await self.cache.connect()
            self._connected = True
            
    async def close(self):
        """Close cache connection"""
        if self._connected:
            await self.cache.close()
            self._connected = False
    
    def _hash_url(self, url: str) -> str:
        """Create a hash of the URL for storage"""
        return hashlib.sha256(url.encode()).hexdigest()
    
    async def is_duplicate(self, url: str) -> bool:
        """Check if URL has been seen before"""
        if not self._connected:
            await self.connect()
            
        key = f"{self.key_prefix}{self._hash_url(url)}"
        return await self.cache.exists(key)
    
    async def mark_seen(self, url: str):
        """Mark a URL as seen with TTL"""
        if not self._connected:
            await self.connect()
            
        key = f"{self.key_prefix}{self._hash_url(url)}"
        await self.cache.set(key, "1", ttl=self.ttl_seconds)
