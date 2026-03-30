"""Shared test fixtures for the dubbing pipeline test suite."""

import os
import shutil
import subprocess
import sys

import pytest

# Add project root to Python path so step modules are importable
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from config import Config
from models import PipelineContext, Segment


def _find_ffmpeg_bin():
    """Search for FFmpeg binary, including winget install locations."""
    env = os.getenv("FFMPEG_PATH", "")
    if env and (shutil.which(env) or os.path.isfile(env)):
        return env
    found = shutil.which("ffmpeg")
    if found:
        return found
    # Check common winget install location on Windows
    import glob
    patterns = [
        os.path.expandvars(r"%LOCALAPPDATA%/Microsoft/WinGet/Packages/Gyan.FFmpeg*/ffmpeg*/bin/ffmpeg.exe"),
    ]
    for pat in patterns:
        matches = glob.glob(pat)
        if matches:
            return matches[0]
    return "ffmpeg"


def _ffmpeg_path():
    """Find real ffmpeg for fixture generation."""
    return _find_ffmpeg_bin()


def _ffprobe_path():
    """Find real ffprobe."""
    ff = _find_ffmpeg_bin()
    d = os.path.dirname(ff)
    if d:
        probe = os.path.join(d, "ffprobe.exe" if sys.platform == "win32" else "ffprobe")
        if os.path.isfile(probe):
            return probe
        probe = os.path.join(d, "ffprobe")
        if os.path.isfile(probe):
            return probe
    found = shutil.which("ffprobe")
    return found or "ffprobe"


def _run_ffmpeg_fixture(args, path):
    """Run FFmpeg to generate a fixture file."""
    result = subprocess.run(
        [_ffmpeg_path()] + args + ["-y", path],
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        stdin=subprocess.DEVNULL,
    )
    if result.returncode != 0:
        raise RuntimeError(f"Fixture generation failed: {result.stderr.decode()}")


@pytest.fixture(scope="session")
def ffmpeg_path():
    return _ffmpeg_path()


@pytest.fixture(scope="session")
def ffprobe_path():
    return _ffprobe_path()


@pytest.fixture
def work_dir(tmp_path):
    """Temporary work directory (per-test)."""
    d = tmp_path / "work"
    d.mkdir()
    return str(d)


# Session-scoped audio/video fixtures — generated once, shared across all tests.
# Uses tmp_path_factory instead of tmp_path for session scope.

@pytest.fixture(scope="session")
def sample_wav(tmp_path_factory):
    """Generate a 1-second mono sine WAV at 44100Hz via FFmpeg lavfi."""
    path = str(tmp_path_factory.mktemp("fixtures") / "test_1s.wav")
    _run_ffmpeg_fixture(
        ["-f", "lavfi", "-i", "sine=frequency=440:duration=1",
         "-ar", "44100", "-ac", "1", "-acodec", "pcm_s16le"],
        path,
    )
    return path


@pytest.fixture(scope="session")
def sample_short_wav(tmp_path_factory):
    """Generate a 0.5-second mono sine WAV."""
    path = str(tmp_path_factory.mktemp("fixtures") / "test_0.5s.wav")
    _run_ffmpeg_fixture(
        ["-f", "lavfi", "-i", "sine=frequency=440:duration=0.5",
         "-ar", "44100", "-ac", "1", "-acodec", "pcm_s16le"],
        path,
    )
    return path


@pytest.fixture(scope="session")
def sample_long_wav(tmp_path_factory):
    """Generate a 2-second mono sine WAV."""
    path = str(tmp_path_factory.mktemp("fixtures") / "test_2s.wav")
    _run_ffmpeg_fixture(
        ["-f", "lavfi", "-i", "sine=frequency=440:duration=2",
         "-ar", "44100", "-ac", "1", "-acodec", "pcm_s16le"],
        path,
    )
    return path


@pytest.fixture(scope="session")
def sample_mp4(tmp_path_factory):
    """Generate a 1-second MP4 with color bars video + sine audio."""
    path = str(tmp_path_factory.mktemp("fixtures") / "test_1s.mp4")
    _run_ffmpeg_fixture(
        ["-f", "lavfi", "-i", "smptebars=duration=1:size=320x240:rate=30",
         "-f", "lavfi", "-i", "sine=frequency=440:duration=1",
         "-ar", "44100", "-ac", "1",
         "-c:v", "libx264", "-preset", "ultrafast", "-pix_fmt", "yuv420p",
         "-c:a", "aac", "-shortest"],
        path,
    )
    return path


@pytest.fixture(scope="session")
def mock_config():
    """Config with test API keys and real ffmpeg paths."""
    return Config(
        lalal_license_key="test-lalal-key",
        deepgram_api_key="test-deepgram-key",
        deepl_api_key="test-deepl-key",
        elevenlabs_api_key="test-elevenlabs-key",
        ffmpeg_path=_ffmpeg_path(),
        ffprobe_path=_ffprobe_path(),
    )


@pytest.fixture
def sample_segments():
    """Three sample Segment objects with timing/text/speaker info."""
    return [
        Segment(
            index=0,
            start=0.0,
            end=1.0,
            speaker="speaker_0",
            original_text="안녕하세요",
            translated_text="Hello",
            gender="female",
            voice_id="EXAVITQu4vr4xnSDxMaL",
        ),
        Segment(
            index=1,
            start=1.5,
            end=3.0,
            speaker="speaker_1",
            original_text="반갑습니다",
            translated_text="Nice to meet you",
            gender="male",
            voice_id="pNInz6obpgDQGcFmaJgB",
        ),
        Segment(
            index=2,
            start=3.5,
            end=5.0,
            speaker="speaker_0",
            original_text="감사합니다",
            translated_text="Thank you",
            gender="female",
            voice_id="EXAVITQu4vr4xnSDxMaL",
        ),
    ]


@pytest.fixture
def sample_context(work_dir, sample_mp4, sample_segments):
    """PipelineContext wired to fixtures."""
    return PipelineContext(
        input_video=sample_mp4,
        source_language="ko",
        work_dir=work_dir,
        segments=sample_segments,
    )
