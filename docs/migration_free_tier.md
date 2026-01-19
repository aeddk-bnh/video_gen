# 💰 Zero Cost Cost Migration Plan

**Date:** Jan 20, 2026
**Status:** PROPOSED
**Objective:** Replace expensive API dependencies (OpenAI, ElevenLabs) with high-quality free alternatives without sacrificing core functionality.

---

## 🏗️ Architecture Comparison

| Component | Current (Paid) | **New (Free)** | **Limits / Notes** |
| :--- | :--- | :--- | :--- |
| **Script Gen (LLM)** | OpenAI GPT-4 | **Google Gemini 2.0 Flash-Lite** | Free: 1,500 req/day. 1M Token Context. No Credit Card needed. |
| **Image Gen** | DALL-E 3 | **Pollinations.ai** | Free: Unlimited (Fair use). No API Key. |
| **Voiceover (TTS)** | ElevenLabs | **Edge TTS** | Free: Unlimited. Uses MS Edge Neural Voices. |
| **Transcription** | Whisper API | **Faster Whisper (Local)** | Free: Unlimited. Runs on local CPU/GPU. |

---

## 🛠️ Implementation Strategy

### 1. New Dependencies
The following Python packages will be added to `requirements.txt`:
```text
google-generativeai>=0.3.2  # For Gemini
edge-tts>=6.1.9            # For Voice
requests                   # For Pollinations (likely already present)
```

### 2. Module Changes

#### A. Script Generator (`services/script_generator.py`)
- **Action**: Create `GeminiScriptGenerator` class.
- **Config**: Add `GOOGLE_API_KEY` to `.env`.
- **Logic**: Use `google.generativeai` client. Map prompt template to Gemini system instruction.

#### B. Image Generator (`services/image_generator.py`)
- **Action**: Create `PollinationsimageGenerator` class.
- **Config**: No key required.
- **Logic**: 
    - Construct URL: `https://pollinations.ai/p/{prompt}?width=1024&height=1024&model=flux&seed={seed}` with `seed` for determinism.
    - Download image bytes directly.

#### C. Voice Generator (`services/voice_generator.py`)
- **Action**: Promote `EdgeTTSGenerator` to primary.
- **Config**: Remove ElevenLabs check.
- **Selection**: Default voice `en-US-AriaNeural` (Female) or `en-US-ChristopherNeural` (Male).

### 3. Environment Variables (.env)
**Remove/Optional:**
- `OPENAI_API_KEY`
- `ELEVENLABS_API_KEY`

**Add:**
- `GOOGLE_API_KEY` (Get from [Google AI Studio](https://aistudio.google.com/))

---

## 🔄 Migration Steps

1.  **Install Deps**: Update `requirements.txt` and install.
2.  **Voice Switch**: Configure `EdgeTTS` as strictly default.
3.  **Image Switch**: Implement `Pollinations` adapter and swap.
4.  **Script Switch**: Implement `Gemini` adapter and swap.
5.  **Clean Up**: Remove OpenAI/ElevenLabs specific code paths (or keep as explicit fallback).

## 🧪 Testing Plan

- [ ] **Unit Test**: Verify Gemini accepts prompts and returns JSON-structured scripts.
- [ ] **Unit Test**: Verify Pollinations downloads a valid `.jpg`.
- [ ] **Integration**: Run full `test_full_flow.py` (if exists) without any env keys for paid services.
