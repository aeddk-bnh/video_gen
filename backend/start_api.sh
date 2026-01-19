#!/bin/bash
# Start FastAPI development server

echo "Starting FastAPI server..."
echo

# Activate virtual environment if it exists
if [ -f venv/bin/activate ]; then
    source venv/bin/activate
fi

# Start FastAPI with uvicorn
python main.py
