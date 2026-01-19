"""Script generation engine using LLM to create scene-based narratives."""
import json
from typing import List, Optional

from openai import OpenAI

from app.core.config import settings
from app.core.exceptions import ScriptGenerationError
from app.core.logging import get_logger
from app.models.project import Scene

logger = get_logger(__name__)


class ScriptGeneratorService:
    """Service for generating scene-based scripts from transcripts using LLM."""
    
    def __init__(self, api_key: Optional[str] = None):
        """Initialize with configured LLM provider."""
        self.provider = settings.DEFAULT_LLM_PROVIDER
        
        if self.provider == "gemini":
            from app.services.adapters.gemini_adapter import GeminiScriptGenerator
            self.adapter = GeminiScriptGenerator()
        else:
            # Fallback to OpenAI (Legacy logic or new adapter)
            # For this migration, we will keep OpenAI logic inline or move to adapter later.
            # But the goal is Gemini.
            # Let's simple check:
            if settings.OPENAI_API_KEY:
                self.client = OpenAI(api_key=api_key or settings.OPENAI_API_KEY)
                self.model = settings.DEFAULT_LLM_MODEL
            else:
                 # If no OpenAI key and provider is gemini, satisfied. 
                 # If provider is openai but no key, warn.
                 pass

    
    async def generate_script(
        self,
        transcript: str,
        target_word_count: int,
        language: str = "en",
        visual_style: str = "cinematic"
    ) -> List[Scene]:
        """
        Generate scene-based script from transcript.
        
        Args:
            transcript: Cleaned transcript text
            target_word_count: Target word count for final script
            language: Content language
            visual_style: Visual style for image prompts
            
        Returns:
            List of Scene objects
            
        Raises:
            ScriptGenerationError: If generation fails
        """
        logger.info(
            "Starting script generation",
            target_word_count=target_word_count,
            visual_style=visual_style
        )
        
        try:
            # Build the prompt
            system_prompt = self._build_system_prompt(visual_style)
            user_prompt = self._build_user_prompt(transcript, target_word_count, language)
            
            # Delegate to adapter if available
            if hasattr(self, 'adapter'):
                # Map arguments to adapter interface
                # Adapter expects: prompt (topic) + word_count
                # But here we have transcript... 
                # Our Gemini adapter interface was: generate_script(topic, word_count)
                # But the service logic builds a huge prompt from transcript.
                
                # ADAPTATION: The Adapter's interface `generate_script(prompt, word_count)` 
                # is slightly mismatched with `generate_script(transcript, word_count)`.
                # We should update the Adapter to accept the full prompt or the transcript.
                
                # Let's construct the prompt here and pass it to the adapter.
                full_prompt = f"{system_prompt}\n\n{user_prompt}"
                
                # Calling adapter
                # Note: Adapter returns List[Scene] directly.
                return await self.adapter.generate_script(full_prompt, target_word_count)

            # Fallback to OpenAI (internal legacy logic)
            logger.info("Calling OpenAI LLM for script generation")
            response = self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_prompt}
                ],
                temperature=self.temperature,
                response_format={"type": "json_object"}
            )
            
            # OpenAI Parsing Logic
            content = response.choices[0].message.content
            logger.info("LLM response received", length=len(content))
            script_data = json.loads(content)
            scenes = self._parse_scenes(script_data)
            
            logger.info(
                "Script generation complete",
                scene_count=len(scenes),
                total_words=sum(len(s.text.split()) for s in scenes)
            )
            return scenes
        
        except json.JSONDecodeError as e:
            logger.error("Failed to parse LLM response as JSON", error=str(e))
            raise ScriptGenerationError(f"Invalid JSON response from LLM: {str(e)}")
        
        except Exception as e:
            logger.error("Script generation failed", error=str(e), exc_info=True)
            raise ScriptGenerationError(
                f"Script generation failed: {str(e)}",
                retry_possible=True
            )
    
    def _build_system_prompt(self, visual_style: str) -> str:
        """Build the system prompt for the LLM."""
        return f"""You are an expert video scriptwriter and visual storyteller. Your task is to transform video transcripts into engaging, scene-based narratives optimized for AI-generated video production.

CRITICAL REQUIREMENTS:

1. OUTPUT FORMAT: You MUST respond with valid JSON only, following this exact schema:
{{
  "scenes": [
    {{
      "scene_id": 1,
      "text": "Narration text for this scene",
      "image_prompt": "Detailed visual description for image generation",
      "estimated_duration": 4.5
    }}
  ]
}}

2. SCENE STRUCTURE:
- Each scene represents ONE image + ONE voice segment + ONE subtitle segment
- Scene IDs must be sequential integers starting from 1
- Text should be natural, engaging narration (not raw transcript)
- Image prompts must be highly descriptive and visually specific

3. IMAGE PROMPT GUIDELINES (Style: {visual_style}):
- Be extremely specific about visual elements
- Describe composition, lighting, colors, mood
- Avoid text, people's faces (use "silhouette" or "back view"), or copyrighted content
- Style should be: {visual_style}
- Make prompts suitable for DALL-E or Stable Diffusion
- Example: "A vast digital landscape at sunset, glowing circuit patterns flowing like rivers through crystalline mountains, warm orange and purple sky, cinematic wide angle, photorealistic"

4. DURATION CALCULATION:
- Use 150 words per minute as base speech rate
- estimated_duration = (word_count_in_text / 150) * 60
- Minimum duration: 3 seconds
- Maximum duration: 10 seconds per scene

5. NARRATIVE QUALITY:
- Rewrite the content, don't just split it
- Make it engaging and coherent
- Maintain the core message and facts
- Remove filler words and redundancy
- Each scene should tell part of a story

6. VISUAL CONSISTENCY:
- Maintain consistent visual style across scenes
- Create smooth narrative flow
- Each scene should be visually distinct but cohesive

Remember: Output ONLY valid JSON. No markdown, no explanations, no code blocks."""

    def _build_user_prompt(
        self,
        transcript: str,
        target_word_count: int,
        language: str
    ) -> str:
        """Build the user prompt with transcript and requirements."""
        
        # Calculate recommended scene count based on word count
        # Average 50-80 words per scene
        avg_words_per_scene = 65
        recommended_scenes = max(5, target_word_count // avg_words_per_scene)
        
        return f"""Transform the following transcript into a scene-based video script.

REQUIREMENTS:
- Target word count: {target_word_count} words (±10% is acceptable)
- Recommended scenes: {recommended_scenes} scenes
- Language: {language}
- Each scene: 50-80 words of narration
- Each scene: Highly descriptive image prompt

SOURCE TRANSCRIPT:
{transcript}

INSTRUCTIONS:
1. Analyze the transcript and identify key points
2. Rewrite the content into engaging narration
3. Split into {recommended_scenes} scenes with smooth transitions
4. Create vivid, detailed image prompts for each scene
5. Calculate accurate duration for each scene based on narration word count
6. Ensure total word count is close to {target_word_count}

Output the result as a JSON object with a "scenes" array. Each scene MUST have:
- scene_id (integer, starting from 1)
- text (narration, 50-80 words)
- image_prompt (detailed visual description, 20-40 words)
- estimated_duration (float, in seconds)

Begin generation now."""

    def _parse_scenes(self, script_data: dict) -> List[Scene]:
        """
        Parse and validate scene data from LLM response.
        
        Args:
            script_data: Parsed JSON from LLM
            
        Returns:
            List of validated Scene objects
            
        Raises:
            ScriptGenerationError: If data is invalid
        """
        if "scenes" not in script_data:
            raise ScriptGenerationError("Response missing 'scenes' array")
        
        scenes_data = script_data["scenes"]
        
        if not isinstance(scenes_data, list) or len(scenes_data) == 0:
            raise ScriptGenerationError("'scenes' must be a non-empty array")
        
        scenes = []
        
        for idx, scene_data in enumerate(scenes_data, 1):
            try:
                # Validate required fields
                if "text" not in scene_data:
                    raise ValueError(f"Scene {idx} missing 'text'")
                if "image_prompt" not in scene_data:
                    raise ValueError(f"Scene {idx} missing 'image_prompt'")
                
                # Use provided scene_id or assign sequential
                scene_id = scene_data.get("scene_id", idx)
                
                # Calculate duration if not provided
                if "estimated_duration" not in scene_data:
                    word_count = len(scene_data["text"].split())
                    estimated_duration = (word_count / settings.WORDS_PER_MINUTE) * 60
                    estimated_duration = max(3.0, min(10.0, estimated_duration))
                else:
                    estimated_duration = float(scene_data["estimated_duration"])
                
                # Create Scene object
                scene = Scene(
                    scene_id=scene_id,
                    text=scene_data["text"].strip(),
                    image_prompt=scene_data["image_prompt"].strip(),
                    estimated_duration=estimated_duration
                )
                
                scenes.append(scene)
            
            except (ValueError, KeyError) as e:
                logger.error(f"Invalid scene data at index {idx}", error=str(e))
                raise ScriptGenerationError(f"Invalid scene data: {str(e)}")
        
        # Validate scene IDs are sequential
        expected_ids = list(range(1, len(scenes) + 1))
        actual_ids = [s.scene_id for s in scenes]
        
        if actual_ids != expected_ids:
            logger.warning(
                "Scene IDs not sequential, renumbering",
                expected=expected_ids,
                actual=actual_ids
            )
            # Renumber scenes
            for idx, scene in enumerate(scenes, 1):
                scene.scene_id = idx
        
        return scenes
    
    def regenerate_scene(
        self,
        scene: Scene,
        context_before: Optional[str] = None,
        context_after: Optional[str] = None,
        visual_style: str = "cinematic"
    ) -> Scene:
        """
        Regenerate a single scene with optional context.
        
        Useful for fixing individual scenes without regenerating entire script.
        
        Args:
            scene: Original scene to regenerate
            context_before: Text from previous scene for context
            context_after: Text from next scene for context
            visual_style: Visual style for image prompt
            
        Returns:
            Regenerated Scene object
        """
        logger.info("Regenerating scene", scene_id=scene.scene_id)
        
        prompt = f"""Regenerate this video scene with improvements.

ORIGINAL SCENE:
Text: {scene.text}
Image Prompt: {scene.image_prompt}

CONTEXT:
Previous scene: {context_before or "N/A"}
Next scene: {context_after or "N/A"}

REQUIREMENTS:
- Keep similar length and topic
- Improve clarity and engagement
- Create better visual description ({visual_style} style)
- Maintain narrative flow with context

Output as JSON:
{{
  "scene_id": {scene.scene_id},
  "text": "improved narration",
  "image_prompt": "improved visual description",
  "estimated_duration": duration_in_seconds
}}"""

        try:
            response = self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {"role": "system", "content": self._build_system_prompt(visual_style)},
                    {"role": "user", "content": prompt}
                ],
                temperature=self.temperature,
                response_format={"type": "json_object"}
            )
            
            content = response.choices[0].message.content
            scene_data = json.loads(content)
            scenes = self._parse_scenes({"scenes": [scene_data]})
            
            return scenes[0]
        
        except Exception as e:
            logger.error("Scene regeneration failed", error=str(e))
            raise ScriptGenerationError(f"Scene regeneration failed: {str(e)}")
