"""FastAPI application for RapidSales.ai."""
from contextlib import asynccontextmanager
from fastapi import FastAPI

from cache.voice_script_cache import voice_cache
from cache.email_semantic_cache import email_cache
from services.queue_monitor import get_queue_depth


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan events."""
    # Startup
    print("Starting RapidSales.ai...")
    
    # Initialize caches
    await voice_cache.connect()
    await email_cache.connect()
    
    print("RapidSales.ai ready!")
    yield
    
    # Shutdown
    print("Shutting down RapidSales.ai...")


app = FastAPI(
    title="RapidSales.ai API",
    description="AI Pipeline Architecture with Cost Optimization",
    version="1.0.0",
    lifespan=lifespan,
)


@app.get("/")
async def root():
    """Root endpoint."""
    return {
        "name": "RapidSales.ai API",
        "version": "1.0.0",
        "docs": "/docs",
    }


@app.get("/health")
async def health_check():
    """Health check with queue depth monitoring."""
    queue_metrics = await get_queue_depth()
    redis_healthy = voice_cache.get_metrics().get("redis_connected") or email_cache.get_metrics().get("redis_connected")
    
    health = {
        "api": "healthy",
        "redis": "healthy" if redis_healthy else "warning",
        "celery": "healthy" if queue_metrics["worker_count"] > 0 else "warning",
        "queue": queue_metrics,
    }
    
    return health


@app.get("/metrics")
async def get_metrics():
    """Get system metrics for 5-metric dashboard."""
    voice_metrics = voice_cache.get_metrics()
    email_metrics = email_cache.get_metrics()
    queue_metrics = await get_queue_depth()
    
    return {
        "voice_cache": voice_metrics,
        "email_cache": email_metrics,
        "queue": queue_metrics,
    }


# Import and include additional routers
# from routers import campaigns, leads, analytics
# app.include_router(campaigns.router)
# app.include_router(leads.router)
# app.include_router(analytics.router)
