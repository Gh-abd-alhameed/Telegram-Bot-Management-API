"""Redis caching module for FastAPI async applications.

Provides a simple async Redis client wrapper with get/set/delete operations
and TTL-based caching for dashboard endpoints.

Connection settings are read from the environment (loaded by the entry
points before this module is imported):

* ``REDIS_URL``      - the Redis address, e.g. ``redis://localhost:6379/0``.
  An ``http://`` prefix is normalized to ``redis://`` because the Redis
  wire protocol is not HTTP.
* ``REDIS_PASSWORD`` - optional password (AUTH). It is applied without
  ever being logged or written to documentation.

The module follows the project rule in ``core/config.py``: it never loads
the environment file itself, so the entry points (``main.py``,
``tests/conftest.py``) must call ``load_dotenv()`` first.
"""

import logging
import os
from typing import Optional

import redis.asyncio as aioredis

logger = logging.getLogger(__name__)

# Prefix used by every cache key this application writes, so a shared Redis
# instance can be flushed per-application without touching other data.
KEY_PREFIX = "app:cache:"


def build_redis_url() -> str:
    """Build the Redis connection URL from the environment.

    ``REDIS_URL`` is normalized (``http://`` -> ``redis://``) and the
    ``REDIS_PASSWORD`` is embedded in the URL credentials position when it
    is set. Neither value is ever logged.
    """
    raw_url = os.getenv("REDIS_URL", "redis://localhost:6379/0").strip()

    # The Redis protocol is not HTTP; accept an http(s) URL as a convenience
    # and rewrite the scheme so ``redis.asyncio.from_url`` accepts it.
    if raw_url.startswith("http://"):
        raw_url = "redis://" + raw_url[len("http://"):]
    elif raw_url.startswith("https://"):
        raw_url = "redis://" + raw_url[len("https://"):]

    password = os.getenv("REDIS_PASSWORD", "").strip()
    if password:
        # redis://:<password>@host:port/db  (empty username, password only)
        if "://" in raw_url and "@" not in raw_url:
            scheme, rest = raw_url.split("://", 1)
            raw_url = f"{scheme}::{password}@{rest}"

    return raw_url


class RedisCache:
    """Async Redis cache with TTL support and graceful degradation.

    Every operation catches its own connection errors and logs a warning:
    a Redis outage must never take a dashboard endpoint down, it only
    costs a cache miss and the request falls through to PostgreSQL.
    """

    def __init__(
        self,
        url: Optional[str] = None,
        default_ttl: int = 60,
    ):
        if url is None:
            url = build_redis_url()
        # decode_responses=True: values come back as ``str``, not ``bytes``.
        self._client = aioredis.from_url(url, decode_responses=True)
        self.default_ttl = default_ttl
        self._available: Optional[bool] = None

    async def ping(self) -> bool:
        """Check the connection once. Used by the startup sequence only."""
        try:
            await self._client.ping()
            self._available = True
            return True
        except Exception as exc:
            self._available = False
            logger.warning("Redis ping failed (cache disabled): %s", type(exc).__name__)
            return False

    async def get(self, key: str) -> Optional[str]:
        """Retrieve a cached value. Returns ``None`` on a miss or a failure."""
        try:
            return await self._client.get(KEY_PREFIX + key)
        except Exception as exc:
            logger.warning("Redis GET failed for key %s%s: %s", KEY_PREFIX, key, type(exc).__name__)
            return None

    async def set(self, key: str, value: str, ttl: Optional[int] = None) -> bool:
        """Store a value with a TTL (seconds). Returns ``True`` on success."""
        try:
            await self._client.set(KEY_PREFIX + key, value, ex=ttl or self.default_ttl)
            return True
        except Exception as exc:
            logger.warning("Redis SET failed for key %s%s: %s", KEY_PREFIX, key, type(exc).__name__)
            return False

    async def delete(self, *keys: str) -> int:
        """Delete one or more keys. Returns the number of keys removed."""
        if not keys:
            return 0
        try:
            return int(await self._client.delete(*(KEY_PREFIX + k for k in keys)))
        except Exception as exc:
            logger.warning("Redis DELETE failed: %s", type(exc).__name__)
            return 0

    async def invalidate_prefix(self, prefix: str) -> int:
        """Delete all keys matching ``prefix*`` using SCAN (non-blocking)."""
        count = 0
        cursor = 0
        full_pattern = KEY_PREFIX + prefix + "*"
        try:
            while True:
                cursor, keys = await self._client.scan(
                    cursor, match=full_pattern, count=100
                )
                if keys:
                    await self._client.delete(*keys)
                    count += len(keys)
                if cursor == 0:
                    break
        except Exception as exc:
            logger.warning("Redis SCAN/DELETE failed for prefix %s: %s", prefix, type(exc).__name__)
        return count

    async def invalidate_prefixes(self, *prefixes: str) -> int:
        """Delete all keys matching any of the given prefixes.

        A write operation usually invalidates more than one key family at
        once (the resource list/detail keys plus the dashboard aggregates),
        so the write paths call this with every affected prefix.
        """
        total = 0
        for prefix in prefixes:
            total += await self.invalidate_prefix(prefix)
        return total

    async def close(self) -> None:
        """Close the underlying connection pool."""
        try:
            await self._client.aclose()
        except Exception as exc:
            logger.warning("Redis close failed: %s", type(exc).__name__)


# Module-level singleton. ``initialize_cache`` replaces it at startup so the
# real URL/password from the environment are used; tests may inject a fake.
_cache: Optional[RedisCache] = None


def initialize_cache(default_ttl: int = 60) -> RedisCache:
    """Create (or replace) the process-wide cache instance."""
    global _cache
    if _cache is not None:
        # Close the previous instance before replacing it.
        import asyncio
        try:
            asyncio.get_running_loop().create_task(_cache.close())
        except RuntimeError:
            pass
    _cache = RedisCache(default_ttl=default_ttl)
    return _cache


async def get_cache() -> RedisCache:
    """Return the global cache, creating a lazily-configured one if needed.

    The lazy path exists for tests and tooling; the real application calls
    ``initialize_cache`` from the lifespan handler before serving traffic.
    """
    global _cache
    if _cache is None:
        _cache = RedisCache()
    return _cache


async def close_cache() -> None:
    """Close and discard the global cache instance (shutdown path)."""
    global _cache
    if _cache is not None:
        await _cache.close()
        _cache = None
