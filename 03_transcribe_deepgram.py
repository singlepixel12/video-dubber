"""Step 03: Transcribe vocals with timestamps and speaker diarization using Deepgram."""

import os

from deepgram import DeepgramClient, FileSource, PrerecordedOptions

from config import Config
from logger import StepTracker, get_logger
from models import PipelineContext, Segment
from utils.audio import validate_audio_file
from utils.costing import estimate_deepgram_cost
from utils.ffmpeg import get_duration

STEP_NAME = "03_transcribe"

log = get_logger()

# Map source language codes to Deepgram language codes
LANGUAGE_MAP = {
    "ko": "ko",
    "zh": "zh",
    "ja": "ja",
    "auto": None,  # Let Deepgram auto-detect
}


def run(ctx: PipelineContext, config: Config, tracker: StepTracker) -> None:
    """Transcribe vocals and create Segment objects with timing and speaker info."""
    validate_audio_file(ctx.vocals_audio)

    dg_client = DeepgramClient(config.deepgram_api_key)

    with open(ctx.vocals_audio, "rb") as f:
        audio_data = f.read()

    source = FileSource(buffer=audio_data, mimetype="audio/wav")

    options = PrerecordedOptions(
        model=config.deepgram_model,
        diarize=True,
        utterances=True,
        punctuate=True,
    )

    # Set language if specified
    dg_lang = LANGUAGE_MAP.get(ctx.source_language)
    if dg_lang:
        options.language = dg_lang
    else:
        options.detect_language = True

    log.info(f"Transcribing with Deepgram (model={config.deepgram_model})...")
    response = dg_client.listen.rest.v("1").transcribe_file(source, options)

    # Parse utterances into segments
    utterances = response.results.utterances
    if not utterances:
        log.warning("No utterances found in transcription!")
        ctx.segments = []
        return

    segments = []
    for i, utt in enumerate(utterances):
        seg = Segment(
            index=i,
            start=utt.start,
            end=utt.end,
            speaker=f"speaker_{utt.speaker}" if hasattr(utt, "speaker") else f"speaker_{i % 2}",
            original_text=utt.transcript,
        )
        segments.append(seg)

    ctx.segments = segments
    log.info(f"Found {len(segments)} segments from {len(set(s.speaker for s in segments))} speakers")

    # Cost tracking
    duration = get_duration(ctx.vocals_audio, config.ffprobe_path)
    cost = estimate_deepgram_cost(duration)
    tracker.add_cost(cost)
