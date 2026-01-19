# 🎬 YouTube-to-AI Video Generator

**Transform YouTube videos into brand new AI-generated content with rewritten scripts, custom images, professional voice-over, and synchronized subtitles.**

---

## 📋 Table of Contents

- [Overview](#overview)
- [Features](#features)
- [System Architecture](#system-architecture)
- [Quick Start](#quick-start)
- [Project Structure](#project-structure)
- [Technical Stack](#technical-stack)
- [API Usage](#api-usage)
- [Development](#development)
- [Roadmap](#roadmap)
- [License](#license)

---

## 🎯 Overview

This system takes any YouTube video and automatically:

1. **Extracts** the transcript (subtitles or speech-to-text)
2. **Rewrites** the content into an engaging scene-based script
3. **Generates** unique images for each scene using AI
4. **Creates** professional voice-over narration
5. **Produces** synchronized subtitles
6. **Renders** a complete video ready to publish

**Perfect for**: Content creators, educators, marketers, and anyone who wants to repurpose YouTube content into fresh, original videos.

---

## ✨ Features

### Core Capabilities

- ✅ **Automatic Transcript Extraction** - Supports both subtitles and speech-to-text
- ✅ **AI Script Rewriting** - GPT-4 powered content transformation
- ✅ **Custom Word Count** - Generate videos of any length (100-5000 words)
- ✅ **AI Image Generation** - DALL-E 3 creates unique visuals for each scene
- ✅ **Professional Voice-Over** - ElevenLabs or free Edge TTS
- ✅ **Synchronized Subtitles** - SRT format with perfect audio timing
- ✅ **Scene-Level Control** - Regenerate individual scenes without redoing entire video
- ✅ **Multiple Visual Styles** - Cinematic, realistic, artistic, minimalist
- ✅ **Async Processing** - Celery-powered background tasks
- ✅ **REST API** - Full programmatic control

### Advanced Features

- 🔄 **Retry Logic** - Automatic retry on failures (up to 3 attempts)
- 📊 **Status Tracking** - Real-time progress monitoring
- 🎨 **Customizable Styles** - Control visual and voice characteristics
- 💾 **Persistent Storage** - All artifacts saved for later use
- 🔧 **Modular Design** - Swap AI providers easily (DALL-E ↔ SD, ElevenLabs ↔ Edge TTS)

---

## 🏗️ System Architecture

```
┌─────────────────────────────────────────────────────────────────┐
│                        FastAPI REST API                          │
│                   (Project Management Layer)                     │
└────────────┬────────────────────────────────────────────────────┘
             │
             ▼
┌─────────────────────────────────────────────────────────────────┐
│                    Celery Task Queue (Redis)                     │
│              (Async Processing & Job Distribution)               │
└────────────┬────────────────────────────────────────────────────┘
             │
             ▼
┌─────────────────────────────────────────────────────────────────┐
│                      Processing Pipeline                         │
│                                                                  │
│  1. YouTube Extractor → 2. Content Cleaner → 3. Script Gen      │
│     (yt-dlp/Whisper)      (Text Processing)     (GPT-4)         │
│                                                                  │
│  4. Image Generator  → 5. Voice Generator → 6. Subtitle Gen     │
│     (DALL-E 3)            (ElevenLabs/Edge)    (SRT)            │
│                                                                  │
│  7. Video Composer                                               │
│     (FFmpeg)                                                     │
└─────────────────────────────────────────────────────────────────┘
             │
             ▼
┌─────────────────────────────────────────────────────────────────┐
│                     Generated Output                             │
│   • Final Video (MP4)  • Subtitles (SRT)  • Scene Artifacts     │
└─────────────────────────────────────────────────────────────────┘
```

### Pipeline Stages

| Stage | Status | Description | Duration |
|-------|--------|-------------|----------|
| 1 | `CREATED` | Project initialized | Instant |
| 2 | `TRANSCRIBING` | Extracting YouTube transcript | 30-120s |
| 3 | `SCRIPTING` | Generating scene-based script | 60-180s |
| 4 | `MEDIA_GENERATION` | Creating images + voice-over | 5-15 min |
| 5 | `RENDERING` | Composing final video | 2-5 min |
| 6 | `COMPLETED` | Ready to download | - |

---

## 🚀 Quick Start

### Prerequisites

Install required software:

```bash
# Python 3.10+
python --version

# FFmpeg (media processing)
# Windows: choco install ffmpeg
# macOS: brew install ffmpeg
# Linux: sudo apt-get install ffmpeg
ffmpeg -version

# Redis (task queue)
# Windows: choco install redis-64
# macOS: brew install redis
# Linux: sudo apt-get install redis-server
redis-cli ping  # Should return PONG
```

### Installation (5 minutes)

```bash
# 1. Navigate to backend
cd backend

# 2. Create virtual environment
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# 3. Install dependencies
pip install -r requirements.txt

# 4. Configure environment
cp .env.example .env
# Edit .env and add your OpenAI API key

# 5. Start Redis (in a separate terminal)
redis-server

# 6. Start Celery worker (in another terminal)
celery -A app.workers.celery_app worker --loglevel=info --pool=solo

# 7. Start API server
python main.py
```

### Create Your First Video

```bash
# Create a project
curl -X POST "http://localhost:8000/api/v1/projects" \
  -H "Content-Type: application/json" \
  -d '{
    "youtube_url": "https://www.youtube.com/watch?v=dQw4w9WgXcQ",
    "target_word_count": 500,
    "language": "en",
    "visual_style": "cinematic",
    "voice_style": "male-neutral"
  }'

# Save the returned project_id, then check status:
curl "http://localhost:8000/api/v1/projects/{project_id}"

# When status is "COMPLETED", download:
curl "http://localhost:8000/api/v1/projects/{project_id}/download" -o video.mp4
```

---

## 📁 Project Structure

```
video_gen/
├── backend/                    # Backend application
│   ├── app/
│   │   ├── api/               # REST API endpoints
│   │   ├── core/              # Configuration & utilities
│   │   ├── models/            # Data models & schemas
│   │   ├── services/          # Business logic
│   │   │   ├── youtube_extractor.py
│   │   │   ├── content_cleaner.py
│   │   │   ├── script_generator.py
│   │   │   ├── image_generator.py
│   │   │   ├── voice_generator.py
│   │   │   ├── subtitle_generator.py
│   │   │   └── video_composer.py
│   │   └── workers/           # Celery tasks
│   ├── main.py                # FastAPI app
│   └── requirements.txt       # Dependencies
│
├── media/                     # Generated content
│   ├── images/               # AI-generated images
│   ├── audio/                # Voice-over files
│   ├── subtitles/            # SRT files
│   └── videos/               # Final rendered videos
│
├── prompts/                   # AI prompt templates
└── spec.md                    # Technical specification
```

---

## 🛠️ Technical Stack

### Backend
- **Framework**: FastAPI 0.109+
- **Task Queue**: Celery 5.3+ with Redis
- **Media Processing**: FFmpeg
- **Data Validation**: Pydantic 2.5+

### AI Services
- **LLM**: OpenAI GPT-4 Turbo (script generation)
- **Image**: OpenAI DALL-E 3
- **Voice**: ElevenLabs API / Microsoft Edge TTS
- **STT**: OpenAI Whisper / Faster-Whisper

### Media Tools
- **YouTube**: yt-dlp
- **Subtitles**: pysrt
- **Video**: FFmpeg

---

## 📡 API Usage

### Interactive Documentation

Visit http://localhost:8000/docs for full Swagger UI documentation.

### Key Endpoints

#### Create Project
```http
POST /api/v1/projects
Content-Type: application/json

{
  "youtube_url": "https://youtube.com/watch?v=...",
  "target_word_count": 500,
  "language": "en",
  "visual_style": "cinematic",
  "voice_style": "male-neutral"
}
```

#### Get Project Status
```http
GET /api/v1/projects/{project_id}
```

Response:
```json
{
  "id": "uuid",
  "status": "COMPLETED",
  "scenes_count": 10,
  "final_video_path": "/path/to/video.mp4",
  ...
}
```

#### List Scenes
```http
GET /api/v1/projects/{project_id}/scenes
```

#### Regenerate Scene
```http
POST /api/v1/projects/{project_id}/scenes/{scene_id}/regenerate
```

#### Download Video
```http
GET /api/v1/projects/{project_id}/download
```

---

## 👩‍💻 Development

### Running Tests

```bash
# Test YouTube extraction
python test_youtube_extraction.py

# Run pytest suite (when implemented)
pytest
```

### Debugging

Enable debug mode in `.env`:
```env
DEBUG=true
```

View logs:
```bash
# API logs
tail -f logs/api.log

# Celery logs
tail -f logs/celery.log
```

### Code Quality

```bash
# Format code
black .

# Lint
ruff check .

# Type check
mypy app/
```

---

## 🗺️ Roadmap

### ✅ Phase 1 - MVP (Completed)
- Core pipeline implementation
- All AI services integrated
- Async task processing
- REST API

### 🔄 Phase 2 - Production Ready (In Progress)
- [ ] PostgreSQL database
- [ ] S3 storage support
- [ ] Webhook notifications
- [ ] Admin dashboard
- [ ] User authentication

### 🚀 Phase 3 - Advanced Features
- [ ] Multi-voice conversations
- [ ] Background music
- [ ] Advanced scene transitions
- [ ] Vertical video (9:16) support
- [ ] Auto-highlight clip generation
- [ ] Batch processing API

---

## 📝 License

**Proprietary** - Internal Use Only

This software is not open source. Unauthorized copying, distribution, or modification is prohibited.

---

## 🤝 Contributing

This is a private project. For questions or collaboration inquiries, contact the development team.

---

## 📞 Support

- **Documentation**: http://localhost:8000/docs
- **Health Check**: http://localhost:8000/health
- **Technical Spec**: [spec.md](spec.md)
- **Backend README**: [backend/README.md](backend/README.md)

---

## 🎓 How It Works

1. **Input**: YouTube URL + preferences (word count, style)
2. **Extract**: Download transcript via subtitles or Whisper STT
3. **Clean**: Remove filler words, normalize text
4. **Generate Script**: LLM rewrites into scene-based narrative
5. **Create Media**: Generate images (DALL-E) and voice (ElevenLabs)
6. **Sync Subtitles**: Create SRT file matched to audio timing
7. **Compose Video**: FFmpeg combines all elements into final MP4
8. **Deliver**: Download via API

**Total Processing Time**: 10-25 minutes (depending on video length)

---

**Built with ❤️ using Python, FastAPI, OpenAI, and FFmpeg**
