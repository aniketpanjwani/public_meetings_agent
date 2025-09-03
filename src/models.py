"""Pydantic models for data structures."""

from datetime import datetime
from typing import List, Optional
from pydantic import BaseModel


class VideoMetadata(BaseModel):
    """Metadata for a downloaded video."""
    video_id: str
    title: str
    duration: int  # in seconds
    upload_date: datetime
    channel: str
    url: str
    description: Optional[str] = None
    tags: Optional[List[str]] = None


class TranscriptSegment(BaseModel):
    """A segment of transcribed text with timing."""
    text: str
    start_time: float
    end_time: float
    speaker: Optional[str] = None


class Transcript(BaseModel):
    """Complete transcript of an audio file."""
    text: str
    segments: List[TranscriptSegment]
    duration: float
    language: str


class TranscriptMetadata(BaseModel):
    """Metadata for a transcript including cost tracking."""
    text: str
    segments: List[dict]  # List of segment dictionaries
    duration: float
    language: str
    audio_file: str
    model: str
    chunks: int
    total_words: int
    cost: float


class KeyPoint(BaseModel):
    """A key discussion point from the meeting."""
    topic: str
    summary: str
    quotes: List[str]
    importance_score: float
    timestamp_start: Optional[str] = None
    timestamp_end: Optional[str] = None
    speaker: Optional[str] = None


class AnalysisResult(BaseModel):
    """Complete analysis of a meeting transcript."""
    meeting_title: str
    meeting_date: str
    key_points: List[KeyPoint]
    overall_summary: str


class AnalysisMetadata(BaseModel):
    """Metadata for a content analysis including tracking."""
    meeting_title: str
    meeting_date: str
    key_points: List[dict]  # List of key point dictionaries
    overall_summary: str
    num_points: int
    total_quotes: int
    model: str
    analyzed_at: datetime


class Quote(BaseModel):
    """A quote with attribution."""
    text: str
    speaker: str
    timestamp: Optional[str] = None


class Article(BaseModel):
    """A generated news article."""
    headline: str
    subheadline: Optional[str] = None
    body: str
    quotes: List[Quote]
    tags: List[str]
    generated_at: datetime
    word_count: int
    article_number: int
    key_point_topic: str
    importance_score: float


class ArticleMetadata(BaseModel):
    """Metadata for article generation batch."""
    meeting_title: str
    meeting_date: str
    num_articles: int
    total_words: int
    avg_words_per_article: int
    articles: List[dict]  # List of article summaries
    generated_at: datetime
    model: str
    source_analysis: str