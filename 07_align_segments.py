"""Step 07: Align TTS audio timing to match original segment duration."""

import os

from config import Config
from logger import StepTracker, get_logger
from models import PipelineContext
from utils.audio import get_wav_duration, validate_audio_file
from utils.ffmpeg import run_ffmpeg
from utils.timing import calculate_alignment

STEP_NAME = "07_align_segments"

log = get_logger()


def run(ctx: PipelineContext, config: Config, tracker: StepTracker) -> None:
    """Align each TTS segment to match original timing using pad/speed/truncate."""
    for seg in ctx.segments:
        if not seg.tts_audio_path:
            continue

        validate_audio_file(seg.tts_audio_path)
        aligned_path = os.path.join(ctx.work_dir, f"07_aligned_{seg.index:03d}.wav")

        alignment = calculate_alignment(
            tts_duration=seg.tts_duration,
            original_duration=seg.original_duration,
            max_speedup=config.max_speedup,
        )

        log.info(
            f"  Segment {seg.index}: strategy={alignment.strategy} "
            f"(TTS={seg.tts_duration:.2f}s → target={seg.original_duration:.2f}s)"
        )

        if alignment.strategy == "pad":
            # Pad with silence to match original duration
            total_samples = int(seg.original_duration * config.audio_sample_rate)
            run_ffmpeg(
                [
                    "-i", seg.tts_audio_path,
                    "-af", f"apad=whole_dur={seg.original_duration}",
                    "-ar", str(config.audio_sample_rate),
                    "-ac", str(config.audio_channels),
                    "-y",
                    aligned_path,
                ],
                ffmpeg_path=config.ffmpeg_path,
            )

        elif alignment.strategy == "speed_up":
            # Speed up audio with atempo
            run_ffmpeg(
                [
                    "-i", seg.tts_audio_path,
                    "-af", f"atempo={alignment.tempo:.4f}",
                    "-ar", str(config.audio_sample_rate),
                    "-ac", str(config.audio_channels),
                    "-y",
                    aligned_path,
                ],
                ffmpeg_path=config.ffmpeg_path,
            )

        elif alignment.strategy == "truncate":
            # Speed up to max, then truncate to original duration
            run_ffmpeg(
                [
                    "-i", seg.tts_audio_path,
                    "-af", f"atempo={alignment.tempo:.4f}",
                    "-t", f"{alignment.truncate_to:.3f}",
                    "-ar", str(config.audio_sample_rate),
                    "-ac", str(config.audio_channels),
                    "-y",
                    aligned_path,
                ],
                ffmpeg_path=config.ffmpeg_path,
            )
            log.warning(
                f"  Segment {seg.index}: truncated to {seg.original_duration:.2f}s "
                f"(TTS was {seg.tts_duration:.2f}s)"
            )

        seg.aligned_audio_path = aligned_path
        seg.aligned_duration = get_wav_duration(aligned_path)
