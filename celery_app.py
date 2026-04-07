"""Celery application configuration."""
from celery import Celery
from celery.schedules import crontab
from config import settings


celery_app = Celery(
    "rapidsales",
    broker=settings.REDIS_URL,
    backend=settings.REDIS_URL,
    include=[
        "tasks.whatsapp",
        "tasks.email",
        "tasks.voice_pregen",
    ],
)

# Celery configuration
celery_app.conf.update(
    task_serializer="json",
    accept_content=["json"],
    result_serializer="json",
    timezone="UTC",
    enable_utc=True,
    
    # Task execution
    task_always_eager=False,
    task_store_eager_result=False,
    
    # Rate limiting
    task_default_rate_limit="100/m",
    
    # Worker settings
    worker_prefetch_multiplier=4,
    worker_max_tasks_per_child=1000,
    
    # Result backend
    result_expires=3600,
    
    # Broker settings
    broker_connection_retry_on_startup=True,
)

# Scheduled tasks (Celery Beat)
celery_app.conf.beat_schedule = {
    "voice-pregeneration": {
        "task": "tasks.voice_pregen.pre_generate_voice_scripts_task",
        "schedule": crontab(hour=21, minute=0),  # 9pm daily
    },
}
