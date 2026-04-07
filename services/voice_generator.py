"""Voice script generation with cache-aside pattern."""
import time
import logging
from typing import Optional

from services.llm_router import generate_with_llm
from cache.voice_script_cache import voice_cache, VoiceScript


logger = logging.getLogger(__name__)


# Universal fallback script
UNIVERSAL_FALLBACK_SCRIPT = (
    "Hi {LEAD_NAME}, this is calling on behalf of our team. "
    "I know this is unexpected — I'll be brief. "
    "We've been helping {industry} companies like {COMPANY_NAME} "
    "save significant time and resources with {product_category} solutions. "
    "Would you have 15 minutes this week? "
    "I could do Thursday or Friday — whatever works for your schedule."
)

VOICE_SCRIPT_PROMPT = """Generate a natural AI voice call script for a sales outreach call.

Context: Industry={industry}, Product category={product_category}, Product={product_description}

Structure and timing:
- Opening (10s): Introduce caller, state reason in one sentence
- Pain point (20s): Specific, common challenge for {industry} companies
- Value prop (20s): How {product_category} addresses it (concrete, not generic)
- Objection handlers:
  * "Not interested" → acknowledge concern + pivot to 15-min discovery call
  * "Send an email" → confirm email + propose a specific call slot
- Close (10s): Propose two specific days for a 15-minute call

Personalization placeholders (fill at call time via string replacement, DO NOT fill now):
  {{LEAD_NAME}}, {{COMPANY_NAME}}

Target: 90 seconds at 140 words/minute. Output ONLY the script text, no stage labels."""


async def get_or_generate_voice_script(
    industry: str,
    product_category: str,
    product_description: str,
) -> VoiceScript:
    """
    Cache-aside pattern for voice script generation.
    
    1. Check cache (L1 → L2) → return if hit (<50ms)
    2. Generate with gpt-4.1-mini → cache → return
    3. On failure → return universal fallback
    """
    # Step 1: Cache lookup
    cached = await voice_cache.get(industry, product_category)
    if cached:
        return cached
    
    # Step 2: Generate
    t0 = time.monotonic()
    try:
        prompt = VOICE_SCRIPT_PROMPT.format(
            industry=industry,
            product_category=product_category,
            product_description=product_description,
        )
        
        content, actual_model, cost = await generate_with_llm(
            model="voice-model",
            messages=[{"role": "user", "content": prompt}],
            metadata={
                "channel": "voice",
                "industry": industry,
                "product_category": product_category,
                "cache_hit": False,
            },
            max_tokens=600,
            temperature=0.7,
        )
        
        latency_ms = int((time.monotonic() - t0) * 1000)
        
        script = VoiceScript(
            script_text=content.strip(),
            industry=industry,
            product_category=product_category,
            generated_at=time.time(),
            model=actual_model,
            latency_ms=latency_ms,
            cache_hit=False,
        )
        
        # Cache the result
        await voice_cache.set(script)
        
        logger.info("voice_script_generated", extra={
            "industry": industry,
            "product_category": product_category,
            "latency_ms": latency_ms,
            "model": actual_model,
            "cost_usd": cost,
        })
        
        return script
        
    except Exception as exc:
        latency_ms = int((time.monotonic() - t0) * 1000)
        logger.error("voice_script_generation_failed", extra={
            "industry": industry,
            "product_category": product_category,
            "error": str(exc),
        })
        
        # Step 3: Universal fallback
        return VoiceScript(
            script_text=UNIVERSAL_FALLBACK_SCRIPT,
            industry=industry,
            product_category=product_category,
            generated_at=time.time(),
            model="fallback",
            latency_ms=latency_ms,
            cache_hit=False,
        )


async def pre_generate_voice_scripts(combos: list[tuple[str, str, str]]):
    """
    Pre-generate voice scripts for upcoming campaigns.
    Runs at 9pm Day 2 for Day 3 calls.
    """
    generated = 0
    cached = 0
    
    for industry, product_category, product_description in combos:
        # Check cache first
        existing = await voice_cache.get(industry, product_category)
        if existing:
            cached += 1
            continue
        
        # Generate and cache
        try:
            await get_or_generate_voice_script(industry, product_category, product_description)
            generated += 1
        except Exception as exc:
            logger.error(f"Failed to pre-generate script for {industry}/{product_category}: {exc}")
    
    logger.info("voice_pregeneration_complete", extra={
        "generated": generated,
        "already_cached": cached,
        "total": len(combos),
    })
    
    return {"generated": generated, "cached": cached}
