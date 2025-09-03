"""Configuration management for the City Council Article Generator."""

import os
from pathlib import Path
from typing import Optional
import logging

from pydantic_settings import BaseSettings, SettingsConfigDict
from pydantic import Field, validator
from dotenv import load_dotenv
from rich.logging import RichHandler


# Load environment variables from .env file
load_dotenv()


class Settings(BaseSettings):
    """Application settings."""
    
    # API Keys
    openai_api_key: str = Field(..., env='OPENAI_API_KEY')
    
    # Directories
    output_dir: Path = Field(default=Path('output'), env='OUTPUT_DIR')
    
    # Processing defaults
    default_key_points: int = Field(default=5, env='DEFAULT_KEY_POINTS', ge=1, le=10)
    
    # Model settings
    whisper_model: str = Field(default='whisper-1', env='WHISPER_MODEL')
    gpt_model: str = Field(default='gpt-5', env='GPT_MODEL')
    gpt_temperature_analysis: float = Field(default=0.3, env='GPT_TEMP_ANALYSIS', ge=0, le=2)
    gpt_temperature_creative: float = Field(default=0.7, env='GPT_TEMP_CREATIVE', ge=0, le=2)
    
    # Video settings
    max_video_quality: str = Field(default='720p', env='MAX_VIDEO_QUALITY')
    
    # Cost settings
    whisper_cost_per_minute: float = Field(default=0.006, env='WHISPER_COST_PER_MINUTE')
    
    # Debug
    debug: bool = Field(default=False, env='DEBUG')
    
    model_config = SettingsConfigDict(
        env_file='.env',
        env_file_encoding='utf-8',
        case_sensitive=False
    )
    
    @validator('output_dir', pre=True)
    def parse_path(cls, v):
        """Convert string paths to Path objects."""
        if isinstance(v, str):
            return Path(v)
        return v
    
    @validator('openai_api_key')
    def validate_api_key(cls, v):
        """Ensure API key is not empty."""
        if not v or v == 'your_openai_api_key_here':
            raise ValueError(
                "OpenAI API key not configured. "
                "Please set OPENAI_API_KEY in your .env file"
            )
        return v
    
    def setup_directories(self):
        """Create necessary directories."""
        self.output_dir.mkdir(parents=True, exist_ok=True)
        (self.output_dir / 'videos').mkdir(exist_ok=True)
        (self.output_dir / 'articles').mkdir(exist_ok=True)
        (self.output_dir / 'analysis').mkdir(exist_ok=True)


# Global settings instance
_settings: Optional[Settings] = None


def get_settings() -> Settings:
    """Get or create settings instance."""
    global _settings
    if _settings is None:
        _settings = Settings()
        _settings.setup_directories()
    return _settings


def setup_logging(debug: bool = False) -> None:
    """Configure logging with Rich handler."""
    level = logging.DEBUG if debug else logging.INFO
    
    logging.basicConfig(
        level=level,
        format="%(message)s",
        datefmt="[%X]",
        handlers=[RichHandler(rich_tracebacks=True)]
    )
    
    # Set specific loggers
    logging.getLogger('yt_dlp').setLevel(logging.WARNING)
    logging.getLogger('urllib3').setLevel(logging.WARNING)
    logging.getLogger('httpx').setLevel(logging.WARNING)


def validate_environment() -> bool:
    """Validate that the environment is properly configured."""
    try:
        settings = get_settings()
        return True
    except Exception as e:
        logging.error(f"Environment validation failed: {e}")
        return False