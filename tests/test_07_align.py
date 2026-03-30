"""Tests for 07_align_segments.py — alignment with real FFmpeg."""

import importlib
import os

import pytest

from logger import StepTracker
from models import PipelineContext, Segment
from utils.audio import get_wav_duration

step_07 = importlib.import_module("07_align_segments")


class TestAlignSegments:
    def test_pad_strategy(self, sample_short_wav, work_dir, mock_config):
        """0.5s TTS against 1.0s original → pad with silence."""
        segments = [
            Segment(
                index=0, start=0.0, end=1.0,
                tts_audio_path=sample_short_wav,
                tts_duration=get_wav_duration(sample_short_wav),
            ),
        ]
        ctx = PipelineContext(work_dir=work_dir, segments=segments)
        tracker = StepTracker("07_align_segments")

        with tracker:
            step_07.run(ctx, mock_config, tracker)

        aligned_dur = ctx.segments[0].aligned_duration
        assert aligned_dur == pytest.approx(1.0, abs=0.1)
        assert os.path.isfile(ctx.segments[0].aligned_audio_path)

    def test_speed_up_strategy(self, sample_wav, work_dir, mock_config):
        """1.0s TTS against 0.9s original (ratio ~1.11) → speed up."""
        segments = [
            Segment(
                index=0, start=0.0, end=0.9,
                tts_audio_path=sample_wav,
                tts_duration=get_wav_duration(sample_wav),
            ),
        ]
        ctx = PipelineContext(work_dir=work_dir, segments=segments)
        tracker = StepTracker("07_align_segments")

        with tracker:
            step_07.run(ctx, mock_config, tracker)

        aligned_dur = ctx.segments[0].aligned_duration
        # Should be close to 0.9s after speedup
        assert aligned_dur < 1.0
        assert os.path.isfile(ctx.segments[0].aligned_audio_path)

    def test_truncate_strategy(self, sample_long_wav, work_dir, mock_config):
        """2.0s TTS against 1.0s original (ratio 2.0) → truncate."""
        segments = [
            Segment(
                index=0, start=0.0, end=1.0,
                tts_audio_path=sample_long_wav,
                tts_duration=get_wav_duration(sample_long_wav),
            ),
        ]
        ctx = PipelineContext(work_dir=work_dir, segments=segments)
        tracker = StepTracker("07_align_segments")

        with tracker:
            step_07.run(ctx, mock_config, tracker)

        aligned_dur = ctx.segments[0].aligned_duration
        # Should be truncated to ~1.0s
        assert aligned_dur <= 1.1
        assert os.path.isfile(ctx.segments[0].aligned_audio_path)

    def test_multiple_segments(self, sample_wav, sample_short_wav, work_dir, mock_config):
        segments = [
            Segment(
                index=0, start=0.0, end=1.5,
                tts_audio_path=sample_wav,
                tts_duration=get_wav_duration(sample_wav),
            ),
            Segment(
                index=1, start=2.0, end=3.0,
                tts_audio_path=sample_short_wav,
                tts_duration=get_wav_duration(sample_short_wav),
            ),
        ]
        ctx = PipelineContext(work_dir=work_dir, segments=segments)
        tracker = StepTracker("07_align_segments")

        with tracker:
            step_07.run(ctx, mock_config, tracker)

        for seg in ctx.segments:
            assert seg.aligned_audio_path != ""
            assert os.path.isfile(seg.aligned_audio_path)
            assert seg.aligned_duration > 0

    def test_skips_segment_without_tts(self, work_dir, mock_config):
        segments = [
            Segment(index=0, start=0.0, end=1.0, tts_audio_path=""),
        ]
        ctx = PipelineContext(work_dir=work_dir, segments=segments)
        tracker = StepTracker("07_align_segments")

        with tracker:
            step_07.run(ctx, mock_config, tracker)

        assert ctx.segments[0].aligned_audio_path == ""
        assert ctx.segments[0].aligned_duration == 0.0

    def test_output_in_work_dir(self, sample_wav, work_dir, mock_config):
        segments = [
            Segment(
                index=0, start=0.0, end=1.5,
                tts_audio_path=sample_wav,
                tts_duration=get_wav_duration(sample_wav),
            ),
        ]
        ctx = PipelineContext(work_dir=work_dir, segments=segments)
        tracker = StepTracker("07_align_segments")

        with tracker:
            step_07.run(ctx, mock_config, tracker)

        assert ctx.segments[0].aligned_audio_path.startswith(work_dir)
        assert "07_aligned_000" in ctx.segments[0].aligned_audio_path

    def test_no_cost(self, sample_wav, work_dir, mock_config):
        segments = [
            Segment(
                index=0, start=0.0, end=1.5,
                tts_audio_path=sample_wav,
                tts_duration=get_wav_duration(sample_wav),
            ),
        ]
        ctx = PipelineContext(work_dir=work_dir, segments=segments)
        tracker = StepTracker("07_align_segments")

        with tracker:
            step_07.run(ctx, mock_config, tracker)

        assert tracker.cost == 0.0
