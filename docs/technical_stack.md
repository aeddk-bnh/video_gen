# Technical Stack (Zero Cost Edition)

## core
- **Language**: Python 3.10+
- **Framework**: FastAPI
- **Async Runtime**: Uvicorn

## ai_services
- **LLM**: `google-generativeai` (Gemini 2.0 Flash-Lite)
- **Image Gen**: `requests` (Pollinations.ai)
- **Voice Gen**: `edge-tts` (Microsoft Edge Neural Voices)
- **Transcribe**: `faster-whisper` (Local implementation)

## media_processing
- **Video**: `ffmpeg-python` (Wrapper for FFmpeg binary)
- **Subtitles**: `pysrt`

## infra
- **Task Queue**: Celery 5.x
- **Broker**: Redis (Local)
- **Storage**: Local Filesystem

## testing
- **Unit**: Pytest
- **Mocks**: `unittest.mock`

## dev_ops
- **Env**: `python-dotenv`
- **Lint**: `black`, `isort`
