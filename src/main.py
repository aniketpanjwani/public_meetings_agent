"""Main CLI entry point for City Council Article Generator."""

import click
from rich.console import Console
from rich import print as rprint
from pathlib import Path
import sys
import logging
import json

from . import __version__
from .config import get_settings, setup_logging, validate_environment
from .video_downloader import VideoDownloader
from .transcriber import Transcriber
from .content_analyzer import ContentAnalyzer
from .article_generator import ArticleGenerator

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
              default='json', help='Output format for transcript')
@click.option('--estimate-cost', is_flag=True, help='Only show cost estimate without transcribing')
@click.option('--output-dir', '-o', type=click.Path(), default=None,
              help='Output directory for transcript')
@click.pass_context
def transcribe(ctx, audio_file, output_format, estimate_cost, output_dir):
    """Transcribe an audio file to text.
    
    AUDIO_FILE: Path to audio file to transcribe
    """
    settings = ctx.obj['settings']
    audio_path = Path(audio_file)
    
    console.print(f"[bold blue]Processing audio file:[/bold blue] {audio_path.name}")
    
    try:
        # Initialize transcriber
        transcriber = Transcriber(settings.openai_api_key, settings.whisper_model)
        
        # If only estimating cost
        if estimate_cost:
            from pydub import AudioSegment
            audio = AudioSegment.from_file(str(audio_path))
            duration = len(audio) / 1000.0  # Convert to seconds
            cost = transcriber.estimate_cost(duration)
            
            console.print(f"Duration: {duration / 60:.1f} minutes")
            console.print(f"[bold]Estimated cost: ${cost:.3f}[/bold]")
            return
        
        # Transcribe the audio
        metadata = transcriber.transcribe(audio_path)
        
        # Handle output
        if output_format == 'text':
            # Save as plain text
            output_path = audio_path.with_suffix('.txt')
            if output_dir:
                output_path = Path(output_dir) / output_path.name
                output_path.parent.mkdir(parents=True, exist_ok=True)
                
            with open(output_path, 'w') as f:
                f.write(metadata.text)
            console.print(f"[green]✓[/green] Plain text saved: {output_path}")
        else:
            # JSON format is already saved by transcriber
            console.print(f"[green]✓[/green] JSON transcript saved with audio file")
            
        # Show summary
        console.print(f"\n[bold green]Transcription Summary:[/bold green]")
        console.print(f"Total words: {metadata.total_words:,}")
        console.print(f"Duration: {metadata.duration / 60:.1f} minutes")
        console.print(f"Chunks processed: {metadata.chunks}")
        console.print(f"Cost: ${metadata.cost:.3f}")
        
    except FileNotFoundError as e:
        console.print(f"[red]Error: {e}[/red]")
        sys.exit(1)
    except Exception as e:
        logger.exception("Unexpected error during transcription")
        console.print(f"[red]Unexpected error: {e}[/red]")
        sys.exit(1)


@cli.command()
@click.argument('transcript-file', type=click.Path(exists=True))
@click.option('--points', '-p', type=int, default=None, 
              help='Number of key points to extract (default: from config)')
@click.option('--output-dir', '-o', type=click.Path(), default=None,
              help='Output directory for analysis')
@click.option('--no-save', is_flag=True, help='Do not save analysis to file')
@click.pass_context
def analyze(ctx, transcript_file, points, output_dir, no_save):
    """Analyze a transcript for key points.
    
    TRANSCRIPT_FILE: Path to transcript JSON file to analyze
    """
    settings = ctx.obj['settings']
    transcript_path = Path(transcript_file)
    
    # Use default points from config if not specified
    if points is None:
        points = settings.default_key_points
    
    console.print(f"[bold blue]Analyzing transcript:[/bold blue] {transcript_path.name}")
    console.print(f"Extracting {points} key points")
    
    try:
        # Load transcript
        if transcript_path.suffix == '.json':
            with open(transcript_path, 'r') as f:
                transcript_data = json.load(f)
                transcript_text = transcript_data.get('text', '')
                
            if not transcript_text:
                console.print("[red]Error: No transcript text found in JSON file[/red]")
                sys.exit(1)
                
        else:
            # Plain text file
            with open(transcript_path, 'r') as f:
                transcript_text = f.read()
        
        # Initialize analyzer
        analyzer = ContentAnalyzer(settings.openai_api_key, settings.gpt_model)
        
        # Set output path
        if output_dir:
            output_path = Path(output_dir)
        else:
            # Save analysis next to transcript by default
            output_path = transcript_path.parent
        
        # Analyze transcript
        metadata = analyzer.analyze(
            transcript_text,
            num_points=points,
            save_analysis=not no_save,
            output_path=output_path
        )
        
        # Display full analysis if not too many points
        if points <= 10:
            console.print(f"\n[bold]Full Analysis:[/bold]\n")
            console.print(f"[yellow]{metadata.overall_summary}[/yellow]\n")
            
            for i, kp in enumerate(metadata.key_points, 1):
                console.print(f"[bold cyan]{i}. {kp['topic']}[/bold cyan]")
                console.print(f"   Importance: {kp['importance_score']:.2f}")
                console.print(f"   {kp['summary']}")
                if kp['quotes']:
                    console.print("   [dim]Quotes:[/dim]")
                    for quote in kp['quotes'][:2]:  # Show first 2 quotes
                        console.print(f"   [dim]- \"{quote[:100]}...\"[/dim]" if len(quote) > 100 else f"   [dim]- \"{quote}\"[/dim]")
                console.print()
        
    except FileNotFoundError as e:
        console.print(f"[red]Error: {e}[/red]")
        sys.exit(1)
    except Exception as e:
        logger.exception("Unexpected error during analysis")
        console.print(f"[red]Unexpected error: {e}[/red]")
        sys.exit(1)


@cli.command()
@click.argument('analysis-file', type=click.Path(exists=True))
@click.option('--output-dir', '-o', type=click.Path(), default=None,
              help='Output directory for articles')
@click.pass_context
def generate(ctx, analysis_file, output_dir):
    """Generate articles from analysis.
    
    ANALYSIS_FILE: Path to analysis JSON file
    """
    settings = ctx.obj['settings']
    analysis_path = Path(analysis_file)
    
    console.print(f"[bold blue]Generating articles from:[/bold blue] {analysis_path.name}")
    
    # Set output directory
    if output_dir:
        output_path = Path(output_dir)
    else:
        # Default to articles subdirectory next to analysis
        output_path = analysis_path.parent / 'articles'
    
    output_path.mkdir(parents=True, exist_ok=True)
    console.print(f"Output directory: {output_path}")
    
    try:
        # Initialize generator
        generator = ArticleGenerator(settings.openai_api_key, settings.gpt_model)
        
        # Generate articles
        metadata = generator.generate_articles(analysis_path, output_path)
        
        # Show cost estimate (rough approximation)
        # GPT-5 pricing varies, using a rough estimate
        estimated_cost = metadata.num_articles * 0.10  # Estimate $0.10 per article
        console.print(f"\n[yellow]Estimated generation cost: ${estimated_cost:.2f}[/yellow]")
        
    except FileNotFoundError as e:
        console.print(f"[red]Error: {e}[/red]")
        sys.exit(1)
    except Exception as e:
        logger.exception("Unexpected error during article generation")
        console.print(f"[red]Unexpected error: {e}[/red]")
        sys.exit(1)


@cli.command()
@click.argument('url')
@click.option('--output-dir', '-o', type=click.Path(), default='output',
              help='Output directory for all files')
@click.option('--points', '-p', type=int, default=None,
              help='Number of key points to extract (default: from config)')
@click.option('--skip-download', is_flag=True, help='Skip download, use existing file')
@click.option('--transcript-only', is_flag=True, help='Stop after transcription')
@click.option('--analyze-only', is_flag=True, help='Stop after analysis')
@click.option('--video-id', type=str, default=None, help='Video ID for skip-download mode')
@click.pass_context
def process(ctx, url, output_dir, points, skip_download, transcript_only, analyze_only, video_id):
    """Run the full pipeline: download, transcribe, analyze, and generate articles.
    
    URL: YouTube video URL to process (or placeholder if using --skip-download)
    """
    settings = ctx.obj['settings']
    output_path = Path(output_dir)
    
    # Use default points from config if not specified
    if points is None:
        points = settings.default_key_points
    
    console.print("[bold green]City Council Article Generator - Full Pipeline[/bold green]")
    console.print(f"[bold blue]Processing video:[/bold blue] {url}")
    console.print(f"Output directory: {output_path}")
    console.print(f"Key points to extract: {points}")
    
    total_cost = 0.0
    
    try:
        # Step 1: Download video/audio
        if not skip_download:
            console.print("\n[bold cyan]Step 1: Downloading audio...[/bold cyan]")
            downloader = VideoDownloader(output_path / 'videos', settings.max_video_quality)
            metadata = downloader.download(url, audio_only=True)
            video_id = metadata.video_id
            audio_path = output_path / 'videos' / video_id / f"{metadata.title}.mp3"
        else:
            if not video_id:
                console.print("[red]Error: --video-id required when using --skip-download[/red]")
                sys.exit(1)
            console.print(f"\n[bold cyan]Step 1: Skipping download, using video ID: {video_id}[/bold cyan]")
            # Find audio file
            video_dir = output_path / 'videos' / video_id
            audio_files = list(video_dir.glob("*.mp3"))
            if not audio_files:
                console.print(f"[red]Error: No audio file found in {video_dir}[/red]")
                sys.exit(1)
            audio_path = audio_files[0]
        
        # Step 2: Transcribe audio
        console.print("\n[bold cyan]Step 2: Transcribing audio...[/bold cyan]")
        transcriber = Transcriber(settings.openai_api_key, settings.whisper_model)
        transcript_metadata = transcriber.transcribe(audio_path)
        transcript_path = audio_path.with_suffix('.transcript.json')
        total_cost += transcript_metadata.cost
        
        if transcript_only:
            console.print(f"\n[green]Pipeline stopped after transcription as requested[/green]")
            console.print(f"Total cost: ${total_cost:.3f}")
            return
        
        # Step 3: Analyze transcript
        console.print(f"\n[bold cyan]Step 3: Analyzing transcript for {points} key points...[/bold cyan]")
        analyzer = ContentAnalyzer(settings.openai_api_key, settings.gpt_model)
        
        # Load transcript text
        with open(transcript_path, 'r') as f:
            transcript_data = json.load(f)
        
        analysis_metadata = analyzer.analyze(
            transcript_data['text'],
            num_points=points,
            save_analysis=True,
            output_path=transcript_path.parent
        )
        
        # Find the analysis file
        analysis_files = list(transcript_path.parent.glob("analysis_*.json"))
        if not analysis_files:
            console.print("[red]Error: Analysis file not found[/red]")
            sys.exit(1)
        analysis_path = sorted(analysis_files)[-1]  # Get most recent
        
        # Estimate analysis cost (rough approximation)
        analysis_cost = 0.05 * points  # Estimate $0.05 per key point
        total_cost += analysis_cost
        
        if analyze_only:
            console.print(f"\n[green]Pipeline stopped after analysis as requested[/green]")
            console.print(f"Total cost: ${total_cost:.3f}")
            return
        
        # Step 4: Generate articles
        console.print(f"\n[bold cyan]Step 4: Generating {analysis_metadata.num_points} articles...[/bold cyan]")
        generator = ArticleGenerator(settings.openai_api_key, settings.gpt_model)
        
        articles_dir = transcript_path.parent / 'articles'
        articles_metadata = generator.generate_articles(analysis_path, articles_dir)
        
        # Estimate article generation cost
        article_cost = 0.10 * articles_metadata.num_articles  # Estimate $0.10 per article
        total_cost += article_cost
        
        # Final summary
        console.print("\n" + "="*60)
        console.print("[bold green]Pipeline Complete![/bold green]")
        console.print(f"\n[bold]Summary:[/bold]")
        console.print(f"Video ID: {video_id}")
        console.print(f"Transcript: {transcript_metadata.total_words:,} words")
        console.print(f"Key points: {analysis_metadata.num_points}")
        console.print(f"Articles: {articles_metadata.num_articles} ({articles_metadata.total_words:,} total words)")
        console.print(f"\n[bold]Output locations:[/bold]")
        console.print(f"Audio: {audio_path}")
        console.print(f"Transcript: {transcript_path}")
        console.print(f"Analysis: {analysis_path}")
        console.print(f"Articles: {articles_dir}")
        console.print(f"\n[bold yellow]Total estimated cost: ${total_cost:.3f}[/bold yellow]")
        
    except Exception as e:
        logger.exception("Error in pipeline")
        console.print(f"\n[red]Pipeline error: {e}[/red]")
        console.print(f"Progress saved. You can resume from where it stopped.")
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