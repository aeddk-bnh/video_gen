#!/bin/bash
# Start Celery worker for video generation tasks

echo "Starting Celery worker..."
echo

# Activate virtual environment if it exists
if [ -f venv/bin/activate ]; then
    source venv/bin/activate
fi

# Start Celery worker
celery -A app.workers.celery_app worker --loglevel=info --concurrency=2
