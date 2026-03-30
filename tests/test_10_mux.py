"""Tests for 10_mux_video_ffmpeg.py — mux audio into video with real FFmpeg."""

import importlib
import os

import pytest

from logger import StepTracker
from models import PipelineContext
from utils.ffmpeg import get_duration

step_10 = importlib.import_module("10_mux_video_ffmpeg")


class TestMuxVideo:
    def test_muxes_audio_into_video(self, sample_mp4, sample_wav, work_dir, mock_config, tmp_path):
        ctx = PipelineContext(
            input_video=sample_mp4,
            work_dir=work_dir,
            mixed_audio=sample_wav,
        )
        tracker = StepTracker("10_mux_video")

        with tracker:
            step_10.run(ctx, mock_config, tracker)

        assert ctx.output_video != ""
        assert os.path.isfile(ctx.output_video)
        assert ctx.output_video.endswith("_dubbed.mp4")

    def test_output_is_valid_mp4(self, sample_mp4, sample_wav, work_dir, mock_config, ffprobe_path):
        ctx = PipelineContext(
            input_video=sample_mp4,
            work_dir=work_dir,
            mixed_audio=sample_wav,
        )
        tracker = StepTracker("10_mux_video")

        with tracker:
            step_10.run(ctx, mock_config, tracker)

        dur = get_duration(ctx.output_video, ffprobe_path)
        assert dur > 0

    def test_output_in_output_directory(self, sample_mp4, sample_wav, work_dir, mock_config):
        ctx = PipelineContext(
            input_video=sample_mp4,
            work_dir=work_dir,
            mixed_audio=sample_wav,
        )
        tracker = StepTracker("10_mux_video")

        with tracker:
            step_10.run(ctx, mock_config, tracker)

        assert os.sep + "output" + os.sep in ctx.output_video or "/output/" in ctx.output_video

    def test_missing_mixed_audio_raises(self, sample_mp4, work_dir, mock_config):
        ctx = PipelineContext(
            input_video=sample_mp4,
            work_dir=work_dir,
            mixed_audio="/nonexistent/mixed.wav",
        )
        tracker = StepTracker("10_mux_video")

        with pytest.raises(FileNotFoundError):
            with tracker:
                step_10.run(ctx, mock_config, tracker)

    def test_no_cost(self, sample_mp4, sample_wav, work_dir, mock_config):
        ctx = PipelineContext(
            input_video=sample_mp4,
            work_dir=work_dir,
            mixed_audio=sample_wav,
        )
        tracker = StepTracker("10_mux_video")

        with tracker:
            step_10.run(ctx, mock_config, tracker)

        assert tracker.cost == 0.0
