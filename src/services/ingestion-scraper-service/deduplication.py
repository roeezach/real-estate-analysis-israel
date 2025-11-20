"""
Deduplication Service using Redis
Prevents duplicate processing of the same listing URLs
"""
import hashlib
import os
from redis import Redis


class DeduplicationService:
    def __init__(self):
        redis_host = os.getenv("REDIS_HOST", "localhost")
        redis_port = int(os.getenv("REDIS_PORT", 6379))
        self.redis_client = Redis(host=redis_host, port=redis_port, decode_responses=True)
        self.key_prefix = "listing:seen:"
        self.ttl_seconds = 60 * 60 * 24 * 7  # 7 days
    
    def _hash_url(self, url: str) -> str:
        """Create a hash of the URL for storage"""
        return hashlib.sha256(url.encode()).hexdigest()
    
    def is_duplicate(self, url: str) -> bool:
        """Check if URL has been seen before"""
        key = f"{self.key_prefix}{self._hash_url(url)}"
        return self.redis_client.exists(key) > 0
    
    def mark_seen(self, url: str):
        """Mark a URL as seen with TTL"""
        key = f"{self.key_prefix}{self._hash_url(url)}"
        self.redis_client.setex(key, self.ttl_seconds, "1")
