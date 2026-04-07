"""WhatsApp message generation tasks."""
import asyncio
import logging
from typing import List

from celery import shared_task
from celery.exceptions import MaxRetriesExceededError

from services.whatsapp_generator import generate_whatsapp_message
from config import settings
import redis.asyncio as redis


logger = logging.getLogger(__name__)


async def _process_whatsapp_batch(campaign_id: str, lead_ids: List[str]) -> dict:
    """Run the whole batch in one event loop so async clients stay valid."""
    results = {
        "sent": 0,
        "failed": 0,
        "cached": 0,
        "generated": 0,
    }
    cache_client = redis.Redis.from_url(settings.REDIS_URL, decode_responses=True)

    try:
        for lead_id in lead_ids:
            try:
                # Fetch lead and product data (mock for now)
                lead = fetch_lead(lead_id)
                product = fetch_product(lead.get("product_id"))

                # Generate message
                result = await generate_whatsapp_message(lead, product, cache_client)

                if result["cache_hit"]:
                    results["cached"] += 1
                else:
                    results["generated"] += 1

                # Send message (mock)
                send_whatsapp_message(lead.get("phone"), result["message"])
                results["sent"] += 1

            except Exception as exc:
                logger.error(f"Failed to send WhatsApp to lead {lead_id}: {exc}")
                results["failed"] += 1
                raise
    finally:
        await cache_client.aclose()

    return results


@shared_task(bind=True, max_retries=3)
def send_whatsapp_batch(self, campaign_id: str, lead_ids: List[str]):
    """
    Async WhatsApp message generation and delivery for a batch of leads.
    
    Args:
        campaign_id: Campaign identifier
        lead_ids: List of lead IDs to process
    """
    logger.info(f"Processing WhatsApp batch for campaign {campaign_id}", extra={
        "campaign_id": campaign_id,
        "batch_size": len(lead_ids),
    })
    
    try:
        results = asyncio.run(_process_whatsapp_batch(campaign_id, lead_ids))
    except Exception as exc:
        # Retry with exponential backoff
        try:
            raise self.retry(exc=exc, countdown=60 * (2 ** self.request.retries))
        except MaxRetriesExceededError:
            logger.error(f"Max retries exceeded for campaign {campaign_id}")
            raise

    logger.info(f"WhatsApp batch complete for campaign {campaign_id}", extra=results)
    return results


def fetch_lead(lead_id: str) -> dict:
    """Fetch lead data from database."""
    # Mock implementation
    return {
        "id": lead_id,
        "name": "John Doe",
        "company_name": "Acme Corp",
        "industry": "saas",
        "role": "CTO",
        "segment": "enterprise",
        "phone": "+1234567890",
        "product_id": "prod_123",
    }


def fetch_product(product_id: str) -> dict:
    """Fetch product data from database."""
    # Mock implementation
    return {
        "id": product_id,
        "name": "AI Platform",
        "category": "saas",
        "description": "AI-powered workflow automation platform",
        "value_prop": "reducing operational overhead by 40%",
    }


def send_whatsapp_message(phone: str, message: str):
    """Send WhatsApp message via WhatsApp Business API."""
    # Mock implementation
    logger.info(f"Sending WhatsApp to {phone}: {message[:50]}...")
    return True
