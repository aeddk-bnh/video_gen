"""Core domain models for Project and Scene entities."""
from datetime import datetime
from enum import Enum
from typing import List, Optional
from uuid import UUID, uuid4

from pydantic import BaseModel, Field


class ProjectStatus(str, Enum):
    """Project lifecycle status."""
    
    CREATED = "CREATED"
    TRANSCRIBING = "TRANSCRIBING"
    SCRIPTING = "SCRIPTING"
    MEDIA_GENERATION = "MEDIA_GENERATION"
    RENDERING = "RENDERING"
    COMPLETED = "COMPLETED"
    FAILED = "FAILED"


class Scene(BaseModel):
    """Scene entity representing one segment of the final video."""
    
    scene_id: int = Field(..., description="Sequential scene identifier starting from 1")
    text: str = Field(..., description="Narration text for this scene")
    image_prompt: str = Field(..., description="Detailed image generation prompt")
    estimated_duration: float = Field(..., description="Estimated duration in seconds", gt=0)
    
    # Generated artifacts (populated after media generation)
    image_path: Optional[str] = Field(None, description="Path to generated image")
    audio_path: Optional[str] = Field(None, description="Path to generated audio")
    actual_duration: Optional[float] = Field(None, description="Actual audio duration in seconds")
    
    class Config:
        frozen = False


class Project(BaseModel):
    """Project entity representing the complete video generation pipeline."""
    
    id: UUID = Field(default_factory=uuid4, description="Unique project identifier")
    youtube_url: str = Field(..., description="Source YouTube video URL")
    target_word_count: int = Field(..., description="Target word count for generated script", gt=0)
    language: str = Field(default="en", description="Content language code")
    video_format: str = Field(default="16:9", description="Aspect ratio for output video")
    visual_style: str = Field(default="cinematic", description="Visual style for image generation")
    voice_style: str = Field(default="male-neutral", description="Voice style for TTS")
    
    # Processing state
    status: ProjectStatus = Field(default=ProjectStatus.CREATED, description="Current processing status")
    error_message: Optional[str] = Field(None, description="Error message if status is FAILED")
    
    # Extracted content
    raw_transcript: Optional[str] = Field(None, description="Raw transcript from YouTube")
    clean_transcript: Optional[str] = Field(None, description="Cleaned and normalized transcript")
    video_duration_seconds: Optional[float] = Field(None, description="Source video duration")
    
    # Generated content
    scenes: List[Scene] = Field(default_factory=list, description="Generated scenes")
    final_video_path: Optional[str] = Field(None, description="Path to final rendered video")
    subtitle_path: Optional[str] = Field(None, description="Path to subtitle file (SRT)")
    
    # Timestamps
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)
    
    class Config:
        frozen = False
    
    def update_status(self, new_status: ProjectStatus, error_message: Optional[str] = None) -> None:
        """Update project status and timestamp."""
        self.status = new_status
        self.error_message = error_message
        self.updated_at = datetime.utcnow()
    
    def set_transcript(self, transcript: str, duration: float) -> None:
        """Set raw transcript and update status."""
        self.raw_transcript = transcript
        self.video_duration_seconds = duration
        self.updated_at = datetime.utcnow()
    
    def set_scenes(self, scenes: List[Scene]) -> None:
        """Set generated scenes and update status."""
        self.scenes = scenes
        self.updated_at = datetime.utcnow()
    
    def get_scene_by_id(self, scene_id: int) -> Optional[Scene]:
        """Retrieve a specific scene by ID."""
        for scene in self.scenes:
            if scene.scene_id == scene_id:
                return scene
        return None
