"""Step 09: Mix dubbed audio with background audio."""

import os

from config import Config
from logger import StepTracker, get_logger
from models import PipelineContext
from utils.audio import validate_audio_file
from utils.ffmpeg import run_ffmpeg

STEP_NAME = "09_mix_audio"

log = get_logger()


def run(ctx: PipelineContext, config: Config, tracker: StepTracker) -> None:
    """Mix stitched TTS audio with background audio (reduced volume)."""
    validate_audio_file(ctx.stitched_audio)
    validate_audio_file(ctx.background_audio)

    output_path = os.path.join(ctx.work_dir, "09_mixed_audio.wav")

    # Mix: background at reduced volume + dubbed audio at full volume
    run_ffmpeg(
        [
            "-i", ctx.stitched_audio,
            "-i", ctx.background_audio,
            "-filter_complex",
            f"[1]volume={config.background_volume}[bg];"
            f"[0][bg]amix=inputs=2:duration=first:dropout_transition=0",
            "-acodec", "pcm_s16le",
            "-ar", str(config.audio_sample_rate),
            "-ac", str(config.audio_channels),
            "-y",
            output_path,
        ],
        ffmpeg_path=config.ffmpeg_path,
    )

    ctx.mixed_audio = output_path
    log.info("Mixed dubbed audio with background")
