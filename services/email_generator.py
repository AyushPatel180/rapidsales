"""Email generation with semantic cache and quality gate."""
import time
import logging
from typing import Optional, Tuple

from tenacity import retry, stop_after_attempt, wait_exponential
from services.llm_router import generate_with_llm
from cache.email_semantic_cache import email_cache


logger = logging.getLogger(__name__)


EMAIL_PROMPT = """Generate a persuasive email for a sales lead follow-up.

Lead: Industry={industry}, Company={company_name}, Role={lead_role}
Product: {product_description}
Previous: WhatsApp message sent Day 1, no response

Requirements:
- Subject line: concise, compelling
- 3 short paragraphs (pain point, value prop, CTA)
- Total: 50-300 words
- Professional but warm tone

Output format:
SUBJECT: [subject line]

BODY:
[email body]"""

EMAIL_FALLBACK_TEMPLATES = {
    "saas": "SUBJECT: Streamline your {industry} operations\n\nBODY:\nHi {lead_name},\n\nI noticed you downloaded our guide on {product_category} solutions. Many {industry} teams struggle with manual workflows — our platform automates the repetitive parts so you can focus on strategy.\n\nWorth a 15-minute call to see if it fits your setup?\n\nBest,",
    "default": "SUBJECT: Quick follow-up on {product_name}\n\nBODY:\nHi {lead_name},\n\nI reached out earlier about {product_name}. Wanted to follow up in case it got buried.\n\nCan we find 15 minutes this week?\n\nBest,",
}

# Quality gate spam words
SPAM_WORDS = {"guaranteed", "free", "urgent", "act now", "limited time", "click here", "order now"}


def passes_quality_gate(email_text: str) -> Tuple[bool, str]:
    """
    Quality gate for generated emails.
    
    Returns: (passed, reason)
    """
    # Check structure
    if not email_text.strip().startswith("SUBJECT:"):
        return False, "missing_subject"
    
    if "BODY:" not in email_text:
        return False, "missing_body_marker"
    
    # Check length
    word_count = len(email_text.split())
    if word_count < 50:
        return False, "too_short"
    if word_count > 300:
        return False, "too_long"
    
    # Check spam words
    email_lower = email_text.lower()
    found_spam = [w for w in SPAM_WORDS if w in email_lower]
    if found_spam:
        return False, f"spam_words: {found_spam}"
    
    # Check for unsubstituted placeholders
    if "{" in email_text and "}" in email_text:
        return False, "unsubstituted_placeholders"
    
    return True, "passed"


@retry(
    stop=stop_after_attempt(2),
    wait=wait_exponential(multiplier=1, min=1, max=5),
)
async def generate_email_with_retry(
    lead: dict,
    product: dict,
    temperature: float = 0.7,
) -> Tuple[str, str, float]:
    """Generate email with retry and temperature fallback."""
    industry = lead.get("industry", "")
    product_category = product.get("category", "")
    lead_segment = lead.get("segment", "default")
    
    # Check semantic cache
    cached = await email_cache.get(industry, product_category, lead_segment)
    if cached:
        return cached, "cache", 0.0
    
    # Generate
    prompt = EMAIL_PROMPT.format(
        industry=industry,
        company_name=lead.get("company_name", ""),
        lead_role=lead.get("role", ""),
        product_description=product.get("description", ""),
    )
    
    content, actual_model, cost = await generate_with_llm(
        model="email-model",
        messages=[{"role": "user", "content": prompt}],
        metadata={
            "channel": "email",
            "lead_id": lead.get("id"),
            "client_id": lead.get("client_id"),
            "cache_hit": False,
        },
        max_tokens=500,
        temperature=temperature,
    )
    
    return content, actual_model, cost


async def generate_email(lead: dict, product: dict) -> dict:
    """
    Generate email with semantic cache, quality gate, and fallback.
    """
    industry = lead.get("industry", "")
    product_category = product.get("category", "")
    lead_segment = lead.get("segment", "default")
    
    try:
        # Try generation (with retry)
        content, actual_model, cost = await generate_email_with_retry(lead, product, temperature=0.7)
        
        # Quality gate
        passed, reason = passes_quality_gate(content)
        
        if passed:
            # Cache the good result
            await email_cache.set(industry, product_category, lead_segment, content, actual_model)
            
            return {
                "email": content,
                "cache_hit": False,
                "model": actual_model,
                "cost_usd": cost,
                "quality_gate": "passed",
            }
        
        # Quality gate failed - try once more at lower temperature
        logger.warning(f"Email quality gate failed ({reason}), retrying with lower temperature")
        
        content, actual_model, cost = await generate_email_with_retry(lead, product, temperature=0.3)
        passed, reason = passes_quality_gate(content)
        
        if passed:
            await email_cache.set(industry, product_category, lead_segment, content, actual_model)
            return {
                "email": content,
                "cache_hit": False,
                "model": actual_model,
                "cost_usd": cost,
                "quality_gate": "passed_on_retry",
            }
        
        # Both attempts failed - use fallback template
        logger.error(f"Email quality gate failed twice ({reason}), using fallback")
        raise ValueError(f"Quality gate failed: {reason}")
        
    except Exception as exc:
        # Use industry fallback template
        template = EMAIL_FALLBACK_TEMPLATES.get(industry, EMAIL_FALLBACK_TEMPLATES["default"])
        
        fallback_email = template.format(
            lead_name=lead.get("name", ""),
            company_name=lead.get("company_name", ""),
            industry=industry,
            product_name=product.get("name", ""),
            product_category=product_category,
        )
        
        logger.info("email_fallback_used", extra={
            "lead_id": lead.get("id"),
            "reason": str(exc),
        })
        
        return {
            "email": fallback_email,
            "cache_hit": False,
            "model": "fallback",
            "cost_usd": 0,
            "quality_gate": "fallback_used",
        }
