"""Timing alignment calculations for TTS segments."""

from dataclasses import dataclass


@dataclass
class AlignmentResult:
    """Result of alignment calculation."""

    strategy: str  # "pad", "speed_up", "truncate"
    tempo: float = 1.0  # atempo factor (1.0 = no change)
    pad_duration: float = 0.0  # silence to add (seconds)
    truncate_to: float = 0.0  # truncate to this duration (seconds)


def calculate_alignment(
    tts_duration: float,
    original_duration: float,
    max_speedup: float = 1.15,
) -> AlignmentResult:
    """Determine how to align TTS audio to original segment timing.

    - If TTS is shorter or equal → pad with silence
    - If TTS is up to max_speedup longer → speed up with atempo
    - If TTS is more than max_speedup longer → speed up to max + truncate
    """
    if tts_duration <= 0 or original_duration <= 0:
        return AlignmentResult(strategy="pad", pad_duration=0)

    ratio = tts_duration / original_duration

    if ratio <= 1.0:
        # TTS is shorter — pad with silence
        pad = original_duration - tts_duration
        return AlignmentResult(strategy="pad", pad_duration=pad)

    if ratio <= max_speedup:
        # TTS is slightly longer — speed up
        return AlignmentResult(strategy="speed_up", tempo=ratio)

    # TTS is much longer — speed up to max, then truncate
    return AlignmentResult(
        strategy="truncate",
        tempo=max_speedup,
        truncate_to=original_duration,
    )
