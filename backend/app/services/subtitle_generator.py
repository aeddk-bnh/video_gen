"""Subtitle generation service for creating SRT files."""
import re
from datetime import timedelta
from pathlib import Path
from typing import List, Optional
from uuid import UUID

import pysrt

from app.core.config import settings
from app.core.exceptions import SubtitleGenerationError
from app.core.logging import get_logger
from app.models.project import Scene

logger = get_logger(__name__)


class SubtitleGeneratorService:
    """Service for generating synchronized subtitles."""
    
    def __init__(self):
        """Initialize subtitle generator."""
        pass
    
    def generate_subtitles(
        self,
        scenes: List[Scene],
        project_id: UUID,
        max_chars_per_line: int = 42,
        max_lines: int = 2
    ) -> Path:
        """
        Generate SRT subtitle file from scenes.
        
        Args:
            scenes: List of Scene objects with text and actual_duration
            project_id: Project UUID for file organization
            max_chars_per_line: Maximum characters per subtitle line
            max_lines: Maximum number of lines per subtitle
            
        Returns:
            Path to generated SRT file
            
        Raises:
            SubtitleGenerationError: If generation fails
        """
        logger.info("Starting subtitle generation", scene_count=len(scenes))
        
        try:
            # Create subtitle entries
            subs = pysrt.SubRipFile()
            current_time = 0.0  # Start time in seconds
            
            for scene in scenes:
                # Get scene duration (use actual if available, otherwise estimated)
                duration = scene.actual_duration or scene.estimated_duration
                
                # Split text into subtitle chunks
                chunks = self._split_text_into_chunks(
                    scene.text,
                    max_chars_per_line,
                    max_lines
                )
                
                # Calculate duration per chunk
                chunk_duration = duration / len(chunks) if chunks else duration
                
                # Create subtitle entry for each chunk
                for chunk in chunks:
                    start_time = self._seconds_to_srt_time(current_time)
                    end_time = self._seconds_to_srt_time(current_time + chunk_duration)
                    
                    sub = pysrt.SubRipItem(
                        index=len(subs) + 1,
                        start=start_time,
                        end=end_time,
                        text=chunk
                    )
                    
                    subs.append(sub)
                    current_time += chunk_duration
            
            # Save to file
            subtitle_path = self._save_subtitles(subs, project_id)
            
            logger.info(
                "Subtitle generation complete",
                path=str(subtitle_path),
                entry_count=len(subs),
                total_duration=current_time
            )
            
            return subtitle_path
        
        except Exception as e:
            logger.error("Subtitle generation failed", error=str(e), exc_info=True)
            raise SubtitleGenerationError(f"Subtitle generation failed: {str(e)}")
    
    def _split_text_into_chunks(
        self,
        text: str,
        max_chars_per_line: int,
        max_lines: int
    ) -> List[str]:
        """
        Split text into subtitle-friendly chunks.
        
        Respects sentence boundaries and word boundaries.
        
        Args:
            text: Text to split
            max_chars_per_line: Maximum characters per line
            max_lines: Maximum lines per subtitle
            
        Returns:
            List of text chunks
        """
        max_chars_total = max_chars_per_line * max_lines
        
        # Split into sentences
        sentences = re.split(r'([.!?]+\s+)', text)
        
        chunks = []
        current_chunk = ""
        
        for i in range(0, len(sentences), 2):
            sentence = sentences[i]
            delimiter = sentences[i + 1] if i + 1 < len(sentences) else ""
            full_sentence = sentence + delimiter
            
            # If adding this sentence exceeds limit, save current chunk
            if current_chunk and len(current_chunk) + len(full_sentence) > max_chars_total:
                # Split current chunk into lines
                formatted = self._format_subtitle_text(current_chunk, max_chars_per_line)
                chunks.append(formatted)
                current_chunk = full_sentence.strip()
            else:
                current_chunk += full_sentence
        
        # Add remaining text
        if current_chunk:
            formatted = self._format_subtitle_text(current_chunk, max_chars_per_line)
            chunks.append(formatted)
        
        return chunks
    
    def _format_subtitle_text(self, text: str, max_chars_per_line: int) -> str:
        """
        Format text with proper line breaks.
        
        Args:
            text: Text to format
            max_chars_per_line: Maximum characters per line
            
        Returns:
            Formatted text with line breaks
        """
        words = text.split()
        lines = []
        current_line = ""
        
        for word in words:
            test_line = f"{current_line} {word}".strip()
            
            if len(test_line) <= max_chars_per_line:
                current_line = test_line
            else:
                if current_line:
                    lines.append(current_line)
                current_line = word
        
        if current_line:
            lines.append(current_line)
        
        return "\n".join(lines)
    
    def _seconds_to_srt_time(self, seconds: float) -> pysrt.SubRipTime:
        """
        Convert seconds to SRT time format.
        
        Args:
            seconds: Time in seconds
            
        Returns:
            SubRipTime object
        """
        td = timedelta(seconds=seconds)
        hours = td.seconds // 3600
        minutes = (td.seconds % 3600) // 60
        secs = td.seconds % 60
        millis = td.microseconds // 1000
        
        return pysrt.SubRipTime(hours=hours, minutes=minutes, seconds=secs, milliseconds=millis)
    
    def _save_subtitles(self, subs: pysrt.SubRipFile, project_id: UUID) -> Path:
        """
        Save subtitles to file.
        
        Args:
            subs: SubRipFile object
            project_id: Project UUID
            
        Returns:
            Path to saved file
        """
        # Create project directory
        project_dir = settings.SUBTITLES_DIR / str(project_id)
        project_dir.mkdir(parents=True, exist_ok=True)
        
        # Generate filename
        subtitle_path = project_dir / "final.srt"
        
        # Save
        subs.save(str(subtitle_path), encoding='utf-8')
        
        return subtitle_path
    
    def update_subtitle_timing(
        self,
        subtitle_path: Path,
        scene_updates: dict[int, tuple[float, float]]
    ) -> Path:
        """
        Update subtitle timing based on actual audio durations.
        
        Useful when regenerating individual scenes.
        
        Args:
            subtitle_path: Path to existing SRT file
            scene_updates: Dictionary mapping scene_id to (new_start, new_duration)
            
        Returns:
            Path to updated subtitle file
        """
        logger.info("Updating subtitle timing", updates=len(scene_updates))
        
        try:
            # Load existing subtitles
            subs = pysrt.open(str(subtitle_path))
            
            # Update timing (implementation depends on scene-to-subtitle mapping)
            # For now, this is a placeholder
            # TODO: Implement proper scene-to-subtitle mapping
            
            # Save updated file
            backup_path = subtitle_path.with_suffix('.srt.bak')
            subtitle_path.rename(backup_path)
            subs.save(str(subtitle_path), encoding='utf-8')
            
            logger.info("Subtitle timing updated")
            return subtitle_path
        
        except Exception as e:
            logger.error("Subtitle timing update failed", error=str(e))
            raise SubtitleGenerationError(f"Failed to update timing: {str(e)}")
    
    def generate_vtt(self, srt_path: Path) -> Path:
        """
        Convert SRT to WebVTT format.
        
        Args:
            srt_path: Path to SRT file
            
        Returns:
            Path to VTT file
        """
        try:
            subs = pysrt.open(str(srt_path))
            vtt_path = srt_path.with_suffix('.vtt')
            
            # Convert to VTT format
            with open(vtt_path, 'w', encoding='utf-8') as f:
                f.write('WEBVTT\n\n')
                
                for sub in subs:
                    # Convert SRT time format to VTT (they're similar)
                    start = str(sub.start).replace(',', '.')
                    end = str(sub.end).replace(',', '.')
                    
                    f.write(f"{start} --> {end}\n")
                    f.write(f"{sub.text}\n\n")
            
            logger.info("VTT subtitle generated", path=str(vtt_path))
            return vtt_path
        
        except Exception as e:
            logger.error("VTT generation failed", error=str(e))
            raise SubtitleGenerationError(f"VTT generation failed: {str(e)}")
