"""Voice-over generation service using ElevenLabs or Edge TTS."""
import asyncio
import subprocess
from pathlib import Path
from typing import Optional
from uuid import UUID

import edge_tts

from app.core.config import settings
from app.core.exceptions import VoiceGenerationError
from app.core.logging import get_logger

logger = get_logger(__name__)


class VoiceGeneratorService:
    """Service for generating voice-over from text."""
    
    def __init__(
        self,
        api_key: Optional[str] = None,
        engine: Optional[str] = None,
        voice_id: Optional[str] = None
    ):
        """
        Initialize voice generator.
        
        Args:
            api_key: ElevenLabs API key
            engine: TTS engine ('elevenlabs' or 'edge-tts')
            voice_id: Voice identifier
        """
        self.engine = engine or settings.DEFAULT_TTS_ENGINE
        self.voice_id = voice_id or settings.DEFAULT_VOICE_ID
        
        if self.engine == "elevenlabs":
            try:
                from elevenlabs.client import ElevenLabs
                self.client = ElevenLabs(api_key=api_key or settings.ELEVENLABS_API_KEY)
            except ImportError:
                logger.warning("ElevenLabs not installed, falling back to edge-tts")
                self.engine = "edge-tts"
        
        if self.engine == "edge-tts":
            from app.services.adapters.edgetts_adapter import EdgeTTSGenerator
            self.adapter = EdgeTTSGenerator()
        
        logger.info("VoiceGeneratorService initialized", engine=self.engine, voice=self.voice_id)
    
    async def generate_voice(
        self,
        text: str,
        project_id: UUID,
        scene_id: int,
        voice_style: Optional[str] = None
    ) -> tuple[Path, float]:
        """
        Generate voice-over from text.
        
        Args:
            text: Text to convert to speech
            project_id: Project UUID for file organization
            scene_id: Scene number for filename
            voice_style: Voice style override
            
        Returns:
            Tuple of (audio_file_path, duration_seconds)
            
        Raises:
            VoiceGenerationError: If generation fails
        """
        logger.info(
            "Starting voice generation",
            scene_id=scene_id,
            text_length=len(text),
            engine=self.engine
        )
        
        try:
            if self.engine == "elevenlabs":
                audio_path, duration = self._generate_with_elevenlabs(
                    text, project_id, scene_id, voice_style
                )
            elif self.engine == "edge-tts":
                # Use Adapter
                project_dir = settings.AUDIO_DIR / str(project_id)
                project_dir.mkdir(parents=True, exist_ok=True)
                filename = f"scene_{scene_id:03d}.mp3"
                audio_path = project_dir / filename
                
                # Adapter call
                # Note: Voice style mapping needs to happen here or inside adapter.
                # The adapter takes `voice_id`.
                voice_map = {
                    "male-neutral": "en-US-GuyNeural",
                    "female-warm": "en-US-JennyNeural",
                    "male-professional": "en-US-ChristopherNeural",
                    "female-friendly": "en-US-AriaNeural",
                }
                voice_id = voice_map.get(voice_style or "male-neutral", "en-US-GuyNeural")
                
                await self.adapter.generate_voice(text, voice_id, str(audio_path))
                
                # Get duration
                duration = self._get_audio_duration(audio_path)

            else:
                raise VoiceGenerationError(f"Unsupported engine: {self.engine}")
            
            logger.info(
                "Voice generation complete",
                path=str(audio_path),
                duration=duration
            )
            return audio_path, duration
        
        except VoiceGenerationError:
            raise
        except Exception as e:
            logger.error("Voice generation failed", error=str(e), exc_info=True)
            raise VoiceGenerationError(
                f"Voice generation failed: {str(e)}",
                retry_possible=True
            )
    
    def _generate_with_elevenlabs(
        self,
        text: str,
        project_id: UUID,
        scene_id: int,
        voice_style: Optional[str] = None
    ) -> tuple[Path, float]:
        """
        Generate voice using ElevenLabs API.
        
        Args:
            text: Text to speak
            project_id: Project UUID
            scene_id: Scene number
            voice_style: Voice style
            
        Returns:
            Tuple of (audio_path, duration)
        """
        # Create project directory
        project_dir = settings.AUDIO_DIR / str(project_id)
        project_dir.mkdir(parents=True, exist_ok=True)
        
        # Generate filename
        filename = f"scene_{scene_id:03d}.mp3"
        audio_path = project_dir / filename
        
        try:
            logger.info("Calling ElevenLabs API", voice_id=self.voice_id)
            
            # Generate audio
            audio_generator = self.client.generate(
                text=text,
                voice=self.voice_id,
                model="eleven_monolingual_v1"
            )
            
            # Save audio chunks
            with open(audio_path, "wb") as f:
                for chunk in audio_generator:
                    if chunk:
                        f.write(chunk)
            
            # Get duration
            duration = self._get_audio_duration(audio_path)
            
            return audio_path, duration
        
        except Exception as e:
            logger.error("ElevenLabs generation failed", error=str(e))
            raise VoiceGenerationError(f"ElevenLabs failed: {str(e)}")
    
    def _generate_with_edge_tts(
        self,
        text: str,
        project_id: UUID,
        scene_id: int,
        voice_style: Optional[str] = None
    ) -> tuple[Path, float]:
        """
        Generate voice using Edge TTS (free alternative).
        
        Args:
            text: Text to speak
            project_id: Project UUID
            scene_id: Scene number
            voice_style: Voice style
            
        Returns:
            Tuple of (audio_path, duration)
        """
        # Create project directory
        project_dir = settings.AUDIO_DIR / str(project_id)
        project_dir.mkdir(parents=True, exist_ok=True)
        
        # Generate filename
        filename = f"scene_{scene_id:03d}.mp3"
        audio_path = project_dir / filename
        
        try:
            # Map voice style to Edge TTS voice
            voice_map = {
                "male-neutral": "en-US-GuyNeural",
                "female-warm": "en-US-JennyNeural",
                "male-professional": "en-US-ChristopherNeural",
                "female-friendly": "en-US-AriaNeural",
            }
            
            voice = voice_map.get(voice_style or "male-neutral", "en-US-GuyNeural")
            
            logger.info("Generating with Edge TTS", voice=voice)
            
            # Generate audio asynchronously
            asyncio.run(self._edge_tts_generate(text, str(audio_path), voice))
            
            # Get duration
            duration = self._get_audio_duration(audio_path)
            
            return audio_path, duration
        
        except Exception as e:
            logger.error("Edge TTS generation failed", error=str(e))
            raise VoiceGenerationError(f"Edge TTS failed: {str(e)}")
    
    async def _edge_tts_generate(self, text: str, output_path: str, voice: str) -> None:
        """Async helper for Edge TTS generation."""
        communicate = edge_tts.Communicate(text, voice)
        await communicate.save(output_path)
    
    def _get_audio_duration(self, audio_path: Path) -> float:
        """
        Get audio file duration using ffprobe.
        
        Args:
            audio_path: Path to audio file
            
        Returns:
            Duration in seconds
        """
        try:
            import json
            
            cmd = [
                'ffprobe',
                '-v', 'error',
                '-show_entries', 'format=duration',
                '-of', 'json',
                str(audio_path)
            ]
            
            result = subprocess.run(cmd, capture_output=True, text=True, check=True)
            data = json.loads(result.stdout)
            duration = float(data['format']['duration'])
            
            return duration
        
        except Exception as e:
            logger.warning("Failed to get audio duration", error=str(e))
            # Fallback: estimate based on text length and WPM
            # Fallback: Return a default since we don't have text here
            return 5.0
    
    def batch_generate(
        self,
        texts: list[tuple[str, int]],
        project_id: UUID,
        voice_style: Optional[str] = None
    ) -> dict[int, tuple[Path, float]]:
        """
        Generate multiple voice-overs in sequence.
        
        Args:
            texts: List of (text, scene_id) tuples
            project_id: Project UUID
            voice_style: Voice style
            
        Returns:
            Dictionary mapping scene_id to (audio_path, duration)
        """
        logger.info("Starting batch voice generation", count=len(texts))
        
        results = {}
        failed = []
        
        for text, scene_id in texts:
            try:
                audio_path, duration = self.generate_voice(
                    text, project_id, scene_id, voice_style
                )
                results[scene_id] = (audio_path, duration)
            except VoiceGenerationError as e:
                logger.error("Scene voice generation failed", scene_id=scene_id, error=str(e))
                failed.append((scene_id, str(e)))
        
        logger.info(
            "Batch generation complete",
            successful=len(results),
            failed=len(failed)
        )
        
        if failed:
            failed_scenes = [scene_id for scene_id, _ in failed]
            raise VoiceGenerationError(
                f"Failed to generate voice for scenes: {failed_scenes}",
                retry_possible=True
            )
        
        return results
    
    def list_available_voices(self) -> list[dict]:
        """
        List available voices for the current engine.
        
        Returns:
            List of voice information dictionaries
        """
        if self.engine == "elevenlabs":
            try:
                voices = self.client.voices.get_all()
                return [
                    {
                        "id": voice.voice_id,
                        "name": voice.name,
                        "category": voice.category,
                    }
                    for voice in voices.voices
                ]
            except Exception as e:
                logger.error("Failed to list ElevenLabs voices", error=str(e))
                return []
        
        elif self.engine == "edge-tts":
            # Return common Edge TTS voices
            return [
                {"id": "en-US-GuyNeural", "name": "Guy (Male, Neutral)", "category": "Standard"},
                {"id": "en-US-JennyNeural", "name": "Jenny (Female, Warm)", "category": "Standard"},
                {"id": "en-US-ChristopherNeural", "name": "Christopher (Male, Professional)", "category": "Standard"},
                {"id": "en-US-AriaNeural", "name": "Aria (Female, Friendly)", "category": "Standard"},
            ]
        
        return []
