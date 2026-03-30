"""Tests for utils/ffmpeg.py — run_ffmpeg and get_duration with real FFmpeg."""

import pytest

from utils.ffmpeg import get_duration, run_ffmpeg


class TestRunFfmpeg:
    def test_success(self, sample_wav, tmp_path, ffmpeg_path):
        output = str(tmp_path / "output.wav")
        result = run_ffmpeg(
            ["-i", sample_wav, "-y", output],
            ffmpeg_path=ffmpeg_path,
        )
        assert result.returncode == 0

    def test_failure_raises(self, ffmpeg_path):
        with pytest.raises(RuntimeError, match="ffmpeg failed"):
            run_ffmpeg(
                ["-i", "nonexistent_file.wav", "-y", "out.wav"],
                ffmpeg_path=ffmpeg_path,
            )

    def test_returns_completed_process(self, sample_wav, tmp_path, ffmpeg_path):
        import subprocess
        output = str(tmp_path / "output.wav")
        result = run_ffmpeg(
            ["-i", sample_wav, "-y", output],
            ffmpeg_path=ffmpeg_path,
        )
        assert isinstance(result, subprocess.CompletedProcess)

    def test_output_file_created(self, sample_wav, tmp_path, ffmpeg_path):
        import os
        output = str(tmp_path / "converted.wav")
        run_ffmpeg(
            ["-i", sample_wav, "-ar", "22050", "-y", output],
            ffmpeg_path=ffmpeg_path,
        )
        assert os.path.isfile(output)
        assert os.path.getsize(output) > 0


class TestGetDuration:
    def test_wav_duration(self, sample_wav, ffprobe_path):
        duration = get_duration(sample_wav, ffprobe_path=ffprobe_path)
        assert 0.9 <= duration <= 1.1  # ~1 second

    def test_mp4_duration(self, sample_mp4, ffprobe_path):
        duration = get_duration(sample_mp4, ffprobe_path=ffprobe_path)
        assert 0.8 <= duration <= 1.3  # ~1 second

    def test_short_wav_duration(self, sample_short_wav, ffprobe_path):
        duration = get_duration(sample_short_wav, ffprobe_path=ffprobe_path)
        assert 0.4 <= duration <= 0.6  # ~0.5 seconds

    def test_nonexistent_file_raises(self, ffprobe_path):
        with pytest.raises(RuntimeError):
            get_duration("nonexistent.wav", ffprobe_path=ffprobe_path)
