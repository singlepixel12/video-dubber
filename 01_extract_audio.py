"""Step 01: Extract audio from video using FFmpeg."""

import os

from config import Config
from logger import StepTracker
from models import PipelineContext
from utils.ffmpeg import run_ffmpeg

STEP_NAME = "01_extract_audio"


def run(ctx: PipelineContext, config: Config, tracker: StepTracker) -> None:
    """Extract mono WAV audio from input video."""
    output_path = os.path.join(ctx.work_dir, "01_extracted_audio.wav")

    run_ffmpeg(
        [
            "-i", ctx.input_video,
            "-vn",
            "-acodec", "pcm_s16le",
            "-ar", str(config.audio_sample_rate),
            "-ac", str(config.audio_channels),
            "-y",
            output_path,
        ],
        ffmpeg_path=config.ffmpeg_path,
    )

    ctx.extracted_audio = output_path
