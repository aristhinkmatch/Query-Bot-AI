from typing import Any, Optional
import json
import hashlib
from datetime import datetime, timedelta
import asyncio
from functools import wraps

class SimpleCache:
    """Simple in-memory cache with TTL support"""

    def __init__(self):
        self.cache = {}
        self._cleanup_task = None

    def _get_key(self, key: str) -> str:
        """Generate cache key"""
        if isinstance(key, str):
            return hashlib.md5(key.encode()).hexdigest()
        return hashlib.md5(json.dumps(key, sort_keys=True).encode()).hexdigest()

    def set(self, key: str, value: Any, ttl_seconds: int = 300) -> None:
        """Set cache value with TTL"""
        cache_key = self._get_key(key)
        expires_at = datetime.now() + timedelta(seconds=ttl_seconds)
        self.cache[cache_key] = {
            'value': value,
            'expires_at': expires_at
        }

    def get(self, key: str) -> Optional[Any]:
        """Get cache value if not expired"""
        cache_key = self._get_key(key)
        if cache_key in self.cache:
            item = self.cache[cache_key]
            if datetime.now() < item['expires_at']:
                return item['value']
            else:
                # Remove expired item
                del self.cache[cache_key]
        return None

    def delete(self, key: str) -> None:
        """Delete cache entry"""
        cache_key = self._get_key(key)
        if cache_key in self.cache:
            del self.cache[cache_key]

    def clear(self) -> None:
        """Clear all cache entries"""
        self.cache.clear()

    async def cleanup_expired(self) -> None:
        """Periodically clean up expired entries"""
        while True:
            await asyncio.sleep(60)  # Clean up every minute
            current_time = datetime.now()
            expired_keys = [
                key for key, item in self.cache.items()
                if current_time >= item['expires_at']
            ]
            for key in expired_keys:
                del self.cache[key]

# Global cache instance
cache = SimpleCache()

def cached(ttl_seconds: int = 300):
    """Decorator for caching function results"""
    def decorator(func):
        @wraps(func)
        async def wrapper(*args, **kwargs):
            # Create cache key from function name and arguments
            key_parts = [func.__name__]
            key_parts.extend(str(arg) for arg in args)
            key_parts.extend(f"{k}:{v}" for k, v in kwargs.items())
            cache_key = "|".join(key_parts)

            # Check cache
            cached_result = cache.get(cache_key)
            if cached_result is not None:
                return cached_result

            # Execute function
            result = await func(*args, **kwargs)

            # Cache result
            cache.set(cache_key, result, ttl_seconds)
            return result

        return wrapper
    return decorator