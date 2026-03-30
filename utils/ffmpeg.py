"""FFmpeg/FFprobe subprocess wrappers."""

import json
import subprocess

from logger import get_logger

log = get_logger()


def run_ffmpeg(args: list[str], ffmpeg_path: str = "ffmpeg") -> subprocess.CompletedProcess:
    """Run an ffmpeg command. Raises on non-zero exit."""
    cmd = [ffmpeg_path] + args
    log.info(f"ffmpeg: {' '.join(cmd)}")
    result = subprocess.run(
        cmd,
        capture_output=True,
        text=True,
        stdin=subprocess.DEVNULL,
    )
    if result.returncode != 0:
        raise RuntimeError(f"ffmpeg failed (exit {result.returncode}):\n{result.stderr}")
    return result


def get_duration(file_path: str, ffprobe_path: str = "ffprobe") -> float:
    """Get duration of an audio/video file in seconds using ffprobe."""
    cmd = [
        ffprobe_path,
        "-v", "error",
        "-show_entries", "format=duration",
        "-of", "json",
        file_path,
    ]
    result = subprocess.run(cmd, capture_output=True, text=True, stdin=subprocess.DEVNULL)
    if result.returncode != 0:
        raise RuntimeError(f"ffprobe failed: {result.stderr}")
    data = json.loads(result.stdout)
    return float(data["format"]["duration"])
