"""Tests for 06_tts_elevenlabs.py — ElevenLabs API mocked."""

import importlib
import os
from unittest.mock import MagicMock

import pytest

from logger import StepTracker
from models import PipelineContext, Segment

step_06 = importlib.import_module("06_tts_elevenlabs")


class TestTTS:
    def test_generates_tts_for_segments(self, work_dir, mock_config, mocker):
        segments = [
            Segment(
                index=0, start=0.0, end=1.0,
                translated_text="Hello", voice_id="v1",
            ),
        ]
        ctx = PipelineContext(work_dir=work_dir, segments=segments)

        mock_client = MagicMock()
        mock_client.text_to_speech.convert.return_value = iter([b"\x00" * 100])
        mocker.patch.object(step_06, "ElevenLabs", return_value=mock_client)
        mocker.patch.object(step_06, "run_ffmpeg")
        mocker.patch.object(step_06, "get_wav_duration", return_value=0.9)

        tracker = StepTracker("06_tts")
        with tracker:
            step_06.run(ctx, mock_config, tracker)

        assert ctx.segments[0].tts_audio_path != ""
        assert ctx.segments[0].tts_duration == 0.9
        mock_client.text_to_speech.convert.assert_called_once()

    def test_skips_segment_without_translated_text(self, work_dir, mock_config, mocker):
        segments = [
            Segment(index=0, start=0.0, end=1.0, translated_text="", voice_id="v1"),
            Segment(index=1, start=1.0, end=2.0, translated_text="Hello", voice_id="v1"),
        ]
        ctx = PipelineContext(work_dir=work_dir, segments=segments)

        mock_client = MagicMock()
        mock_client.text_to_speech.convert.return_value = iter([b"\x00" * 100])
        mocker.patch.object(step_06, "ElevenLabs", return_value=mock_client)
        mocker.patch.object(step_06, "run_ffmpeg")
        mocker.patch.object(step_06, "get_wav_duration", return_value=0.8)

        tracker = StepTracker("06_tts")
        with tracker:
            step_06.run(ctx, mock_config, tracker)

        # Only segment 1 should have TTS
        assert ctx.segments[0].tts_audio_path == ""
        assert ctx.segments[1].tts_audio_path != ""
        assert mock_client.text_to_speech.convert.call_count == 1

    def test_empty_segments_returns_early(self, work_dir, mock_config, mocker):
        ctx = PipelineContext(work_dir=work_dir, segments=[])

        tracker = StepTracker("06_tts")
        with tracker:
            step_06.run(ctx, mock_config, tracker)

        assert tracker.cost == 0.0

    def test_writes_mp3_file(self, work_dir, mock_config, mocker):
        segments = [
            Segment(index=0, start=0.0, end=1.0, translated_text="Hi", voice_id="v1"),
        ]
        ctx = PipelineContext(work_dir=work_dir, segments=segments)

        audio_data = b"\xff\xfb\x90" * 100  # Fake MP3 data
        mock_client = MagicMock()
        mock_client.text_to_speech.convert.return_value = iter([audio_data])
        mocker.patch.object(step_06, "ElevenLabs", return_value=mock_client)
        mocker.patch.object(step_06, "run_ffmpeg")
        mocker.patch.object(step_06, "get_wav_duration", return_value=0.5)

        tracker = StepTracker("06_tts")
        with tracker:
            step_06.run(ctx, mock_config, tracker)

        mp3_path = os.path.join(work_dir, "06_tts_000.mp3")
        assert os.path.isfile(mp3_path)

    def test_converts_mp3_to_wav(self, work_dir, mock_config, mocker):
        segments = [
            Segment(index=0, start=0.0, end=1.0, translated_text="Hi", voice_id="v1"),
        ]
        ctx = PipelineContext(work_dir=work_dir, segments=segments)

        mock_client = MagicMock()
        mock_client.text_to_speech.convert.return_value = iter([b"\x00" * 50])
        mocker.patch.object(step_06, "ElevenLabs", return_value=mock_client)
        mock_ffmpeg = mocker.patch.object(step_06, "run_ffmpeg")
        mocker.patch.object(step_06, "get_wav_duration", return_value=1.0)

        tracker = StepTracker("06_tts")
        with tracker:
            step_06.run(ctx, mock_config, tracker)

        # Verify ffmpeg was called for MP3→WAV conversion
        mock_ffmpeg.assert_called_once()
        ffmpeg_args = mock_ffmpeg.call_args[0][0]
        assert "-acodec" in ffmpeg_args
        assert "pcm_s16le" in ffmpeg_args

    def test_uses_correct_voice_id(self, work_dir, mock_config, mocker):
        segments = [
            Segment(index=0, start=0.0, end=1.0, translated_text="Hi", voice_id="custom_voice"),
        ]
        ctx = PipelineContext(work_dir=work_dir, segments=segments)

        mock_client = MagicMock()
        mock_client.text_to_speech.convert.return_value = iter([b"\x00" * 50])
        mocker.patch.object(step_06, "ElevenLabs", return_value=mock_client)
        mocker.patch.object(step_06, "run_ffmpeg")
        mocker.patch.object(step_06, "get_wav_duration", return_value=0.8)

        tracker = StepTracker("06_tts")
        with tracker:
            step_06.run(ctx, mock_config, tracker)

        call_kwargs = mock_client.text_to_speech.convert.call_args[1]
        assert call_kwargs["voice_id"] == "custom_voice"

    def test_tracks_cost(self, work_dir, mock_config, mocker):
        # 10 chars → (10/1000) * 0.30 = $0.003
        segments = [
            Segment(index=0, start=0.0, end=1.0, translated_text="0123456789", voice_id="v1"),
        ]
        ctx = PipelineContext(work_dir=work_dir, segments=segments)

        mock_client = MagicMock()
        mock_client.text_to_speech.convert.return_value = iter([b"\x00" * 50])
        mocker.patch.object(step_06, "ElevenLabs", return_value=mock_client)
        mocker.patch.object(step_06, "run_ffmpeg")
        mocker.patch.object(step_06, "get_wav_duration", return_value=0.8)

        tracker = StepTracker("06_tts")
        with tracker:
            step_06.run(ctx, mock_config, tracker)

        assert tracker.cost == pytest.approx(0.003)
