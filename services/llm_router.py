"""LiteLLM Router with cost tracking."""
import logging

import litellm
from litellm import Router

from config import settings


logger = logging.getLogger(__name__)


def _build_model_list() -> list[dict]:
    return [
        {
            "model_name": "whatsapp-model",
            "litellm_params": {
                "model": f"openai/{settings.WHATSAPP_MODEL}",
                "api_key": settings.OPENAI_API_KEY,
            },
            "rpm": 10000,
        },
        {
            "model_name": "email-model",
            "litellm_params": {
                "model": f"openai/{settings.EMAIL_MODEL}",
                "api_key": settings.OPENAI_API_KEY,
            },
            "rpm": 5000,
        },
        {
            "model_name": "voice-model",
            "litellm_params": {
                "model": f"openai/{settings.VOICE_MODEL}",
                "api_key": settings.OPENAI_API_KEY,
                "timeout": 6,
            },
            "rpm": 500,
        },
    ]


router = Router(
    model_list=_build_model_list(),
    routing_strategy="usage-based-routing",
    enable_pre_call_checks=True,
)


# Cost tracking callback
async def track_channel_cost(kwargs, completion_response, start_time, end_time):
    """Track LLM costs per channel via LiteLLM callback."""
    cost = kwargs.get("response_cost", 0)
    metadata = kwargs.get("litellm_params", {}).get("metadata", {})
    
    channel = metadata.get("channel", "unknown")
    lead_id = metadata.get("lead_id", "unknown")
    campaign_id = metadata.get("campaign_id", "unknown")
    
    # Log structured data
    logger.info("llm_call_complete", extra={
        "event_type": "llm_call_complete",
        "channel": channel,
        "lead_id": lead_id,
        "campaign_id": campaign_id,
        "model_requested": kwargs.get("model"),
        "model_actual": completion_response.model if completion_response else None,
        "input_tokens": completion_response.usage.prompt_tokens if completion_response and completion_response.usage else 0,
        "output_tokens": completion_response.usage.completion_tokens if completion_response and completion_response.usage else 0,
        "cost_usd": cost,
        "latency_ms": int((end_time - start_time).total_seconds() * 1000),
        "cache_hit": metadata.get("cache_hit", False),
    })


# Register callback
litellm.success_callback = [track_channel_cost]


async def generate_with_llm(
    model: str,
    messages: list,
    metadata: dict,
    max_tokens: int = 500,
    temperature: float = 0.7,
) -> tuple[str, str, float]:
    """
    Generate text using LiteLLM Router.
    
    Returns:
        tuple of (content, actual_model_used, cost_usd)
    """
    response = await router.acompletion(
        model=model,
        messages=messages,
        max_tokens=max_tokens,
        temperature=temperature,
        metadata=metadata,
    )
    
    content = response.choices[0].message.content
    actual_model = response.model
    cost = litellm.completion_cost(response)
    
    return content, actual_model, cost
