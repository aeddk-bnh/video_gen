"""Core configuration and constants."""
from pathlib import Path
from typing import Optional

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""
    
    # Application
    APP_NAME: str = "YouTube-to-AI Video Generator"
    APP_VERSION: str = "0.2.0-free-tier"
    DEBUG: bool = False
    
    # API
    API_V1_PREFIX: str = "/api/v1"
    
    # Paths
    BASE_DIR: Path = Path(__file__).parent.parent.parent
    MEDIA_DIR: Path = BASE_DIR / "media"
    IMAGES_DIR: Path = MEDIA_DIR / "images"
    AUDIO_DIR: Path = MEDIA_DIR / "audio"
    SUBTITLES_DIR: Path = MEDIA_DIR / "subtitles"
    VIDEOS_DIR: Path = MEDIA_DIR / "videos"
    
    # Celery / Redis
    REDIS_URL: str = "redis://localhost:6379/0"
    CELERY_BROKER_URL: str = "redis://localhost:6379/0"
    CELERY_RESULT_BACKEND: str = "redis://localhost:6379/0"
    
    # AI Services (Free Tier)
    GOOGLE_API_KEY: Optional[str] = None
    
    # Legacy (Optional)
    OPENAI_API_KEY: Optional[str] = None
    ANTHROPIC_API_KEY: Optional[str] = None
    ELEVENLABS_API_KEY: Optional[str] = None
    
    # LLM Configuration
    DEFAULT_LLM_PROVIDER: str = "gemini" # gemini, openai
    DEFAULT_LLM_MODEL: str = "gemini-2.0-flash-lite"
    SCRIPT_GENERATION_TEMPERATURE: float = 0.7
    
    # TTS Configuration
    DEFAULT_TTS_ENGINE: str = "edge-tts"  # edge-tts, elevenlabs
    DEFAULT_VOICE_ID: str = "en-US-AriaNeural"
    
    # Image Generation
    DEFAULT_IMAGE_ENGINE: str = "pollinations"  # pollinations, dalle
    IMAGE_SIZE: str = "1280x720" # Standard YouTube HD
    
    # Video Processing
    DEFAULT_VIDEO_FPS: int = 30
    DEFAULT_VIDEO_RESOLUTION: str = "1280x720"
    
    # Speech Parameters
    WORDS_PER_MINUTE: int = 150
    
    # Retry Configuration
    MAX_RETRIES: int = 3
    RETRY_DELAY_SECONDS: int = 2
    
    # Limits
    MAX_WORD_COUNT: int = 5000
    MIN_WORD_COUNT: int = 100
    MAX_VIDEO_DURATION_SECONDS: int = 3600  # 1 hour
    
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=True,
        extra="ignore" # Allow extra fields in .env
    )
    
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        # Ensure media directories exist
        for directory in [
            self.MEDIA_DIR,
            self.IMAGES_DIR,
            self.AUDIO_DIR,
            self.SUBTITLES_DIR,
            self.VIDEOS_DIR,
        ]:
            directory.mkdir(parents=True, exist_ok=True)


# Global settings instance
settings = Settings()
