"""WhatsApp message generation with exact-match caching."""
import hashlib
import logging

from services.llm_router import generate_with_llm


logger = logging.getLogger(__name__)


def _cache_key(industry: str, product_category: str, lead_segment: str) -> str:
    raw = f"{industry.strip().lower()}:{product_category.strip().lower()}:{lead_segment.strip().lower()}"
    return f"whatsapp:v1:{hashlib.sha256(raw.encode()).hexdigest()[:16]}"


WHATSAPP_PROMPT = """Generate a WhatsApp outreach message for a sales lead.

Lead: Industry={industry}, Company={company_name}, Role={lead_role}
Product: {product_description}

Requirements:
- 3-4 sentences max
- Tone: professional but conversational
- Single, clear CTA (one specific next step)
- No bullet points, no subject line

Output ONLY the message text."""

WHATSAPP_FALLBACK_TEMPLATE = (
    "Hi {lead_name}, I wanted to reach out about {product_name} — "
    "it's been helping {industry} companies like {company_name} with {value_prop}. "
    "Worth a 10-minute call?"
)


async def generate_whatsapp_message(
    lead: dict,
    product: dict,
    cache_client,
) -> dict:
    """
    Generate WhatsApp message with exact-match caching.
    
    Cache key: hash(industry + product_category + lead_segment)
    """
    # Build cache key
    industry = lead.get("industry", "")
    product_category = product.get("category", "")
    lead_segment = lead.get("segment", "default")
    
    cache_key = _cache_key(industry, product_category, lead_segment)
    
    # Check cache
    cached = await cache_client.get(cache_key)
    if cached:
        return {
            "message": cached,
            "cache_hit": True,
            "model": "cache",
            "cost_usd": 0,
        }
    
    # Generate
    try:
        prompt = WHATSAPP_PROMPT.format(
            industry=industry,
            company_name=lead.get("company_name", ""),
            lead_role=lead.get("role", ""),
            product_description=product.get("description", ""),
        )
        
        content, actual_model, cost = await generate_with_llm(
            model="whatsapp-model",
            messages=[{"role": "user", "content": prompt}],
            metadata={
                "channel": "whatsapp",
                "lead_id": lead.get("id"),
                "client_id": lead.get("client_id"),
                "campaign_id": lead.get("campaign_id"),
                "cache_hit": False,
            },
            max_tokens=250,
            temperature=0.7,
        )
        
        # Cache result (1 hour TTL)
        await cache_client.setex(cache_key, 3600, content.strip())
        
        return {
            "message": content.strip(),
            "cache_hit": False,
            "model": actual_model,
            "cost_usd": cost,
        }
        
    except Exception as exc:
        logger.error(f"WhatsApp generation failed: {exc}")
        
        # Fallback template
        fallback = WHATSAPP_FALLBACK_TEMPLATE.format(
            lead_name=lead.get("name", ""),
            product_name=product.get("name", ""),
            industry=industry,
            company_name=lead.get("company_name", ""),
            value_prop=product.get("value_prop", ""),
        )
        
        return {
            "message": fallback,
            "cache_hit": False,
            "model": "fallback",
            "cost_usd": 0,
        }
