"""Voice script pre-generation tasks."""
import asyncio
import logging
from typing import List, Tuple

from celery import shared_task

from services.voice_generator import pre_generate_voice_scripts


logger = logging.getLogger(__name__)


@shared_task
def pre_generate_voice_scripts_task():
    """
    Pre-generate voice scripts for Day 3 calls.
    
    Runs at 9pm Day 2 via Celery Beat scheduler.
    Caches scripts for all unique (industry × product_category) combos
    scheduled for Day 3 voice calls.
    """
    logger.info("Starting voice script pre-generation")
    
    # Get unique combos from campaigns with Day 3 calls enabled
    combos = get_day3_combos()
    
    logger.info(f"Found {len(combos)} unique combos for pre-generation")
    
    # Generate and cache
    result = asyncio.run(pre_generate_voice_scripts(combos))
    
    logger.info("Voice script pre-generation complete", extra=result)
    return result


def get_day3_combos() -> List[Tuple[str, str, str]]:
    """
    Query database for unique industry/product combos in tomorrow's campaigns.
    
    Returns:
        List of (industry, product_category, product_description) tuples
    """
    # Mock data - in production, query from database
    # These are campaigns scheduled for Day 3 voice calls
    campaigns = [
        {
            "industry": "saas",
            "product_category": "productivity",
            "product_description": "AI-powered workflow automation",
        },
        {
            "industry": "fintech",
            "product_category": "compliance",
            "product_description": "Automated regulatory reporting",
        },
        {
            "industry": "healthcare",
            "product_category": "analytics",
            "product_description": "Patient data analytics platform",
        },
        {
            "industry": "retail",
            "product_category": "inventory",
            "product_description": "AI demand forecasting",
        },
        {
            "industry": "manufacturing",
            "product_category": "iot",
            "product_description": "Industrial IoT monitoring",
        },
    ]
    
    return [
        (c["industry"], c["product_category"], c["product_description"])
        for c in campaigns
    ]
