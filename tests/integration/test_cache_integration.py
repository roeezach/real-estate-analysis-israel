"""
Integration tests for cache abstraction layer
Tests both Redis and in-memory cache (if available)
"""
import pytest
import asyncio
from src.services.shared.cache_abstraction import (
    CacheConnection,
    detect_cache_backend,
    CacheBackend
)


@pytest.mark.integration
@pytest.mark.asyncio
async def test_detect_cache_backend():
    """Test cache backend detection"""
    backend = detect_cache_backend()
    assert backend in [CacheBackend.REDIS, CacheBackend.MEMORY]


@pytest.mark.integration
@pytest.mark.asyncio
async def test_cache_connection():
    """Test cache connection"""
    cache = CacheConnection()
    await cache.connect()
    await cache.close()


@pytest.mark.integration
@pytest.mark.asyncio
async def test_set_and_get():
    """Test setting and getting values"""
    cache = CacheConnection()
    await cache.connect()
    
    try:
        # Set value
        await cache.set("test_key", "test_value")
        
        # Get value
        value = await cache.get("test_key")
        assert value == "test_value"
        
        # Get non-existent key
        value = await cache.get("nonexistent_key")
        assert value is None
        
    finally:
        await cache.close()


@pytest.mark.integration
@pytest.mark.asyncio
async def test_set_with_ttl():
    """Test setting values with TTL"""
    cache = CacheConnection()
    await cache.connect()
    
    try:
        # Set value with short TTL
        await cache.set("ttl_key", "ttl_value", ttl=2)
        
        # Value should exist immediately
        value = await cache.get("ttl_key")
        assert value == "ttl_value"
        
        # Wait for expiry
        await asyncio.sleep(3)
        
        # Value should be expired
        value = await cache.get("ttl_key")
        assert value is None
        
    finally:
        await cache.close()


@pytest.mark.integration
@pytest.mark.asyncio
async def test_delete():
    """Test deleting values"""
    cache = CacheConnection()
    await cache.connect()
    
    try:
        # Set value
        await cache.set("delete_key", "delete_value")
        
        # Verify exists
        value = await cache.get("delete_key")
        assert value == "delete_value"
        
        # Delete
        await cache.delete("delete_key")
        
        # Verify deleted
        value = await cache.get("delete_key")
        assert value is None
        
    finally:
        await cache.close()


@pytest.mark.integration
@pytest.mark.asyncio
async def test_exists():
    """Test checking if key exists"""
    cache = CacheConnection()
    await cache.connect()
    
    try:
        # Key should not exist
        exists = await cache.exists("exists_key")
        assert not exists
        
        # Set value
        await cache.set("exists_key", "exists_value")
        
        # Key should exist
        exists = await cache.exists("exists_key")
        assert exists
        
        # Delete
        await cache.delete("exists_key")
        
        # Key should not exist
        exists = await cache.exists("exists_key")
        assert not exists
        
    finally:
        await cache.close()


@pytest.mark.integration
@pytest.mark.asyncio
async def test_json_operations():
    """Test JSON set and get operations"""
    cache = CacheConnection()
    await cache.connect()
    
    try:
        # Test object
        test_obj = {
            "id": 123,
            "name": "Test Property",
            "price": 2500000,
            "features": ["parking", "elevator"],
            "metadata": {
                "created_at": "2024-01-01",
                "updated_at": "2024-01-02"
            }
        }
        
        # Set JSON
        await cache.set_json("json_key", test_obj)
        
        # Get JSON
        retrieved_obj = await cache.get_json("json_key")
        
        # Verify
        assert retrieved_obj == test_obj
        assert retrieved_obj["id"] == 123
        assert retrieved_obj["name"] == "Test Property"
        assert "parking" in retrieved_obj["features"]
        assert retrieved_obj["metadata"]["created_at"] == "2024-01-01"
        
        # Clean up
        await cache.delete("json_key")
        
    finally:
        await cache.close()


@pytest.mark.integration
@pytest.mark.asyncio
async def test_json_with_ttl():
    """Test JSON operations with TTL"""
    cache = CacheConnection()
    await cache.connect()
    
    try:
        test_obj = {"data": "test"}
        
        # Set with TTL
        await cache.set_json("json_ttl_key", test_obj, ttl=2)
        
        # Should exist immediately
        value = await cache.get_json("json_ttl_key")
        assert value == test_obj
        
        # Wait for expiry
        await asyncio.sleep(3)
        
        # Should be expired
        value = await cache.get_json("json_ttl_key")
        assert value is None
        
    finally:
        await cache.close()


@pytest.mark.integration
@pytest.mark.asyncio
async def test_concurrent_access():
    """Test concurrent cache access"""
    cache = CacheConnection()
    await cache.connect()
    
    try:
        # Set multiple values concurrently
        async def set_value(key, value):
            await cache.set(f"concurrent_{key}", value)
        
        tasks = [set_value(i, f"value_{i}") for i in range(10)]
        await asyncio.gather(*tasks)
        
        # Get all values concurrently
        async def get_value(key):
            return await cache.get(f"concurrent_{key}")
        
        tasks = [get_value(i) for i in range(10)]
        results = await asyncio.gather(*tasks)
        
        # Verify all values
        for i, result in enumerate(results):
            assert result == f"value_{i}"
        
        # Clean up
        for i in range(10):
            await cache.delete(f"concurrent_{i}")
        
    finally:
        await cache.close()


@pytest.mark.integration
@pytest.mark.asyncio
async def test_memory_cache_eviction():
    """Test in-memory cache eviction (only for memory backend)"""
    if detect_cache_backend() != CacheBackend.MEMORY:
        pytest.skip("Memory cache-specific test")
    
    cache = CacheConnection()
    await cache.connect()
    
    try:
        # Set many values to trigger eviction
        # Default max size is 10000, so set 11000 values
        for i in range(11000):
            await cache.set(f"evict_key_{i}", f"value_{i}")
        
        # Some early keys should be evicted
        # Check that at least some keys don't exist
        missing_count = 0
        for i in range(100):
            exists = await cache.exists(f"evict_key_{i}")
            if not exists:
                missing_count += 1
        
        # At least some should be evicted
        assert missing_count > 0
        
        # Recent keys should still exist
        for i in range(10900, 11000):
            exists = await cache.exists(f"evict_key_{i}")
            assert exists
        
    finally:
        await cache.close()
