"""Content analysis module using GPT-5."""

from typing import List, Optional, Dict, Any
from pydantic import BaseModel, Field
from datetime import datetime
import json
import logging
from pathlib import Path
import re

from openai import OpenAI
from rich.console import Console
from rich.progress import Progress, SpinnerColumn, TextColumn

from .models import AnalysisResult, KeyPoint, AnalysisMetadata


logger = logging.getLogger(__name__)
console = Console()

# System prompt for analysis
ANALYSIS_SYSTEM_PROMPT = """You are a city council meeting analyst. Extract the most important and newsworthy topics from city council meeting transcripts.

Focus on:
- Policy decisions and votes
- Budget allocations and financial matters
- New programs or initiatives
- Community concerns raised
- Infrastructure projects
- Public safety issues
- Controversial or debated topics

For each key point, extract:
- A clear topic title
- A comprehensive summary (3-5 sentences)
- 2-3 direct quotes that support the point
- An importance score (0-1) based on newsworthiness and community impact

Output structured data as requested."""

# User prompt template
ANALYSIS_USER_PROMPT = """Analyze this city council meeting transcript and identify the {num_points} most important topics that would be newsworthy for local residents.

For context:
- Meeting: {meeting_context}
- Date: {date_context}

Transcript:
{transcript}

Provide a structured analysis with the requested key points, focusing on decisions, debates, and community impact."""


class ContentAnalyzer:
    """Analyze meeting transcripts for key points using GPT-5."""
    
    def __init__(self, api_key: str, model: str = "gpt-5"):
        """Initialize analyzer.
        
        Args:
            api_key: OpenAI API key
            model: GPT model to use (default: gpt-5)
        """
        self.client = OpenAI(api_key=api_key)
        self.model = model
    
    def _extract_meeting_info(self, transcript: str) -> tuple[str, str]:
        """Extract meeting title and date from transcript.
        
        Args:
            transcript: Full transcript text
            
        Returns:
            Tuple of (meeting_title, meeting_date)
        """
        # Try to find meeting name in first few lines
        lines = transcript.split('\n')[:20]
        transcript_start = ' '.join(lines)
        
        # Common patterns for meeting titles
        meeting_patterns = [
            r'welcome to the (.+?(?:committee|council|board|commission).*?meeting)',
            r'(.+?(?:committee|council|board|commission).*?meeting)',
            r'this is the (.+?meeting)',
            r'meeting of the (.+?)\.',
        ]
        
        meeting_title = "City Council Meeting"
        for pattern in meeting_patterns:
            match = re.search(pattern, transcript_start, re.IGNORECASE)
            if match:
                meeting_title = match.group(1).strip().title()
                break
        
        # Try to find date
        date_patterns = [
            r'(january|february|march|april|may|june|july|august|september|october|november|december)\s+\d{1,2}(?:st|nd|rd|th)?,?\s+\d{4}',
            r'\d{1,2}[-/]\d{1,2}[-/]\d{2,4}',
            r'(jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)[a-z]*\s+\d{1,2},?\s+\d{4}',
        ]
        
        meeting_date = datetime.now().strftime("%B %d, %Y")
        for pattern in date_patterns:
            match = re.search(pattern, transcript_start, re.IGNORECASE)
            if match:
                meeting_date = match.group(0)
                break
                
        return meeting_title, meeting_date
    
    def analyze(self, transcript_text: str, num_points: int = 5, 
                save_analysis: bool = True, output_path: Optional[Path] = None) -> AnalysisMetadata:
        """Analyze transcript for key points.
        
        Args:
            transcript_text: Full transcript text
            num_points: Number of key points to extract
            save_analysis: Whether to save analysis to file
            output_path: Optional path to save analysis
            
        Returns:
            AnalysisMetadata with analysis results and metadata
        """
        console.print(f"[bold blue]Analyzing transcript for {num_points} key points[/bold blue]")
        
        # Extract meeting info
        meeting_title, meeting_date = self._extract_meeting_info(transcript_text)
        console.print(f"Meeting: {meeting_title}")
        console.print(f"Date: {meeting_date}")
        
        # Prepare structured output schema
        response_schema = {
            "type": "object",
            "properties": {
                "meeting_title": {"type": "string"},
                "meeting_date": {"type": "string"},
                "key_points": {
                    "type": "array",
                    "items": {
                        "type": "object",
                        "properties": {
                            "topic": {"type": "string"},
                            "summary": {"type": "string"},
                            "quotes": {
                                "type": "array",
                                "items": {"type": "string"}
                            },
                            "importance_score": {"type": "number", "minimum": 0, "maximum": 1}
                        },
                        "required": ["topic", "summary", "quotes", "importance_score"]
                    }
                },
                "overall_summary": {"type": "string"}
            },
            "required": ["meeting_title", "meeting_date", "key_points", "overall_summary"]
        }
        
        with Progress(
            SpinnerColumn(),
            TextColumn("[progress.description]{task.description}"),
            console=console
        ) as progress:
            task = progress.add_task("[cyan]Analyzing content with GPT-5...", total=None)
            
            try:
                # Call GPT-5 with structured output
                response = self.client.beta.chat.completions.parse(
                    model=self.model,
                    messages=[
                        {"role": "system", "content": ANALYSIS_SYSTEM_PROMPT},
                        {"role": "user", "content": ANALYSIS_USER_PROMPT.format(
                            num_points=num_points,
                            meeting_context=meeting_title,
                            date_context=meeting_date,
                            transcript=transcript_text[:15000]  # Limit context window
                        )}
                    ],
                    response_format={
                        "type": "json_schema",
                        "json_schema": {
                            "name": "meeting_analysis",
                            "schema": response_schema
                        }
                    }
                )
                
                # Parse the response
                analysis_data = json.loads(response.choices[0].message.content)
                
                # Create AnalysisResult object
                key_points = [KeyPoint(**kp) for kp in analysis_data['key_points']]
                analysis_result = AnalysisResult(
                    meeting_title=analysis_data['meeting_title'],
                    meeting_date=analysis_data['meeting_date'],
                    key_points=key_points,
                    overall_summary=analysis_data['overall_summary']
                )
                
                progress.update(task, completed=True)
                
            except Exception as e:
                logger.error(f"Error during analysis: {e}")
                console.print(f"[red]Error during analysis: {e}[/red]")
                raise
        
        # Calculate metadata
        metadata = AnalysisMetadata(
            meeting_title=analysis_result.meeting_title,
            meeting_date=analysis_result.meeting_date,
            key_points=[kp.model_dump() for kp in analysis_result.key_points],
            overall_summary=analysis_result.overall_summary,
            num_points=len(analysis_result.key_points),
            total_quotes=sum(len(kp.quotes) for kp in analysis_result.key_points),
            model=self.model,
            analyzed_at=datetime.now()
        )
        
        # Save analysis
        if save_analysis:
            if output_path:
                save_path = output_path / f"analysis_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
            else:
                save_path = Path("analysis.json")
            
            save_path.parent.mkdir(parents=True, exist_ok=True)
            
            with open(save_path, 'w') as f:
                json.dump(metadata.model_dump(mode='json'), f, indent=2, default=str)
            
            console.print(f"[green]✓[/green] Analysis saved: {save_path}")
        
        # Display summary
        console.print(f"\n[bold green]Analysis Summary:[/bold green]")
        console.print(f"Key points identified: {metadata.num_points}")
        console.print(f"Total quotes extracted: {metadata.total_quotes}")
        console.print(f"\n[bold]Top Topics:[/bold]")
        
        for i, kp in enumerate(analysis_result.key_points[:3], 1):
            console.print(f"{i}. {kp.topic} (importance: {kp.importance_score:.2f})")
        
        return metadata