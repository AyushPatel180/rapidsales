"""Tests for WhatsApp task execution."""
import importlib
import sys
import types


class AsyncRedisStub:
    """Small async Redis stub for task-level tests."""

    def __init__(self):
        self.values = {}
        self.closed = False

    @classmethod
    def from_url(cls, *args, **kwargs):
        return cls()

    async def get(self, key):
        return self.values.get(key)

    async def setex(self, key, ttl, value):
        self.values[key] = value

    async def aclose(self):
        self.closed = True


class TestWhatsAppTask:
    """Test WhatsApp batch task behavior."""

    def test_batch_uses_async_cache_client(self, monkeypatch):
        """Task should process leads without retrying on cache operations."""
        celery_module = types.ModuleType("celery")
        celery_exceptions = types.ModuleType("celery.exceptions")

        def shared_task(*decorator_args, **decorator_kwargs):
            def decorator(func):
                func.run = func
                return func
            return decorator

        class MaxRetriesExceededError(Exception):
            pass

        celery_module.shared_task = shared_task
        celery_exceptions.MaxRetriesExceededError = MaxRetriesExceededError
        monkeypatch.setitem(sys.modules, "celery", celery_module)
        monkeypatch.setitem(sys.modules, "celery.exceptions", celery_exceptions)

        whatsapp = importlib.import_module("tasks.whatsapp")

        async def fake_generate_whatsapp_message(lead, product, cache_client):
            await cache_client.setex("cache-key", 60, "Hello from cache")
            return {
                "message": "Hello from RapidSales",
                "cache_hit": False,
                "model": "test-model",
                "cost_usd": 0.01,
            }

        monkeypatch.setattr(whatsapp.redis, "Redis", AsyncRedisStub)
        monkeypatch.setattr(whatsapp, "generate_whatsapp_message", fake_generate_whatsapp_message)

        task_self = types.SimpleNamespace(
            request=types.SimpleNamespace(retries=0),
            retry=lambda **kwargs: None,
        )

        result = whatsapp.send_whatsapp_batch.run(task_self, "campaign_123", ["lead_001", "lead_002"])

        assert result == {
            "sent": 2,
            "failed": 0,
            "cached": 0,
            "generated": 2,
        }
