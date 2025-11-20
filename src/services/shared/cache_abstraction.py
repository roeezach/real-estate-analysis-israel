"""
Cache abstraction layer - supports both Redis and in-memory caching
Automatically detects which cache backend is configured and uses it
"""
import os
import logging
from typing import Optional, Any
from enum import Enum
import json
from functools import lru_cache
import asyncio
from datetime import timedelta

logger = logging.getLogger(__name__)


class CacheBackend(Enum):
    """Available cache backends"""
    REDIS = "redis"
    MEMORY = "memory"


def detect_cache_backend() -> CacheBackend:
    """
    Detect which cache backend is configured
    
    Priority:
    1. REDIS if REDIS_CONNECTION_STRING is set
    2. MEMORY as fallback (low-cost mode)
    
    Returns:
        CacheBackend enum value
    """
    if os.getenv("REDIS_CONNECTION_STRING") or os.getenv("REDIS_HOST"):
        logger.info("Using Redis cache backend")
        return CacheBackend.REDIS
    else:
        logger.info("Using in-memory cache backend (low-cost mode)")
        return CacheBackend.MEMORY


class InMemoryCache:
    """Simple in-memory cache with TTL support"""
    
    def __init__(self, max_size: int = 10000):
        """
        Initialize in-memory cache
        
        Args:
            max_size: Maximum number of items to cache
        """
        self._cache: Dict[str, tuple[Any, float]] = {}
        self._max_size = max_size
        self._lock = asyncio.Lock()
        
    async def get(self, key: str) -> Optional[str]:
        """
        Get value from cache
        
        Args:
            key: Cache key
            
        Returns:
            Cached value or None if not found/expired
        """
        async with self._lock:
            if key in self._cache:
                value, expiry = self._cache[key]
                
                # Check if expired
                if expiry > 0 and asyncio.get_event_loop().time() > expiry:
                    del self._cache[key]
                    return None
                    
                return value
                
            return None
            
    async def set(self, key: str, value: str, ttl: Optional[int] = None):
        """
        Set value in cache
        
        Args:
            key: Cache key
            value: Value to cache
            ttl: Time to live in seconds (None = no expiry)
        """
        async with self._lock:
            # Calculate expiry time
            expiry = 0
            if ttl:
                expiry = asyncio.get_event_loop().time() + ttl
                
            # Add to cache
            self._cache[key] = (value, expiry)
            
            # Evict oldest items if cache is full
            if len(self._cache) > self._max_size:
                # Remove 10% of oldest items
                items_to_remove = int(self._max_size * 0.1)
                for _ in range(items_to_remove):
                    self._cache.pop(next(iter(self._cache)))
                    
    async def delete(self, key: str):
        """
        Delete value from cache
        
        Args:
            key: Cache key
        """
        async with self._lock:
            self._cache.pop(key, None)
            
    async def exists(self, key: str) -> bool:
        """
        Check if key exists in cache
        
        Args:
            key: Cache key
            
        Returns:
            True if key exists and not expired
        """
        value = await self.get(key)
        return value is not None
        
    async def clear(self):
        """Clear all cached values"""
        async with self._lock:
            self._cache.clear()


class CacheConnection:
    """
    Unified cache connection interface
    Automatically uses Redis or in-memory cache based on configuration
    """
    
    def __init__(self):
        """Initialize cache connection"""
        self.backend = detect_cache_backend()
        self._client = None
        self._memory_cache = None
        
    async def connect(self):
        """Connect to the cache backend"""
        if self.backend == CacheBackend.REDIS:
            await self._connect_redis()
        else:  # MEMORY
            self._memory_cache = InMemoryCache()
            
        logger.info(f"Connected to {self.backend.value} cache")
        
    async def _connect_redis(self):
        """Connect to Redis"""
        try:
            import redis.asyncio as redis
            
            # Get connection string
            conn_str = os.getenv("REDIS_CONNECTION_STRING")
            
            if conn_str:
                # Parse connection string
                self._client = redis.from_url(conn_str, decode_responses=True)
            else:
                # Use individual parameters
                host = os.getenv("REDIS_HOST", "localhost")
                port = int(os.getenv("REDIS_PORT", "6379"))
                password = os.getenv("REDIS_PASSWORD")
                
                self._client = redis.Redis(
                    host=host,
                    port=port,
                    password=password,
                    decode_responses=True
                )
                
            # Test connection
            await self._client.ping()
            logger.info("Connected to Redis")
            
        except ImportError:
            raise ImportError(
                "redis is required for Redis support. "
                "Install it with: pip install redis"
            )
            
    async def get(self, key: str) -> Optional[str]:
        """
        Get value from cache
        
        Args:
            key: Cache key
            
        Returns:
            Cached value or None if not found
        """
        if self.backend == CacheBackend.REDIS:
            return await self._client.get(key)
        else:  # MEMORY
            return await self._memory_cache.get(key)
            
    async def set(self, key: str, value: str, ttl: Optional[int] = None):
        """
        Set value in cache
        
        Args:
            key: Cache key
            value: Value to cache
            ttl: Time to live in seconds (None = no expiry)
        """
        if self.backend == CacheBackend.REDIS:
            if ttl:
                await self._client.setex(key, ttl, value)
            else:
                await self._client.set(key, value)
        else:  # MEMORY
            await self._memory_cache.set(key, value, ttl)
            
    async def delete(self, key: str):
        """
        Delete value from cache
        
        Args:
            key: Cache key
        """
        if self.backend == CacheBackend.REDIS:
            await self._client.delete(key)
        else:  # MEMORY
            await self._memory_cache.delete(key)
            
    async def exists(self, key: str) -> bool:
        """
        Check if key exists in cache
        
        Args:
            key: Cache key
            
        Returns:
            True if key exists
        """
        if self.backend == CacheBackend.REDIS:
            return await self._client.exists(key) > 0
        else:  # MEMORY
            return await self._memory_cache.exists(key)
            
    async def get_json(self, key: str) -> Optional[Any]:
        """
        Get JSON value from cache
        
        Args:
            key: Cache key
            
        Returns:
            Deserialized JSON value or None
        """
        value = await self.get(key)
        if value:
            try:
                return json.loads(value)
            except json.JSONDecodeError:
                logger.error(f"Failed to decode JSON for key {key}")
                return None
        return None
        
    async def set_json(self, key: str, value: Any, ttl: Optional[int] = None):
        """
        Set JSON value in cache
        
        Args:
            key: Cache key
            value: Value to serialize and cache
            ttl: Time to live in seconds
        """
        json_value = json.dumps(value)
        await self.set(key, json_value, ttl)
        
    async def close(self):
        """Close the cache connection"""
        if self.backend == CacheBackend.REDIS:
            if self._client:
                await self._client.close()
                self._client = None
        else:  # MEMORY
            if self._memory_cache:
                await self._memory_cache.clear()
                self._memory_cache = None
                
        logger.info(f"Closed {self.backend.value} cache connection")


# Convenience function
async def create_connection() -> CacheConnection:
    """
    Create and connect to the cache
    
    Returns:
        Connected cache connection
    """
    cache = CacheConnection()
    await cache.connect()
    return cache
