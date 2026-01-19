"""Celery tasks for asynchronous processing."""
from typing import List
from uuid import UUID

from app.core.exceptions import (
    ScriptGenerationError,
    ImageGenerationError,
    VoiceGenerationError,
    SubtitleGenerationError,
    VideoRenderingError,
    YouTubeExtractionError,
)
from app.core.logging import get_logger
from app.core.storage import project_store
from app.models.project import ProjectStatus, Scene
from app.services import (
    YouTubeExtractorService,
    ContentCleanerService,
    ScriptGeneratorService,
    ImageGeneratorService,
    VoiceGeneratorService,
    SubtitleGeneratorService,
    VideoComposerService,
)
from app.workers.celery_app import celery_app

logger = get_logger(__name__)


@celery_app.task(bind=True, max_retries=3)
def extract_transcript_task(self, project_id: str, youtube_url: str, language: str = "en"):
    """
    Task: Extract transcript from YouTube video.
    
    Args:
        project_id: Project UUID as string
        youtube_url: YouTube video URL
        language: Content language
    """
    project_uuid = UUID(project_id)
    logger.info("Starting transcript extraction task", project_id=project_id)
    
    try:
        # Get project
        project = project_store.get(project_uuid)
        project.update_status(ProjectStatus.TRANSCRIBING)
        project_store.update(project)
        
        # Extract transcript
        extractor = YouTubeExtractorService()
        transcript, duration, source = extractor.extract_transcript(youtube_url, language)
        
        # Clean transcript
        cleaner = ContentCleanerService()
        clean_transcript = cleaner.clean_transcript(transcript)
        
        # Update project
        project.set_transcript(transcript, duration)
        project.clean_transcript = clean_transcript
        project.update_status(ProjectStatus.SCRIPTING)
        project_store.update(project)
        
        logger.info("Transcript extraction complete", project_id=project_id)
        
        # Chain to next task: script generation
        generate_script_task.delay(project_id)
        
    except YouTubeExtractionError as e:
        logger.error("Transcript extraction failed", project_id=project_id, error=str(e))
        project = project_store.get(project_uuid)
        project.update_status(ProjectStatus.FAILED, error_message=str(e))
        project_store.update(project)
        raise self.retry(exc=e, countdown=60)  # Retry after 1 minute
    
    except Exception as e:
        logger.error("Unexpected error in transcript extraction", project_id=project_id, error=str(e), exc_info=True)
        project = project_store.get(project_uuid)
        project.update_status(ProjectStatus.FAILED, error_message=f"Unexpected error: {str(e)}")
        project_store.update(project)
        raise


@celery_app.task(bind=True, max_retries=3)
def generate_script_task(self, project_id: str):
    """
    Task: Generate scene-based script from transcript.
    
    Args:
        project_id: Project UUID as string
    """
    project_uuid = UUID(project_id)
    logger.info("Starting script generation task", project_id=project_id)
    
    try:
        # Get project
        project = project_store.get(project_uuid)
        
        if not project.clean_transcript:
            raise ScriptGenerationError("No clean transcript available")
        
        # Generate script (Async)
        import asyncio
        generator = ScriptGeneratorService()
        scenes = asyncio.run(generator.generate_script(
            transcript=project.clean_transcript,
            target_word_count=project.target_word_count,
            language=project.language,
            visual_style=project.visual_style
        ))
        
        # Update project
        project.set_scenes(scenes)
        project.update_status(ProjectStatus.MEDIA_GENERATION)
        project_store.update(project)
        
        logger.info("Script generation complete", project_id=project_id, scene_count=len(scenes))
        
        # Chain to next task: media generation
        generate_media_task.delay(project_id)
    
    except ScriptGenerationError as e:
        logger.error("Script generation failed", project_id=project_id, error=str(e))
        project = project_store.get(project_uuid)
        project.update_status(ProjectStatus.FAILED, error_message=str(e))
        project_store.update(project)
        raise self.retry(exc=e, countdown=30)
    
    except Exception as e:
        logger.error("Unexpected error in script generation", project_id=project_id, error=str(e), exc_info=True)
        project = project_store.get(project_uuid)
        project.update_status(ProjectStatus.FAILED, error_message=f"Unexpected error: {str(e)}")
        project_store.update(project)
        raise


@celery_app.task(bind=True, max_retries=3)
def generate_media_task(self, project_id: str):
    """
    Task: Generate images and voice-over for all scenes.
    
    Args:
        project_id: Project UUID as string
    """
    project_uuid = UUID(project_id)
    logger.info("Starting media generation task", project_id=project_id)
    
    try:
        # Get project
        project = project_store.get(project_uuid)
        
        if not project.scenes:
            raise ValueError("No scenes available for media generation")
        
        # Initialize services
        image_gen = ImageGeneratorService()
        voice_gen = VoiceGeneratorService()
        
        # Generate media for each scene
        import asyncio
        
        async def process_scene_media(scene):
             # Generate image
             image_path = await image_gen.generate_image(
                 prompt=scene.image_prompt,
                 project_id=project_uuid,
                 scene_id=scene.scene_id
             )
             scene.image_path = str(image_path)
             
             # Generate voice
             audio_path, duration = await voice_gen.generate_voice(
                 text=scene.text,
                 project_id=project_uuid,
                 scene_id=scene.scene_id,
                 voice_style=project.voice_style
             )
             scene.audio_path = str(audio_path)
             scene.actual_duration = duration
        
        # Run async loop for all scenes
        # We can run them sequentially or parallel. 
        # Sequentially is safer for free tier rate limits.
        async def process_all_scenes():
             for scene in project.scenes:
                 logger.info(f"Generating media for scene {scene.scene_id}")
                 await process_scene_media(scene)
        
        asyncio.run(process_all_scenes())
        
        # Update project
        project_store.update(project)
        project.update_status(ProjectStatus.RENDERING)
        project_store.update(project)
        
        logger.info("Media generation complete", project_id=project_id)
        
        # Chain to next task: video rendering
        render_video_task.delay(project_id)
    
    except (ImageGenerationError, VoiceGenerationError) as e:
        logger.error("Media generation failed", project_id=project_id, error=str(e))
        project = project_store.get(project_uuid)
        project.update_status(ProjectStatus.FAILED, error_message=str(e))
        project_store.update(project)
        raise self.retry(exc=e, countdown=60)
    
    except Exception as e:
        logger.error("Unexpected error in media generation", project_id=project_id, error=str(e), exc_info=True)
        project = project_store.get(project_uuid)
        project.update_status(ProjectStatus.FAILED, error_message=f"Unexpected error: {str(e)}")
        project_store.update(project)
        raise


@celery_app.task(bind=True, max_retries=2)
def render_video_task(self, project_id: str):
    """
    Task: Render final video with subtitles.
    
    Args:
        project_id: Project UUID as string
    """
    project_uuid = UUID(project_id)
    logger.info("Starting video rendering task", project_id=project_id)
    
    try:
        # Get project
        project = project_store.get(project_uuid)
        
        if not project.scenes:
            raise ValueError("No scenes available for rendering")
        
        # Generate subtitles
        subtitle_gen = SubtitleGeneratorService()
        subtitle_path = subtitle_gen.generate_subtitles(
            scenes=project.scenes,
            project_id=project_uuid
        )
        project.subtitle_path = str(subtitle_path)
        
        # Compose video
        video_composer = VideoComposerService()
        video_path = video_composer.compose_video(
            scenes=project.scenes,
            subtitle_path=subtitle_path,
            project_id=project_uuid
        )
        
        # Update project
        project.final_video_path = str(video_path)
        project.update_status(ProjectStatus.COMPLETED)
        project_store.update(project)
        
        logger.info("Video rendering complete", project_id=project_id, video_path=str(video_path))
    
    except (SubtitleGenerationError, VideoRenderingError) as e:
        logger.error("Video rendering failed", project_id=project_id, error=str(e))
        project = project_store.get(project_uuid)
        project.update_status(ProjectStatus.FAILED, error_message=str(e))
        project_store.update(project)
        raise self.retry(exc=e, countdown=120)  # Retry after 2 minutes
    
    except Exception as e:
        logger.error("Unexpected error in video rendering", project_id=project_id, error=str(e), exc_info=True)
        project = project_store.get(project_uuid)
        project.update_status(ProjectStatus.FAILED, error_message=f"Unexpected error: {str(e)}")
        project_store.update(project)
        raise


@celery_app.task
def regenerate_scene_media_task(project_id: str, scene_id: int):
    """
    Task: Regenerate media for a specific scene.
    
    Args:
        project_id: Project UUID as string
        scene_id: Scene ID to regenerate
    """
    project_uuid = UUID(project_id)
    logger.info("Regenerating scene media", project_id=project_id, scene_id=scene_id)
    
    try:
        # Get project and scene
        project = project_store.get(project_uuid)
        scene = project.get_scene_by_id(scene_id)
        
        if not scene:
            raise ValueError(f"Scene {scene_id} not found")
        
        # Regenerate media (Async)
        import asyncio
        async def process_regenerate():
            # Regenerate image
            image_gen = ImageGeneratorService()
            image_path = await image_gen.generate_image(
                prompt=scene.image_prompt,
                project_id=project_uuid,
                scene_id=scene.scene_id
            )
            scene.image_path = str(image_path)
            
            # Regenerate voice
            voice_gen = VoiceGeneratorService()
            audio_path, duration = await voice_gen.generate_voice(
                text=scene.text,
                project_id=project_uuid,
                scene_id=scene.scene_id,
                voice_style=project.voice_style
            )
            scene.audio_path = str(audio_path)
            scene.actual_duration = duration
        
        asyncio.run(process_regenerate())
        
        # Update project
        project_store.update(project)
        
        logger.info("Scene media regenerated", project_id=project_id, scene_id=scene_id)
    
    except Exception as e:
        logger.error("Scene regeneration failed", project_id=project_id, scene_id=scene_id, error=str(e), exc_info=True)
        raise
