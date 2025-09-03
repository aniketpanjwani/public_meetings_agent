"""Video downloader module for YouTube videos."""

from pathlib import Path
from typing import Optional, Dict, Any, Callable
import json
from datetime import datetime
import logging
import re

import yt_dlp
from rich.progress import Progress, SpinnerColumn, BarColumn, TextColumn, TimeRemainingColumn
from rich.console import Console

from .models import VideoMetadata

logger = logging.getLogger(__name__)
console = Console()


class VideoDownloader:
    """Download YouTube videos using yt-dlp."""
    
    def __init__(self, output_dir: Path, max_quality: str = '720p'):
        """Initialize video downloader.
        
        Args:
            output_dir: Directory to save downloaded files
            max_quality: Maximum video quality to download
        """
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(parents=True, exist_ok=True)
        self.max_quality = max_quality
        self.progress = None
        self.download_task = None
    
    def _get_video_id(self, url: str) -> str:
        """Extract video ID from YouTube URL."""
        patterns = [
            r'(?:youtube\.com/watch\?v=|youtu\.be/|youtube\.com/embed/)([a-zA-Z0-9_-]{11})',
            r'youtube\.com/shorts/([a-zA-Z0-9_-]{11})'
        ]
        
        for pattern in patterns:
            match = re.search(pattern, url)
            if match:
                return match.group(1)
        
        raise ValueError(f"Could not extract video ID from URL: {url}")
    
    def _progress_hook(self, d: Dict[str, Any]) -> None:
        """Progress hook for yt-dlp downloads."""
        if d['status'] == 'downloading':
            if self.progress and self.download_task is not None:
                total = d.get('total_bytes') or d.get('total_bytes_estimate', 0)
                downloaded = d.get('downloaded_bytes', 0)
                
                if total > 0:
                    self.progress.update(self.download_task, total=total, completed=downloaded)
                    
        elif d['status'] == 'finished':
            if self.progress and self.download_task is not None:
                self.progress.update(self.download_task, completed=self.progress.tasks[self.download_task].total)
    
    def _get_ydl_opts(self, video_id: str, audio_only: bool = False) -> Dict[str, Any]:
        """Get yt-dlp options for download."""
        base_opts = {
            'outtmpl': str(self.output_dir / video_id / '%(title)s.%(ext)s'),
            'quiet': True,
            'no_warnings': True,
            'progress_hooks': [self._progress_hook],
            'postprocessors': [],
        }
        
        if audio_only:
            base_opts.update({
                'format': 'bestaudio/best',
                'postprocessors': [{
                    'key': 'FFmpegExtractAudio',
                    'preferredcodec': 'mp3',
                    'preferredquality': '192',
                }],
            })
        else:
            # Extract height from max_quality (e.g., '720p' -> 720)
            max_height = int(self.max_quality.rstrip('p'))
            base_opts.update({
                'format': f'bestvideo[height<={max_height}]+bestaudio/best[height<={max_height}]',
                'merge_output_format': 'mp4',
            })
            
        return base_opts
    
    def download(self, url: str, audio_only: bool = False) -> VideoMetadata:
        """Download a video from YouTube.
        
        Args:
            url: YouTube video URL
            audio_only: If True, download only audio
            
        Returns:
            VideoMetadata object with download information
        """
        video_id = self._get_video_id(url)
        video_dir = self.output_dir / video_id
        video_dir.mkdir(exist_ok=True)
        
        # Check if already downloaded
        metadata_file = video_dir / 'metadata.json'
        if metadata_file.exists():
            logger.info(f"Video {video_id} already downloaded, loading metadata")
            with open(metadata_file, 'r') as f:
                metadata_dict = json.load(f)
                return VideoMetadata(**metadata_dict)
        
        logger.info(f"Downloading video {video_id} from {url}")
        
        ydl_opts = self._get_ydl_opts(video_id, audio_only)
        
        with Progress(
            SpinnerColumn(),
            TextColumn("[progress.description]{task.description}"),
            BarColumn(),
            TextColumn("[progress.percentage]{task.percentage:>3.0f}%"),
            TimeRemainingColumn(),
            console=console
        ) as progress:
            self.progress = progress
            self.download_task = progress.add_task(
                f"[cyan]Downloading {'audio' if audio_only else 'video'}...", 
                total=None
            )
            
            with yt_dlp.YoutubeDL(ydl_opts) as ydl:
                info = ydl.extract_info(url, download=True)
                
        # Parse metadata
        upload_date = info.get('upload_date', '')
        if upload_date:
            upload_date = datetime.strptime(upload_date, '%Y%m%d')
        else:
            upload_date = datetime.now()
            
        metadata = VideoMetadata(
            video_id=video_id,
            title=info.get('title', 'Unknown'),
            duration=info.get('duration', 0),
            upload_date=upload_date,
            channel=info.get('uploader', 'Unknown'),
            url=url,
            description=info.get('description'),
            tags=info.get('tags', [])
        )
        
        # Save metadata
        with open(metadata_file, 'w') as f:
            json.dump(metadata.model_dump(mode='json'), f, indent=2, default=str)
        
        # If video was downloaded, also extract audio
        if not audio_only:
            video_file = next(video_dir.glob('*.mp4'), None)
            if video_file:
                self.extract_audio(video_file)
        
        console.print(f"[green]✓[/green] Download complete: {metadata.title}")
        return metadata
    
    def extract_audio(self, video_path: Path) -> Path:
        """Extract audio from a video file.
        
        Args:
            video_path: Path to video file
            
        Returns:
            Path to extracted audio file
        """
        audio_path = video_path.with_suffix('.mp3')
        
        if audio_path.exists():
            logger.info(f"Audio already extracted: {audio_path}")
            return audio_path
        
        logger.info(f"Extracting audio from {video_path}")
        
        ydl_opts = {
            'quiet': True,
            'no_warnings': True,
            'postprocessors': [{
                'key': 'FFmpegExtractAudio',
                'preferredcodec': 'mp3',
                'preferredquality': '192',
            }],
        }
        
        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            ydl.process_info({
                'filepath': str(video_path),
                'ext': video_path.suffix[1:],
            })
        
        console.print(f"[green]✓[/green] Audio extracted: {audio_path.name}")
        return audio_path