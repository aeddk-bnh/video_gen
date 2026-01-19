# PROJECT CONTEXT & MEMORY

## 🎯 Current Focus
**Objective**: Migrate the Video Generator backend to a "Zero Cost" stack using free APIs.
**Active Task**: ✅ System Verified. Ready for production usage.

## 🧠 System Architecture (Free Tier)
- **LLM**: Google Gemini 2.5 Flash (via `google-generativeai`)
- **Images**: Pollinations.ai (Flux Model via HTTP)
- **Voice**: Edge TTS (Microsoft Neural Voices)
- **Orchestration**: FastAPI + Celery

## 📂 Key Files
- `docs/migration_free_tier.md`: The master plan for this migration.
- `backend/app/services/script_generator.py`: Needs Gemini implementation.
- `backend/app/services/image_generator.py`: Needs Pollinations implementation.
- `backend/app/services/voice_generator.py`: Switch to EdgeTTS default.

## 📝 Recent Decisions
- **2026-01-20**: User approved researching specific free APIs.
- **2026-01-20**: Selected Gemini (LLM), Pollinations (Image), EdgeTTS (Voice) as the stack.

## 🚫 Constraints
- **Zero Cost**: Avoid any API that requires a credit card or per-request usage fee.
- **Quality**: Must maintain close-to-original quality (Gemini is comparable to GPT-4, Flux/Pollinations is decent).
