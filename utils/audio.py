"""Audio utility functions using Python's built-in wave module."""

import os
import wave


def get_wav_duration(file_path: str) -> float:
    """Get duration of a WAV file in seconds."""
    with wave.open(file_path, "rb") as wf:
        frames = wf.getnframes()
        rate = wf.getframerate()
        return frames / rate


def validate_audio_file(file_path: str) -> None:
    """Validate that an audio file exists and is non-empty."""
    if not os.path.isfile(file_path):
        raise FileNotFoundError(f"Audio file not found: {file_path}")
    if os.path.getsize(file_path) == 0:
        raise ValueError(f"Audio file is empty: {file_path}")
