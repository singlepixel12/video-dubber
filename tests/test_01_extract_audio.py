"""Tests for 01_extract_audio.py — extract audio from video with real FFmpeg."""

import importlib
import os

import pytest

from logger import StepTracker
from models import PipelineContext
from utils.audio import get_wav_duration

step_01 = importlib.import_module("01_extract_audio")


class TestExtractAudio:
    def test_extracts_wav_from_mp4(self, sample_mp4, work_dir, mock_config):
        ctx = PipelineContext(input_video=sample_mp4, work_dir=work_dir)
        tracker = StepTracker("01_extract_audio")

        with tracker:
            step_01.run(ctx, mock_config, tracker)

        assert ctx.extracted_audio != ""
        assert os.path.isfile(ctx.extracted_audio)
        assert ctx.extracted_audio.endswith(".wav")

    def test_output_is_valid_wav(self, sample_mp4, work_dir, mock_config):
        ctx = PipelineContext(input_video=sample_mp4, work_dir=work_dir)
        tracker = StepTracker("01_extract_audio")

        with tracker:
            step_01.run(ctx, mock_config, tracker)

        duration = get_wav_duration(ctx.extracted_audio)
        assert duration > 0.5  # At least some audio extracted

    def test_output_path_in_work_dir(self, sample_mp4, work_dir, mock_config):
        ctx = PipelineContext(input_video=sample_mp4, work_dir=work_dir)
        tracker = StepTracker("01_extract_audio")

        with tracker:
            step_01.run(ctx, mock_config, tracker)

        assert ctx.extracted_audio.startswith(work_dir)
        assert "01_extracted_audio.wav" in ctx.extracted_audio

    def test_invalid_input_raises(self, work_dir, mock_config):
        ctx = PipelineContext(input_video="/nonexistent/video.mp4", work_dir=work_dir)
        tracker = StepTracker("01_extract_audio")

        with pytest.raises(RuntimeError):
            with tracker:
                step_01.run(ctx, mock_config, tracker)

    def test_no_api_cost(self, sample_mp4, work_dir, mock_config):
        ctx = PipelineContext(input_video=sample_mp4, work_dir=work_dir)
        tracker = StepTracker("01_extract_audio")

        with tracker:
            step_01.run(ctx, mock_config, tracker)

        assert tracker.cost == 0.0
