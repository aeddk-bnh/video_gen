@echo off
REM Start FastAPI development server

echo Starting FastAPI server...
echo.

REM Activate virtual environment if it exists
if exist venv\Scripts\activate.bat (
    call venv\Scripts\activate.bat
)

REM Start FastAPI with uvicorn
python main.py

pause
