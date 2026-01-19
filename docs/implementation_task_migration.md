# Implementation Task: Migration to Free Tier

**Role**: Coder / Implementation
**Status**: TODO
**Context**: The system is currently coupled to paid APIs. We need to refactor it to use interfaces and implement free adapters.

## Steps

### 1. Refactor Interfaces
- [ ] Create `backend/app/core/interfaces.py` with content from `docs/api_contracts.md`.
- [ ] Update data models if necessary in `backend/app/models/`.

### 2. Implement Adapters (in `backend/app/services/adapters/`)
- [ ] `GeminiScriptGenerator` (implements `IScriptGenerator`)
- [ ] `PollinationsImageGenerator` (implements `IImageGenerator`)
- [ ] `EdgeTTSGenerator` (implements `IVoiceGenerator`)

### 3. Dependency Injection
- [ ] Update `backend/app/services/__init__.py` or `factory.py` to instantiate the new adapters based on ENV configuration.
- [ ] Ensure `script_generator.py` uses `IScriptGenerator`.
- [ ] Ensure `image_generator.py` uses `IImageGenerator`.
- [ ] Ensure `voice_generator.py` uses `IVoiceGenerator`.

### 4. Configuration
- [ ] Update `backend/app/core/config.py` to read `GOOGLE_API_KEY`.
- [ ] Update `requirements.txt`.

### 5. Cleanup
- [ ] Remove `openai` and `elevenlabs` import dependencies from core logic (move to legacy adapters if preserving).
