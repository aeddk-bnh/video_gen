# Data Models (DTOs)

## Shared Types

### `Scene`
- `scene_id`: int
- `text`: str
- `image_prompt`: str
- `image_url`: Optional[str]
- `audio_path`: Optional[str]
- `duration`: float

### `ProjectStatus` (Enum)
- `CREATED`
- `PROCESSING`
- `COMPLETED`
- `FAILED`

### `ProjectConfig`
- `youtube_url`: str
- `target_word_count`: int
- `voice_id`: str (e.g., "en-US-AriaNeural")
- `visual_style`: str

### `ProjectState`
- `id`: UUID
- `config`: ProjectConfig
- `status`: ProjectStatus
- `scenes`: List[Scene]
- `final_video_path`: Optional[str]
- `created_at`: datetime

## API Payloads

### `CreateProjectRequest`
- `url`: str
- `style`: Optional[str]

### `CreateProjectResponse`
- `project_id`: UUID
- `status`: str
