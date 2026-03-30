"""Tests for 09_mix_audio_ffmpeg.py — mix audio with real FFmpeg."""

import importlib
import os

import pytest

from logger import StepTracker
from models import PipelineContext
from utils.ffmpeg import get_duration

step_09 = importlib.import_module("09_mix_audio_ffmpeg")


class TestMixAudio:
    def test_mixes_two_wavs(self, sample_wav, sample_short_wav, work_dir, mock_config, ffprobe_path):
        ctx = PipelineContext(
            work_dir=work_dir,
            stitched_audio=sample_wav,
            background_audio=sample_short_wav,
        )
        tracker = StepTracker("09_mix_audio")

        with tracker:
            step_09.run(ctx, mock_config, tracker)

        assert ctx.mixed_audio != ""
        assert os.path.isfile(ctx.mixed_audio)

        dur = get_duration(ctx.mixed_audio, ffprobe_path)
        assert dur > 0

    def test_output_path(self, sample_wav, work_dir, mock_config):
        ctx = PipelineContext(
            work_dir=work_dir,
            stitched_audio=sample_wav,
            background_audio=sample_wav,
        )
        tracker = StepTracker("09_mix_audio")

        with tracker:
            step_09.run(ctx, mock_config, tracker)

        assert "09_mixed_audio.wav" in ctx.mixed_audio
        assert ctx.mixed_audio.startswith(work_dir)

    def test_missing_stitched_raises(self, sample_wav, work_dir, mock_config):
        ctx = PipelineContext(
            work_dir=work_dir,
            stitched_audio="/nonexistent/stitched.wav",
            background_audio=sample_wav,
        )
        tracker = StepTracker("09_mix_audio")

        with pytest.raises(FileNotFoundError):
            with tracker:
                step_09.run(ctx, mock_config, tracker)

    def test_missing_background_raises(self, sample_wav, work_dir, mock_config):
        ctx = PipelineContext(
            work_dir=work_dir,
            stitched_audio=sample_wav,
            background_audio="/nonexistent/bg.wav",
        )
        tracker = StepTracker("09_mix_audio")

        with pytest.raises(FileNotFoundError):
            with tracker:
                step_09.run(ctx, mock_config, tracker)

    def test_no_cost(self, sample_wav, work_dir, mock_config):
        ctx = PipelineContext(
            work_dir=work_dir,
            stitched_audio=sample_wav,
            background_audio=sample_wav,
        )
        tracker = StepTracker("09_mix_audio")

        with tracker:
            step_09.run(ctx, mock_config, tracker)

        assert tracker.cost == 0.0

    def test_output_duration_matches_first_input(self, sample_wav, sample_long_wav, work_dir, mock_config, ffprobe_path):
        """amix duration=first means output matches first input's duration."""
        ctx = PipelineContext(
            work_dir=work_dir,
            stitched_audio=sample_wav,         # 1s
            background_audio=sample_long_wav,  # 2s
        )
        tracker = StepTracker("09_mix_audio")

        with tracker:
            step_09.run(ctx, mock_config, tracker)

        dur = get_duration(ctx.mixed_audio, ffprobe_path)
        # Output should be ~1s (first input duration)
        assert 0.8 <= dur <= 1.2
