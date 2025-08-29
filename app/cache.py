from __future__ import annotations
import asyncio
import time
import logging
from typing import Optional

try:
    from redis import asyncio as redis_async
except Exception:  # pragma: no cover
    redis_async = None  # type: ignore

logger = logging.getLogger("mlops_nlp")

class BaseCache:
    async def get(self, key: str) -> Optional[dict]:  # pragma: no cover - interface
        raise NotImplementedError
    async def set(self, key: str, value: dict, ttl: int) -> None:  # pragma: no cover - interface
        raise NotImplementedError

class MemoryCache(BaseCache):
    def __init__(self):
        self._data: dict[str, tuple[float, dict]] = {}
        self._lock = asyncio.Lock()

    async def get(self, key: str) -> Optional[dict]:
        async with self._lock:
            item = self._data.get(key)
            if not item:
                return None
            expires_at, value = item
            if time.time() > expires_at:
                self._data.pop(key, None)
                return None
            return value

    async def set(self, key: str, value: dict, ttl: int) -> None:
        async with self._lock:
            self._data[key] = (time.time() + ttl, value)

class RedisCache(BaseCache):
    def __init__(self, url: str):
        if redis_async is None:
            raise RuntimeError("redis-py not installed. Please add 'redis' package.")
        self._client = redis_async.from_url(url, encoding="utf-8", decode_responses=True)

    async def get(self, key: str) -> Optional[dict]:
        raw = await self._client.get(key)
        if not raw:
            return None
        import json
        return json.loads(raw)

    async def set(self, key: str, value: dict, ttl: int) -> None:
        import json
        await self._client.setex(key, ttl, json.dumps(value, ensure_ascii=False))
