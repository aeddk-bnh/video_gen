# System Structure

## Module Topology

```mermaid
graph TD
    A[API Layer] --> B[Orchestrator]
    B --> C[ScriptService]
    B --> D[ImageService]
    B --> E[VoiceService]
    B --> F[VideoService]

    C --> C1(Gemini Adapter)
    D --> D1(Pollinations Adapter)
    E --> E1(EdgeTTS Adapter)
    F --> F1(FFmpeg Adapter)

    B --> Q[Celery Queue]
    Q --> W[Workers]
    W --> C1
    W --> D1
    W --> E1
    W --> F1
```

## Directory Structure Strategy
The project already follows `backend/app` structure.
We will enforce:
- `backend/app/services/adapters/` -> New folder for specific implementations.
- `backend/app/core/interfaces.py` -> Place for `api_contracts`.
