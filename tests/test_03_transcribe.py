"""Tests for 03_transcribe_deepgram.py — Deepgram API mocked."""

import importlib
import os
import sys
from unittest.mock import MagicMock, patch

import pytest

# Patch deepgram module to provide names that moved/renamed across SDK versions.
# The step module imports FileSource and PrerecordedOptions which may not be
# top-level exports in the installed SDK version.
import deepgram as _dg
if not hasattr(_dg, "FileSource"):
    _dg.FileSource = type("FileSource", (), {"__init__": lambda self, **kw: None})
if not hasattr(_dg, "PrerecordedOptions"):
    _dg.PrerecordedOptions = type("PrerecordedOptions", (), {"__init__": lambda self, **kw: None})

from logger import StepTracker
from models import PipelineContext, Segment

step_03 = importlib.import_module("03_transcribe_deepgram")


def _make_utterance(start, end, speaker, transcript):
    utt = MagicMock()
    utt.start = start
    utt.end = end
    utt.speaker = speaker
    utt.transcript = transcript
    return utt


class TestTranscribe:
    def _make_mock_client(self, utterances):
        mock_client = MagicMock()
        mock_response = MagicMock()
        mock_response.results.utterances = utterances
        mock_client.listen.rest.v.return_value.transcribe_file.return_value = mock_response
        return mock_client

    def test_creates_segments_from_utterances(self, work_dir, mock_config, mocker):
        vocals = os.path.join(work_dir, "vocals.wav")
        with open(vocals, "wb") as f:
            f.write(b"\x00" * 100)

        ctx = PipelineContext(work_dir=work_dir, vocals_audio=vocals, source_language="ko")

        utterances = [
            _make_utterance(0.0, 1.5, 0, "안녕하세요"),
            _make_utterance(2.0, 3.5, 1, "반갑습니다"),
        ]
        mock_client = self._make_mock_client(utterances)

        mocker.patch.object(step_03, "DeepgramClient", return_value=mock_client)
        mocker.patch.object(step_03, "validate_audio_file")
        mocker.patch.object(step_03, "get_duration", return_value=5.0)

        tracker = StepTracker("03_transcribe")
        with tracker:
            step_03.run(ctx, mock_config, tracker)

        assert len(ctx.segments) == 2
        assert ctx.segments[0].start == 0.0
        assert ctx.segments[0].end == 1.5
        assert ctx.segments[0].speaker == "speaker_0"
        assert ctx.segments[0].original_text == "안녕하세요"
        assert ctx.segments[1].speaker == "speaker_1"

    def test_no_utterances_returns_empty(self, work_dir, mock_config, mocker):
        vocals = os.path.join(work_dir, "vocals.wav")
        with open(vocals, "wb") as f:
            f.write(b"\x00" * 100)

        ctx = PipelineContext(work_dir=work_dir, vocals_audio=vocals)
        mock_client = self._make_mock_client(None)

        mocker.patch.object(step_03, "DeepgramClient", return_value=mock_client)
        mocker.patch.object(step_03, "validate_audio_file")

        tracker = StepTracker("03_transcribe")
        with tracker:
            step_03.run(ctx, mock_config, tracker)

        assert ctx.segments == []

    def test_segment_indices_sequential(self, work_dir, mock_config, mocker):
        vocals = os.path.join(work_dir, "vocals.wav")
        with open(vocals, "wb") as f:
            f.write(b"\x00" * 100)

        ctx = PipelineContext(work_dir=work_dir, vocals_audio=vocals)

        utterances = [
            _make_utterance(0.0, 1.0, 0, "one"),
            _make_utterance(1.5, 2.5, 1, "two"),
            _make_utterance(3.0, 4.0, 0, "three"),
        ]
        mock_client = self._make_mock_client(utterances)

        mocker.patch.object(step_03, "DeepgramClient", return_value=mock_client)
        mocker.patch.object(step_03, "validate_audio_file")
        mocker.patch.object(step_03, "get_duration", return_value=5.0)

        tracker = StepTracker("03_transcribe")
        with tracker:
            step_03.run(ctx, mock_config, tracker)

        assert [s.index for s in ctx.segments] == [0, 1, 2]

    def test_auto_language_sets_detect(self, work_dir, mock_config, mocker):
        vocals = os.path.join(work_dir, "vocals.wav")
        with open(vocals, "wb") as f:
            f.write(b"\x00" * 100)

        ctx = PipelineContext(work_dir=work_dir, vocals_audio=vocals, source_language="auto")
        mock_client = self._make_mock_client([_make_utterance(0.0, 1.0, 0, "hello")])

        mocker.patch.object(step_03, "DeepgramClient", return_value=mock_client)
        mocker.patch.object(step_03, "validate_audio_file")
        mocker.patch.object(step_03, "get_duration", return_value=1.0)

        # Capture the options passed to transcribe_file
        tracker = StepTracker("03_transcribe")
        with tracker:
            step_03.run(ctx, mock_config, tracker)

        call_args = mock_client.listen.rest.v.return_value.transcribe_file.call_args
        options = call_args[0][1]
        assert options.detect_language is True

    def test_ko_language_sets_language(self, work_dir, mock_config, mocker):
        vocals = os.path.join(work_dir, "vocals.wav")
        with open(vocals, "wb") as f:
            f.write(b"\x00" * 100)

        ctx = PipelineContext(work_dir=work_dir, vocals_audio=vocals, source_language="ko")
        mock_client = self._make_mock_client([_make_utterance(0.0, 1.0, 0, "hello")])

        mocker.patch.object(step_03, "DeepgramClient", return_value=mock_client)
        mocker.patch.object(step_03, "validate_audio_file")
        mocker.patch.object(step_03, "get_duration", return_value=1.0)

        tracker = StepTracker("03_transcribe")
        with tracker:
            step_03.run(ctx, mock_config, tracker)

        call_args = mock_client.listen.rest.v.return_value.transcribe_file.call_args
        options = call_args[0][1]
        assert options.language == "ko"

    def test_tracks_cost(self, work_dir, mock_config, mocker):
        vocals = os.path.join(work_dir, "vocals.wav")
        with open(vocals, "wb") as f:
            f.write(b"\x00" * 100)

        ctx = PipelineContext(work_dir=work_dir, vocals_audio=vocals)
        mock_client = self._make_mock_client([_make_utterance(0.0, 1.0, 0, "text")])

        mocker.patch.object(step_03, "DeepgramClient", return_value=mock_client)
        mocker.patch.object(step_03, "validate_audio_file")
        mocker.patch.object(step_03, "get_duration", return_value=60.0)

        tracker = StepTracker("03_transcribe")
        with tracker:
            step_03.run(ctx, mock_config, tracker)

        # 60s → ~$0.0059
        assert tracker.cost == pytest.approx(0.0059)

    def test_utterance_without_speaker_attr(self, work_dir, mock_config, mocker):
        """When utterance doesn't have speaker attribute, falls back to i % 2."""
        vocals = os.path.join(work_dir, "vocals.wav")
        with open(vocals, "wb") as f:
            f.write(b"\x00" * 100)

        ctx = PipelineContext(work_dir=work_dir, vocals_audio=vocals)

        utt = MagicMock(spec=[])  # No attributes by default
        utt.start = 0.0
        utt.end = 1.0
        utt.transcript = "test"
        # hasattr(utt, "speaker") will be False

        mock_client = self._make_mock_client([utt])

        mocker.patch.object(step_03, "DeepgramClient", return_value=mock_client)
        mocker.patch.object(step_03, "validate_audio_file")
        mocker.patch.object(step_03, "get_duration", return_value=1.0)

        tracker = StepTracker("03_transcribe")
        with tracker:
            step_03.run(ctx, mock_config, tracker)

        assert ctx.segments[0].speaker == "speaker_0"
