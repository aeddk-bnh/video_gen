"""Celery application configuration."""
from celery import Celery

from app.core.config import settings

# Create Celery app
celery_app = Celery(
    "video_generator",
    broker=settings.CELERY_BROKER_URL,
    backend=settings.CELERY_RESULT_BACKEND,
    include=["app.workers.tasks"]
)

# Configuration
celery_app.conf.update(
    task_serializer="json",
    accept_content=["json"],
    result_serializer="json",
    timezone="UTC",
    enable_utc=True,
    task_track_started=True,
    task_time_limit=3600,  # 1 hour max per task
    task_soft_time_limit=3300,  # 55 minutes soft limit
    worker_prefetch_multiplier=1,  # Process one task at a time
    worker_max_tasks_per_child=10,  # Restart worker after 10 tasks
)

# Task routing (optional - for dedicated queues)
celery_app.conf.task_routes = {
    "app.workers.tasks.extract_transcript_task": {"queue": "transcription"},
    "app.workers.tasks.generate_script_task": {"queue": "script"},
    "app.workers.tasks.generate_media_task": {"queue": "media"},
    "app.workers.tasks.render_video_task": {"queue": "rendering"},
}
