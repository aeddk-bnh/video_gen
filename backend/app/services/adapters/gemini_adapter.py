import google.generativeai as genai
import os
import json
import logging
from typing import List
from app.core.interfaces import IScriptGenerator, Scene

logger = logging.getLogger(__name__)

class GeminiScriptGenerator(IScriptGenerator):
    def __init__(self):
        api_key = os.getenv("GOOGLE_API_KEY")
        if not api_key:
            logger.warning("GOOGLE_API_KEY not found. Gemini Adapter will fail.")
        else:
            genai.configure(api_key=api_key)
            # Specific model from user list
            self.model = genai.GenerativeModel("gemini-2.5-flash")

    async def generate_script(self, topic: str, target_word_count: int) -> List[Scene]:
        prompt = f"""
        You are a professional video scriptwriter.
        Create a compelling video script about: "{topic}".
        Target word count: approximately {target_word_count} words.
        
        Rules:
        1. Break the script into Scenes.
        2. Each scene must have:
           - 'scene_id' (integer, detailed order)
           - 'text' (the voiceover narration, keep it engaging)
           - 'image_prompt' (a detailed AI image generation prompt describing the visual, optimized for Flux/Midjourney)
           - 'duration' (estimate based on 150 words/minute)
        
        Output MUST be valid JSON list of objects.
        Example:
        [
            {{
                "scene_id": 1,
                "text": "Welcome to the future...",
                "image_prompt": "Futuristic city skyline at sunset, cyberpunk style, 8k render",
                "duration": 5.0
            }}
        ]
        
        Return ONLY the JSON. No markdown formatting.
        """
        
        try:
            response = await self.model.generate_content_async(prompt)
            raw_text = response.text
            # Clean potential markdown
            if raw_text.startswith("```json"):
                raw_text = raw_text.replace("```json", "").replace("```", "")
            
            data = json.loads(raw_text)
            
            # Handle {"scenes": [...]} or [...]
            if isinstance(data, dict):
                if "scenes" in data:
                    data = data["scenes"]
                else:
                    # Try to find any list in values
                    for v in data.values():
                        if isinstance(v, list):
                            data = v
                            break
            
            scenes = []
            if isinstance(data, list):
                for item in data:
                    if isinstance(item, dict):
                         # Normalize keys if needed or just pass
                         scenes.append(Scene(**item))
            
            return scenes
            
        except Exception as e:
            logger.error(f"Gemini generation failed: {e}")
            raise e
