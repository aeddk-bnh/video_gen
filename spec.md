# YouTube-to-AI Generated Video System

## 1. Overview

This document defines the complete technical specification, system architecture, functional flow, and project structure for an application that:

1. Accepts a YouTube video link
2. Analyzes and extracts its content
3. Generates a new scripted narrative with a user-defined word count
4. Generates images based on the script
5. Produces a final video with subtitles and AI voice-over

The system is designed to be modular, scalable, and suitable for both MVP and production-grade deployment.

---

## 2. Functional Flow (End-to-End)

```
User Input (YouTube URL, Word Count, Style)
        ↓
Transcript Extraction (Subtitle / STT)
        ↓
Content Analysis & Cleaning
        ↓
Script Generation (Scene-based)
        ↓
Image Generation per Scene
        ↓
Voice-over Generation per Scene
        ↓
Subtitle Generation & Sync
        ↓
Video Composition
        ↓
Final Video Export
```

---

## 3. System Architecture

### 3.1 High-Level Architecture

```
Frontend (Web / Desktop)
        │
        ▼
Backend API (FastAPI)
        │
        ├── AI Services Layer
        │     ├── LLM (Script Engine)
        │     ├── Image Generation
        │     ├── Speech-to-Text
        │     └── Text-to-Speech
        │
        ├── Media Processing Layer
        │     ├── Audio Processing
        │     ├── Subtitle Engine
        │     └── Video Composer (FFmpeg)
        │
        ├── Task Queue (Celery + Redis)
        │
        └── Storage Layer (Local / S3)
```

---

## 4. Module Breakdown

### 4.1 Input Module

**Responsibilities**

* Validate YouTube URL
* Receive user configuration

**Input Parameters**

```json
{
  "youtube_url": "string",
  "target_word_count": 500,
  "language": "en",
  "video_format": "16:9",
  "visual_style": "cinematic",
  "voice_style": "male-neutral"
}
```

---

### 4.2 YouTube Content Extraction Module

**Responsibilities**

* Fetch subtitles if available
* Fallback to speech-to-text if subtitles are missing

**Tools**

* yt-dlp
* Whisper / Faster-Whisper

**Output**

```json
{
  "raw_transcript": "string",
  "duration_seconds": 620,
  "language": "en"
}
```

---

### 4.3 Content Cleaning & Analysis Module

**Responsibilities**

* Remove filler words
* Normalize grammar
* Segment content logically

**Output**

```json
{
  "clean_script": "string",
  "topics": ["topic1", "topic2"]
}
```

---

### 4.4 Script Generation Engine (Core AI Logic)

**Responsibilities**

* Rewrite content based on target word count
* Convert content into scene-based structure
* Generate image prompts per scene

**Scene Definition Contract**

```json
{
  "scenes": [
    {
      "scene_id": 1,
      "text": "Narration text",
      "image_prompt": "Detailed image prompt",
      "estimated_duration": 4.5
    }
  ]
}
```

**Key Rules**

* One image per scene
* One voice segment per scene
* Scene duration derived from speech rate

---

### 4.5 Image Generation Module

**Responsibilities**

* Generate images from prompts
* Enforce consistent visual style

**Supported Engines**

* DALL·E
* Stable Diffusion (SDXL)

**Output**

```
/images/
  scene_001.png
  scene_002.png
```

---

### 4.6 Voice-over Generation Module

**Responsibilities**

* Convert scene text to speech
* Maintain consistent voice style

**Output**

```
/audio/
  scene_001.wav
  scene_002.wav
```

**Speech Rate Standard**

* 140–160 words per minute

---

### 4.7 Subtitle Generation Module

**Responsibilities**

* Generate subtitles aligned with voice-over timing
* Support multi-language subtitles

**Formats**

* SRT (default)
* VTT (optional)

**Output**

```
/subtitles/final.srt
```

---

### 4.8 Video Composition Module

**Responsibilities**

* Convert images into timed video clips
* Sync audio tracks
* Overlay subtitles
* Apply transitions

**Processing Pipeline**

```
Image → Video Clip
Audio → Timeline Sync
Subtitle → Overlay
Final Render → MP4
```

**Tools**

* FFmpeg (primary)
* MoviePy (optional abstraction)

---

## 5. Backend API Design

### 5.1 Project Lifecycle

| Status       | Description           |
| ------------ | --------------------- |
| CREATED      | Input received        |
| TRANSCRIBING | Extracting transcript |
| SCRIPTING    | Generating scenes     |
| RENDERING    | Media generation      |
| COMPLETED    | Video ready           |
| FAILED       | Error occurred        |

---

### 5.2 Example API Endpoints

```
POST   /projects
GET    /projects/{id}
POST   /projects/{id}/generate-script
POST   /projects/{id}/generate-media
POST   /projects/{id}/render-video
GET    /projects/{id}/download
```

---

## 6. Database Schema (Simplified)

### Project Table

```
id (UUID)
youtube_url
target_word_count
language
status
created_at
```

### Scene Table

```
id
project_id
scene_index
text
image_path
audio_path
duration
```

---

## 7. Project Directory Structure

```
project-root/
│
├── backend/
│   ├── app/
│   │   ├── api/
│   │   ├── core/
│   │   ├── services/
│   │   ├── workers/
│   │   └── models/
│   ├── main.py
│   └── requirements.txt
│
├── media/
│   ├── images/
│   ├── audio/
│   ├── subtitles/
│   └── videos/
│
├── prompts/
│   ├── script_generation.md
│   ├── image_generation.md
│   └── voice_generation.md
│
├── docker/
│   ├── backend.Dockerfile
│   └── worker.Dockerfile
│
└── README.md
```

---

## 8. Task Queue & Scalability

* Use Celery for long-running tasks
* Redis as broker
* Separate workers for:

  * Transcription
  * Image generation
  * Video rendering

---

## 9. Error Handling Strategy

* Scene-level retry
* Partial regeneration support
* Persistent logs per project

---

## 10. Security & Abuse Control

* Rate limit YouTube requests
* Content moderation on generated scripts
* File size & duration limits

---

## 11. MVP vs Future Extensions

### MVP

* One language
* Fixed video template
* Single voice

### Future

* Multi-voice scenes
* Music background
* Vertical short-video mode
* Auto-highlight clip generation

---

## 12. Non-Goals

* Real-time video editing
* Live streaming support

---

## 13. Conclusion

This system is designed as a fully automated AI-powered video generation pipeline with strong modularity. Each component can be independently improved, replaced, or scaled without affecting the entire system.

This document can be directly used as:

* Product technical specification
* AI agent instruction source
* Backend implementation blueprint
* Startup MVP architecture reference
