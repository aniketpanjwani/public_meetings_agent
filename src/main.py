"""Main CLI entry point for City Council Article Generator."""

import click
from rich.console import Console
from rich import print as rprint
from pathlib import Path
import sys
import logging

from . import __version__
from .config import get_settings, setup_logging, validate_environment
from .video_downloader import VideoDownloader

console = Console()
logger = logging.getLogger(__name__)


@click.group()
@click.version_option(version=__version__, prog_name="City Council Article Generator")
@click.option('--debug', is_flag=True, help='Enable debug logging')
@click.pass_context
def cli(ctx, debug):
    """City Council Meeting Article Generator.
    
    Transform YouTube videos of city council meetings into professional news articles.
    """
    # Setup logging
    setup_logging(debug)
    
    # Validate environment
    if not validate_environment():
        console.print("[red]Environment validation failed. Check your .env file.[/red]")
        sys.exit(1)
    
    # Store context
    ctx.ensure_object(dict)
    ctx.obj['DEBUG'] = debug
    ctx.obj['settings'] = get_settings()
    
    if debug:
        console.print("[yellow]Debug mode enabled[/yellow]")
        logger.debug(f"Output directory: {ctx.obj['settings'].output_dir}")


@cli.command()
@click.argument('url')
@click.option('--output-dir', '-o', type=click.Path(), default=None, 
              help='Output directory for downloads')
@click.option('--video', '-v', is_flag=True, help='Download full video (default: audio only)')
@click.pass_context
def download(ctx, url, output_dir, video):
    """Download audio from a YouTube video (use --video for full video).
    
    URL: YouTube video URL to download
    """
    settings = ctx.obj['settings']
    output_path = Path(output_dir) if output_dir else settings.output_dir / 'videos'
    
    console.print(f"[bold blue]Downloading from:[/bold blue] {url}")
    console.print(f"Output directory: {output_path}")
    console.print(f"Download mode: {'Full video' if video else 'Audio only'}")
    if video:
        console.print(f"Max quality: {settings.max_video_quality}")
    
    try:
        downloader = VideoDownloader(output_path, settings.max_video_quality)
        metadata = downloader.download(url, audio_only=not video)
        
        console.print("\n[bold green]Download Summary:[/bold green]")
        console.print(f"Title: {metadata.title}")
        console.print(f"Channel: {metadata.channel}")
        console.print(f"Duration: {metadata.duration // 60}:{metadata.duration % 60:02d}")
        console.print(f"Video ID: {metadata.video_id}")
        console.print(f"\nFiles saved in: {output_path / metadata.video_id}")
        
    except ValueError as e:
        console.print(f"[red]Error: {e}[/red]")
        sys.exit(1)
    except Exception as e:
        logger.exception("Unexpected error during download")
        console.print(f"[red]Unexpected error: {e}[/red]")
        sys.exit(1)


@cli.command()
@click.argument('audio-file', type=click.Path(exists=True))
@click.option('--output-format', type=click.Choice(['text', 'json']), 
              default='text', help='Output format for transcript')
@click.option('--estimate-cost', is_flag=True, help='Show cost estimate before transcribing')
@click.pass_context
def transcribe(ctx, audio_file, output_format, estimate_cost):
    """Transcribe an audio file to text.
    
    AUDIO_FILE: Path to audio file to transcribe
    """
    console.print(f"[bold blue]Transcribing audio file:[/bold blue] {audio_file}")
    console.print(f"Output format: {output_format}")
    
    # Placeholder for transcriber implementation
    console.print("[red]Transcriber not yet implemented[/red]")
    sys.exit(1)


@cli.command()
@click.argument('transcript-file', type=click.Path(exists=True))
@click.option('--points', '-p', type=int, default=5, 
              help='Number of key points to extract')
@click.option('--save-json', is_flag=True, help='Save analysis as JSON')
@click.pass_context
def analyze(ctx, transcript_file, points, save_json):
    """Analyze a transcript for key points.
    
    TRANSCRIPT_FILE: Path to transcript file to analyze
    """
    console.print(f"[bold blue]Analyzing transcript:[/bold blue] {transcript_file}")
    console.print(f"Extracting {points} key points")
    
    # Placeholder for content analyzer implementation
    console.print("[red]Content analyzer not yet implemented[/red]")
    sys.exit(1)


@cli.command()
@click.argument('analysis-file', type=click.Path(exists=True))
@click.option('--output-dir', '-o', type=click.Path(), default='output/articles',
              help='Output directory for articles')
@click.pass_context
def generate(ctx, analysis_file, output_dir):
    """Generate articles from analysis.
    
    ANALYSIS_FILE: Path to analysis JSON file
    """
    console.print(f"[bold blue]Generating articles from:[/bold blue] {analysis_file}")
    console.print(f"Output directory: {output_dir}")
    
    # Placeholder for article generator implementation
    console.print("[red]Article generator not yet implemented[/red]")
    sys.exit(1)


@cli.command()
@click.argument('url')
@click.option('--output-dir', '-o', type=click.Path(), default='output',
              help='Output directory for all files')
@click.option('--points', '-p', type=int, default=5,
              help='Number of key points to extract')
@click.option('--skip-download', is_flag=True, help='Skip download, use existing file')
@click.option('--transcript-only', is_flag=True, help='Stop after transcription')
@click.option('--analyze-only', is_flag=True, help='Stop after analysis')
@click.pass_context
def process(ctx, url, output_dir, points, skip_download, transcript_only, analyze_only):
    """Run the full pipeline: download, transcribe, analyze, and generate articles.
    
    URL: YouTube video URL to process
    """
    console.print("[bold green]City Council Article Generator[/bold green]")
    console.print(f"[bold blue]Processing video:[/bold blue] {url}")
    console.print(f"Output directory: {output_dir}")
    console.print(f"Key points to extract: {points}")
    
    if skip_download:
        console.print("[yellow]Skipping download[/yellow]")
    
    # Placeholder for full pipeline implementation
    console.print("[red]Full pipeline not yet implemented[/red]")
    sys.exit(1)


def main():
    """Main entry point."""
    try:
        cli()
    except Exception as e:
        console.print(f"[red]Error: {e}[/red]")
        sys.exit(1)


if __name__ == '__main__':
    main()