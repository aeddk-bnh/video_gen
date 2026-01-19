"""Image generation service using DALL-E or Stable Diffusion."""
from pathlib import Path
from typing import Optional
from uuid import UUID

from openai import OpenAI

from app.core.config import settings
from app.core.exceptions import ImageGenerationError
from app.core.logging import get_logger

logger = get_logger(__name__)


class ImageGeneratorService:
    """Service for generating images from text prompts."""
    
    def __init__(self, api_key: Optional[str] = None, engine: Optional[str] = None):
        """
        Initialize image generator.
        
        Args:
            api_key: OpenAI API key (for DALL-E)
            engine: Image generation engine ('dalle' or 'pollinations')
        """
        self.engine = engine or settings.DEFAULT_IMAGE_ENGINE
        
        if self.engine == "pollinations":
            from app.services.adapters.pollinations_adapter import PollinationsImageGenerator
            self.adapter = PollinationsImageGenerator()
        elif self.engine == "dalle":
            self.client = OpenAI(api_key=api_key or settings.OPENAI_API_KEY)

        # TODO: Add Stable Diffusion support
        # elif self.engine == "stable-diffusion":
        #     self.sd_client = ...
        
        logger.info("ImageGeneratorService initialized", engine=self.engine)
    
    async def generate_image(
        self,
        prompt: str,
        project_id: UUID,
        scene_id: int,
        size: Optional[str] = None,
        quality: Optional[str] = None
    ) -> Path:
        """
        Generate an image from a text prompt.
        
        Args:
            prompt: Text description of the image
            project_id: Project UUID for file organization
            scene_id: Scene number for filename
            size: Image size (e.g., "1024x1024")
            quality: Image quality ("standard" or "hd")
            
        Returns:
            Path to the saved image file
            
        Raises:
            ImageGenerationError: If generation fails
        """
        logger.info(
            "Starting image generation",
            scene_id=scene_id,
            prompt_length=len(prompt),
            engine=self.engine
        )
        
        try:
            if self.engine == "pollinations":
                # Ensure directory exists
                project_dir = settings.IMAGES_DIR / str(project_id)
                project_dir.mkdir(parents=True, exist_ok=True)
                filename = f"scene_{scene_id:03d}.png"
                output_path = project_dir / filename
                
                # Call Adapter (async)
                import asyncio
                # Check if we are in async loop? 
                # This method `generate_image` is synchronous in current signature: `def generate_image(...)`
                # But adapters are async. 
                # Ideally we refactor service to be async.
                # For now, we wrap in asyncio.run if no loop, or await if refactored.
                # Assuming we will CHANGE signature to async def below.
                
                # WAIT! I cannot change signature easily if caller relies on sync.
                # However, FastAPI path operations are async usually.
                # Let's assume we can change this method to `async def` or use `asyncio.run`.
                # Given Step 72, I will modify signature to async def in next chunk.
                
                success = await self.adapter.generate_image(prompt, str(output_path))
                if not success:
                    raise ImageGenerationError("Pollinations generation failed")
                return output_path

            elif self.engine == "dalle":
                image_path = self._generate_with_dalle(
                    prompt, project_id, scene_id, size, quality
                )
            else:
                raise ImageGenerationError(f"Unsupported engine: {self.engine}")
            
            logger.info("Image generation complete", path=str(image_path))
            return image_path
        
        except ImageGenerationError:
            raise
        except Exception as e:
            logger.error("Image generation failed", error=str(e), exc_info=True)
            raise ImageGenerationError(
                f"Image generation failed: {str(e)}",
                retry_possible=True
            )
    
    def _generate_with_dalle(
        self,
        prompt: str,
        project_id: UUID,
        scene_id: int,
        size: Optional[str] = None,
        quality: Optional[str] = None
    ) -> Path:
        """
        Generate image using DALL-E.
        
        Args:
            prompt: Image description
            project_id: Project UUID
            scene_id: Scene number
            size: Image size
            quality: Image quality
            
        Returns:
            Path to saved image
        """
        # Use settings defaults if not specified
        size = size or settings.IMAGE_SIZE
        quality = quality or settings.IMAGE_QUALITY
        
        # Validate size
        valid_sizes = ["1024x1024", "1792x1024", "1024x1792"]
        if size not in valid_sizes:
            logger.warning(f"Invalid size {size}, using default", default=settings.IMAGE_SIZE)
            size = settings.IMAGE_SIZE
        
        try:
            logger.info("Calling DALL-E API", size=size, quality=quality)
            
            response = self.client.images.generate(
                model="dall-e-3",
                prompt=prompt,
                size=size,
                quality=quality,
                n=1,
            )
            
            # Get image URL
            image_url = response.data[0].url
            
            # Download and save image
            image_path = self._download_and_save_image(
                image_url, project_id, scene_id
            )
            
            return image_path
        
        except Exception as e:
            logger.error("DALL-E generation failed", error=str(e))
            raise ImageGenerationError(f"DALL-E failed: {str(e)}")
    
    def _download_and_save_image(
        self,
        image_url: str,
        project_id: UUID,
        scene_id: int
    ) -> Path:
        """
        Download image from URL and save to disk.
        
        Args:
            image_url: URL of the generated image
            project_id: Project UUID
            scene_id: Scene number
            
        Returns:
            Path to saved image file
        """
        import httpx
        
        # Create project directory
        project_dir = settings.IMAGES_DIR / str(project_id)
        project_dir.mkdir(parents=True, exist_ok=True)
        
        # Generate filename
        filename = f"scene_{scene_id:03d}.png"
        image_path = project_dir / filename
        
        try:
            # Download image
            logger.info("Downloading image", url=image_url)
            with httpx.Client(timeout=30.0) as client:
                response = client.get(image_url)
                response.raise_for_status()
                
                # Save to disk
                image_path.write_bytes(response.content)
                
                logger.info("Image saved", path=str(image_path), size=len(response.content))
                return image_path
        
        except Exception as e:
            logger.error("Image download failed", error=str(e))
            raise ImageGenerationError(f"Failed to download image: {str(e)}")
    
    def regenerate_image(
        self,
        prompt: str,
        existing_path: Path,
        project_id: UUID,
        scene_id: int
    ) -> Path:
        """
        Regenerate an image, replacing the existing one.
        
        Args:
            prompt: New or modified prompt
            existing_path: Path to existing image (will be backed up)
            project_id: Project UUID
            scene_id: Scene number
            
        Returns:
            Path to new image
        """
        logger.info("Regenerating image", scene_id=scene_id, existing=str(existing_path))
        
        # Backup existing image
        if existing_path.exists():
            backup_path = existing_path.with_suffix('.png.bak')
            existing_path.rename(backup_path)
            logger.info("Backed up existing image", backup=str(backup_path))
        
        # Generate new image
        try:
            new_path = self.generate_image(prompt, project_id, scene_id)
            return new_path
        except Exception as e:
            # Restore backup on failure
            if existing_path.with_suffix('.png.bak').exists():
                existing_path.with_suffix('.png.bak').rename(existing_path)
                logger.info("Restored backup after failure")
            raise
    
    def batch_generate(
        self,
        prompts: list[tuple[str, int]],
        project_id: UUID
    ) -> dict[int, Path]:
        """
        Generate multiple images in sequence.
        
        Note: In production, this should be parallelized with rate limiting.
        
        Args:
            prompts: List of (prompt, scene_id) tuples
            project_id: Project UUID
            
        Returns:
            Dictionary mapping scene_id to image path
        """
        logger.info("Starting batch image generation", count=len(prompts))
        
        results = {}
        failed = []
        
        for prompt, scene_id in prompts:
            try:
                image_path = self.generate_image(prompt, project_id, scene_id)
                results[scene_id] = image_path
            except ImageGenerationError as e:
                logger.error("Scene image generation failed", scene_id=scene_id, error=str(e))
                failed.append((scene_id, str(e)))
        
        logger.info(
            "Batch generation complete",
            successful=len(results),
            failed=len(failed)
        )
        
        if failed:
            failed_scenes = [scene_id for scene_id, _ in failed]
            raise ImageGenerationError(
                f"Failed to generate images for scenes: {failed_scenes}",
                retry_possible=True
            )
        
        return results
    
    def optimize_prompt(self, prompt: str, style: str = "cinematic") -> str:
        """
        Enhance an image prompt for better results.
        
        This adds style-specific keywords and improves clarity.
        
        Args:
            prompt: Original prompt
            style: Visual style
            
        Returns:
            Enhanced prompt
        """
        style_suffixes = {
            "cinematic": "cinematic composition, dramatic lighting, high quality, detailed, 4k",
            "realistic": "photorealistic, highly detailed, professional photography, sharp focus",
            "artistic": "digital art, vibrant colors, creative composition, artistic style",
            "minimalist": "minimalist design, clean composition, simple elegant style",
        }
        
        suffix = style_suffixes.get(style, style_suffixes["cinematic"])
        
        # Check if prompt already contains style keywords
        if any(keyword in prompt.lower() for keyword in suffix.lower().split(", ")):
            return prompt
        
        # Add suffix
        enhanced = f"{prompt}, {suffix}"
        
        # Ensure it's not too long (DALL-E has a limit)
        if len(enhanced) > 1000:
            enhanced = enhanced[:997] + "..."
        
        return enhanced
