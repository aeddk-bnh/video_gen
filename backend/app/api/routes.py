"""API routes for project management and video generation."""
from pathlib import Path
from typing import List
from uuid import UUID

from fastapi import APIRouter, HTTPException, BackgroundTasks
from fastapi.responses import FileResponse

from app.core.exceptions import ProjectNotFoundError
from app.core.logging import get_logger
from app.core.storage import project_store
from app.models.project import Project, ProjectStatus
from app.models.schemas import (
    ProjectCreateRequest,
    ProjectResponse,
    SceneResponse,
)
from app.workers.tasks import extract_transcript_task, regenerate_scene_media_task

logger = get_logger(__name__)

router = APIRouter(prefix="/api/v1", tags=["projects"])


@router.post("/projects", response_model=ProjectResponse, status_code=201)
async def create_project(request: ProjectCreateRequest, background_tasks: BackgroundTasks):
    """
    Create a new video generation project.
    
    This endpoint:
    1. Creates a new project
    2. Triggers asynchronous transcript extraction
    3. Returns immediately with project details
    """
    logger.info("Creating new project", youtube_url=str(request.youtube_url))
    
    try:
        # Create project
        project = Project(
            youtube_url=str(request.youtube_url),
            target_word_count=request.target_word_count,
            language=request.language,
            video_format=request.video_format,
            visual_style=request.visual_style,
            voice_style=request.voice_style,
        )
        
        # Store project
        project_store.create(project)
        
        # Trigger async processing
        extract_transcript_task.delay(
            str(project.id),
            str(request.youtube_url),
            request.language
        )
        
        logger.info("Project created", project_id=str(project.id))
        
        return _project_to_response(project)
    
    except Exception as e:
        logger.error("Failed to create project", error=str(e), exc_info=True)
        raise HTTPException(status_code=500, detail=f"Failed to create project: {str(e)}")


@router.get("/projects/{project_id}", response_model=ProjectResponse)
async def get_project(project_id: UUID):
    """Get project details by ID."""
    try:
        project = project_store.get(project_id)
        return _project_to_response(project)
    
    except ProjectNotFoundError:
        raise HTTPException(status_code=404, detail=f"Project {project_id} not found")
    
    except Exception as e:
        logger.error("Failed to get project", project_id=str(project_id), error=str(e))
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/projects", response_model=List[ProjectResponse])
async def list_projects():
    """List all projects."""
    try:
        projects = project_store.list_all()
        return [_project_to_response(p) for p in projects]
    
    except Exception as e:
        logger.error("Failed to list projects", error=str(e))
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/projects/{project_id}/scenes", response_model=List[SceneResponse])
async def get_project_scenes(project_id: UUID):
    """Get all scenes for a project."""
    try:
        project = project_store.get(project_id)
        return [_scene_to_response(s) for s in project.scenes]
    
    except ProjectNotFoundError:
        raise HTTPException(status_code=404, detail=f"Project {project_id} not found")
    
    except Exception as e:
        logger.error("Failed to get scenes", project_id=str(project_id), error=str(e))
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/projects/{project_id}/scenes/{scene_id}/regenerate", status_code=202)
async def regenerate_scene(project_id: UUID, scene_id: int):
    """
    Regenerate media for a specific scene.
    
    Useful for fixing individual scenes without regenerating entire video.
    """
    try:
        project = project_store.get(project_id)
        scene = project.get_scene_by_id(scene_id)
        
        if not scene:
            raise HTTPException(status_code=404, detail=f"Scene {scene_id} not found")
        
        # Trigger async regeneration
        regenerate_scene_media_task.delay(str(project_id), scene_id)
        
        return {"message": f"Scene {scene_id} regeneration started"}
    
    except ProjectNotFoundError:
        raise HTTPException(status_code=404, detail=f"Project {project_id} not found")
    
    except Exception as e:
        logger.error("Failed to regenerate scene", project_id=str(project_id), scene_id=scene_id, error=str(e))
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/projects/{project_id}/download")
async def download_video(project_id: UUID):
    """
    Download the final rendered video.
    
    Returns 404 if video is not ready yet.
    """
    try:
        project = project_store.get(project_id)
        
        if project.status != ProjectStatus.COMPLETED:
            raise HTTPException(
                status_code=400,
                detail=f"Video not ready. Current status: {project.status}"
            )
        
        if not project.final_video_path:
            raise HTTPException(status_code=404, detail="Video file not found")
        
        video_path = Path(project.final_video_path)
        
        if not video_path.exists():
            raise HTTPException(status_code=404, detail="Video file not found on disk")
        
        return FileResponse(
            path=str(video_path),
            media_type="video/mp4",
            filename=f"video_{project_id}.mp4"
        )
    
    except ProjectNotFoundError:
        raise HTTPException(status_code=404, detail=f"Project {project_id} not found")
    
    except HTTPException:
        raise
    
    except Exception as e:
        logger.error("Failed to download video", project_id=str(project_id), error=str(e))
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/projects/{project_id}/subtitles")
async def download_subtitles(project_id: UUID):
    """Download subtitle file (SRT)."""
    try:
        project = project_store.get(project_id)
        
        if not project.subtitle_path:
            raise HTTPException(status_code=404, detail="Subtitles not generated yet")
        
        subtitle_path = Path(project.subtitle_path)
        
        if not subtitle_path.exists():
            raise HTTPException(status_code=404, detail="Subtitle file not found")
        
        return FileResponse(
            path=str(subtitle_path),
            media_type="text/plain",
            filename=f"subtitles_{project_id}.srt"
        )
    
    except ProjectNotFoundError:
        raise HTTPException(status_code=404, detail=f"Project {project_id} not found")
    
    except HTTPException:
        raise
    
    except Exception as e:
        logger.error("Failed to download subtitles", project_id=str(project_id), error=str(e))
        raise HTTPException(status_code=500, detail=str(e))


@router.delete("/projects/{project_id}", status_code=204)
async def delete_project(project_id: UUID):
    """Delete a project and its associated files."""
    try:
        project = project_store.get(project_id)
        
        # TODO: Delete associated media files
        # For now, just remove from store
        project_store.delete(project_id)
        
        logger.info("Project deleted", project_id=str(project_id))
    
    except ProjectNotFoundError:
        raise HTTPException(status_code=404, detail=f"Project {project_id} not found")
    
    except Exception as e:
        logger.error("Failed to delete project", project_id=str(project_id), error=str(e))
        raise HTTPException(status_code=500, detail=str(e))


def _project_to_response(project: Project) -> ProjectResponse:
    """Convert Project model to response schema."""
    return ProjectResponse(
        id=project.id,
        youtube_url=project.youtube_url,
        target_word_count=project.target_word_count,
        language=project.language,
        video_format=project.video_format,
        visual_style=project.visual_style,
        voice_style=project.voice_style,
        status=project.status,
        error_message=project.error_message,
        video_duration_seconds=project.video_duration_seconds,
        scenes_count=len(project.scenes),
        final_video_path=project.final_video_path,
        subtitle_path=project.subtitle_path,
        created_at=project.created_at,
        updated_at=project.updated_at,
    )


def _scene_to_response(scene) -> SceneResponse:
    """Convert Scene model to response schema."""
    return SceneResponse(
        scene_id=scene.scene_id,
        text=scene.text,
        image_prompt=scene.image_prompt,
        estimated_duration=scene.estimated_duration,
        image_path=scene.image_path,
        audio_path=scene.audio_path,
        actual_duration=scene.actual_duration,
    )
