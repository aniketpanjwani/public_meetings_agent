# City Council Meeting Article Generator - Implementation Guide

A Python command-line tool that automatically generates news articles from YouTube videos of city council meetings using AI.

## Overview

This tool streamlines the process of creating local news content from public meetings by:
1. Downloading YouTube videos of city council meetings
2. Transcribing audio using OpenAI Whisper (whisper-1 model)
3. Analyzing transcripts with GPT-5 to identify key points of community interest
4. Generating headlines and article content (one article per key point, 250-500 words each)
5. Outputting formatted articles as markdown files

## Features

- **Automated Video Processing**: Downloads videos using yt-dlp
- **AI Transcription**: Converts speech to text using OpenAI Whisper (whisper-1 model)
- **Smart Content Analysis**: Uses GPT-5 with structured outputs to identify important topics (filters procedural matters)
- **Article Generation**: Creates professional headlines and article content (New York Times style, 250-500 words)
- **Markdown Output**: Saves articles in easily editable markdown format

## Prerequisites

- Python 3.11 or higher
- OpenAI API key
- UV package manager
- Internet connection for downloading videos

## Installation

1. Install UV (if not already installed):
```bash
curl -LsSf https://astral.sh/uv/install.sh | sh
```

2. Clone the repository:
```bash
git clone <repository-url>
cd public_meetings_agent
```

3. Create and activate virtual environment:
```bash
uv venv
source .venv/bin/activate  # On Windows: .venv\Scripts\activate
```

4. Install dependencies:
```bash
uv pip install -r requirements.txt
```

5. Set up environment variables:
```bash
cp .env.example .env
# Edit .env and add your OpenAI API key
```

## Configuration

### Environment Variables

Create a `.env` file in the project root with:

```
OPENAI_API_KEY=your_openai_api_key_here
```

### Optional Configuration

You can customize various settings in `config.py`:
- Output directory path
- Number of key points to extract
- Article length preferences
- Model parameters

## Usage

Basic usage:
```bash
python city_council_articles.py <youtube-url>
```

Example:
```bash
python city_council_articles.py "https://www.youtube.com/watch?v=VIDEO_ID"
```

### Command Options

```bash
python city_council_articles.py --help
```

Options:
- `--output-dir`: Specify custom output directory (default: `./output`)
- `--points`: Number of key points to extract (default: 5)
- `--no-video`: Skip video download and use existing file
- `--transcript-only`: Only generate transcript, skip article generation

## Output Structure

The tool creates the following output structure:
```
output/
├── videos/
│   └── [video-id]/
│       ├── video.mp4
│       ├── audio.mp3
│       ├── metadata.json
│       └── transcript.txt
└── articles/
    └── [timestamp]/
        ├── article_1.md
        ├── article_2.md
        ├── article_3.md
        └── summary.json
```

Articles are numbered sequentially. Each article includes metadata about the source video and timestamp information.

## Architecture

### Components

1. **Video Downloader (`video_downloader.py`)**
   - Uses yt-dlp to download YouTube videos
   - Handles various video formats and quality settings

2. **Transcriber (`transcriber.py`)**
   - Integrates OpenAI Whisper API (whisper-1 model)
   - Processes audio with automatic chunking for files >25MB
   - Handles long-form content with segment processing

3. **Content Analyzer (`content_analyzer.py`)**
   - Uses GPT-5 with structured outputs
   - Identifies key discussion points (excluding procedural matters)
   - Filters for community relevance
   - Attempts speaker attribution when context is clear

4. **Article Generator (`article_generator.py`)**
   - Creates headlines and article content
   - Formats output as markdown
   - Maintains journalistic standards

### Data Flow

```
YouTube URL → Video Download → Audio Extraction → Transcription → 
Content Analysis → Article Generation → Markdown Files
```

## Development

### Running Tests

```bash
uv run pytest
```

### Code Style

The project uses:
- Black for code formatting
- Ruff for linting
- Type hints throughout

Run formatting:
```bash
uv run black .
uv run ruff check .
```

## Troubleshooting

### Common Issues

1. **API Key Error**: Ensure your OpenAI API key is correctly set in `.env`
2. **Download Failed**: Check YouTube URL is valid and publicly accessible
3. **Transcription Timeout**: Large videos are automatically chunked; the tool will continue past partial failures
4. **Rate Limits**: Implement exponential backoff for API calls

### Debug Mode

Enable verbose logging:
```bash
python city_council_articles.py --debug <youtube-url>
```

## Contributing

1. Fork the repository
2. Create a feature branch
3. Make changes with appropriate tests
4. Submit a pull request

## License

[Specify your license here]

## Acknowledgments

- OpenAI for GPT and Whisper APIs
- yt-dlp community for video downloading capabilities
- Click framework for CLI interface