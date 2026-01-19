"""Test script for YouTube transcript extraction."""
import asyncio
from pathlib import Path
import sys

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from app.services.youtube_extractor import YouTubeExtractorService
from app.core.logging import configure_logging, get_logger

configure_logging(debug=True)
logger = get_logger(__name__)


def test_youtube_extraction():
    """Test YouTube transcript extraction with a sample video."""
    
    # Use a short educational video for testing
    test_url = "https://www.youtube.com/watch?v=dQw4w9WgXcQ"  # Rick Astley - Never Gonna Give You Up
    
    logger.info("Starting YouTube extraction test", url=test_url)
    
    extractor = YouTubeExtractorService()
    
    try:
        # Test 1: Get video info
        logger.info("Test 1: Extracting video info")
        info = extractor.get_video_info(test_url)
        logger.info("Video info", info=info)
        
        # Test 2: Extract transcript
        logger.info("Test 2: Extracting transcript")
        transcript, duration, source = extractor.extract_transcript(test_url, language="en")
        
        logger.info(
            "Transcript extracted successfully",
            duration=duration,
            source=source,
            transcript_length=len(transcript),
            transcript_preview=transcript[:200] + "..."
        )
        
        # Test 3: Validate results
        assert transcript, "Transcript is empty"
        assert duration > 0, "Duration is invalid"
        assert source in ["subtitles", "speech-to-text"], "Invalid source"
        
        logger.info("All tests passed successfully!")
        
        return True
    
    except Exception as e:
        logger.error("Test failed", error=str(e), exc_info=True)
        return False


if __name__ == "__main__":
    success = test_youtube_extraction()
    sys.exit(0 if success else 1)
