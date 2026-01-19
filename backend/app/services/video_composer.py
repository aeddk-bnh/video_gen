"""Video composition service using FFmpeg."""
import subprocess
from pathlib import Path
from typing import List, Optional
from uuid import UUID

from app.core.config import settings
from app.core.exceptions import VideoRenderingError
from app.core.logging import get_logger
from app.models.project import Scene

logger = get_logger(__name__)


class VideoComposerService:
    """Service for composing final video from scenes using FFmpeg."""
    
    def __init__(self):
        """Initialize video composer."""
        # Verify FFmpeg is installed
        self._verify_ffmpeg()
    
    def _verify_ffmpeg(self) -> None:
        """Verify FFmpeg is installed and accessible."""
        try:
            subprocess.run(
                ['ffmpeg', '-version'],
                capture_output=True,
                check=True
            )
            logger.info("FFmpeg verified")
        except (subprocess.CalledProcessError, FileNotFoundError):
            logger.error("FFmpeg not found")
            raise VideoRenderingError(
                "FFmpeg is not installed or not in PATH. Please install FFmpeg to use video rendering."
            )
    
    def compose_video(
        self,
        scenes: List[Scene],
        subtitle_path: Path,
        project_id: UUID,
        output_filename: str = "final.mp4"
    ) -> Path:
        """
        Compose final video from scenes.
        
        Pipeline:
        1. Convert images to video clips
        2. Concatenate video clips
        3. Add audio track
        4. Burn subtitles
        5. Export final video
        
        Args:
            scenes: List of Scene objects with image_path and audio_path
            subtitle_path: Path to SRT subtitle file
            project_id: Project UUID
            output_filename: Output video filename
            
        Returns:
            Path to final rendered video
            
        Raises:
            VideoRenderingError: If rendering fails
        """
        logger.info("Starting video composition", scene_count=len(scenes))
        
        try:
            # Validate scenes have required media
            self._validate_scenes(scenes)
            
            # Create temporary directory for intermediate files
            temp_dir = settings.VIDEOS_DIR / str(project_id) / "temp"
            temp_dir.mkdir(parents=True, exist_ok=True)
            
            # Step 1: Create video clips from images
            logger.info("Creating video clips from images")
            video_clips = self._create_video_clips(scenes, temp_dir)
            
            # Step 2: Create concat file for FFmpeg
            concat_file = self._create_concat_file(video_clips, temp_dir)
            
            # Step 3: Concatenate video clips
            logger.info("Concatenating video clips")
            concat_video = temp_dir / "concat_video.mp4"
            self._concatenate_videos(concat_file, concat_video)
            
            # Step 4: Extract and concatenate audio
            logger.info("Processing audio tracks")
            final_audio = self._concatenate_audio(scenes, temp_dir)
            
            # Step 5: Combine video, audio, and subtitles
            logger.info("Combining video, audio, and subtitles")
            output_path = settings.VIDEOS_DIR / str(project_id) / output_filename
            self._merge_video_audio_subtitles(
                concat_video,
                final_audio,
                subtitle_path,
                output_path
            )
            
            logger.info("Video composition complete", path=str(output_path))
            
            # Cleanup temporary files
            self._cleanup_temp_files(temp_dir)
            
            return output_path
        
        except VideoRenderingError:
            raise
        except Exception as e:
            logger.error("Video composition failed", error=str(e), exc_info=True)
            raise VideoRenderingError(f"Video composition failed: {str(e)}")
    
    def _validate_scenes(self, scenes: List[Scene]) -> None:
        """Validate that all scenes have required media files."""
        for scene in scenes:
            if not scene.image_path or not Path(scene.image_path).exists():
                raise VideoRenderingError(f"Scene {scene.scene_id} missing image")
            if not scene.audio_path or not Path(scene.audio_path).exists():
                raise VideoRenderingError(f"Scene {scene.scene_id} missing audio")
            if not scene.actual_duration or scene.actual_duration <= 0:
                raise VideoRenderingError(f"Scene {scene.scene_id} has invalid duration")
    
    def _create_video_clips(
        self,
        scenes: List[Scene],
        temp_dir: Path
    ) -> List[Path]:
        """
        Convert static images to video clips with correct duration.
        
        Args:
            scenes: List of scenes
            temp_dir: Temporary directory for clips
            
        Returns:
            List of paths to video clips
        """
        video_clips = []
        
        for scene in scenes:
            clip_path = temp_dir / f"clip_{scene.scene_id:03d}.mp4"
            
            # FFmpeg command to create video from image
            cmd = [
                'ffmpeg',
                '-y',  # Overwrite output
                '-loop', '1',  # Loop image
                '-i', str(scene.image_path),  # Input image
                '-t', str(scene.actual_duration),  # Duration
                '-r', str(settings.DEFAULT_VIDEO_FPS),  # Frame rate
                '-vf', f'scale={settings.DEFAULT_VIDEO_RESOLUTION}:force_original_aspect_ratio=decrease,pad={settings.DEFAULT_VIDEO_RESOLUTION}:(ow-iw)/2:(oh-ih)/2',  # Scale and pad
                '-c:v', 'libx264',  # Video codec
                '-pix_fmt', 'yuv420p',  # Pixel format for compatibility
                '-preset', 'medium',  # Encoding preset
                str(clip_path)
            ]
            
            logger.info(f"Creating video clip for scene {scene.scene_id}")
            result = subprocess.run(cmd, capture_output=True, text=True)
            
            if result.returncode != 0:
                logger.error(f"Failed to create clip for scene {scene.scene_id}", stderr=result.stderr)
                raise VideoRenderingError(f"Failed to create video clip: {result.stderr}")
            
            video_clips.append(clip_path)
        
        return video_clips
    
    def _create_concat_file(
        self,
        video_clips: List[Path],
        temp_dir: Path
    ) -> Path:
        """Create FFmpeg concat demuxer file."""
        concat_file = temp_dir / "concat_list.txt"
        
        with open(concat_file, 'w') as f:
            for clip in video_clips:
                f.write(f"file '{clip.absolute()}'\n")
        
        return concat_file
    
    def _concatenate_videos(
        self,
        concat_file: Path,
        output_path: Path
    ) -> None:
        """Concatenate video clips using FFmpeg concat demuxer."""
        cmd = [
            'ffmpeg',
            '-y',
            '-f', 'concat',
            '-safe', '0',
            '-i', str(concat_file),
            '-c', 'copy',  # Copy codec (no re-encoding)
            str(output_path)
        ]
        
        result = subprocess.run(cmd, capture_output=True, text=True)
        
        if result.returncode != 0:
            logger.error("Video concatenation failed", stderr=result.stderr)
            raise VideoRenderingError(f"Video concatenation failed: {result.stderr}")
    
    def _concatenate_audio(
        self,
        scenes: List[Scene],
        temp_dir: Path
    ) -> Path:
        """Concatenate audio files from all scenes."""
        # Create concat file for audio
        audio_concat_file = temp_dir / "audio_concat.txt"
        
        with open(audio_concat_file, 'w') as f:
            for scene in scenes:
                f.write(f"file '{Path(scene.audio_path).absolute()}'\n")
        
        # Output audio path
        final_audio = temp_dir / "final_audio.mp3"
        
        # Concatenate audio
        cmd = [
            'ffmpeg',
            '-y',
            '-f', 'concat',
            '-safe', '0',
            '-i', str(audio_concat_file),
            '-c', 'copy',
            str(final_audio)
        ]
        
        result = subprocess.run(cmd, capture_output=True, text=True)
        
        if result.returncode != 0:
            logger.error("Audio concatenation failed", stderr=result.stderr)
            raise VideoRenderingError(f"Audio concatenation failed: {result.stderr}")
        
        return final_audio
    
    def _merge_video_audio_subtitles(
        self,
        video_path: Path,
        audio_path: Path,
        subtitle_path: Path,
        output_path: Path
    ) -> None:
        """
        Merge video, audio, and burn subtitles into final output.
        
        Args:
            video_path: Path to concatenated video
            audio_path: Path to concatenated audio
            subtitle_path: Path to SRT subtitles
            output_path: Path for final output
        """
        # Create output directory
        output_path.parent.mkdir(parents=True, exist_ok=True)
        
        # Prepare subtitle filter (burn subtitles into video)
        # Escape Windows path for FFmpeg
        subtitle_path_str = str(subtitle_path).replace('\\', '/').replace(':', '\\:')
        
        cmd = [
            'ffmpeg',
            '-y',
            '-i', str(video_path),  # Video input
            '-i', str(audio_path),  # Audio input
            '-vf', f"subtitles='{subtitle_path_str}':force_style='FontName=Arial,FontSize=24,PrimaryColour=&HFFFFFF&,OutlineColour=&H000000&,Outline=2,Shadow=1'",  # Burn subtitles
            '-c:v', 'libx264',  # Video codec
            '-preset', 'medium',  # Encoding preset
            '-crf', '23',  # Quality (lower = better, 18-28 is good range)
            '-c:a', 'aac',  # Audio codec
            '-b:a', '192k',  # Audio bitrate
            '-shortest',  # End when shortest stream ends
            str(output_path)
        ]
        
        logger.info("Merging video, audio, and subtitles")
        result = subprocess.run(cmd, capture_output=True, text=True)
        
        if result.returncode != 0:
            logger.error("Final merge failed", stderr=result.stderr)
            raise VideoRenderingError(f"Final merge failed: {result.stderr}")
    
    def _cleanup_temp_files(self, temp_dir: Path) -> None:
        """Clean up temporary files."""
        try:
            import shutil
            if temp_dir.exists():
                shutil.rmtree(temp_dir)
                logger.info("Temporary files cleaned up")
        except Exception as e:
            logger.warning("Failed to cleanup temp files", error=str(e))
    
    def get_video_info(self, video_path: Path) -> dict:
        """
        Get video file information using ffprobe.
        
        Args:
            video_path: Path to video file
            
        Returns:
            Dictionary with video metadata
        """
        import json
        
        cmd = [
            'ffprobe',
            '-v', 'quiet',
            '-print_format', 'json',
            '-show_format',
            '-show_streams',
            str(video_path)
        ]
        
        try:
            result = subprocess.run(cmd, capture_output=True, text=True, check=True)
            data = json.loads(result.stdout)
            
            # Extract useful info
            video_stream = next(
                (s for s in data.get('streams', []) if s.get('codec_type') == 'video'),
                {}
            )
            
            return {
                'duration': float(data.get('format', {}).get('duration', 0)),
                'size': int(data.get('format', {}).get('size', 0)),
                'width': video_stream.get('width', 0),
                'height': video_stream.get('height', 0),
                'fps': eval(video_stream.get('r_frame_rate', '0/1')) if '/' in video_stream.get('r_frame_rate', '') else 0,
                'codec': video_stream.get('codec_name', 'unknown'),
            }
        except Exception as e:
            logger.error("Failed to get video info", error=str(e))
            return {}
