"""Semantic similarity cache for email templates."""
import hashlib
import json
import time
from dataclasses import dataclass
from typing import Optional

import numpy as np
import redis.asyncio as aioredis

try:
    from sentence_transformers import SentenceTransformer
except ImportError:  # pragma: no cover - optional dependency
    SentenceTransformer = None

from config import settings


@dataclass
class EmailTemplate:
    """Email template data model."""
    email_text: str
    industry: str
    product_category: str
    lead_segment: str
    generated_at: float
    model: str


class EmailSemanticCache:
    """
    Semantic similarity cache for email generation.
    
    Uses embeddings to find similar (industry + product_category + lead_segment)
    combinations. Similarity threshold: 0.92
    """
    
    SIMILARITY_THRESHOLD = settings.EMAIL_SEMANTIC_THRESHOLD
    TTL_SECONDS = settings.EMAIL_CACHE_TTL
    KEY_PREFIX = "email_semantic:v1:"
    
    def __init__(self, redis_url: str = None, embedding_model: str = "all-MiniLM-L6-v2"):
        self.redis_url = redis_url or settings.REDIS_URL
        self.embedding_model = embedding_model
        self.encoder = None
        self._redis: Optional[aioredis.Redis] = None
        self._metrics = {"hits": 0, "misses": 0, "redis_errors": 0}
    
    async def connect(self):
        """Initialize Redis connection."""
        try:
            self._redis = aioredis.from_url(
                self.redis_url,
                encoding="utf-8",
                decode_responses=True,
            )
            await self._redis.ping()
        except Exception:
            self._redis = None
    
    def _make_key(self, embedding: np.ndarray) -> str:
        """Hash embedding to create deterministic key."""
        embedding_bytes = embedding.tobytes()
        return f"{self.KEY_PREFIX}{hashlib.sha256(embedding_bytes).hexdigest()[:16]}"
    
    def _compute_embedding(self, industry: str, product_category: str, lead_segment: str) -> np.ndarray:
        """Compute embedding for template dimensions."""
        query_text = f"{industry}:{product_category}:{lead_segment}"
        if SentenceTransformer is not None:
            if self.encoder is None:
                self.encoder = SentenceTransformer(self.embedding_model)
            return np.array(self.encoder.encode(query_text))

        tokens = [token for token in query_text.lower().replace(":", " ").split() if token]
        vector = np.zeros(32, dtype=float)
        for token in tokens:
            bucket = int(hashlib.sha256(token.encode()).hexdigest(), 16) % len(vector)
            vector[bucket] += 1.0
        norm = np.linalg.norm(vector)
        return vector if norm == 0 else vector / norm
    
    async def get(self, industry: str, product_category: str, lead_segment: str) -> Optional[str]:
        """Check for semantically similar cached email."""
        if not self._redis:
            self._metrics["misses"] += 1
            return None

        query_embedding = self._compute_embedding(industry, product_category, lead_segment)
        
        try:
            async for cache_key in self._redis.scan_iter(f"{self.KEY_PREFIX}*"):
                cached = await self._redis.get(cache_key)
                if not cached:
                    continue

                data = json.loads(cached)
                stored_embedding = np.array(data["embedding"])
                similarity = np.dot(query_embedding, stored_embedding) / (
                    np.linalg.norm(query_embedding) * np.linalg.norm(stored_embedding)
                )

                if similarity >= self.SIMILARITY_THRESHOLD:
                    self._metrics["hits"] += 1
                    return data["email_text"]
        except Exception:
            self._metrics["redis_errors"] += 1
        
        self._metrics["misses"] += 1
        return None
    
    async def set(self, industry: str, product_category: str, lead_segment: str, email_text: str, model: str):
        """Cache email with its embedding."""
        embedding = self._compute_embedding(industry, product_category, lead_segment)
        cache_key = self._make_key(embedding)
        
        data = {
            "email_text": email_text,
            "embedding": embedding.tolist(),
            "industry": industry,
            "product_category": product_category,
            "lead_segment": lead_segment,
            "generated_at": time.time(),
            "model": model,
        }
        
        if not self._redis:
            return
        await self._redis.setex(cache_key, self.TTL_SECONDS, json.dumps(data))
    
    def get_metrics(self) -> dict:
        """Cache metrics."""
        total = self._metrics["hits"] + self._metrics["misses"]
        return {
            "hit_rate": round(self._metrics["hits"] / total, 3) if total > 0 else 0,
            "hits": self._metrics["hits"],
            "misses": self._metrics["misses"],
            "redis_errors": self._metrics["redis_errors"],
            "redis_connected": self._redis is not None,
        }


email_cache = EmailSemanticCache()
