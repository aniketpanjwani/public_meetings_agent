"""Audio transcription module using OpenAI Whisper."""

from pathlib import Path
from typing import Optional, List, Tuple
from pydantic import BaseModel
import json
import logging
import math
from io import BytesIO

from openai import OpenAI
from pydub import AudioSegment
from rich.console import Console
from rich.progress import Progress, SpinnerColumn, BarColumn, TextColumn

from .models import TranscriptMetadata


logger = logging.getLogger(__name__)
console = Console()

# Whisper API has a 25MB file size limit
MAX_FILE_SIZE = 25 * 1024 * 1024  # 25MB in bytes
CHUNK_DURATION_MS = 10 * 60 * 1000  # 10 minutes in milliseconds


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


class Transcriber:
    """Transcribe audio files using OpenAI Whisper API."""
    
    def __init__(self, api_key: str, model: str = "whisper-1"):
        """Initialize transcriber.
        
        Args:
            api_key: OpenAI API key
            model: Whisper model to use (default: whisper-1)
        """
        self.client = OpenAI(api_key=api_key)
        self.model = model
    
    def _get_audio_info(self, audio_path: Path) -> Tuple[int, float]:
        """Get audio file info.
        
        Args:
            audio_path: Path to audio file
            
        Returns:
            Tuple of (file_size_bytes, duration_seconds)
        """
        file_size = audio_path.stat().st_size
        audio = AudioSegment.from_file(str(audio_path))
        duration = len(audio) / 1000.0  # Convert from milliseconds
        return file_size, duration
    
    def _chunk_audio(self, audio_path: Path) -> List[Tuple[AudioSegment, float, float]]:
        """Split audio into chunks if needed.
        
        Args:
            audio_path: Path to audio file
            
        Returns:
            List of (audio_chunk, start_time, end_time) tuples
        """
        audio = AudioSegment.from_file(str(audio_path))
        total_duration_ms = len(audio)
        
        if audio_path.stat().st_size <= MAX_FILE_SIZE:
            # File is small enough, no need to chunk
            return [(audio, 0.0, total_duration_ms / 1000.0)]
        
        chunks = []
        for i in range(0, total_duration_ms, CHUNK_DURATION_MS):
            start_ms = i
            end_ms = min(i + CHUNK_DURATION_MS, total_duration_ms)
            chunk = audio[start_ms:end_ms]
            chunks.append((chunk, start_ms / 1000.0, end_ms / 1000.0))
        
        return chunks
    
    def transcribe(self, audio_path: Path, save_transcript: bool = True) -> TranscriptMetadata:
        """Transcribe an audio file.
        
        Args:
            audio_path: Path to audio file
            save_transcript: Whether to save transcript to file
            
        Returns:
            TranscriptMetadata object
        """
        audio_path = Path(audio_path)
        if not audio_path.exists():
            raise FileNotFoundError(f"Audio file not found: {audio_path}")
        
        # Check if transcript already exists
        transcript_path = audio_path.with_suffix('.transcript.json')
        if transcript_path.exists():
            console.print(f"[yellow]Transcript already exists: {transcript_path}[/yellow]")
            with open(transcript_path, 'r') as f:
                data = json.load(f)
                return TranscriptMetadata(**data)
        
        console.print(f"[bold blue]Transcribing audio file:[/bold blue] {audio_path.name}")
        
        # Get audio info
        file_size, duration = self._get_audio_info(audio_path)
        console.print(f"Duration: {duration / 60:.1f} minutes")
        console.print(f"File size: {file_size / 1024 / 1024:.1f} MB")
        
        # Chunk audio if needed
        chunks = self._chunk_audio(audio_path)
        if len(chunks) > 1:
            console.print(f"[yellow]File exceeds 25MB limit, splitting into {len(chunks)} chunks[/yellow]")
        
        all_text = []
        segments = []
        total_chunks = len(chunks)
        
        with Progress(
            SpinnerColumn(),
            TextColumn("[progress.description]{task.description}"),
            BarColumn(),
            TextColumn("[progress.percentage]{task.percentage:>3.0f}%"),
            console=console
        ) as progress:
            task = progress.add_task(
                "[cyan]Transcribing...", 
                total=total_chunks
            )
            
            for i, (chunk, start_time, end_time) in enumerate(chunks):
                try:
                    # Export chunk to bytes
                    buffer = BytesIO()
                    chunk.export(buffer, format="mp3")
                    buffer.seek(0)
                    
                    # Call Whisper API
                    response = self.client.audio.transcriptions.create(
                        model=self.model,
                        file=("chunk.mp3", buffer, "audio/mp3"),
                        language="en"
                    )
                    
                    chunk_text = response.text
                    all_text.append(chunk_text)
                    
                    # Create segment
                    segments.append(TranscriptSegment(
                        text=chunk_text,
                        start_time=start_time,
                        end_time=end_time
                    ))
                    
                    progress.update(task, advance=1)
                    
                except Exception as e:
                    logger.error(f"Error transcribing chunk {i}: {e}")
                    console.print(f"[red]Error transcribing chunk {i}/{total_chunks}: {e}[/red]")
                    console.print("[yellow]Continuing with remaining chunks...[/yellow]")
                    # Continue with remaining chunks
                    progress.update(task, advance=1)
        
        # Combine all text
        full_text = " ".join(all_text)
        
        # Create transcript metadata
        metadata = TranscriptMetadata(
            text=full_text,
            segments=[seg.model_dump() for seg in segments],
            duration=duration,
            language="en",
            audio_file=audio_path.name,
            model=self.model,
            chunks=len(chunks),
            total_words=len(full_text.split()),
            cost=self.estimate_cost(duration)
        )
        
        # Save transcript
        if save_transcript:
            with open(transcript_path, 'w') as f:
                json.dump(metadata.model_dump(mode='json'), f, indent=2)
            console.print(f"[green]✓[/green] Transcript saved: {transcript_path.name}")
        
        console.print(f"[green]✓[/green] Transcription complete: {metadata.total_words:,} words")
        console.print(f"Estimated cost: ${metadata.cost:.3f}")
        
        return metadata
    
    def estimate_cost(self, audio_duration: float) -> float:
        """Estimate transcription cost.
        
        Args:
            audio_duration: Duration in seconds
            
        Returns:
            Estimated cost in USD
        """
        # Whisper costs $0.006 per minute
        return (audio_duration / 60) * 0.006