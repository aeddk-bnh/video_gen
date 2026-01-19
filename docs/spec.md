# YouTube-to-AI Generated Video System (Free Tier Edition)

## 1. Overview

This document defines the complete technical specification for the "Zero Cost" edition of the application.
Goal: Provide the same end-to-end video generation capability using only free/open-tier APIs.

## 2. Functional Flow (End-to-End)

```
User Input (YouTube URL, Word Count, Style)
        ↓
Transcript Extraction (yt-dlp + Faster-Whisper [Local])
        ↓
Content Analysis & Cleaning
        ↓
Script Generation (Google Gemini 2.5 Flash)
        ↓
Image Generation per Scene (Pollinations.ai / Flux)
        ↓
Voice-over Generation per Scene (Edge TTS)
        ↓
Subtitle Generation & Sync
        ↓
Video Composition (FFmpeg)
        ↓
Final Video Export
```

## 3. System Architecture

### 3.1 High-Level Architecture

```
Frontend (Web / Desktop)
        │
        ▼
Backend API (FastAPI)
        │
        ├── AI Services Layer
        │     ├── LLM: Google Gemini (via google-generativeai)
        │     ├── Image: Pollinations.ai (via HTTP)
        │     ├── STT: Faster-Whisper (Local)
        │     └── TTS: Edge TTS (Local/Online wrapper)
        │
        ├── Media Processing Layer
        │     ├── Audio Processing
        │     ├── Subtitle Engine
        │     └── Video Composer (FFmpeg)
        │
        ├── Task Queue (Celery + Redis)
        │
        └── Storage Layer (Local Filesystem)
```

## 4. Module Breakdown

### 4.1 Input Module
*   **Input**: YouTube URL, visual_style, voice_id.

### 4.2 Script Generation Engine
*   **Provider**: Google Gemini 2.5 Flash.
*   **Constraint**: Use structured JSON prompting to ensure scene compatibility.
*   **Fallback**: Groq (Llama 3).

### 4.3 Image Generation Module
*   **Provider**: Pollinations.ai (Flux Model).
*   **Constraint**: No API Key required. 
*   **Risk Management**: Abstract behind `IImageGenerator` interface to allow easy swapping if Pollinations becomes unavailable or restricted.

### 4.4 Voice-over Generation Module
*   **Provider**: Edge TTS.
*   **Constraint**: Offline-capable (cached voices) or low-latency online.
*   **Voices**: Use `en-US-AriaNeural` (Female) and `en-US-GuyNeural` (Male) as strict defaults.

### 4.5 Video Composition Module
*   **Tool**: FFmpeg.
*   **Logic**: Concatenate image clips (zoom/pan effects optional) + audio tracks + subtitles.

## 5. Backend API Design
*   Standard REST API (FastAPI).
*   Events via WebSockets or Polling (Celery Task IDs).

## 6. Project Directory Structure
(Standardized as per original spec, but with updated service adapters)

## 7. Security & Abuse Control
*   **Rate Limits**: Enforce aggressive rate limits on the API to prevent abusing the free tier providers.
*   **Keys**: Store Google API Key in `.env`.
