"""End-to-end test with only LALAL.AI mocked — requires real API keys.

Run with: RUN_INTEGRATION_TESTS=1 pytest tests/test_e2e_no_lalal.py -v

This test mocks only LALAL.AI (expensive). All other APIs (Deepgram, DeepL,
ElevenLabs) use real keys from .env and make real API calls.
"""

import importlib
import os
import shutil
import sys
from unittest.mock import MagicMock, patch

import pytest

from config import load_config, validate_config
from logger import StepTracker
from models import PipelineContext

pytestmark = pytest.mark.integration

skip_unless_integration = pytest.mark.skipif(
    os.getenv("RUN_INTEGRATION_TESTS", "0") != "1",
    reason="Set RUN_INTEGRATION_TESTS=1 to run integration tests",
)


def _mock_lalal_step(ctx, config, tracker):
    """Mock LALAL.AI by copying extracted audio as both vocals and background."""
    vocals_path = os.path.join(ctx.work_dir, "02_vocals.wav")
    background_path = os.path.join(ctx.work_dir, "02_background.wav")

    # Copy extracted audio as both vocals and background
    shutil.copy2(ctx.extracted_audio, vocals_path)
    shutil.copy2(ctx.extracted_audio, background_path)

    ctx.vocals_audio = vocals_path
    ctx.background_audio = background_path

    # Minimal cost
    tracker.add_cost(0.01)


@skip_unless_integration
class TestE2ENoLalal:
    def test_full_pipeline_real_apis(self, sample_mp4, tmp_path):
        """Run the full pipeline with real APIs except LALAL.AI."""
        config = load_config()

        # Validate config — need Deepgram, DeepL, ElevenLabs keys
        errors = validate_config(config, steps=[
            "03_transcribe", "05_translate", "06_tts",
        ])
        if errors:
            pytest.skip(f"Missing API keys: {errors}")

        work_dir = str(tmp_path / "integration_work")
        os.makedirs(work_dir, exist_ok=True)

        ctx = PipelineContext(
            input_video=sample_mp4,
            source_language="auto",
            work_dir=work_dir,
        )

        steps_to_run = [
            ("01_extract_audio", "01_extract_audio"),
            ("02_separate_audio", None),  # Mocked
            ("03_transcribe", "03_transcribe_deepgram"),
            ("04_assign_speakers", "04_assign_speakers"),
            ("05_translate", "05_translate_deepl"),
            ("06_tts", "06_tts_elevenlabs"),
            ("07_align_segments", "07_align_segments"),
            ("08_stitch_audio", "08_stitch_audio"),
            ("09_mix_audio", "09_mix_audio_ffmpeg"),
            ("10_mux_video", "10_mux_video_ffmpeg"),
        ]

        for step_name, module_name in steps_to_run:
            tracker = StepTracker(step_name)
            with tracker:
                if module_name is None:
                    # Mock LALAL.AI
                    _mock_lalal_step(ctx, config, tracker)
                else:
                    module = importlib.import_module(module_name)
                    module.run(ctx, config, tracker)

            ctx.completed_steps.append(step_name)
            ctx.total_cost += tracker.cost
            ctx.save()

        assert ctx.output_video != ""
        assert os.path.isfile(ctx.output_video)
        assert ctx.total_cost > 0

    def test_pipeline_produces_valid_output(self, sample_mp4, tmp_path):
        """Verify the output video is a valid MP4 with audio."""
        config = load_config()
        errors = validate_config(config, steps=[
            "03_transcribe", "05_translate", "06_tts",
        ])
        if errors:
            pytest.skip(f"Missing API keys: {errors}")

        work_dir = str(tmp_path / "integration_valid")
        os.makedirs(work_dir, exist_ok=True)

        ctx = PipelineContext(
            input_video=sample_mp4,
            source_language="auto",
            work_dir=work_dir,
        )

        # Step 01: Extract audio
        step_01 = importlib.import_module("01_extract_audio")
        tracker = StepTracker("01_extract_audio")
        with tracker:
            step_01.run(ctx, config, tracker)
        ctx.completed_steps.append("01_extract_audio")

        # Step 02: Mock LALAL.AI
        tracker = StepTracker("02_separate_audio")
        with tracker:
            _mock_lalal_step(ctx, config, tracker)
        ctx.completed_steps.append("02_separate_audio")

        # Steps 03-10: Run real
        remaining_steps = [
            ("03_transcribe", "03_transcribe_deepgram"),
            ("04_assign_speakers", "04_assign_speakers"),
            ("05_translate", "05_translate_deepl"),
            ("06_tts", "06_tts_elevenlabs"),
            ("07_align_segments", "07_align_segments"),
            ("08_stitch_audio", "08_stitch_audio"),
            ("09_mix_audio", "09_mix_audio_ffmpeg"),
            ("10_mux_video", "10_mux_video_ffmpeg"),
        ]

        for step_name, module_name in remaining_steps:
            module = importlib.import_module(module_name)
            tracker = StepTracker(step_name)
            with tracker:
                module.run(ctx, config, tracker)
            ctx.completed_steps.append(step_name)
            ctx.total_cost += tracker.cost

        # Verify output
        assert os.path.isfile(ctx.output_video)
        from utils.ffmpeg import get_duration
        dur = get_duration(ctx.output_video, config.ffprobe_path)
        assert dur > 0
