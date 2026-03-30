"""Tests for 05_translate_deepl.py — DeepL API mocked."""

import importlib
from unittest.mock import MagicMock

import pytest

from logger import StepTracker
from models import PipelineContext, Segment

step_05 = importlib.import_module("05_translate_deepl")


def _make_translation(text):
    t = MagicMock()
    t.text = text
    return t


class TestTranslate:
    def test_translates_all_segments(self, work_dir, mock_config, mocker):
        segments = [
            Segment(index=0, start=0.0, end=1.0, original_text="안녕"),
            Segment(index=1, start=1.0, end=2.0, original_text="감사"),
        ]
        ctx = PipelineContext(work_dir=work_dir, segments=segments)

        mock_translator = MagicMock()
        mock_translator.translate_text.return_value = [
            _make_translation("Hello"),
            _make_translation("Thanks"),
        ]
        mocker.patch.object(step_05, "deepl")
        mocker.patch.object(step_05.deepl, "Translator", return_value=mock_translator)

        tracker = StepTracker("05_translate")
        with tracker:
            step_05.run(ctx, mock_config, tracker)

        assert ctx.segments[0].translated_text == "Hello"
        assert ctx.segments[1].translated_text == "Thanks"

    def test_empty_segments_returns_early(self, work_dir, mock_config, mocker):
        ctx = PipelineContext(work_dir=work_dir, segments=[])

        tracker = StepTracker("05_translate")
        with tracker:
            step_05.run(ctx, mock_config, tracker)

        assert tracker.cost == 0.0

    def test_batching_over_50(self, work_dir, mock_config, mocker):
        # Create 75 segments (should be 2 batches: 50 + 25)
        segments = [
            Segment(index=i, start=float(i), end=float(i + 1), original_text=f"text_{i}")
            for i in range(75)
        ]
        ctx = PipelineContext(work_dir=work_dir, segments=segments)

        def mock_translate(texts, target_lang="EN-US"):
            return [_make_translation(f"en_{t}") for t in texts]

        mock_translator = MagicMock()
        mock_translator.translate_text.side_effect = mock_translate
        mocker.patch.object(step_05, "deepl")
        mocker.patch.object(step_05.deepl, "Translator", return_value=mock_translator)

        tracker = StepTracker("05_translate")
        with tracker:
            step_05.run(ctx, mock_config, tracker)

        # Should have called translate_text twice (50 + 25)
        assert mock_translator.translate_text.call_count == 2
        first_batch = mock_translator.translate_text.call_args_list[0][0][0]
        second_batch = mock_translator.translate_text.call_args_list[1][0][0]
        assert len(first_batch) == 50
        assert len(second_batch) == 25

        # All segments should be translated
        for seg in ctx.segments:
            assert seg.translated_text.startswith("en_")

    def test_target_lang_is_en_us(self, work_dir, mock_config, mocker):
        segments = [Segment(index=0, start=0.0, end=1.0, original_text="test")]
        ctx = PipelineContext(work_dir=work_dir, segments=segments)

        mock_translator = MagicMock()
        mock_translator.translate_text.return_value = [_make_translation("test")]
        mocker.patch.object(step_05, "deepl")
        mocker.patch.object(step_05.deepl, "Translator", return_value=mock_translator)

        tracker = StepTracker("05_translate")
        with tracker:
            step_05.run(ctx, mock_config, tracker)

        call_kwargs = mock_translator.translate_text.call_args[1]
        assert call_kwargs["target_lang"] == "EN-US"

    def test_tracks_cost(self, work_dir, mock_config, mocker):
        # 100 chars → (100 / 1_000_000) * 25 = $0.0025
        segments = [
            Segment(index=0, start=0.0, end=1.0, original_text="a" * 50),
            Segment(index=1, start=1.0, end=2.0, original_text="b" * 50),
        ]
        ctx = PipelineContext(work_dir=work_dir, segments=segments)

        mock_translator = MagicMock()
        mock_translator.translate_text.return_value = [
            _make_translation("x" * 50),
            _make_translation("y" * 50),
        ]
        mocker.patch.object(step_05, "deepl")
        mocker.patch.object(step_05.deepl, "Translator", return_value=mock_translator)

        tracker = StepTracker("05_translate")
        with tracker:
            step_05.run(ctx, mock_config, tracker)

        assert tracker.cost == pytest.approx(0.0025)
