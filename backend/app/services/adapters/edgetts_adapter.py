import edge_tts
import logging
import os
from app.core.interfaces import IVoiceGenerator

logger = logging.getLogger(__name__)

class EdgeTTSGenerator(IVoiceGenerator):
    def __init__(self):
        # Default voice. Can be configured.
        self.default_voice = "en-US-AriaNeural"

    async def generate_voice(self, text: str, voice_id: str, output_path: str) -> float:
        voice = voice_id if voice_id else self.default_voice
        
        try:
            logger.info(f"Generating Voice ({voice}) for: {text[:30]}...")
            communicate = edge_tts.Communicate(text, voice)
            await communicate.save(output_path)
            
            # Calculate duration? 
            # EdgeTTS doesn't return duration directly in save.
            # We might need to inspect the file or estimate.
            # For now, we return 0.0 or use a helper to read audio length if critical.
            # Let's simple-return 0.0 and let composition step handle actual length.
            return 0.0 
            
        except Exception as e:
            logger.error(f"EdgeTTS failed: {e}")
            return 0.0
