"""Email generation tasks."""
import asyncio
import logging
from typing import List

from celery import shared_task
from celery.exceptions import MaxRetriesExceededError

from services.email_generator import generate_email
from cache.email_semantic_cache import email_cache


logger = logging.getLogger(__name__)


@shared_task(bind=True, max_retries=2)
def send_email_batch(self, campaign_id: str, lead_ids: List[str]):
    """
    Async email generation and delivery for non-responsive leads.
    
    Args:
        campaign_id: Campaign identifier
        lead_ids: List of lead IDs (who didn't respond to WhatsApp)
    """
    logger.info(f"Processing email batch for campaign {campaign_id}", extra={
        "campaign_id": campaign_id,
        "batch_size": len(lead_ids),
    })
    
    results = {
        "sent": 0,
        "failed": 0,
        "cached": 0,
        "generated": 0,
        "fallback_used": 0,
    }
    
    for lead_id in lead_ids:
        try:
            # Fetch lead and product data
            lead = fetch_lead(lead_id)
            product = fetch_product(lead.get("product_id"))
            
            # Generate email
            result = asyncio.run(generate_email(lead, product))
            
            # Track metrics
            if result["cache_hit"]:
                results["cached"] += 1
            elif result["model"] == "fallback":
                results["fallback_used"] += 1
            else:
                results["generated"] += 1
            
            # Send email (mock)
            send_email_smtp(lead.get("email"), result["email"])
            results["sent"] += 1
            
        except Exception as exc:
            logger.error(f"Failed to send email to lead {lead_id}: {exc}")
            results["failed"] += 1
            
            try:
                raise self.retry(exc=exc, countdown=120 * (2 ** self.request.retries))
            except MaxRetriesExceededError:
                logger.error(f"Max retries exceeded for lead {lead_id}")
    
    logger.info(f"Email batch complete for campaign {campaign_id}", extra=results)
    return results


def fetch_lead(lead_id: str) -> dict:
    """Fetch lead data from database."""
    return {
        "id": lead_id,
        "name": "Jane Smith",
        "email": "jane@example.com",
        "company_name": "TechCorp",
        "industry": "saas",
        "role": "VP Engineering",
        "segment": "mid-market",
        "product_id": "prod_456",
    }


def fetch_product(product_id: str) -> dict:
    """Fetch product data from database."""
    return {
        "id": product_id,
        "name": "DevOps Platform",
        "category": "devops",
        "description": "CI/CD and infrastructure automation platform",
    }


def send_email_smtp(email: str, content: str):
    """Send email via SMTP/SendGrid."""
    logger.info(f"Sending email to {email}")
    return True
