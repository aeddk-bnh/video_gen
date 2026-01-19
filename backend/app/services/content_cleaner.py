"""Content cleaning and analysis service."""
import re
from typing import List, Tuple

from app.core.logging import get_logger

logger = get_logger(__name__)


class ContentCleanerService:
    """Service for cleaning and normalizing transcript text."""
    
    # Common filler words and phrases to remove
    FILLER_WORDS = {
        'um', 'uh', 'er', 'ah', 'like', 'you know', 'i mean',
        'sort of', 'kind of', 'basically', 'actually', 'literally',
        'right', 'okay', 'so', 'well', 'anyway', 'you see'
    }
    
    # Patterns for cleaning
    PATTERNS_TO_REMOVE = [
        r'\[.*?\]',  # Remove [Music], [Applause], etc.
        r'\(.*?\)',  # Remove (laughs), (coughs), etc.
        r'♪.*?♪',    # Remove music notation
        r'<.*?>',    # Remove any remaining HTML tags
    ]
    
    def clean_transcript(self, raw_transcript: str) -> str:
        """
        Clean and normalize transcript text.
        
        Steps:
        1. Remove timestamps and metadata
        2. Remove filler words
        3. Normalize whitespace
        4. Fix common transcription errors
        5. Normalize punctuation
        
        Args:
            raw_transcript: Raw transcript text
            
        Returns:
            Cleaned transcript text
        """
        logger.info("Starting transcript cleaning", length=len(raw_transcript))
        
        text = raw_transcript
        
        # Step 1: Remove metadata and annotations
        for pattern in self.PATTERNS_TO_REMOVE:
            text = re.sub(pattern, '', text, flags=re.IGNORECASE)
        
        # Step 2: Normalize whitespace
        text = re.sub(r'\s+', ' ', text)
        text = text.strip()
        
        # Step 3: Remove excessive filler words (keep some for natural flow)
        text = self._remove_filler_words(text)
        
        # Step 4: Fix common transcription errors
        text = self._fix_transcription_errors(text)
        
        # Step 5: Normalize punctuation
        text = self._normalize_punctuation(text)
        
        # Step 6: Ensure proper sentence structure
        text = self._ensure_sentence_structure(text)
        
        logger.info(
            "Transcript cleaning complete",
            original_length=len(raw_transcript),
            cleaned_length=len(text),
            reduction_percent=round((1 - len(text) / len(raw_transcript)) * 100, 2)
        )
        
        return text
    
    def _remove_filler_words(self, text: str) -> str:
        """Remove excessive filler words while maintaining natural flow."""
        # Only remove filler words at the start of sentences or when repeated
        for filler in self.FILLER_WORDS:
            # Remove at start of sentence
            pattern = r'\b' + re.escape(filler) + r'\b\s+'
            text = re.sub(pattern, '', text, flags=re.IGNORECASE)
            
            # Remove repeated instances
            repeated_pattern = r'(\b' + re.escape(filler) + r'\b\s+)+'
            text = re.sub(repeated_pattern, '', text, flags=re.IGNORECASE)
        
        return text
    
    def _fix_transcription_errors(self, text: str) -> str:
        """Fix common speech-to-text transcription errors."""
        # Common homophones and errors
        replacements = {
            r'\bwanna\b': 'want to',
            r'\bgonna\b': 'going to',
            r'\bgotta\b': 'got to',
            r'\bkinda\b': 'kind of',
            r'\bsorta\b': 'sort of',
            r'\byeah\b': 'yes',
            r'\byep\b': 'yes',
            r'\bnope\b': 'no',
            r'\bcuz\b': 'because',
            r'\bcause\b': 'because',
        }
        
        for pattern, replacement in replacements.items():
            text = re.sub(pattern, replacement, text, flags=re.IGNORECASE)
        
        return text
    
    def _normalize_punctuation(self, text: str) -> str:
        """Normalize and fix punctuation."""
        # Remove multiple punctuation marks
        text = re.sub(r'([.!?]){2,}', r'\1', text)
        
        # Ensure space after punctuation
        text = re.sub(r'([.!?,;:])([A-Za-z])', r'\1 \2', text)
        
        # Remove space before punctuation
        text = re.sub(r'\s+([.!?,;:])', r'\1', text)
        
        # Fix quotes
        text = re.sub(r'``', '"', text)
        text = re.sub(r"''", '"', text)
        
        return text
    
    def _ensure_sentence_structure(self, text: str) -> str:
        """Ensure proper sentence capitalization and structure."""
        # Split into sentences
        sentences = re.split(r'([.!?]+\s+)', text)
        
        # Capitalize first letter of each sentence
        cleaned_sentences = []
        for i, part in enumerate(sentences):
            if i % 2 == 0 and part:  # Text parts (not delimiters)
                part = part.strip()
                if part:
                    part = part[0].upper() + part[1:] if len(part) > 1 else part.upper()
                    cleaned_sentences.append(part)
            else:
                cleaned_sentences.append(part)
        
        text = ''.join(cleaned_sentences)
        
        # Ensure text ends with punctuation
        if text and text[-1] not in '.!?':
            text += '.'
        
        return text
    
    def extract_topics(self, text: str, max_topics: int = 5) -> List[str]:
        """
        Extract main topics from text using simple frequency analysis.
        
        Note: This is a simple implementation. For production, consider using
        NLP libraries like spaCy or transformers for topic modeling.
        
        Args:
            text: Cleaned transcript text
            max_topics: Maximum number of topics to extract
            
        Returns:
            List of topic keywords
        """
        # Remove common stop words
        stop_words = {
            'the', 'a', 'an', 'and', 'or', 'but', 'in', 'on', 'at', 'to', 'for',
            'of', 'with', 'by', 'from', 'as', 'is', 'was', 'are', 'were', 'been',
            'be', 'have', 'has', 'had', 'do', 'does', 'did', 'will', 'would',
            'could', 'should', 'may', 'might', 'can', 'this', 'that', 'these',
            'those', 'i', 'you', 'he', 'she', 'it', 'we', 'they', 'what', 'which',
            'who', 'when', 'where', 'why', 'how'
        }
        
        # Extract words
        words = re.findall(r'\b[a-z]{4,}\b', text.lower())
        
        # Count frequency
        word_freq = {}
        for word in words:
            if word not in stop_words:
                word_freq[word] = word_freq.get(word, 0) + 1
        
        # Sort by frequency and get top topics
        sorted_words = sorted(word_freq.items(), key=lambda x: x[1], reverse=True)
        topics = [word for word, _ in sorted_words[:max_topics]]
        
        return topics
    
    def segment_content(self, text: str, target_word_count: int) -> List[str]:
        """
        Segment long text into logical chunks.
        
        This is preparatory work for script generation, helping to maintain
        context when processing very long transcripts.
        
        Args:
            text: Cleaned transcript text
            target_word_count: Target word count for final script
            
        Returns:
            List of text segments
        """
        # For now, return as single segment
        # In production, implement smart segmentation based on:
        # - Sentence boundaries
        # - Topic shifts
        # - Natural pauses
        return [text]
    
    def get_word_count(self, text: str) -> int:
        """Get accurate word count."""
        words = re.findall(r'\b\w+\b', text)
        return len(words)
    
    def estimate_reading_time(self, text: str, wpm: int = 150) -> float:
        """
        Estimate reading/speaking time in seconds.
        
        Args:
            text: Text to analyze
            wpm: Words per minute (default 150 for natural speech)
            
        Returns:
            Estimated time in seconds
        """
        word_count = self.get_word_count(text)
        minutes = word_count / wpm
        return minutes * 60
