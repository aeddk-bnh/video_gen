"""Custom exceptions for the application."""


class VideoGenerationError(Exception):
    """Base exception for all video generation errors."""
    
    def __init__(self, message: str, retry_possible: bool = False):
        self.message = message
        self.retry_possible = retry_possible
        super().__init__(self.message)


class YouTubeExtractionError(VideoGenerationError):
    """YouTube content extraction failed."""
    pass


class TranscriptNotFoundError(YouTubeExtractionError):
    """No transcript available for the video."""
    pass


class SpeechToTextError(VideoGenerationError):
    """Speech-to-text conversion failed."""
    pass


class ScriptGenerationError(VideoGenerationError):
    """Script generation failed."""
    pass


class ImageGenerationError(VideoGenerationError):
    """Image generation failed."""
    pass


class VoiceGenerationError(VideoGenerationError):
    """Voice-over generation failed."""
    pass


class SubtitleGenerationError(VideoGenerationError):
    """Subtitle generation failed."""
    pass


class VideoRenderingError(VideoGenerationError):
    """Video composition/rendering failed."""
    pass


class ProjectNotFoundError(VideoGenerationError):
    """Requested project does not exist."""
    pass


class InvalidStatusTransitionError(VideoGenerationError):
    """Invalid project status transition attempted."""
    pass
