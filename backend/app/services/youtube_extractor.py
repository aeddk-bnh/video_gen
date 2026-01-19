"""YouTube content extraction service using yt-dlp with Whisper fallback."""
import json
import re
import subprocess
import tempfile
from pathlib import Path
from typing import Dict, Optional, Tuple

import yt_dlp
from faster_whisper import WhisperModel

from app.core.config import settings
from app.core.exceptions import (
    SpeechToTextError,
    TranscriptNotFoundError,
    YouTubeExtractionError,
)
from app.core.logging import get_logger

logger = get_logger(__name__)


class YouTubeExtractorService:
    """Service for extracting transcripts and metadata from YouTube videos."""
    
    def __init__(self):
        self._whisper_model: Optional[WhisperModel] = None
    
    @property
    def whisper_model(self) -> WhisperModel:
        """Lazy-load Whisper model."""
        if self._whisper_model is None:
            logger.info("Loading Whisper model (base)")
            self._whisper_model = WhisperModel("base", device="cpu", compute_type="int8")
        return self._whisper_model
    
    def extract_transcript(
        self,
        youtube_url: str,
        language: str = "en"
    ) -> Tuple[str, float, str]:
        """
        Extract transcript from YouTube video.
        
        Returns:
            Tuple of (transcript_text, duration_seconds, source)
            where source is either 'subtitles' or 'speech-to-text'
        
        Raises:
            YouTubeExtractionError: If extraction fails completely
        """
        logger.info("Starting transcript extraction", youtube_url=youtube_url)
        
        # Step 1: Validate URL
        if not self._is_valid_youtube_url(youtube_url):
            raise YouTubeExtractionError(f"Invalid YouTube URL: {youtube_url}")
        
        # Step 2: Try to get subtitles
        try:
            transcript, duration = self._extract_subtitles(youtube_url, language)
            logger.info("Successfully extracted subtitles", duration=duration)
            return transcript, duration, "subtitles"
        except TranscriptNotFoundError:
            logger.warning("Subtitles not found, falling back to speech-to-text")
        
        # Step 3: Fallback to speech-to-text
        try:
            transcript, duration = self._extract_via_whisper(youtube_url, language)
            logger.info("Successfully extracted via Whisper", duration=duration)
            return transcript, duration, "speech-to-text"
        except SpeechToTextError as e:
            logger.error("Both subtitle and STT extraction failed", error=str(e))
            raise YouTubeExtractionError(
                f"Failed to extract transcript: {e.message}",
                retry_possible=True
            )
    
    def get_video_info(self, youtube_url: str) -> Dict:
        """Get video metadata without downloading."""
        try:
            ydl_opts = {
                'quiet': True,
                'no_warnings': True,
                'extract_flat': False,
            }
            
            with yt_dlp.YoutubeDL(ydl_opts) as ydl:
                info = ydl.extract_info(youtube_url, download=False)
                
                return {
                    'title': info.get('title', 'Unknown'),
                    'duration': info.get('duration', 0),
                    'uploader': info.get('uploader', 'Unknown'),
                    'view_count': info.get('view_count', 0),
                    'upload_date': info.get('upload_date'),
                }
        except Exception as e:
            logger.error("Failed to extract video info", error=str(e))
            raise YouTubeExtractionError(f"Failed to get video info: {str(e)}")
    
    def _is_valid_youtube_url(self, url: str) -> bool:
        """Validate YouTube URL format."""
        youtube_patterns = [
            r'(https?://)?(www\.)?youtube\.com/watch\?v=[\w-]+',
            r'(https?://)?(www\.)?youtu\.be/[\w-]+',
        ]
        return any(re.match(pattern, url) for pattern in youtube_patterns)
    
    def _extract_subtitles(
        self,
        youtube_url: str,
        language: str
    ) -> Tuple[str, float]:
        """
        Extract subtitles using yt-dlp.
        
        Raises:
            TranscriptNotFoundError: If no subtitles are available
        """
        try:
            # Configure yt-dlp to extract subtitles
            ydl_opts = {
                'writesubtitles': True,
                'writeautomaticsub': True,
                'subtitleslangs': [language],
                'skip_download': True,
                'quiet': True,
                'no_warnings': True,
            }
            
            with tempfile.TemporaryDirectory() as temp_dir:
                ydl_opts['outtmpl'] = str(Path(temp_dir) / 'video')
                
                with yt_dlp.YoutubeDL(ydl_opts) as ydl:
                    info = ydl.extract_info(youtube_url, download=True)
                    
                    # Get video duration
                    duration = info.get('duration', 0)
                    
                    # Check for subtitle files
                    subtitle_file = None
                    for file in Path(temp_dir).glob(f'video.{language}.*'):
                        if file.suffix in ['.vtt', '.srt']:
                            subtitle_file = file
                            break
                    
                    if not subtitle_file:
                        raise TranscriptNotFoundError("No subtitles found for this video")
                    
                    # Parse subtitle file
                    transcript = self._parse_subtitle_file(subtitle_file)
                    
                    if not transcript.strip():
                        raise TranscriptNotFoundError("Empty subtitle file")
                    
                    return transcript, float(duration)
        
        except TranscriptNotFoundError:
            raise
        except Exception as e:
            logger.error("Subtitle extraction error", error=str(e))
            raise TranscriptNotFoundError(f"Subtitle extraction failed: {str(e)}")
    
    def _parse_subtitle_file(self, subtitle_path: Path) -> str:
        """Parse VTT or SRT subtitle file and extract text."""
        try:
            content = subtitle_path.read_text(encoding='utf-8')
            
            # Remove VTT header
            if subtitle_path.suffix == '.vtt':
                content = re.sub(r'^WEBVTT\n\n', '', content)
            
            # Remove timestamp lines and subtitle numbers
            lines = content.split('\n')
            text_lines = []
            
            for line in lines:
                line = line.strip()
                # Skip empty lines, numbers, and timestamps
                if not line or line.isdigit() or '-->' in line:
                    continue
                # Skip VTT style tags
                if line.startswith('<') or line.startswith('NOTE'):
                    continue
                text_lines.append(line)
            
            # Join and clean
            transcript = ' '.join(text_lines)
            # Remove HTML tags
            transcript = re.sub(r'<[^>]+>', '', transcript)
            # Normalize whitespace
            transcript = re.sub(r'\s+', ' ', transcript).strip()
            
            return transcript
        
        except Exception as e:
            logger.error("Subtitle parsing error", error=str(e))
            raise TranscriptNotFoundError(f"Failed to parse subtitles: {str(e)}")
    
    def _extract_via_whisper(
        self,
        youtube_url: str,
        language: str
    ) -> Tuple[str, float]:
        """
        Extract transcript using Whisper speech-to-text.
        
        Raises:
            SpeechToTextError: If speech-to-text fails
        """
        try:
            with tempfile.TemporaryDirectory() as temp_dir:
                audio_path = Path(temp_dir) / "audio.mp3"
                
                # Download audio using yt-dlp
                logger.info("Downloading audio for transcription")
                self._download_audio(youtube_url, audio_path)
                
                # Get duration
                duration = self._get_audio_duration(audio_path)
                
                # Transcribe with Whisper
                logger.info("Transcribing audio with Whisper")
                segments, info = self.whisper_model.transcribe(
                    str(audio_path),
                    language=language,
                    beam_size=5,
                    word_timestamps=False
                )
                
                # Combine segments into full transcript
                transcript_parts = []
                for segment in segments:
                    transcript_parts.append(segment.text.strip())
                
                transcript = ' '.join(transcript_parts)
                
                if not transcript.strip():
                    raise SpeechToTextError("Whisper produced empty transcript")
                
                return transcript, duration
        
        except SpeechToTextError:
            raise
        except Exception as e:
            logger.error("Whisper transcription error", error=str(e))
            raise SpeechToTextError(
                f"Speech-to-text failed: {str(e)}",
                retry_possible=True
            )
    
    def _download_audio(self, youtube_url: str, output_path: Path) -> None:
        """Download audio from YouTube video."""
        try:
            ydl_opts = {
                'format': 'bestaudio/best',
                'postprocessors': [{
                    'key': 'FFmpegExtractAudio',
                    'preferredcodec': 'mp3',
                    'preferredquality': '192',
                }],
                'outtmpl': str(output_path.with_suffix('')),
                'quiet': True,
                'no_warnings': True,
            }
            
            with yt_dlp.YoutubeDL(ydl_opts) as ydl:
                ydl.download([youtube_url])
        
        except Exception as e:
            raise SpeechToTextError(f"Audio download failed: {str(e)}")
    
    def _get_audio_duration(self, audio_path: Path) -> float:
        """Get audio file duration using ffprobe."""
        try:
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
            logger.warning("Failed to get audio duration, using default", error=str(e))
            return 0.0
