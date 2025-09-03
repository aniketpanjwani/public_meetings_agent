# City Council Meeting Article Generator

Transform YouTube videos of city council meetings into professional news articles with AI.

## What It Does

This tool automatically:
- Downloads audio from YouTube videos (default) or full videos
- Transcribes speech to text using OpenAI Whisper
- Analyzes content to identify key newsworthy topics
- Generates professional news articles (250-500 words each)
- Saves articles as markdown files ready for publication

## Quick Start

### Prerequisites
- Python 3.11+
- OpenAI API key with access to GPT-5 and Whisper
- UV package manager (recommended) or pip
- ffmpeg (for audio processing)

### Installation

1. Install UV (recommended):
```bash
curl -LsSf https://astral.sh/uv/install.sh | sh
```

2. Clone and setup:
```bash
git clone <repository-url>
cd public_meetings_agent
uv venv
source .venv/bin/activate  # On Windows: .venv\Scripts\activate
uv pip install -r requirements.txt
```

3. Configure:
```bash
cp .env.example .env
# Edit .env and add your OpenAI API key
```

4. Install ffmpeg if not already installed:
```bash
# macOS
brew install ffmpeg

# Ubuntu/Debian
sudo apt update && sudo apt install ffmpeg

# Windows
# Download from https://ffmpeg.org/download.html
```

### Usage

#### Full Pipeline (Recommended)
```bash
# Process a complete meeting video
python city_council_articles.py process "https://www.youtube.com/watch?v=VIDEO_ID"

# With custom settings
python city_council_articles.py process "URL" -p 3  # Only extract 3 key points
python city_council_articles.py process "URL" -o custom_output/  # Custom output directory
```

#### Individual Commands

```bash
# 1. Download audio from YouTube
python city_council_articles.py download "https://www.youtube.com/watch?v=VIDEO_ID"

# 2. Transcribe audio file
python city_council_articles.py transcribe "path/to/audio.mp3"

# 3. Analyze transcript for key points
python city_council_articles.py analyze "path/to/transcript.json" -p 5

# 4. Generate articles from analysis
python city_council_articles.py generate "path/to/analysis.json"
```

#### Resume/Skip Options

```bash
# Skip download if you already have audio
python city_council_articles.py process "dummy_url" --skip-download --video-id ABC123

# Stop after transcription
python city_council_articles.py process "URL" --transcript-only

# Stop after analysis
python city_council_articles.py process "URL" --analyze-only
```

## Commands

- `process` - Run the complete pipeline
- `download` - Download audio/video from YouTube
- `transcribe` - Convert audio to text
- `analyze` - Extract key discussion points
- `generate` - Create articles from analysis

## Options

### Global Options
- `--debug` - Enable debug logging
- `--help` - Show help for any command

### Process Command Options
- `-o, --output-dir PATH` - Output directory (default: `output/`)
- `-p, --points N` - Number of key points to extract (default: 5)
- `--skip-download` - Use existing audio file
- `--transcript-only` - Stop after transcription
- `--analyze-only` - Stop after analysis
- `--video-id ID` - Video ID when using --skip-download

### Download Command Options
- `-o, --output-dir PATH` - Output directory for downloads
- `-v, --video` - Download full video instead of audio only

### Transcribe Command Options
- `--output-format [json|text]` - Output format (default: json)
- `--estimate-cost` - Show cost estimate without transcribing
- `-o, --output-dir PATH` - Output directory for transcript

### Analyze Command Options
- `-p, --points N` - Number of key points (default: from config)
- `-o, --output-dir PATH` - Output directory for analysis
- `--no-save` - Display analysis without saving

### Generate Command Options
- `-o, --output-dir PATH` - Output directory for articles

## Output Structure

```
output/
└── videos/
    └── VIDEO_ID/
        ├── Meeting_Title.mp3              # Downloaded audio
        ├── Meeting_Title.transcript.json   # Full transcript with metadata
        ├── metadata.json                   # Video metadata
        ├── analysis_YYYYMMDD_HHMMSS.json # Key points analysis
        └── articles/                       # Generated articles
            ├── article_01_topic-slug.md
            ├── article_02_topic-slug.md
            ├── article_03_topic-slug.md
            └── articles_metadata.json
```

## Article Format

Each article includes:
- **Headline**: Compelling, newsworthy title
- **Subheadline**: Additional context (optional)
- **Body**: 250-500 words in NYT-style journalism
- **Metadata**: Word count, tags, generation date
- **Attribution**: Source meeting and importance score

## Costs

Estimated costs per meeting:
- **Transcription**: $0.006 per minute (~$0.72 for 2 hours)
- **Analysis**: ~$0.05 per key point (~$0.25 for 5 points)
- **Articles**: ~$0.10 per article (~$0.50 for 5 articles)
- **Total**: ~$1.50-2.00 for a typical 2-hour meeting

## Configuration

Environment variables in `.env`:
- `OPENAI_API_KEY` - Required: Your OpenAI API key
- `OUTPUT_DIR` - Optional: Default output directory
- `DEFAULT_KEY_POINTS` - Optional: Default number of key points (1-10)

## Features

- **Automatic chunking**: Handles audio files >25MB by splitting into chunks
- **Progress tracking**: Visual progress bars for all operations
- **Cost tracking**: Shows estimated costs throughout the pipeline
- **Caching**: Avoids re-downloading or re-transcribing existing files
- **Error recovery**: Resume from any step if interrupted
- **Structured output**: Uses GPT-5's JSON mode for reliable parsing

## Troubleshooting

**ModuleNotFoundError: pydantic_settings**
```bash
uv pip install pydantic-settings
```

**"API key not found"**
- Check `.env` file has `OPENAI_API_KEY=sk-...`
- Ensure no extra quotes or spaces

**"Download failed"**
- Verify YouTube URL is correct and video is public
- Check internet connection
- Try updating yt-dlp: `uv pip install --upgrade yt-dlp`

**Large files taking too long**
- Files >25MB are automatically chunked
- Progress bar shows chunk processing
- Transcription continues even if one chunk fails

**GPT-5 errors**
- Ensure your API key has access to GPT-5
- The tool uses GPT-5 (reasoning model) by default
- No temperature settings needed for GPT-5

## Tips

- **Audio quality**: Works best with clear audio, multiple speakers OK
- **Meeting length**: 2-3 hour meetings work well
- **Key points**: Default 5 points captures main topics; use 3 for shorter meetings
- **Article focus**: Emphasizes decisions, community impact, and policy changes
- **Quotes**: Automatically extracts relevant quotes for each topic

## Support

For issues or questions, please open an issue on GitHub.

## License

MIT License