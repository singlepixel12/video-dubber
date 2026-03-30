"""Tests for 02_separate_audio_lalal.py — LALAL.AI API with all HTTP mocked."""

import importlib
import os
from unittest.mock import MagicMock, patch

import pytest

from logger import StepTracker
from models import PipelineContext

step_02 = importlib.import_module("02_separate_audio_lalal")


def _make_mock_response(json_data, status_code=200):
    resp = MagicMock()
    resp.status_code = status_code
    resp.json.return_value = json_data
    resp.raise_for_status = MagicMock()
    return resp


class TestSeparateAudio:
    def _setup_mocks(self, mocker, work_dir):
        """Set up common mocks for LALAL.AI HTTP flow."""
        upload_resp = _make_mock_response({"id": "test-file-id"})
        split_resp = _make_mock_response({"status": "ok"})
        check_resp = _make_mock_response({
            "task": {
                "state": "success",
                "result": {
                    "vocals": {"url": "https://example.com/vocals.wav"},
                    "background": {"url": "https://example.com/background.wav"},
                },
            }
        })

        def requests_side_effect(method, url, **kwargs):
            if "/upload/" in url:
                return upload_resp
            elif "/split/" in url:
                return split_resp
            elif "/check/" in url:
                return check_resp
            return _make_mock_response({})

        mock_requests = mocker.patch.object(
            step_02, "requests_with_retry", side_effect=requests_side_effect
        )

        def mock_download(url, output_path, **kwargs):
            # Write a small file so validate_audio_file doesn't fail later
            with open(output_path, "wb") as f:
                f.write(b"\x00" * 100)

        mock_dl = mocker.patch.object(step_02, "download_file", side_effect=mock_download)
        mocker.patch.object(step_02, "validate_audio_file")
        mocker.patch.object(step_02, "get_duration", return_value=60.0)
        mocker.patch("time.sleep")

        return mock_requests, mock_dl

    def test_full_flow_success(self, work_dir, mock_config, mocker):
        # Create a fake extracted audio file
        extracted = os.path.join(work_dir, "extracted.wav")
        with open(extracted, "wb") as f:
            f.write(b"\x00" * 100)

        ctx = PipelineContext(work_dir=work_dir, extracted_audio=extracted)
        tracker = StepTracker("02_separate_audio")

        self._setup_mocks(mocker, work_dir)

        with tracker:
            step_02.run(ctx, mock_config, tracker)

        assert ctx.vocals_audio.endswith("02_vocals.wav")
        assert ctx.background_audio.endswith("02_background.wav")

    def test_uploads_extracted_audio(self, work_dir, mock_config, mocker):
        extracted = os.path.join(work_dir, "extracted.wav")
        with open(extracted, "wb") as f:
            f.write(b"\x00" * 100)

        ctx = PipelineContext(work_dir=work_dir, extracted_audio=extracted)
        tracker = StepTracker("02_separate_audio")

        mock_requests, _ = self._setup_mocks(mocker, work_dir)

        with tracker:
            step_02.run(ctx, mock_config, tracker)

        # First call should be upload
        first_call = mock_requests.call_args_list[0]
        assert first_call[0][0] == "POST"
        assert "/upload/" in first_call[0][1]

    def test_downloads_vocals_and_background(self, work_dir, mock_config, mocker):
        extracted = os.path.join(work_dir, "extracted.wav")
        with open(extracted, "wb") as f:
            f.write(b"\x00" * 100)

        ctx = PipelineContext(work_dir=work_dir, extracted_audio=extracted)
        tracker = StepTracker("02_separate_audio")

        _, mock_dl = self._setup_mocks(mocker, work_dir)

        with tracker:
            step_02.run(ctx, mock_config, tracker)

        assert mock_dl.call_count == 2
        urls = [c[0][0] for c in mock_dl.call_args_list]
        assert "https://example.com/vocals.wav" in urls
        assert "https://example.com/background.wav" in urls

    def test_tracks_cost(self, work_dir, mock_config, mocker):
        extracted = os.path.join(work_dir, "extracted.wav")
        with open(extracted, "wb") as f:
            f.write(b"\x00" * 100)

        ctx = PipelineContext(work_dir=work_dir, extracted_audio=extracted)
        tracker = StepTracker("02_separate_audio")

        self._setup_mocks(mocker, work_dir)

        with tracker:
            step_02.run(ctx, mock_config, tracker)

        # 60s duration → $0.30
        assert tracker.cost == pytest.approx(0.30)

    def test_error_state_raises(self, work_dir, mock_config, mocker):
        extracted = os.path.join(work_dir, "extracted.wav")
        with open(extracted, "wb") as f:
            f.write(b"\x00" * 100)

        ctx = PipelineContext(work_dir=work_dir, extracted_audio=extracted)
        tracker = StepTracker("02_separate_audio")

        error_check = _make_mock_response({
            "task": {"state": "error", "error": "Processing failed"}
        })

        def requests_side_effect(method, url, **kwargs):
            if "/upload/" in url:
                return _make_mock_response({"id": "test-id"})
            elif "/split/" in url:
                return _make_mock_response({"status": "ok"})
            elif "/check/" in url:
                return error_check
            return _make_mock_response({})

        mocker.patch.object(step_02, "requests_with_retry", side_effect=requests_side_effect)
        mocker.patch.object(step_02, "validate_audio_file")
        mocker.patch("time.sleep")

        with pytest.raises(RuntimeError, match="LALAL.AI separation failed"):
            with tracker:
                step_02.run(ctx, mock_config, tracker)

    def test_polling_multiple_checks(self, work_dir, mock_config, mocker):
        extracted = os.path.join(work_dir, "extracted.wav")
        with open(extracted, "wb") as f:
            f.write(b"\x00" * 100)

        ctx = PipelineContext(work_dir=work_dir, extracted_audio=extracted)
        tracker = StepTracker("02_separate_audio")

        processing_resp = _make_mock_response({"task": {"state": "processing"}})
        success_resp = _make_mock_response({
            "task": {
                "state": "success",
                "result": {
                    "vocals": {"url": "https://example.com/v.wav"},
                    "background": {"url": "https://example.com/b.wav"},
                },
            }
        })

        check_call_count = 0

        def requests_side_effect(method, url, **kwargs):
            nonlocal check_call_count
            if "/upload/" in url:
                return _make_mock_response({"id": "test-id"})
            elif "/split/" in url:
                return _make_mock_response({"status": "ok"})
            elif "/check/" in url:
                check_call_count += 1
                if check_call_count < 3:
                    return processing_resp
                return success_resp
            return _make_mock_response({})

        mocker.patch.object(step_02, "requests_with_retry", side_effect=requests_side_effect)
        mocker.patch.object(step_02, "validate_audio_file")
        mocker.patch.object(step_02, "get_duration", return_value=60.0)
        mock_sleep = mocker.patch("time.sleep")

        def mock_download(url, output_path, **kwargs):
            with open(output_path, "wb") as f:
                f.write(b"\x00" * 100)

        mocker.patch.object(step_02, "download_file", side_effect=mock_download)

        with tracker:
            step_02.run(ctx, mock_config, tracker)

        assert check_call_count == 3
        assert mock_sleep.call_count >= 3

    def test_missing_download_urls_raises(self, work_dir, mock_config, mocker):
        extracted = os.path.join(work_dir, "extracted.wav")
        with open(extracted, "wb") as f:
            f.write(b"\x00" * 100)

        ctx = PipelineContext(work_dir=work_dir, extracted_audio=extracted)
        tracker = StepTracker("02_separate_audio")

        def requests_side_effect(method, url, **kwargs):
            if "/upload/" in url:
                return _make_mock_response({"id": "test-id"})
            elif "/split/" in url:
                return _make_mock_response({"status": "ok"})
            elif "/check/" in url:
                return _make_mock_response({
                    "task": {"state": "success", "result": {}}
                })
            return _make_mock_response({})

        mocker.patch.object(step_02, "requests_with_retry", side_effect=requests_side_effect)
        mocker.patch.object(step_02, "validate_audio_file")
        mocker.patch("time.sleep")

        with pytest.raises(RuntimeError, match="Missing download URLs"):
            with tracker:
                step_02.run(ctx, mock_config, tracker)
