"""Tests for voice script generation."""
import pytest

from cache.voice_script_cache import VoiceScriptCache, VoiceScript
from services.voice_generator import get_or_generate_voice_script


class TestVoiceScriptCache:
    """Test voice script caching."""
    
    async def test_cache_miss_then_hit(self):
        """Test that cache miss followed by cache hit works."""
        cache = VoiceScriptCache(redis_url="redis://localhost:6379/0")
        await cache.connect()
        
        # Clear any existing
        await cache.invalidate("saas", "productivity")
        
        # First call - cache miss
        script = VoiceScript(
            script_text="Test script",
            industry="saas",
            product_category="productivity",
            generated_at=12345.0,
            model="gpt-4.1-mini",
            latency_ms=100,
        )
        await cache.set(script)
        
        # Second call - cache hit
        cached = await cache.get("saas", "productivity")
        assert cached is not None
        assert cached.script_text == "Test script"
        assert cached.cache_hit is True
    
    async def test_cache_key_determinism(self):
        """Test that same inputs produce same cache key."""
        cache = VoiceScriptCache()
        
        key1 = cache._make_key("Saas", "Productivity")
        key2 = cache._make_key("saas", "productivity")
        key3 = cache._make_key(" SAAS ", " PRODUCTIVITY ")
        
        assert key1 == key2 == key3


class TestVoiceScriptGeneration:
    """Test voice script generation."""
    
    async def test_fallback_on_error(self):
        """Test that fallback script is returned on generation error."""
        # This would test the fallback logic
        pass
