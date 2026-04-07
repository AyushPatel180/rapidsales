"""Queue monitoring utilities."""
import logging
from typing import Dict

from celery_app import celery_app


logger = logging.getLogger(__name__)


async def get_queue_depth() -> Dict:
    """
    Get current Celery queue statistics for observability.
    
    Returns metrics for the 5-metric dashboard.
    """
    try:
        inspect = celery_app.control.inspect()
        
        # Get task counts
        active = inspect.active() or {}
        scheduled = inspect.scheduled() or {}
        reserved = inspect.reserved() or {}
        
        # Calculate metrics
        total_active = sum(len(tasks) for tasks in active.values())
        total_scheduled = sum(len(tasks) for tasks in scheduled.values())
        total_reserved = sum(len(tasks) for tasks in reserved.values())
        queue_depth = total_scheduled + total_reserved
        
        # Determine health status
        status = "healthy"
        if queue_depth > 5000:
            status = "warning"
        if queue_depth > 10000:
            status = "critical"
        
        return {
            "queue_depth": queue_depth,
            "active_tasks": total_active,
            "scheduled_tasks": total_scheduled,
            "reserved_tasks": total_reserved,
            "status": status,
            "worker_count": len(active.keys()) if active else 0,
        }
        
    except Exception as exc:
        logger.error(f"Failed to get queue metrics: {exc}")
        return {
            "queue_depth": -1,
            "active_tasks": -1,
            "scheduled_tasks": -1,
            "reserved_tasks": -1,
            "status": "unknown",
            "worker_count": 0,
            "error": str(exc),
        }


def get_worker_stats() -> Dict:
    """Get detailed worker statistics."""
    try:
        inspect = celery_app.control.inspect()
        
        stats = inspect.stats()
        if not stats:
            return {"error": "No workers available"}
        
        total_processed = sum(
            worker.get("total", {}).get("tasks", 0)
            for worker in stats.values()
        )
        
        return {
            "workers": len(stats),
            "total_tasks_processed": total_processed,
            "worker_details": {
                name: {
                    "processed": worker.get("total", {}).get("tasks", 0),
                    "prefetch_count": worker.get("prefetch_count", 0),
                }
                for name, worker in stats.items()
            },
        }
        
    except Exception as exc:
        logger.error(f"Failed to get worker stats: {exc}")
        return {"error": str(exc)}
