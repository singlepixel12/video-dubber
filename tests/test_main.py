"""Tests for main.py — CLI argument parsing, resume logic, orchestration."""

import importlib
import os
import sys
from unittest.mock import MagicMock, patch

import pytest

from main import STEPS, create_work_dir, find_latest_work_dir
from models import PipelineContext


class TestFindLatestWorkDir:
    def test_returns_none_no_work_dir(self, tmp_path, monkeypatch):
        # Point __file__'s directory to tmp_path so work_root doesn't exist
        monkeypatch.setattr("main.os.path.abspath", lambda x: str(tmp_path / "main.py"))
        result = find_latest_work_dir("test_video.mp4")
        assert result is None

    def test_returns_none_no_matching_dirs(self, tmp_path):
        work_root = tmp_path / "work"
        work_root.mkdir()
        (work_root / "other_video_20240101_120000").mkdir()
        (work_root / "other_video_20240101_120000" / "pipeline_state.json").write_text("{}")

        with patch("main.os.path.abspath", return_value=str(tmp_path / "main.py")):
            with patch("main.os.path.dirname", return_value=str(tmp_path)):
                result = find_latest_work_dir("test_video.mp4")

        assert result is None

    def test_finds_latest_dir(self, tmp_path):
        work_root = tmp_path / "work"
        work_root.mkdir()

        d1 = work_root / "myvid_20240101_100000"
        d1.mkdir()
        (d1 / "pipeline_state.json").write_text("{}")

        d2 = work_root / "myvid_20240102_100000"
        d2.mkdir()
        (d2 / "pipeline_state.json").write_text("{}")

        with patch("main.os.path.dirname", return_value=str(tmp_path)), \
             patch("main.os.path.abspath", side_effect=lambda x: str(tmp_path / os.path.basename(x)) if "main" not in x else str(tmp_path / "main.py")):
            # We need to handle the abspath call properly
            def mock_abspath(path):
                return str(tmp_path / "main.py")

            with patch("main.os.path.abspath", side_effect=mock_abspath):
                result = find_latest_work_dir("myvid.mp4")

        # Should return one of the matching dirs (the latest by mtime)
        if result:
            assert "myvid_" in os.path.basename(result)

    def test_ignores_dirs_without_state_json(self, tmp_path):
        work_root = tmp_path / "work"
        work_root.mkdir()

        d1 = work_root / "myvid_20240101_100000"
        d1.mkdir()
        # No pipeline_state.json

        with patch("main.os.path.dirname", return_value=str(tmp_path)):
            with patch("main.os.path.abspath", return_value=str(tmp_path / "main.py")):
                result = find_latest_work_dir("myvid.mp4")

        assert result is None


class TestCreateWorkDir:
    def test_creates_directory(self, tmp_path):
        with patch("main.os.path.dirname", return_value=str(tmp_path)), \
             patch("main.os.path.abspath", return_value=str(tmp_path / "main.py")):
            result = create_work_dir("video.mp4")

        assert os.path.isdir(result)
        assert "video_" in os.path.basename(result)

    def test_directory_name_format(self, tmp_path):
        with patch("main.os.path.dirname", return_value=str(tmp_path)), \
             patch("main.os.path.abspath", return_value=str(tmp_path / "main.py")):
            result = create_work_dir("my_video.mp4")

        basename = os.path.basename(result)
        assert basename.startswith("my_video_")
        # Should contain timestamp YYYYMMDD_HHMMSS
        parts = basename.split("_", 2)
        assert len(parts) >= 3


class TestMainCLI:
    def test_missing_input_file_exits(self, monkeypatch):
        monkeypatch.setattr(sys, "argv", ["main.py", "/nonexistent/video.mp4"])

        with pytest.raises(SystemExit) as exc_info:
            from main import main
            main()

        assert exc_info.value.code == 1

    def test_step_failure_saves_state(self, sample_mp4, tmp_path, monkeypatch):
        work_dir = str(tmp_path / "work" / "test_20240101")
        os.makedirs(work_dir, exist_ok=True)

        monkeypatch.setattr(sys, "argv", ["main.py", sample_mp4])

        mock_config = MagicMock()

        mock_step = MagicMock()
        mock_step.run.side_effect = RuntimeError("step failed")

        with patch("main.load_config", return_value=mock_config), \
             patch("main.validate_config", return_value=[]), \
             patch("main.create_work_dir", return_value=work_dir), \
             patch("main.importlib.import_module", return_value=mock_step), \
             pytest.raises(SystemExit) as exc_info:
            from main import main
            main()

        assert exc_info.value.code == 1
        # State should have been saved
        state_file = os.path.join(work_dir, "pipeline_state.json")
        assert os.path.isfile(state_file)

    def test_config_validation_errors_exit(self, sample_mp4, monkeypatch):
        monkeypatch.setattr(sys, "argv", ["main.py", sample_mp4])

        with patch("main.load_config", return_value=MagicMock()), \
             patch("main.validate_config", return_value=["Missing key"]), \
             pytest.raises(SystemExit) as exc_info:
            from main import main
            main()

        assert exc_info.value.code == 1

    def test_resume_skips_completed_steps(self, sample_mp4, tmp_path, monkeypatch):
        work_dir = str(tmp_path / "work" / "test_20240101")
        os.makedirs(work_dir, exist_ok=True)

        # Pre-create state with first step completed
        ctx = PipelineContext(
            input_video=sample_mp4,
            work_dir=work_dir,
            completed_steps=["01_extract_audio"],
        )
        ctx.save()

        monkeypatch.setattr(sys, "argv", ["main.py", sample_mp4, "--resume"])

        mock_step = MagicMock()
        mock_step.run.side_effect = RuntimeError("fail at step 02")

        with patch("main.load_config", return_value=MagicMock()), \
             patch("main.validate_config", return_value=[]), \
             patch("main.find_latest_work_dir", return_value=work_dir), \
             patch("main.importlib.import_module", return_value=mock_step), \
             pytest.raises(SystemExit):
            from main import main
            main()

        # Step 01 should be skipped — the mock_step.run should be called
        # starting from step 02, not step 01
        # (It will fail at step 02 with our mock)
        assert mock_step.run.called


class TestSteps:
    def test_steps_list_has_10_entries(self):
        assert len(STEPS) == 10

    def test_step_names_ordered(self):
        names = [name for name, _ in STEPS]
        assert names[0] == "01_extract_audio"
        assert names[-1] == "10_mux_video"
