# YouTube-to-AI Video Generator - Backend

A production-ready backend system that converts YouTube videos into newly generated videos with AI-powered rewritten scripts, generated images, voice-over, and subtitles.

## 🎯 System Architecture

This system implements a complete AI pipeline:

```
YouTube URL → Transcript Extraction → Script Generation → Media Generation → Video Composition
```

### Pipeline Stages

1. **CREATED**: Project initialized
2. **TRANSCRIBING**: Extracting transcript from YouTube
3. **SCRIPTING**: Generating scene-based script with LLM
4. **MEDIA_GENERATION**: Creating images and voice-over
5. **RENDERING**: Composing final video
6. **COMPLETED**: Video ready for download

## ⚡ Quick Start

### Prerequisites

1. **Python 3.10+**
2. **FFmpeg** - For media processing
   ```bash
   # Windows (using Chocolatey)
   choco install ffmpeg
   
   # macOS
   brew install ffmpeg
   
   # Linux
   sudo apt-get install ffmpeg
   ```

3. **Redis** - For task queue
   ```bash
   # Windows (using Chocolatey)
   choco install redis-64
   
   # macOS
   brew install redis
   
   # Linux
   sudo apt-get install redis-server
   ```

### Installation

1. **Setup Python environment**:
   ```bash
   cd backend
   python -m venv venv
   
   # Windows
   venv\Scripts\activate
   
   # macOS/Linux
   source venv/bin/activate
   
   pip install -r requirements.txt
   ```

2. **Configure environment**:
   ```bash
   cp .env.example .env
   ```
   
   Edit `.env` and add your API keys:
   ```env
   OPENAI_API_KEY=sk-...
   ELEVENLABS_API_KEY=...  # Optional: use edge-tts as free alternative
   ```

3. **Start Redis**:
   ```bash
   redis-server
   ```

4. **Start Celery worker** (in a new terminal):
   ```bash
   # Windows
   start_worker.bat
   
   # macOS/Linux
   ./start_worker.sh
   ```

5. **Start API server** (in another terminal):
   ```bash
   # Windows
   start_api.bat
   
   # macOS/Linux
   ./start_api.sh
   ```

6. **Access API**:
   - API: http://localhost:8000
   - Documentation: http://localhost:8000/docs
   - Health check: http://localhost:8000/health

## 🚀 Usage

### Create a Video Project

```bash
curl -X POST "http://localhost:8000/api/v1/projects" \
  -H "Content-Type: application/json" \
  -d '{
    "youtube_url": "https://www.youtube.com/watch?v=dQw4w9WgXcQ",
    "target_word_count": 500,
    "language": "en",
    "visual_style": "cinematic",
    "voice_style": "male-neutral"
  }'
```

### Check Project Status

```bash
curl "http://localhost:8000/api/v1/projects/{project_id}"
```

### Download Completed Video

```bash
curl "http://localhost:8000/api/v1/projects/{project_id}/download" \
  -o output.mp4
```

## 📁 Project Structure

```
backend/
├── app/
│   ├── api/              # FastAPI endpoints
│   │   ├── __init__.py
│   │   └── routes.py     # REST API routes
│   ├── core/             # Configuration and utilities
│   │   ├── config.py     # Settings management
│   │   ├── exceptions.py # Custom exceptions
│   │   ├── logging.py    # Structured logging
│   │   └── storage.py    # In-memory storage
│   ├── models/           # Data models and schemas
│   │   ├── project.py    # Project & Scene models
│   │   └── schemas.py    # API request/response schemas
│   ├── services/         # Business logic services
│   │   ├── youtube_extractor.py    # YouTube transcript extraction
│   │   ├── content_cleaner.py      # Text normalization
│   │   ├── script_generator.py     # LLM-powered script generation
│   │   ├── image_generator.py      # DALL-E image generation
│   │   ├── voice_generator.py      # ElevenLabs/Edge TTS
│   │   ├── subtitle_generator.py   # SRT subtitle generation
│   │   └── video_composer.py       # FFmpeg video composition
│   └── workers/          # Celery background tasks
│       ├── celery_app.py # Celery configuration
│       └── tasks.py      # Async task definitions
├── main.py               # FastAPI application entry point
├── requirements.txt      # Python dependencies
├── .env.example          # Environment template
└── README.md             # This file
```

## ✅ Implementation Status

### Completed Features

✅ **Core Infrastructure**
- Pydantic data models (Project, Scene)
- Configuration management
- Structured logging
- Exception hierarchy
- In-memory storage

✅ **YouTube Extraction Service**
- yt-dlp subtitle extraction
- Whisper STT fallback
- URL validation
- Metadata extraction

✅ **Content Processing**
- Transcript cleaning
- Filler word removal
- Text normalization
- Topic extraction

✅ **Script Generation Engine**
- LLM-powered scene generation (GPT-4)
- Scene-based structure
- Image prompt generation
- Duration calculation

✅ **Media Generation**
- DALL-E 3 image generation
- ElevenLabs voice-over
- Edge TTS free alternative
- Batch processing

✅ **Subtitle Generation**
- SRT format support
- Audio-synchronized timing
- Multi-line text formatting
- VTT conversion

✅ **Video Composition**
- FFmpeg-based rendering
- Image-to-video conversion
- Audio synchronization
- Subtitle burning

✅ **API & Task Queue**
- FastAPI REST endpoints
- Celery async tasks
- Redis integration
- Project lifecycle management

✅ **Error Handling**
- Scene-level retry logic
- Graceful degradation
- Structured error messages
- Partial regeneration support

## 🔧 Configuration

### Environment Variables

| Variable | Description | Default | Required |
|----------|-------------|---------|----------|
| `OPENAI_API_KEY` | OpenAI API key for GPT-4 and DALL-E | - | Yes |
| `ELEVENLABS_API_KEY` | ElevenLabs API key for voice-over | - | No* |
| `REDIS_URL` | Redis connection URL | `redis://localhost:6379/0` | Yes |
| `DEFAULT_TTS_ENGINE` | TTS engine (`elevenlabs` or `edge-tts`) | `elevenlabs` | No |
| `DEFAULT_LLM_MODEL` | OpenAI model for script generation | `gpt-4-turbo-preview` | No |
| `WORDS_PER_MINUTE` | Speech rate for duration calculation | `150` | No |

*Falls back to free edge-tts if not provided

## 🧪 Testing

### Test YouTube Extraction

```bash
python test_youtube_extraction.py
```

This validates:
- YouTube URL processing
- Subtitle extraction
- Whisper fallback
- Metadata extraction

### Manual Testing Flow

1. Create project via API
2. Monitor status: `CREATED → TRANSCRIBING → SCRIPTING → MEDIA_GENERATION → RENDERING → COMPLETED`
3. Download final video
4. Verify subtitle file

## 📊 Performance Considerations

- **Whisper Model**: Lazy-loaded on first use (base model ~1GB)
- **Audio Caching**: Per-project audio files cached
- **Parallel Processing**: Scene-level parallelization (future enhancement)
- **Rate Limiting**: Built-in retry logic for API calls
- **Resource Management**: Celery worker cleanup after 10 tasks

## 🔐 Security

- API keys stored in environment variables
- No credential hardcoding
- Input validation via Pydantic
- File path sanitization
- CORS configuration required for production

## 🐛 Troubleshooting

### FFmpeg not found
```bash
# Verify FFmpeg installation
ffmpeg -version

# Add to PATH if needed
```

### Redis connection error
```bash
# Check Redis is running
redis-cli ping
# Expected: PONG
```

### Celery worker not processing tasks
```bash
# Check worker logs
# Ensure Redis is accessible
# Verify CELERY_BROKER_URL in .env
```

### DALL-E API errors
```bash
# Check API key validity
# Verify account has credits
# Review prompt length (<1000 chars)
```

## 🚧 Roadmap & Future Enhancements

### Phase 1 (Current)
- ✅ Core pipeline implementation
- ✅ Async task processing
- ✅ REST API

### Phase 2 (Planned)
- [ ] PostgreSQL database integration
- [ ] S3 storage support
- [ ] Webhook notifications
- [ ] Scene-level parallel processing

### Phase 3 (Future)
- [ ] Multi-voice support
- [ ] Background music integration
- [ ] Vertical video (9:16) mode
- [ ] Auto-highlight clip generation
- [ ] Advanced scene transitions

## 📝 API Documentation

Interactive API documentation available at:
- **Swagger UI**: http://localhost:8000/docs
- **ReDoc**: http://localhost:8000/redoc

### Key Endpoints

- `POST /api/v1/projects` - Create new project
- `GET /api/v1/projects/{id}` - Get project status
- `GET /api/v1/projects/{id}/scenes` - List scenes
- `GET /api/v1/projects/{id}/download` - Download video
- `GET /api/v1/projects/{id}/subtitles` - Download subtitles
- `POST /api/v1/projects/{id}/scenes/{scene_id}/regenerate` - Regenerate scene

## 💡 Design Principles

1. **Scene-Centric**: Everything revolves around Scene objects
2. **Modular**: Each AI component independently replaceable
3. **Fail at Scene Level**: Individual scenes can fail/regenerate
4. **Automation First**: Designed for headless operation
5. **Deterministic**: Structured JSON contracts between modules

## 📄 License

Proprietary - Internal Use Only

## 🤝 Support

For issues or questions:
1. Check troubleshooting section
2. Review API documentation
3. Contact development team

---

**Built with**: Python, FastAPI, Celery, FFmpeg, OpenAI, ElevenLabs
