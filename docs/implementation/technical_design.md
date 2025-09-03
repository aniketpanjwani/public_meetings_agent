# Technical Design Document

## Architecture Overview

The City Council Meeting Article Generator follows a modular pipeline architecture:

```
YouTube URL → Video Downloader → Transcriber → Content Analyzer → Article Generator → Markdown Output
```

Each module is independent and can be tested/run separately, with well-defined interfaces between components.

## Core Components

### 1. Video Downloader Module

**Purpose**: Download YouTube videos and extract audio for transcription.

**Technology**: yt-dlp library

**Key Design Decisions**:
- Use yt-dlp instead of youtube-dl for better maintenance and features
- Download 720p max to balance quality and file size
- Extract audio as MP3 for optimal Whisper compatibility
- Save metadata for future reference

**Interface**:
```python
class VideoDownloader:
    def download(self, url: str, output_dir: Path) -> VideoMetadata:
        """Downloads video and returns metadata"""
    
    def extract_audio(self, video_path: Path) -> Path:
        """Extracts audio from video file"""
```

### 2. Transcriber Module

**Purpose**: Convert audio to text using OpenAI Whisper API.

**Technology**: OpenAI Whisper API (whisper-1 model)

**Key Design Decisions**:
- Use whisper-1 model for transcription
- Chunk large files to stay under 25MB API limit using PyDub
- Implement exponential backoff for API resilience
- Preserve timestamps for quote attribution when possible

**Interface**:
```python
class Transcriber:
    def transcribe(self, audio_path: Path) -> Transcript:
        """Transcribes audio file to text"""
    
    def estimate_cost(self, audio_duration: float) -> float:
        """Estimates API cost for transcription"""
```

### 3. Content Analyzer Module

**Purpose**: Extract key points using GPT-5 with structured outputs.

**Technology**: OpenAI GPT-5 API with Structured Outputs

**Key Design Decisions**:
- Use Pydantic models for structured output schema
- Design prompts specifically for city council context (exclude procedural matters)
- Implement relevance scoring for community impact
- Batch long transcripts to fit context window
- Attempt speaker attribution when clear from context

**Structured Output Schema**:
```python
class KeyPoint(BaseModel):
    topic: str
    summary: str
    quotes: List[str]
    importance_score: float
    timestamp_start: Optional[str]
    timestamp_end: Optional[str]
    speaker: Optional[str]  # When identifiable from context

class AnalysisResult(BaseModel):
    meeting_title: str
    meeting_date: str
    key_points: List[KeyPoint]
    overall_summary: str
```

**Interface**:
```python
class ContentAnalyzer:
    def analyze(self, transcript: Transcript) -> AnalysisResult:
        """Analyzes transcript for key points"""
```

### 4. Article Generator Module

**Purpose**: Generate journalistic articles from analyzed content.

**Technology**: OpenAI GPT-5 API

**Key Design Decisions**:
- Generate one article per key point identified
- Use New York Times style guidelines (250-500 words per article)
- Optimize for local news style
- Include relevant quotes with attribution when speaker is identifiable

**Article Structure**:
```markdown
# [Compelling Headline]

[Lead paragraph - who, what, when, where, why]

[Body paragraphs with key information]

> "[Relevant quote]" - Speaker Name

[Additional context and implications]

[Conclusion with next steps or calls to action]
```

**Interface**:
```python
class ArticleGenerator:
    def generate_articles(self, analysis: AnalysisResult) -> List[Article]:
        """Generates articles from analysis"""
    
    def format_as_markdown(self, article: Article) -> str:
        """Formats article as markdown"""
```

## Data Models

### Core Pydantic Models

```python
class VideoMetadata(BaseModel):
    video_id: str
    title: str
    duration: int
    upload_date: datetime
    channel: str
    url: str

class Transcript(BaseModel):
    text: str
    segments: List[TranscriptSegment]
    duration: float
    language: str

class TranscriptSegment(BaseModel):
    text: str
    start_time: float
    end_time: float
    speaker: Optional[str]

class Article(BaseModel):
    headline: str
    subheadline: Optional[str]
    body: str
    quotes: List[Quote]
    tags: List[str]
    generated_at: datetime

class Quote(BaseModel):
    text: str
    speaker: str
    timestamp: Optional[str]
```

## API Integration

### OpenAI API Usage

**Whisper API**:
- Model: `whisper-1`
- Max file size: 25MB
- Cost: $0.006 per minute
- Supported formats: mp3, mp4, mpeg, mpga, m4a, wav, webm

**GPT-5 API**:
- Model: `gpt-5` 
- Structured outputs enabled
- Temperature: 0.7 for creative tasks, 0.3 for analysis
- Max tokens: Adjust based on task

### Rate Limiting Strategy

```python
class RateLimiter:
    def __init__(self, max_requests_per_minute: int):
        self.max_requests = max_requests_per_minute
        self.requests = deque()
    
    async def acquire(self):
        """Wait if necessary to respect rate limits"""
```

### Error Handling

```python
class APIError(Exception):
    """Base exception for API errors"""

class TranscriptionError(APIError):
    """Error during transcription"""

class AnalysisError(APIError):
    """Error during content analysis"""

@retry(
    stop=stop_after_attempt(3),
    wait=wait_exponential(multiplier=1, min=4, max=10)
)
def call_api_with_retry(func, *args, **kwargs):
    """Wrapper for API calls with retry logic"""
```

## File System Organization

```
output/
├── videos/
│   └── {video_id}/
│       ├── video.mp4
│       ├── audio.mp3
│       ├── metadata.json
│       └── transcript.txt
├── analysis/
│   └── {video_id}/
│       ├── analysis.json
│       └── key_points.md
└── articles/
    └── {timestamp}/
        ├── article_{n}.md
        ├── summary.json
        └── metrics.json
```

## Performance Considerations

### Chunking Strategy

For large files and transcripts:

```python
def chunk_audio(file_path: Path, chunk_size_mb: int = 24) -> List[Path]:
    """Split audio file into chunks under 25MB limit using PyDub"""

def chunk_transcript(text: str, max_tokens: int = 3000) -> List[str]:
    """Split transcript into processable chunks"""
```

### Caching

Implement caching at multiple levels:
1. Video metadata cache
2. Transcript cache
3. Analysis results cache

```python
class Cache:
    def __init__(self, cache_dir: Path):
        self.cache_dir = cache_dir
    
    def get(self, key: str) -> Optional[Any]:
        """Retrieve from cache"""
    
    def set(self, key: str, value: Any, ttl: Optional[int] = None):
        """Store in cache with optional TTL"""
```

## Security Considerations

1. **API Key Management**:
   - Store in environment variables
   - Never commit to repository
   - Validate on startup

2. **Input Validation**:
   - Validate YouTube URLs
   - Sanitize file paths
   - Check file sizes before processing

3. **Output Sanitization**:
   - Escape special characters in markdown
   - Validate generated content
   - Implement content filtering

## Cost Management

### Cost Estimation

```python
class CostEstimator:
    WHISPER_COST_PER_MINUTE = 0.006
    GPT5_COST_PER_1K_INPUT = 0.015  # Estimated
    GPT5_COST_PER_1K_OUTPUT = 0.045  # Estimated
    
    def estimate_total_cost(self, video_duration: float, 
                          transcript_length: int) -> float:
        """Estimate total processing cost"""
```

### Cost Tracking

```python
class CostTracker:
    def __init__(self):
        self.costs = []
    
    def log_api_call(self, service: str, tokens: int, cost: float):
        """Log API usage for cost tracking"""
    
    def get_session_total(self) -> float:
        """Get total cost for current session"""
```

## Monitoring and Logging

### Logging Configuration

```python
import logging
from rich.logging import RichHandler

logging.basicConfig(
    level=logging.INFO,
    format="%(message)s",
    handlers=[RichHandler(rich_tracebacks=True)]
)
```

### Metrics to Track

1. Processing time per stage
2. API response times
3. Error rates
4. Cost per article
5. Output quality metrics

## Future Enhancements

1. **Multi-language Support**:
   - Detect meeting language
   - Translate articles
   - Localize output

2. **Speaker Diarization**:
   - Identify individual speakers
   - Attribute quotes accurately
   - Track speaker time

3. **Real-time Processing**:
   - Process live streams
   - Generate articles during meeting
   - Push notifications

4. **Advanced Analytics**:
   - Sentiment analysis
   - Topic trending
   - Historical comparisons

5. **Integration Options**:
   - CMS integration
   - RSS feed generation
   - Email distribution

## Testing Strategy

### Unit Tests
- Mock external API calls
- Test each module independently
- Validate data transformations

### Integration Tests
- Test module interactions
- Validate full pipeline
- Check error propagation

### End-to-End Tests
- Use sample videos
- Verify output quality
- Measure performance

## Deployment Considerations

1. **Environment Requirements**:
   - Python 3.11+
   - Sufficient disk space for videos
   - Stable internet connection

2. **Scaling Options**:
   - Queue system for batch processing
   - Parallel processing for multiple videos
   - Cloud deployment ready

3. **Maintenance**:
   - Regular dependency updates
   - API version monitoring
   - Cost optimization reviews