"""End-to-end test with ALL APIs mocked — verifies orchestration flow."""

import importlib
import os
import sys
from unittest.mock import MagicMock, call, patch

import pytest

from models import PipelineContext, Segment


class TestE2EMocked:
    def test_full_pipeline_orchestration(self, sample_mp4, tmp_path, monkeypatch):
        """Run full pipeline with all step modules mocked to verify orchestration."""
        work_dir = str(tmp_path / "work" / "test_run")
        os.makedirs(work_dir, exist_ok=True)

        monkeypatch.setattr(sys, "argv", ["main.py", sample_mp4])

        mock_config = MagicMock()
        mock_config.ffmpeg_path = "ffmpeg"

        # Track which steps were called and in what order
        called_steps = []

        def make_mock_step(step_name):
            mock = MagicMock()
            def run(ctx, config, tracker):
                called_steps.append(step_name)
                # Simulate setting some state
                if step_name == "01_extract_audio":
                    ctx.extracted_audio = os.path.join(ctx.work_dir, "audio.wav")
                elif step_name == "10_mux_video":
                    ctx.output_video = os.path.join(ctx.work_dir, "output.mp4")
            mock.run = run
            return mock

        step_mocks = {}
        from main import STEPS
        for step_name, module_name in STEPS:
            step_mocks[module_name] = make_mock_step(step_name)

        def mock_import(name):
            if name in step_mocks:
                return step_mocks[name]
            return importlib.__import__(name)

        with patch("main.load_config", return_value=mock_config), \
             patch("main.validate_config", return_value=[]), \
             patch("main.create_work_dir", return_value=work_dir), \
             patch("main.importlib.import_module", side_effect=mock_import):
            from main import main
            main()

        # All 10 steps should have been called in order
        expected = [name for name, _ in STEPS]
        assert called_steps == expected

    def test_state_saved_after_each_step(self, sample_mp4, tmp_path, monkeypatch):
        work_dir = str(tmp_path / "work" / "test_save")
        os.makedirs(work_dir, exist_ok=True)

        monkeypatch.setattr(sys, "argv", ["main.py", sample_mp4])

        save_call_count = 0

        original_save = PipelineContext.save
        def counting_save(self_ctx):
            nonlocal save_call_count
            save_call_count += 1
            original_save(self_ctx)

        mock_step = MagicMock()
        mock_step.run = MagicMock()

        from main import STEPS

        with patch("main.load_config", return_value=MagicMock()), \
             patch("main.validate_config", return_value=[]), \
             patch("main.create_work_dir", return_value=work_dir), \
             patch("main.importlib.import_module", return_value=mock_step), \
             patch.object(PipelineContext, "save", counting_save):
            from main import main
            main()

        # State should be saved after each of the 10 steps
        assert save_call_count == 10

    def test_cost_tracking(self, sample_mp4, tmp_path, monkeypatch):
        work_dir = str(tmp_path / "work" / "test_cost")
        os.makedirs(work_dir, exist_ok=True)

        monkeypatch.setattr(sys, "argv", ["main.py", sample_mp4])

        def mock_run_with_cost(ctx, config, tracker):
            tracker.add_cost(0.10)

        mock_step = MagicMock()
        mock_step.run = mock_run_with_cost

        from main import STEPS

        # Capture the final context
        saved_contexts = []
        original_save = PipelineContext.save
        def capture_save(self_ctx):
            saved_contexts.append(self_ctx.total_cost)
            original_save(self_ctx)

        with patch("main.load_config", return_value=MagicMock()), \
             patch("main.validate_config", return_value=[]), \
             patch("main.create_work_dir", return_value=work_dir), \
             patch("main.importlib.import_module", return_value=mock_step), \
             patch.object(PipelineContext, "save", capture_save):
            from main import main
            main()

        # Total cost should accumulate: 10 steps × $0.10 = $1.00
        assert saved_contexts[-1] == pytest.approx(1.0)

    def test_resume_skips_completed(self, sample_mp4, tmp_path, monkeypatch):
        work_dir = str(tmp_path / "work" / "test_resume")
        os.makedirs(work_dir, exist_ok=True)

        # Pre-save state with first 3 steps completed
        ctx = PipelineContext(
            input_video=sample_mp4,
            work_dir=work_dir,
            completed_steps=["01_extract_audio", "02_separate_audio", "03_transcribe"],
        )
        ctx.save()

        monkeypatch.setattr(sys, "argv", ["main.py", sample_mp4, "--resume"])

        called_steps = []

        def mock_run(ctx, config, tracker):
            pass

        mock_step = MagicMock()
        mock_step.run = mock_run

        from main import STEPS

        def mock_import(name):
            mock = MagicMock()
            def tracked_run(ctx_arg, config, tracker):
                called_steps.append(name)
            mock.run = tracked_run
            return mock

        with patch("main.load_config", return_value=MagicMock()), \
             patch("main.validate_config", return_value=[]), \
             patch("main.find_latest_work_dir", return_value=work_dir), \
             patch("main.importlib.import_module", side_effect=mock_import):
            from main import main
            main()

        # Steps 01-03 should be skipped
        step_modules = [mod for _, mod in STEPS]
        assert step_modules[0] not in called_steps  # 01_extract_audio
        assert step_modules[1] not in called_steps  # 02_separate_audio_lalal
        assert step_modules[2] not in called_steps  # 03_transcribe_deepgram
        # Step 04 onwards should run
        assert step_modules[3] in called_steps  # 04_assign_speakers

    def test_step_failure_saves_and_exits(self, sample_mp4, tmp_path, monkeypatch):
        work_dir = str(tmp_path / "work" / "test_fail")
        os.makedirs(work_dir, exist_ok=True)

        monkeypatch.setattr(sys, "argv", ["main.py", sample_mp4])

        call_count = 0

        def failing_run(ctx, config, tracker):
            nonlocal call_count
            call_count += 1
            if call_count == 3:
                raise RuntimeError("step 3 failed")

        mock_step = MagicMock()
        mock_step.run = failing_run

        with patch("main.load_config", return_value=MagicMock()), \
             patch("main.validate_config", return_value=[]), \
             patch("main.create_work_dir", return_value=work_dir), \
             patch("main.importlib.import_module", return_value=mock_step), \
             pytest.raises(SystemExit) as exc_info:
            from main import main
            main()

        assert exc_info.value.code == 1
        # State should be saved on failure
        state_file = os.path.join(work_dir, "pipeline_state.json")
        assert os.path.isfile(state_file)

        # First 2 steps should be in completed_steps
        loaded = PipelineContext.load(work_dir)
        assert len(loaded.completed_steps) == 2
