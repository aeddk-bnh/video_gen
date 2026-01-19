@echo off
REM Start Celery worker for video generation tasks

echo Starting Celery worker...
echo.

REM Activate virtual environment if it exists
if exist venv\Scripts\activate.bat (
    call venv\Scripts\activate.bat
)

REM Start Celery worker
celery -A app.workers.celery_app worker --loglevel=info --pool=solo

pause
