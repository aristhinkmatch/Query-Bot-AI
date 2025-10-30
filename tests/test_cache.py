import pytest
import asyncio
from unittest.mock import patch
from src.cache import SimpleCache, cached

class TestSimpleCache:
    @pytest.fixture
    def cache(self):
        return SimpleCache()

    def test_set_and_get(self, cache):
        cache.set("test_key", "test_value")
        assert cache.get("test_key") == "test_value"

    def test_get_nonexistent_key(self, cache):
        assert cache.get("nonexistent") is None

    def test_cache_expiration(self, cache):
        import time
        cache.set("test_key", "test_value", ttl_seconds=1)
        assert cache.get("test_key") == "test_value"

        time.sleep(1.1)  # Wait for expiration
        assert cache.get("test_key") is None

    def test_delete_key(self, cache):
        cache.set("test_key", "test_value")
        assert cache.get("test_key") == "test_value"

        cache.delete("test_key")
        assert cache.get("test_key") is None

    def test_clear_cache(self, cache):
        cache.set("key1", "value1")
        cache.set("key2", "value2")
        assert cache.get("key1") == "value1"
        assert cache.get("key2") == "value2"

        cache.clear()
        assert cache.get("key1") is None
        assert cache.get("key2") is None

    def test_key_hashing(self, cache):
        # Same logical key should produce same hash
        cache.set("test", "value1")
        cache.set("test", "value2")  # Overwrite
        assert cache.get("test") == "value2"

@pytest.mark.asyncio
class TestCachedDecorator:
    async def test_cached_function(self):
        call_count = 0

        @cached(ttl_seconds=60)
        async def test_function(x, y=10):
            nonlocal call_count
            call_count += 1
            return x + y

        # First call
        result1 = await test_function(5, y=15)
        assert result1 == 20
        assert call_count == 1

        # Second call with same args should use cache
        result2 = await test_function(5, y=15)
        assert result2 == 20
        assert call_count == 1  # Should not increment

        # Third call with different args
        result3 = await test_function(10, y=15)
        assert result3 == 25
        assert call_count == 2  # Should increment