"""API request and response schemas."""
from datetime import datetime
from typing import List, Optional
from uuid import UUID

from pydantic import BaseModel, Field, HttpUrl

from .project import ProjectStatus


class ProjectCreateRequest(BaseModel):
    """Request schema for creating a new project."""
    
    youtube_url: HttpUrl = Field(..., description="Source YouTube video URL")
    target_word_count: int = Field(..., description="Target word count for generated script", ge=100, le=5000)
    language: str = Field(default="en", description="Content language code (ISO 639-1)")
    video_format: str = Field(default="16:9", description="Aspect ratio (16:9 or 9:16)")
    visual_style: str = Field(default="cinematic", description="Visual style: cinematic, realistic, artistic")
    voice_style: str = Field(default="male-neutral", description="Voice style: male-neutral, female-warm, etc.")
    
    class Config:
        schema_extra = {
            "example": {
                "youtube_url": "https://www.youtube.com/watch?v=dQw4w9WgXcQ",
                "target_word_count": 500,
                "language": "en",
                "video_format": "16:9",
                "visual_style": "cinematic",
                "voice_style": "male-neutral"
            }
        }


class SceneResponse(BaseModel):
    """Response schema for a single scene."""
    
    scene_id: int
    text: str
    image_prompt: str
    estimated_duration: float
    image_path: Optional[str] = None
    audio_path: Optional[str] = None
    actual_duration: Optional[float] = None


class ProjectResponse(BaseModel):
    """Response schema for project details."""
    
    id: UUID
    youtube_url: str
    target_word_count: int
    language: str
    video_format: str
    visual_style: str
    voice_style: str
    status: ProjectStatus
    error_message: Optional[str] = None
    video_duration_seconds: Optional[float] = None
    scenes_count: int = 0
    final_video_path: Optional[str] = None
    subtitle_path: Optional[str] = None
    created_at: datetime
    updated_at: datetime
    
    class Config:
        schema_extra = {
            "example": {
                "id": "550e8400-e29b-41d4-a716-446655440000",
                "youtube_url": "https://www.youtube.com/watch?v=dQw4w9WgXcQ",
                "target_word_count": 500,
                "language": "en",
                "video_format": "16:9",
                "visual_style": "cinematic",
                "voice_style": "male-neutral",
                "status": "CREATED",
                "scenes_count": 0,
                "created_at": "2026-01-07T12:00:00Z",
                "updated_at": "2026-01-07T12:00:00Z"
            }
        }


class TranscriptResponse(BaseModel):
    """Response schema for transcript extraction."""
    
    raw_transcript: str = Field(..., description="Extracted transcript text")
    duration_seconds: float = Field(..., description="Video duration in seconds")
    language: str = Field(..., description="Detected or specified language")
    source: str = Field(..., description="Transcript source: subtitles or speech-to-text")


class ScriptGenerationResponse(BaseModel):
    """Response schema for script generation."""
    
    scenes: List[SceneResponse] = Field(..., description="Generated scenes")
    total_scenes: int = Field(..., description="Total number of scenes")
    estimated_total_duration: float = Field(..., description="Estimated total video duration")
    
    class Config:
        schema_extra = {
            "example": {
                "scenes": [
                    {
                        "scene_id": 1,
                        "text": "In the heart of the digital age, a revolution is unfolding.",
                        "image_prompt": "Futuristic digital landscape with glowing networks and data streams",
                        "estimated_duration": 4.5
                    }
                ],
                "total_scenes": 10,
                "estimated_total_duration": 45.0
            }
        }
