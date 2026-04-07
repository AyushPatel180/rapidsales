"""Multi-layer cache for voice script generation."""
import hashlib
import json
import time
import logging
from dataclasses import dataclass, asdict
from typing import Optional
from functools import lru_cache as functools_lru_cache

import redis.asyncio as aioredis
from config import settings


logger = logging.getLogger(__name__)


@dataclass
class VoiceScript:
    """Voice script data model."""
    script_text: str
    industry: str
    product_category: str
    generated_at: float
    model: str
    latency_ms: int
    cache_hit: bool = False


class VoiceScriptCache:
    """
    Production multi-layer voice script cache.
    
    L1: In-process LRU (top 1000 scripts, <1ms access)
    L2: Redis (shared across instances, ~2ms, 7-day TTL)
    """
    
    CACHE_TTL_SECONDS = settings.VOICE_CACHE_TTL
    KEY_PREFIX = "voice_script:v1:"
    L1_MAX_SIZE = settings.L1_CACHE_SIZE
    
    def __init__(self, redis_url: str = None):
        self._redis_url = redis_url or settings.REDIS_URL
        self._redis: Optional[aioredis.Redis] = None
        self._l1: dict[str, dict] = {}
        self._metrics = {"hits_l1": 0, "hits_l2": 0, "misses": 0, "redis_errors": 0}
    
    async def connect(self):
        """Initialize Redis connection."""
        try:
            self._redis = aioredis.from_url(
                self._redis_url,
                encoding="utf-8",
                decode_responses=True,
                socket_connect_timeout=2,
                socket_timeout=2,
                max_connections=20,
            )
            await self._redis.ping()
            logger.info("VoiceScriptCache: Redis connected")
        except Exception as exc:
            logger.warning(f"VoiceScriptCache: Redis unavailable, L1 only ({exc})")
            self._redis = None
    
    def _make_key(self, industry: str, product_category: str) -> str:
        """Deterministic cache key from industry + product_category."""
        raw = f"{industry.strip().lower()}:{product_category.strip().lower()}"
        hashed = hashlib.sha256(raw.encode()).hexdigest()[:16]
        return f"{self.KEY_PREFIX}{hashed}"
    
    async def get(self, industry: str, product_category: str) -> Optional[VoiceScript]:
        """Tier 1 → Tier 2 lookup."""
        key = self._make_key(industry, product_category)
        
        # L1: in-process (<1ms)
        if key in self._l1:
            self._metrics["hits_l1"] += 1
            logger.debug("cache_hit", extra={"tier": "L1", "key": key})
            return VoiceScript(**self._l1[key], cache_hit=True)
        
        # L2: Redis (~2ms)
        if self._redis:
            try:
                raw = await self._redis.get(key)
                if raw:
                    data = json.loads(raw)
                    self._l1_set(key, data)
                    self._metrics["hits_l2"] += 1
                    logger.debug("cache_hit", extra={"tier": "L2", "key": key})
                    return VoiceScript(**data, cache_hit=True)
            except Exception as exc:
                self._metrics["redis_errors"] += 1
                logger.error(f"Redis GET error: {exc}")
        
        self._metrics["misses"] += 1
        logger.info("cache_miss", extra={"key": key, "industry": industry, "product_category": product_category})
        return None
    
    async def set(self, script: VoiceScript) -> bool:
        """Write-through: L1 always; L2 if available."""
        key = self._make_key(script.industry, script.product_category)
        payload = {
            "script_text": script.script_text,
            "industry": script.industry,
            "product_category": script.product_category,
            "generated_at": script.generated_at,
            "model": script.model,
            "latency_ms": script.latency_ms,
        }
        
        self._l1_set(key, payload)
        
        if self._redis:
            try:
                await self._redis.setex(key, self.CACHE_TTL_SECONDS, json.dumps(payload))
                return True
            except Exception as exc:
                self._metrics["redis_errors"] += 1
                logger.error(f"Redis SET error: {exc}")
                return False
        return True
    
    async def invalidate(self, industry: str, product_category: str) -> bool:
        """Manual invalidation for product description updates."""
        key = self._make_key(industry, product_category)
        self._l1.pop(key, None)
        
        if self._redis:
            try:
                deleted = await self._redis.delete(key)
                return deleted > 0
            except Exception as exc:
                logger.error(f"Redis DELETE error: {exc}")
                return False
        return True
    
    async def flush_all(self) -> int:
        """Global flush after model upgrade or prompt change."""
        count = len(self._l1)
        self._l1.clear()
        
        if self._redis:
            try:
                keys = await self._redis.keys(f"{self.KEY_PREFIX}*")
                if keys:
                    return await self._redis.delete(*keys)
            except Exception as exc:
                logger.error(f"Redis FLUSH error: {exc}")
        
        return count
    
    def get_metrics(self) -> dict:
        """Cache performance for observability dashboard."""
        total = self._metrics["hits_l1"] + self._metrics["hits_l2"] + self._metrics["misses"]
        hit_rate = (self._metrics["hits_l1"] + self._metrics["hits_l2"]) / total if total > 0 else 0.0
        
        return {
            "hit_rate_overall": round(hit_rate, 3),
            "hit_rate_l1": round(self._metrics["hits_l1"] / total, 3) if total > 0 else 0,
            "hit_rate_l2": round(self._metrics["hits_l2"] / total, 3) if total > 0 else 0,
            "misses": self._metrics["misses"],
            "redis_errors": self._metrics["redis_errors"],
            "l1_size": len(self._l1),
            "redis_connected": self._redis is not None,
        }
    
    def _l1_set(self, key: str, data: dict):
        """Insert into L1 with LRU eviction."""
        self._l1[key] = data
        while len(self._l1) > self.L1_MAX_SIZE:
            oldest = min(self._l1, key=lambda k: self._l1[k].get("generated_at", 0))
            del self._l1[oldest]


# Global cache instance
voice_cache = VoiceScriptCache()
