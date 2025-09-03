# City Council Meeting Article Generator

Transform YouTube videos of city council meetings into professional news articles with AI.

## What It Does

This tool automatically:
- Downloads city council meeting videos from YouTube
- Transcribes the audio to text
- Identifies key discussion points that matter to the community
- Generates professional news articles (250-500 words each)
- Saves articles as markdown files ready for publication

## Quick Start

### Prerequisites
- Python 3.11+
- OpenAI API key
- UV package manager

### Installation

1. Install UV:
```bash
curl -LsSf https://astral.sh/uv/install.sh | sh
```

2. Clone and setup:
```bash
git clone <repository-url>
cd public_meetings_agent
uv venv
source .venv/bin/activate
uv pip install -r requirements.txt
```

3. Configure:
```bash
cp .env.example .env
# Add your OpenAI API key to .env
```

### Usage

```bash
python city_council_articles.py "https://www.youtube.com/watch?v=VIDEO_ID"
```

The tool will:
1. Download the video
2. Extract and transcribe audio
3. Analyze content for newsworthy topics
4. Generate individual articles for each major topic
5. Save articles to `output/articles/`

### Example Output

Each article includes:
- Professional headline
- 250-500 word article body
- Relevant quotes from the meeting
- Clear, journalistic writing style

Articles are saved as numbered markdown files (article_1.md, article_2.md, etc.)

## Options

- `--output-dir PATH` - Custom output directory
- `--points N` - Number of topics to extract (default: 5)
- `--no-video` - Use existing downloaded video
- `--transcript-only` - Only transcribe, skip article generation
- `--debug` - Enable detailed logging

## Output Structure

```
output/
├── videos/           # Downloaded videos and transcripts
└── articles/         # Generated articles
    └── [timestamp]/
        ├── article_1.md
        ├── article_2.md
        └── summary.json
```

## Costs

- Transcription: ~$0.006 per minute of audio
- Analysis & Generation: Varies by transcript length
- Typical 2-hour meeting: ~$2-5 total

## Tips

- Works best with clear audio recordings
- Longer meetings may take 5-10 minutes to process
- Articles focus on community impact, not procedural matters
- Each topic becomes its own article

## Troubleshooting

**"API key not found"**: Check your .env file has `OPENAI_API_KEY=your_key_here`

**"Download failed"**: Ensure the YouTube URL is correct and video is public

**Large files**: Audio over 25MB is automatically split for processing

## Support

For issues or questions, please open an issue on GitHub.

## License

[Your license here]