from abc import ABC, abstractmethod
from typing import List, Optional, Any
from pydantic import BaseModel

# We will define minimal DTOs here to avoid circular imports if models are complex.
# In a larger app, these DTOs might live in app.models.
class Scene(BaseModel):
    scene_id: int
    text: str
    image_prompt: str
    image_path: Optional[str] = None
    audio_path: Optional[str] = None
    duration: float = 0.0

class IScriptGenerator(ABC):
    @abstractmethod
    async def generate_script(self, prompt: str, target_word_count: int) -> List[Scene]:
        """Generates a script divided into scenes."""
        pass

class IImageGenerator(ABC):
    @abstractmethod
    async def generate_image(self, prompt: str, output_path: str) -> bool:
        """Generates an image and saves it to output_path."""
        pass

class IVoiceGenerator(ABC):
    @abstractmethod
    async def generate_voice(self, text: str, voice_id: str, output_path: str) -> float:
        """Generates audio and returns duration in seconds."""
        pass

class IVideoComposer(ABC):
    @abstractmethod
    async def compose(self, scenes: List[Scene], output_path: str) -> bool:
        """Composes final video."""
        pass
