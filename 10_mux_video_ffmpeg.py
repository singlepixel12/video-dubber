"""Step 10: Mux mixed audio back into the original video."""

import os
from pathlib import Path

from config import Config
from logger import StepTracker, get_logger
from models import PipelineContext
from utils.audio import validate_audio_file
from utils.ffmpeg import run_ffmpeg

STEP_NAME = "10_mux_video"

log = get_logger()


def run(ctx: PipelineContext, config: Config, tracker: StepTracker) -> None:
    """Replace video audio with dubbed mix. No video re-encoding."""
    validate_audio_file(ctx.mixed_audio)

    # Output to output/ directory with _dubbed suffix
    input_name = Path(ctx.input_video).stem
    output_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), "output")
    os.makedirs(output_dir, exist_ok=True)
    output_path = os.path.join(output_dir, f"{input_name}_dubbed.mp4")

    run_ffmpeg(
        [
            "-i", ctx.input_video,
            "-i", ctx.mixed_audio,
            "-c:v", "copy",
            "-map", "0:v:0",
            "-map", "1:a:0",
            "-y",
            output_path,
        ],
        ffmpeg_path=config.ffmpeg_path,
    )

    ctx.output_video = output_path
    log.info(f"Output: {output_path}")
