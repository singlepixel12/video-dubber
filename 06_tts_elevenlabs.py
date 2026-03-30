"""Step 06: Generate TTS audio per segment using ElevenLabs."""

import os

from elevenlabs import ElevenLabs

from config import Config
from logger import StepTracker, get_logger
from models import PipelineContext
from utils.audio import get_wav_duration
from utils.costing import estimate_elevenlabs_cost
from utils.ffmpeg import run_ffmpeg

STEP_NAME = "06_tts"

log = get_logger()


def run(ctx: PipelineContext, config: Config, tracker: StepTracker) -> None:
    """Generate TTS MP3 for each segment, convert to WAV, measure duration."""
    if not ctx.segments:
        log.warning("No segments for TTS!")
        return

    client = ElevenLabs(api_key=config.elevenlabs_api_key)

    total_chars = 0
    for seg in ctx.segments:
        if not seg.translated_text:
            log.warning(f"Segment {seg.index}: no translated text, skipping TTS")
            continue

        mp3_path = os.path.join(ctx.work_dir, f"06_tts_{seg.index:03d}.mp3")
        wav_path = os.path.join(ctx.work_dir, f"06_tts_{seg.index:03d}.wav")

        total_chars += len(seg.translated_text)

        # Generate TTS audio
        log.info(f"  Segment {seg.index}: generating TTS ({len(seg.translated_text)} chars)...")
        audio_generator = client.text_to_speech.convert(
            voice_id=seg.voice_id,
            text=seg.translated_text,
            model_id="eleven_multilingual_v2",
        )

        # Write MP3
        with open(mp3_path, "wb") as f:
            for chunk in audio_generator:
                f.write(chunk)

        # Convert MP3 to WAV (matching pipeline audio format)
        run_ffmpeg(
            [
                "-i", mp3_path,
                "-acodec", "pcm_s16le",
                "-ar", str(config.audio_sample_rate),
                "-ac", str(config.audio_channels),
                "-y",
                wav_path,
            ],
            ffmpeg_path=config.ffmpeg_path,
        )

        # Measure TTS duration
        seg.tts_audio_path = wav_path
        seg.tts_duration = get_wav_duration(wav_path)
        log.info(
            f"  Segment {seg.index}: TTS={seg.tts_duration:.2f}s "
            f"(original={seg.original_duration:.2f}s)"
        )

    log.info(f"Generated TTS for {len(ctx.segments)} segments ({total_chars} chars)")

    # Cost tracking
    cost = estimate_elevenlabs_cost(total_chars)
    tracker.add_cost(cost)
