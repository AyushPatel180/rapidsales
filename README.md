# RapidSales.ai

Submission package for the RapidSales.ai pipeline redesign: architecture blueprint, cost model, observability plan, and working cache-backed implementation.

This project models a multi-channel outbound sales system where different communication channels have different quality, latency, and cost requirements. The implementation uses cheaper models where quality tolerance is higher, stronger models where content quality matters more, and aggressive caching where latency is the most important constraint.

## What This Project Does

- Routes different sales channels to different model tiers
- Uses Celery workers to decouple generation from request handling
- Uses Redis for caching and queue/broker support
- Implements:
  - WhatsApp generation with exact-match cache
  - Email generation with semantic cache and quality gate
  - Voice scripts with multi-layer cache and pre-generation
- Exposes health and metrics endpoints for runtime visibility
- Includes deterministic fallback behavior so pipelines degrade gracefully

## Solution Focus

This repository is designed to answer the assessment in a practical way:

- channel-specific optimization rather than one-model-for-all
- cache-first voice design for low latency
- async worker architecture for throughput
- cost-aware model routing
- observability and fallback planning
- production-realistic choices instead of theoretical architecture only

## Solution Artifacts

The submission is organized into a small set of clearly scoped artifacts:

- **Architecture Blueprint**: [ARCHITECTURE.md](/Users/ayushpatel/Documents/taska/rapidsales/rapidsales/ARCHITECTURE.md)
  Covers channel model selection, cache strategy, sync vs async decisions, fallbacks, cost analysis, alerts, and the 5-metric dashboard.
- **Runtime Implementation**: [main.py](/Users/ayushpatel/Documents/taska/rapidsales/rapidsales/main.py), [celery_app.py](/Users/ayushpatel/Documents/taska/rapidsales/rapidsales/celery_app.py), [services/](/Users/ayushpatel/Documents/taska/rapidsales/rapidsales/services), [tasks/](/Users/ayushpatel/Documents/taska/rapidsales/rapidsales/tasks)
  Implements the redesigned pipeline in FastAPI, Celery, Redis, and LiteLLM.
- **Voice Cache Layer**: [cache/voice_script_cache.py](/Users/ayushpatel/Documents/taska/rapidsales/rapidsales/cache/voice_script_cache.py), [services/voice_generator.py](/Users/ayushpatel/Documents/taska/rapidsales/rapidsales/services/voice_generator.py)
  Implements the bonus cache with `(industry + product_category)` keying, TTL, invalidation, pre-generation, and fallback behavior.
- **Verification Guide**: [TESTING.md](/Users/ayushpatel/Documents/taska/rapidsales/rapidsales/TESTING.md)
  Shows how to validate health, metrics, worker behavior, caches, and live task execution.
- **Regression Test Suite**: [tests/](/Users/ayushpatel/Documents/taska/rapidsales/rapidsales/tests)
  Covers quality gates, cache behavior, WhatsApp async task handling, and Celery schedule correctness.

## Coverage Map

| Submission area | Primary artifact |
|---|---|
| Revised pipeline architecture | [ARCHITECTURE.md](/Users/ayushpatel/Documents/taska/rapidsales/rapidsales/ARCHITECTURE.md) |
| Channel-by-channel cost reduction and trade-offs | [ARCHITECTURE.md](/Users/ayushpatel/Documents/taska/rapidsales/rapidsales/ARCHITECTURE.md) |
| Practical observability setup | [ARCHITECTURE.md](/Users/ayushpatel/Documents/taska/rapidsales/rapidsales/ARCHITECTURE.md), [main.py](/Users/ayushpatel/Documents/taska/rapidsales/rapidsales/main.py), [services/queue_monitor.py](/Users/ayushpatel/Documents/taska/rapidsales/rapidsales/services/queue_monitor.py) |
| Voice cache implementation | [cache/voice_script_cache.py](/Users/ayushpatel/Documents/taska/rapidsales/rapidsales/cache/voice_script_cache.py), [services/voice_generator.py](/Users/ayushpatel/Documents/taska/rapidsales/rapidsales/services/voice_generator.py) |

## Tech Stack

- API: FastAPI
- Async/background processing: Celery
- Broker and cache: Redis
- Model routing and cost tracking: LiteLLM Router
- Model defaults:
  - WhatsApp: `gpt-4.1-nano`
  - Email: `gpt-4.1-mini`
  - Voice: `gpt-4.1-mini`
- Metrics and logging: structured logging plus metrics endpoints
- Optional semantic embeddings fallback path:
  - uses `sentence-transformers` if present
  - degrades gracefully to lightweight local similarity if not

## Why The Stack Was Kept This Way

The project deliberately does not chase novelty for its own sake. The strongest assessment answer here is:

- keep the system understandable
- optimize by channel
- keep failure behavior explicit
- measure operationally meaningful metrics

That is why the current stack stays with FastAPI, Redis, Celery, and LiteLLM rather than switching to something more exotic.

## Codebase Guide

- [main.py](/Users/ayushpatel/Documents/taska/rapidsales/rapidsales/main.py): FastAPI app, health, and metrics endpoints
- [config.py](/Users/ayushpatel/Documents/taska/rapidsales/rapidsales/config.py): environment-driven runtime configuration
- [celery_app.py](/Users/ayushpatel/Documents/taska/rapidsales/rapidsales/celery_app.py): Celery app and beat schedule
- [services/llm_router.py](/Users/ayushpatel/Documents/taska/rapidsales/rapidsales/services/llm_router.py): channel-aware LiteLLM routing and cost tracking
- [services/whatsapp_generator.py](/Users/ayushpatel/Documents/taska/rapidsales/rapidsales/services/whatsapp_generator.py): WhatsApp generation and exact-match caching
- [services/email_generator.py](/Users/ayushpatel/Documents/taska/rapidsales/rapidsales/services/email_generator.py): email generation, quality gate, fallback
- [services/voice_generator.py](/Users/ayushpatel/Documents/taska/rapidsales/rapidsales/services/voice_generator.py): voice script generation and cache-first behavior
- [cache/voice_script_cache.py](/Users/ayushpatel/Documents/taska/rapidsales/rapidsales/cache/voice_script_cache.py): L1 + Redis voice cache
- [cache/email_semantic_cache.py](/Users/ayushpatel/Documents/taska/rapidsales/rapidsales/cache/email_semantic_cache.py): semantic email cache
- [tasks/whatsapp.py](/Users/ayushpatel/Documents/taska/rapidsales/rapidsales/tasks/whatsapp.py): Celery WhatsApp batch tasks
- [tasks/email.py](/Users/ayushpatel/Documents/taska/rapidsales/rapidsales/tasks/email.py): Celery email tasks
- [tasks/voice_pregen.py](/Users/ayushpatel/Documents/taska/rapidsales/rapidsales/tasks/voice_pregen.py): scheduled voice pre-generation
- [services/queue_monitor.py](/Users/ayushpatel/Documents/taska/rapidsales/rapidsales/services/queue_monitor.py): worker/queue monitoring
- [tests/](/Users/ayushpatel/Documents/taska/rapidsales/rapidsales/tests): quality gate and generation tests

## System Overview

```mermaid
flowchart LR
    A["API / Campaign Trigger"] --> B["Celery Task"]
    B --> C{"Channel"}
    C -- WhatsApp --> D["Exact Cache Check"]
    D -->|Hit| E["Return Cached Message"]
    D -->|Miss| F["LiteLLM Router -> Nano Model"]
    F --> G["Store Cache + Return"]
    C -- Email --> H["Semantic Cache Check"]
    H -->|Hit| I["Return Cached Email"]
    H -->|Miss| J["LiteLLM Router -> Mini Model"]
    J --> K["Quality Gate"]
    K -->|Pass| L["Store Cache + Return"]
    K -->|Fail| M["Retry / Fallback"]
    C -- Voice --> N["L1 Cache"]
    N -->|Miss| O["L2 Redis Cache"]
    O -->|Miss| P["Generate or Pre-Generate"]
    P --> Q["Store in L1 + L2"]
```

## Channel Strategy

Not every outbound message deserves the same model cost.

### WhatsApp

WhatsApp is short-form, repetitive, and high-volume. That makes it the best candidate for the cheapest acceptable model.

- default model: `gpt-4.1-nano`
- output: short, low-cost outreach
- optimization focus: throughput and low unit cost

### Email

Email needs better structure and tone control than WhatsApp, so the project routes email to a stronger model by default.

- default model: `gpt-4.1-mini`
- output: structured sales follow-up email
- optimization focus: quality gate + reusable cached outputs

### Voice

Voice is the most latency-sensitive user-facing channel in the assessment story. Rather than trying to generate high-quality scripts in real time for every request, the project uses cache-first behavior and scheduled pre-generation.

- default model: `gpt-4.1-mini`
- output: reusable voice scripts
- optimization focus: cache hit rate and low perceived latency

## Routing Layer

LiteLLM Router provides:

- one routing layer for all channels
- model-specific configuration
- cost calculation
- a consistent interface across tasks

This repo uses LiteLLM as a client/router, not as a hosted proxy service inside this app. During review we removed the unnecessary `litellm[proxy]` dependency because it created container conflicts without adding value to this repository.

## Processing Backbone

Celery handles asynchronous work so the architecture can scale beyond a single synchronous request path.

Redis serves two roles:

- Celery broker/backend support
- cache storage for email and voice paths

## Channel Walkthroughs

## WhatsApp Flow

1. A campaign batch is queued.
2. Leads are processed through a Celery task.
3. A normalized exact-match cache key is built.
4. If cached, the message is returned immediately.
5. If not cached, the router calls the WhatsApp model.
6. The generated message is stored for reuse.
7. If generation fails, the service falls back to a deterministic template.

### Why Exact-Match Cache

WhatsApp messages are intentionally short and templated. Exact-match caching works well here because reuse frequency is high and variation tolerance is acceptable.

Important implementation note: the cache key is now stable and deterministic. Earlier use of Python `hash(...)` was replaced with a normalized SHA-based key because built-in hashes are process-dependent and unsuitable for distributed cache identity.

## Email Flow

1. The email task receives lead and product context.
2. The semantic cache is checked using industry, product category, and lead segment.
3. If a semantically similar result is found above threshold, it is reused.
4. Otherwise the router generates a fresh email.
5. The result passes through a quality gate.
6. If the quality gate fails, generation is retried at a lower temperature.
7. If that still fails, a deterministic fallback template is returned.

### Quality Gate

The email quality gate checks:

- presence of `SUBJECT:`
- presence of `BODY:`
- minimum and maximum length
- spammy vocabulary
- unsubstituted placeholders

This is a practical way to show production discipline in an assessment setting.

### Semantic Cache Design

The semantic cache was improved so it behaves semantically rather than as an exact hash lookup over embeddings.

Current behavior:

- if `sentence-transformers` is available, it can be used
- if it is not available, the app still works through a lightweight fallback embedding path
- cache lookup scans cached entries and compares similarity rather than relying on exact embedding hashes

This makes the system much more deployable and keeps Docker builds lighter.

## Voice Flow

1. Voice scripts are looked up in L1 memory cache first.
2. If absent, L2 Redis cache is checked.
3. If absent again, the system generates or pre-generates the script.
4. Generated scripts are stored back into both layers.
5. Fallback script is returned on failure.

### Why Cache-First Voice

This is the biggest latency lever in the whole architecture. The project is optimized so the user-facing voice path should usually avoid live generation altogether.

### Pre-Generation

Celery Beat schedules voice script pre-generation so likely-needed scripts are warmed ahead of time. The beat schedule now uses a real Celery `crontab` object rather than a string placeholder.

## Runtime Visibility

The project includes operational visibility rather than just business logic.

### `/health`

Returns:

- API health
- Redis connectivity health
- Celery worker status
- queue metrics

### `/metrics`

Returns:

- voice cache hit/miss state
- email cache hit/miss state
- queue depth and worker counts

### Why This Matters

The assessment asks for architecture thinking, not just generation code. These endpoints make it possible to reason about:

- latency bottlenecks
- worker availability
- cache effectiveness
- degraded runtime states

## Configuration

Copy [`.env.example`](/Users/ayushpatel/Documents/taska/rapidsales/rapidsales/.env.example) to `.env`.

Important variables:

- `OPENAI_API_KEY`
- `WHATSAPP_MODEL`
- `EMAIL_MODEL`
- `VOICE_MODEL`
- `REDIS_URL`
- `LANGFUSE_PUBLIC_KEY`
- `LANGFUSE_SECRET_KEY`
- `LANGFUSE_HOST`
- `LOG_LEVEL`

Cache-related variables:

- `L1_CACHE_SIZE`
- `EMAIL_SEMANTIC_THRESHOLD`
- `WHATSAPP_CACHE_TTL`
- `EMAIL_CACHE_TTL`
- `VOICE_CACHE_TTL`

## Local Setup

```bash
python -m venv venv
source venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
pytest -q
```

## Docker Setup

Docker is the recommended runtime for this project.

```bash
docker compose up -d --build
```

Services:

- API: `http://localhost:8000`
- Redis: `localhost:6379`
- Celery worker
- Celery beat

Stop the stack:

```bash
docker compose down
```

## API Surface

### `GET /`

Basic service metadata.

Example response:

```json
{
  "name": "RapidSales.ai API",
  "version": "1.0.0",
  "docs": "/docs"
}
```

### `GET /health`

Health status including queue and Redis state.

Example response:

```json
{
  "api": "healthy",
  "redis": "healthy",
  "celery": "healthy",
  "queue": {
    "queue_depth": 0,
    "active_tasks": 0,
    "scheduled_tasks": 0,
    "reserved_tasks": 0,
    "status": "healthy",
    "worker_count": 1
  }
}
```

### `GET /metrics`

Runtime metrics for cache and queue behavior.

Example response:

```json
{
  "voice_cache": {
    "hit_rate_overall": 0.0,
    "hit_rate_l1": 0,
    "hit_rate_l2": 0,
    "misses": 0,
    "redis_errors": 0,
    "l1_size": 0,
    "redis_connected": true
  },
  "email_cache": {
    "hit_rate": 0,
    "hits": 0,
    "misses": 0,
    "redis_errors": 0,
    "redis_connected": true
  },
  "queue": {
    "queue_depth": 0,
    "active_tasks": 0,
    "scheduled_tasks": 0,
    "reserved_tasks": 0,
    "status": "healthy",
    "worker_count": 1
  }
}
```

## Example Outputs

### WhatsApp Example

```text
Hi Priya, noticed teams in healthcare ops often lose time to manual follow-ups and fragmented outreach. We help automate that workflow without adding heavy process. Worth a quick look this week?
```

### Email Example

```text
SUBJECT: Reducing manual follow-up for enterprise sales teams

BODY:
Hi Priya,

I wanted to follow up because many enterprise sales teams still spend too much time coordinating outreach manually across channels, which slows response times and makes campaign performance harder to track.

Our platform helps automate that sequence while keeping messaging personalized, so teams can move faster without adding more operational overhead.

Would you be open to a short call this week to see whether this could fit your current workflow?

Best,
Sales Team
```

### Voice Script Example

```text
Hi Priya, this is a quick follow-up from RapidSales. We help teams reduce manual campaign work and speed up outreach with better automation across channels. If improving follow-up efficiency is a priority, I’d be happy to share more.
```

## Validation

### Local

```bash
pytest -q
```

### Docker

```bash
docker compose up -d --build
bash test_integration.sh
docker compose run --rm -v "$PWD":/app api pytest -q
docker compose down
```

### Current Verification Status

The current submission was validated with:

- local pytest passing (`11 passed`)
- Docker stack health checks passing
- end-to-end WhatsApp, email, and voice task execution verified in Docker

## Key Hardening Updates

Several assessment-relevant issues were fixed while hardening this project:

- Celery tasks now bridge async code correctly instead of returning un-awaited coroutine objects
- Celery Beat now points at the implemented voice pre-generation task instead of a non-existent task name
- LiteLLM routing now uses the configured Router instead of bypassing it
- channel-specific model defaults were aligned with the architecture story
- WhatsApp cache keys are deterministic
- email semantic cache now performs real similarity checks
- the Docker build no longer depends on unnecessary LiteLLM proxy extras
- the Docker image no longer forces heavy optional sentence-transformer downloads
- the health endpoint now reports Redis accurately as `healthy` when connected
- the fallback email test was made deterministic instead of depending on missing credentials

## Design Rationale

The strongest optimization story in this repository is not "replace the whole stack." It is:

- use cheaper models where quality tolerance allows it
- pay more only where output quality materially matters
- aggressively cache where latency matters most
- keep fallbacks deterministic
- make operations observable

That is a better assessment answer than building a more complex but less reliable system.

## Next Iteration Ideas

If this were expanded further, the next high-value steps would be:

- expose per-channel latency percentiles directly in metrics
- add explicit fallback-rate counters
- add cost-per-channel aggregation endpoint
- add stronger automated tests around Celery worker task execution
- add optional install extras for semantic embedding models rather than bundling them into the base runtime

## Additional Notes

- Anthropic has been removed from the repository and configuration
- LiteLLM remains the unified routing layer
- the base Docker image is intentionally lighter now because semantic embeddings degrade gracefully when the heavy model package is not installed
