"""Step 08: Stitch all aligned segments into a single timeline."""

import os

from config import Config
from logger import StepTracker, get_logger
from models import PipelineContext
from utils.audio import validate_audio_file
from utils.ffmpeg import get_duration, run_ffmpeg

STEP_NAME = "08_stitch_audio"

log = get_logger()


def run(ctx: PipelineContext, config: Config, tracker: StepTracker) -> None:
    """Place aligned segments on a timeline using adelay + amix over a silent base."""
    output_path = os.path.join(ctx.work_dir, "08_stitched_audio.wav")

    # Get total duration from original video for the base track
    total_duration = get_duration(ctx.input_video, config.ffprobe_path)

    # Collect segments that have aligned audio
    active_segments = [s for s in ctx.segments if s.aligned_audio_path]
    if not active_segments:
        log.warning("No aligned segments to stitch!")
        # Create a silent track
        run_ffmpeg(
            [
                "-f", "lavfi",
                "-i", f"anullsrc=r={config.audio_sample_rate}:cl=mono",
                "-t", str(total_duration),
                "-acodec", "pcm_s16le",
                "-y",
                output_path,
            ],
            ffmpeg_path=config.ffmpeg_path,
        )
        ctx.stitched_audio = output_path
        return

    # Build ffmpeg filter graph:
    # - Input 0: silent base track (full duration)
    # - Inputs 1..N: each aligned segment with adelay to position it
    inputs = [
        "-f", "lavfi",
        "-i", f"anullsrc=r={config.audio_sample_rate}:cl=mono",
    ]
    for seg in active_segments:
        validate_audio_file(seg.aligned_audio_path)
        inputs.extend(["-i", seg.aligned_audio_path])

    # Build filter: delay each segment to its start time, then mix all
    filter_parts = ["[0]atrim=0:{dur},aformat=sample_rates={sr}[base]".format(
        dur=total_duration, sr=config.audio_sample_rate
    )]

    mix_inputs = "[base]"
    for i, seg in enumerate(active_segments):
        delay_ms = int(seg.start * 1000)
        label = f"s{i}"
        filter_parts.append(f"[{i + 1}]adelay={delay_ms}|{delay_ms}[{label}]")
        mix_inputs += f"[{label}]"

    n_inputs = len(active_segments) + 1  # base + segments
    filter_parts.append(
        f"{mix_inputs}amix=inputs={n_inputs}:duration=first:dropout_transition=0"
    )

    filter_graph = ";".join(filter_parts)

    run_ffmpeg(
        inputs + [
            "-filter_complex", filter_graph,
            "-acodec", "pcm_s16le",
            "-ar", str(config.audio_sample_rate),
            "-ac", str(config.audio_channels),
            "-y",
            output_path,
        ],
        ffmpeg_path=config.ffmpeg_path,
    )

    ctx.stitched_audio = output_path
    log.info(f"Stitched {len(active_segments)} segments into timeline ({total_duration:.1f}s)")
