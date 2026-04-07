# RapidSales.ai Verification Guide

## Quick Start

```bash
# 1. Start all services
docker compose up -d

# 2. Wait for services to be ready
./test_integration.sh

# 3. Or test manually with curl
```

## Manual curl Tests

### Health Check
```bash
curl http://localhost:8000/health
```
Expected response:
```json
{
  "api": "healthy",
  "redis": "healthy",
  "celery": "healthy",
  "queue": {
    "queue_depth": 0,
    "active_tasks": 0,
    "status": "healthy"
  }
}
```

### Metrics Dashboard
```bash
curl http://localhost:8000/metrics
```
Expected response:
```json
{
  "voice_cache": {
    "hit_rate_overall": 0.85,
    "hit_rate_l1": 0.62,
    "hit_rate_l2": 0.23,
    "l1_size": 60,
    "redis_connected": true
  },
  "email_cache": {
    "hit_rate": 0.5,
    "hits": 100,
    "misses": 100
  },
  "queue": {
    "queue_depth": 0,
    "active_tasks": 0,
    "scheduled_tasks": 0,
    "status": "healthy"
  }
}
```

## Celery Task Testing

### Trigger WhatsApp Batch
```bash
# Via Python
docker compose exec celery-worker python -c "
from tasks.whatsapp import send_whatsapp_batch
result = send_whatsapp_batch.delay('campaign_123', ['lead_001', 'lead_002'])
print(f'Task ID: {result.id}')
"

# Via celery command
docker compose exec celery-worker \
  celery -A celery_app call tasks.whatsapp.send_whatsapp_batch \
  --args='["campaign_123", ["lead_001", "lead_002"]]'
```

### Trigger Email Batch
```bash
docker compose exec celery-worker \
  celery -A celery_app call tasks.email.send_email_batch \
  --args='["campaign_123", ["lead_003", "lead_004"]]'
```

### Trigger Voice Pre-generation
```bash
docker compose exec celery-worker \
  celery -A celery_app call tasks.voice_pregen.pre_generate_voice_scripts_task
```

## Viewing Logs

```bash
# API logs
docker compose logs -f api

# Celery worker logs
docker compose logs -f celery-worker

# Celery beat (scheduler) logs
docker compose logs -f celery-beat

# Redis logs
docker compose logs -f redis

# All services
docker compose logs -f
```

## Monitoring Celery

```bash
# List active workers
docker compose exec celery-worker celery -A celery_app inspect active

# Check worker stats
docker compose exec celery-worker celery -A celery_app inspect stats

# View scheduled tasks
docker compose exec celery-worker celery -A celery_app inspect scheduled

# Purge all tasks (use with caution)
docker compose exec celery-worker celery -A celery_app purge
```

## Testing Cache Functionality

### Voice Script Cache
```bash
# The cache is automatically populated via pre-generation at 9pm
# To test cache metrics:
curl http://localhost:8000/metrics

# Cache metrics explanation:
# - hit_rate_overall: Total cache hit rate (L1 + L2)
# - hit_rate_l1: In-process cache hit rate (<1ms access)
# - hit_rate_l2: Redis cache hit rate (~2ms access)
# - l1_size: Current number of items in L1 cache
```

### Email Semantic Cache
```bash
# Check email cache metrics
curl http://localhost:8000/metrics | jq '.email_cache'

# Metrics:
# - hit_rate: Percentage of semantic similarity matches (threshold: 0.92)
# - hits: Number of cache hits
# - misses: Number of cache misses
```

## Testing LiteLLM Fallback

```bash
# Check worker logs to see fallback usage and actual model selection:
docker compose logs -f celery-worker | grep -E "(fallback|model_actual)"
```

## Running Tests

```bash
# Run all tests
pytest tests/ -v

# Run specific test file
pytest tests/test_voice.py -v
pytest tests/test_email.py -v

# Run with coverage
pytest tests/ --cov=. --cov-report=html
```

## Troubleshooting

### Workers not processing tasks
```bash
# Check worker is running
docker compose ps

# Check worker logs
docker compose logs celery-worker

# Restart workers
docker compose restart celery-worker celery-beat
```

### Redis connection issues
```bash
# Check Redis is healthy
docker compose exec redis redis-cli ping

# Should return: PONG
```

### Queue buildup
```bash
# Check queue depth
curl http://localhost:8000/health | jq '.queue'

# If queue_depth > 5000, scale up workers or check for blocked tasks
```

## Cost Monitoring

```bash
# Monitor costs in real-time
docker compose logs -f celery-worker | grep "cost_usd"

# Expected cost structure:
# - WhatsApp: ~$0.75 per 1M tokens (gpt-4.1-nano)
# - Email: ~$0.75 per 1M tokens (gpt-4.1-mini)
# - Voice: ~$12.50 per 1M tokens (gpt-4.1-mini, but 85% cached)
```
