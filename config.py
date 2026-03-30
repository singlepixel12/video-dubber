"""Configuration: .env loading, API keys, FFmpeg discovery, tunable params."""

import os
import shutil
from dataclasses import dataclass

from dotenv import load_dotenv


@dataclass
class Config:
    """All configuration for the pipeline."""

    # API keys
    lalal_license_key: str = ""
    deepgram_api_key: str = ""
    deepl_api_key: str = ""
    elevenlabs_api_key: str = ""

    # FFmpeg paths
    ffmpeg_path: str = "ffmpeg"
    ffprobe_path: str = "ffprobe"

    # Audio extraction
    audio_sample_rate: int = 44100
    audio_channels: int = 1

    # LALAL.AI
    lalal_api_base: str = "https://www.lalal.ai/api"
    lalal_poll_interval: int = 5  # seconds
    lalal_filter_type: int = 2  # 2 = vocal and instrumental

    # Deepgram
    deepgram_model: str = "nova-3"

    # TTS voices (ElevenLabs voice IDs)
    male_voice_id: str = "pNInz6obpgDQGcFmaJgB"  # Adam
    female_voice_id: str = "EXAVITQu4vr4xnSDxMaL"  # Sarah

    # Alignment
    max_speedup: float = 1.15
    alignment_tolerance_ms: float = 500.0

    # Mixing
    background_volume: float = 0.35

    # Retry
    max_retries: int = 3
    retry_base_delay: float = 1.0


def load_config() -> Config:
    """Load configuration from .env and environment variables."""
    load_dotenv()

    config = Config(
        lalal_license_key=os.getenv("LALAL_LICENSE_KEY", ""),
        deepgram_api_key=os.getenv("DEEPGRAM_API_KEY", ""),
        deepl_api_key=os.getenv("DEEPL_API_KEY", ""),
        elevenlabs_api_key=os.getenv("ELEVENLABS_API_KEY", ""),
    )

    # FFmpeg discovery: env var override → system PATH
    ffmpeg_env = os.getenv("FFMPEG_PATH", "")
    if ffmpeg_env:
        config.ffmpeg_path = ffmpeg_env
        # Derive ffprobe path from same directory
        ffmpeg_dir = os.path.dirname(ffmpeg_env)
        if ffmpeg_dir:
            config.ffprobe_path = os.path.join(ffmpeg_dir, "ffprobe")
        else:
            config.ffprobe_path = "ffprobe"
    else:
        ffmpeg_found = shutil.which("ffmpeg")
        if ffmpeg_found:
            config.ffmpeg_path = ffmpeg_found
        ffprobe_found = shutil.which("ffprobe")
        if ffprobe_found:
            config.ffprobe_path = ffprobe_found

    return config


def validate_config(config: Config, steps: list[str] | None = None) -> list[str]:
    """Validate config, returning list of errors. Optionally validate only for specific steps."""
    errors = []

    # Always need FFmpeg
    if not shutil.which(config.ffmpeg_path) and not os.path.isfile(config.ffmpeg_path):
        errors.append(f"FFmpeg not found at '{config.ffmpeg_path}'. Install: winget install ffmpeg")
    if not shutil.which(config.ffprobe_path) and not os.path.isfile(config.ffprobe_path):
        errors.append(f"FFprobe not found at '{config.ffprobe_path}'. Install: winget install ffmpeg")

    # API key validation based on which steps will run
    if steps is None or "02_separate_audio" in steps:
        if not config.lalal_license_key:
            errors.append("LALAL_LICENSE_KEY not set. Sign up: https://www.lalal.ai/")
    if steps is None or "03_transcribe" in steps:
        if not config.deepgram_api_key:
            errors.append("DEEPGRAM_API_KEY not set. Sign up: https://console.deepgram.com/signup")
    if steps is None or "05_translate" in steps:
        if not config.deepl_api_key:
            errors.append("DEEPL_API_KEY not set. Sign up: https://www.deepl.com/pro#developer")
    if steps is None or "06_tts" in steps:
        if not config.elevenlabs_api_key:
            errors.append("ELEVENLABS_API_KEY not set. Sign up: https://elevenlabs.io/")

    return errors
