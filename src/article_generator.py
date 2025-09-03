"""Article generation module using GPT-5."""

from typing import List, Optional, Dict, Any
from datetime import datetime
from pydantic import BaseModel
from pathlib import Path
import json
import logging

from openai import OpenAI
from rich.console import Console
from rich.progress import Progress, SpinnerColumn, TextColumn, BarColumn

from .models import Article, ArticleMetadata


logger = logging.getLogger(__name__)
console = Console()

# System prompt for article generation
ARTICLE_SYSTEM_PROMPT = """You are a professional local news journalist writing for an online newspaper. Write clear, engaging articles about city council meetings that inform residents about important local government decisions and community issues.

Your writing style should be:
- Professional and objective, like The New York Times local coverage
- Clear and accessible to general readers
- Focused on community impact and why residents should care
- Between 250-500 words
- Include direct quotes naturally within the narrative
- Written in inverted pyramid style (most important info first)

Avoid:
- Bureaucratic jargon or government-speak
- Passive voice when active voice works better
- Burying the lead
- Excessive background that readers already know"""

# User prompt template
ARTICLE_USER_PROMPT = """Write a news article about this topic from a city council meeting:

Topic: {topic}
Summary: {summary}
Available Quotes: {quotes}
Meeting Context: {meeting_title} on {meeting_date}

Create a compelling article that:
1. Opens with a strong lead paragraph explaining what happened and why it matters
2. Naturally incorporates 1-2 of the provided quotes
3. Provides context and explains the community impact
4. Maintains an objective, journalistic tone
5. Stays between 250-500 words

Write the article as if for immediate publication in a local online newspaper."""


class ArticleGenerator:
    """Generate news articles from meeting analysis using GPT-5."""
    
    def __init__(self, api_key: str, model: str = "gpt-5"):
        """Initialize generator.
        
        Args:
            api_key: OpenAI API key
            model: GPT model to use (default: gpt-5)
        """
        self.client = OpenAI(api_key=api_key)
        self.model = model
    
    def generate_article(self, key_point: dict, meeting_context: dict, article_num: int) -> Article:
        """Generate a single article from a key point.
        
        Args:
            key_point: Key point dictionary from analysis
            meeting_context: Dictionary with meeting_title and meeting_date
            article_num: Article number for ordering
            
        Returns:
            Article object
        """
        # Prepare the structured output schema
        response_schema = {
            "type": "object",
            "properties": {
                "headline": {
                    "type": "string",
                    "description": "Compelling headline that captures the main news"
                },
                "subheadline": {
                    "type": "string", 
                    "description": "Optional subtitle providing additional context"
                },
                "body": {
                    "type": "string",
                    "description": "The full article text in professional news style"
                },
                "quotes_used": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Which quotes from the provided list were used"
                },
                "tags": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "3-5 relevant tags for the article"
                }
            },
            "required": ["headline", "body", "quotes_used", "tags"]
        }
        
        # Format quotes for the prompt
        quotes_text = "\n".join([f'- "{q}"' for q in key_point.get('quotes', [])])
        
        # Generate the article
        response = self.client.beta.chat.completions.parse(
            model=self.model,
            messages=[
                {"role": "system", "content": ARTICLE_SYSTEM_PROMPT},
                {"role": "user", "content": ARTICLE_USER_PROMPT.format(
                    topic=key_point['topic'],
                    summary=key_point['summary'],
                    quotes=quotes_text,
                    meeting_title=meeting_context['meeting_title'],
                    meeting_date=meeting_context['meeting_date']
                )}
            ],
            response_format={
                "type": "json_schema",
                "json_schema": {
                    "name": "news_article",
                    "schema": response_schema
                }
            }
        )
        
        # Parse response
        article_data = json.loads(response.choices[0].message.content)
        
        # Count words in body
        word_count = len(article_data['body'].split())
        
        # Create Article object
        article = Article(
            headline=article_data['headline'],
            subheadline=article_data.get('subheadline'),
            body=article_data['body'],
            quotes=[{"text": q, "speaker": "Meeting Participant"} for q in article_data.get('quotes_used', [])],
            tags=article_data['tags'],
            generated_at=datetime.now(),
            word_count=word_count,
            article_number=article_num,
            key_point_topic=key_point['topic'],
            importance_score=key_point.get('importance_score', 0.5)
        )
        
        return article
    
    def generate_articles(self, analysis_path: Path, output_dir: Path) -> ArticleMetadata:
        """Generate articles from analysis file.
        
        Args:
            analysis_path: Path to analysis JSON file
            output_dir: Directory to save articles
            
        Returns:
            ArticleMetadata with generation results
        """
        # Ensure output directory exists
        output_dir.mkdir(parents=True, exist_ok=True)
        
        # Load analysis
        with open(analysis_path, 'r') as f:
            analysis = json.load(f)
        
        meeting_context = {
            'meeting_title': analysis['meeting_title'],
            'meeting_date': analysis['meeting_date']
        }
        
        articles = []
        total_words = 0
        
        console.print(f"[bold blue]Generating articles from {len(analysis['key_points'])} key points[/bold blue]")
        
        with Progress(
            SpinnerColumn(),
            TextColumn("[progress.description]{task.description}"),
            BarColumn(),
            TextColumn("[progress.percentage]{task.percentage:>3.0f}%"),
            console=console
        ) as progress:
            task = progress.add_task(
                "[cyan]Generating articles...", 
                total=len(analysis['key_points'])
            )
            
            for i, key_point in enumerate(analysis['key_points'], 1):
                try:
                    # Generate article
                    article = self.generate_article(key_point, meeting_context, i)
                    articles.append(article)
                    total_words += article.word_count
                    
                    # Save article as markdown
                    article_path = output_dir / f"article_{i:02d}_{self._slugify(key_point['topic'])}.md"
                    with open(article_path, 'w') as f:
                        f.write(self.format_as_markdown(article))
                    
                    console.print(f"[green]✓[/green] Article {i}: {article.headline} ({article.word_count} words)")
                    progress.update(task, advance=1)
                    
                except Exception as e:
                    logger.error(f"Error generating article {i}: {e}")
                    console.print(f"[red]Error generating article {i}: {e}[/red]")
                    progress.update(task, advance=1)
        
        # Create metadata
        metadata = ArticleMetadata(
            meeting_title=meeting_context['meeting_title'],
            meeting_date=meeting_context['meeting_date'],
            num_articles=len(articles),
            total_words=total_words,
            avg_words_per_article=total_words // len(articles) if articles else 0,
            articles=[{
                'number': a.article_number,
                'headline': a.headline,
                'word_count': a.word_count,
                'topic': a.key_point_topic,
                'tags': a.tags
            } for a in articles],
            generated_at=datetime.now(),
            model=self.model,
            source_analysis=str(analysis_path)
        )
        
        # Save metadata
        metadata_path = output_dir / "articles_metadata.json"
        with open(metadata_path, 'w') as f:
            json.dump(metadata.model_dump(mode='json'), f, indent=2, default=str)
        
        console.print(f"\n[bold green]Article Generation Complete:[/bold green]")
        console.print(f"Articles generated: {metadata.num_articles}")
        console.print(f"Total words: {metadata.total_words:,}")
        console.print(f"Average words per article: {metadata.avg_words_per_article}")
        console.print(f"Articles saved in: {output_dir}")
        
        return metadata
    
    def format_as_markdown(self, article: Article) -> str:
        """Format article as markdown.
        
        Args:
            article: Article object
            
        Returns:
            Markdown formatted string
        """
        lines = []
        
        # Headline
        lines.append(f"# {article.headline}")
        lines.append("")
        
        # Subheadline if present
        if article.subheadline:
            lines.append(f"*{article.subheadline}*")
            lines.append("")
        
        # Metadata
        lines.append(f"**Published:** {article.generated_at.strftime('%B %d, %Y')}")
        lines.append(f"**Word Count:** {article.word_count}")
        lines.append(f"**Tags:** {', '.join(article.tags)}")
        lines.append("")
        lines.append("---")
        lines.append("")
        
        # Body
        lines.append(article.body)
        lines.append("")
        
        # Footer
        lines.append("---")
        lines.append("")
        lines.append(f"*This article was generated from the {article.key_point_topic} "
                    f"discussion with an importance score of {article.importance_score:.2f}.*")
        
        return "\n".join(lines)
    
    def _slugify(self, text: str) -> str:
        """Convert text to URL-safe slug."""
        import re
        text = re.sub(r'[^\w\s-]', '', text.lower())
        text = re.sub(r'[-\s]+', '-', text)
        return text[:50]  # Limit length