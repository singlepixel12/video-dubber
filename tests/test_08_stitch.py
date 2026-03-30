"""Tests for 08_stitch_audio.py — stitch segments with real FFmpeg."""

import importlib
import os

import pytest

from logger import StepTracker
from models import PipelineContext, Segment
from utils.ffmpeg import get_duration

step_08 = importlib.import_module("08_stitch_audio")


class TestStitchAudio:
    def test_stitches_segments_on_timeline(self, sample_wav, sample_mp4, work_dir, mock_config, ffprobe_path):
        segments = [
            Segment(index=0, start=0.0, end=0.5, aligned_audio_path=sample_wav),
        ]
        ctx = PipelineContext(
            input_video=sample_mp4, work_dir=work_dir, segments=segments,
        )
        tracker = StepTracker("08_stitch_audio")

        with tracker:
            step_08.run(ctx, mock_config, tracker)

        assert ctx.stitched_audio != ""
        assert os.path.isfile(ctx.stitched_audio)

        dur = get_duration(ctx.stitched_audio, ffprobe_path)
        # Should be at least as long as the video
        video_dur = get_duration(sample_mp4, ffprobe_path)
        assert dur >= video_dur * 0.8

    def test_multiple_segments(self, sample_wav, sample_short_wav, sample_mp4, work_dir, mock_config, ffprobe_path):
        segments = [
            Segment(index=0, start=0.0, end=0.3, aligned_audio_path=sample_wav),
            Segment(index=1, start=0.5, end=0.8, aligned_audio_path=sample_short_wav),
        ]
        ctx = PipelineContext(
            input_video=sample_mp4, work_dir=work_dir, segments=segments,
        )
        tracker = StepTracker("08_stitch_audio")

        with tracker:
            step_08.run(ctx, mock_config, tracker)

        assert os.path.isfile(ctx.stitched_audio)
        dur = get_duration(ctx.stitched_audio, ffprobe_path)
        assert dur > 0

    def test_empty_segments_creates_silent_track(self, sample_mp4, work_dir, mock_config, ffprobe_path):
        ctx = PipelineContext(
            input_video=sample_mp4, work_dir=work_dir, segments=[],
        )
        tracker = StepTracker("08_stitch_audio")

        with tracker:
            step_08.run(ctx, mock_config, tracker)

        assert ctx.stitched_audio != ""
        assert os.path.isfile(ctx.stitched_audio)

    def test_segments_without_aligned_path_creates_silent(self, sample_mp4, work_dir, mock_config):
        segments = [
            Segment(index=0, start=0.0, end=1.0, aligned_audio_path=""),
        ]
        ctx = PipelineContext(
            input_video=sample_mp4, work_dir=work_dir, segments=segments,
        )
        tracker = StepTracker("08_stitch_audio")

        with tracker:
            step_08.run(ctx, mock_config, tracker)

        assert ctx.stitched_audio != ""
        assert os.path.isfile(ctx.stitched_audio)

    def test_output_path(self, sample_wav, sample_mp4, work_dir, mock_config):
        segments = [
            Segment(index=0, start=0.0, end=0.5, aligned_audio_path=sample_wav),
        ]
        ctx = PipelineContext(
            input_video=sample_mp4, work_dir=work_dir, segments=segments,
        )
        tracker = StepTracker("08_stitch_audio")

        with tracker:
            step_08.run(ctx, mock_config, tracker)

        assert "08_stitched_audio.wav" in ctx.stitched_audio
        assert ctx.stitched_audio.startswith(work_dir)

    def test_no_cost(self, sample_wav, sample_mp4, work_dir, mock_config):
        segments = [
            Segment(index=0, start=0.0, end=0.5, aligned_audio_path=sample_wav),
        ]
        ctx = PipelineContext(
            input_video=sample_mp4, work_dir=work_dir, segments=segments,
        )
        tracker = StepTracker("08_stitch_audio")

        with tracker:
            step_08.run(ctx, mock_config, tracker)

        assert tracker.cost == 0.0
