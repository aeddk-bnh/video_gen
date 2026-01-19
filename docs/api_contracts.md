# API Contracts (Interfaces)

## AI Services

### `IScriptGenerator`
```python
class IScriptGenerator(ABC):
    @abstractmethod
    async def generate_script(self, text: str, word_count: int) -> List[Scene]:
        """Takes raw text and returns a list of Scene objects with narration and prompts."""
        pass
```

### `IImageGenerator`
```python
class IImageGenerator(ABC):
    @abstractmethod
    async def generate_image(self, prompt: str, output_path: str) -> bool:
        """Generates an image from prompt and saves to output_path. Returns success."""
        pass
```

### `IVoiceGenerator`
```python
class IVoiceGenerator(ABC):
    @abstractmethod
    async def generate_voice(self, text: str, voice_id: str, output_path: str) -> float:
        """Generates audio file. Returns duration in seconds."""
        pass
```

### `ITranscriber`
```python
class ITranscriber(ABC):
    @abstractmethod
    async def transcribe(self, audio_path: str) -> str:
        """Returns full text transcript."""
        pass
```

## Media Services

### `IVideoComposer`
```python
class IVideoComposer(ABC):
    @abstractmethod
    async def compose(self, scenes: List[Scene], output_path: str) -> bool:
        """Combines scene assets into final video."""
        pass
```
