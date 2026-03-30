"""Tests for utils/timing.py — pure alignment logic."""

import pytest

from utils.timing import AlignmentResult, calculate_alignment


class TestCalculateAlignment:
    def test_tts_shorter_pads(self):
        result = calculate_alignment(tts_duration=0.8, original_duration=1.0)
        assert result.strategy == "pad"
        assert result.pad_duration == pytest.approx(0.2)
        assert result.tempo == 1.0

    def test_tts_equal_pads_zero(self):
        result = calculate_alignment(tts_duration=1.0, original_duration=1.0)
        assert result.strategy == "pad"
        assert result.pad_duration == pytest.approx(0.0)

    def test_tts_slightly_longer_speeds_up(self):
        # 1.1x is within 1.15x max
        result = calculate_alignment(tts_duration=1.1, original_duration=1.0)
        assert result.strategy == "speed_up"
        assert result.tempo == pytest.approx(1.1)

    def test_tts_at_max_speedup_boundary(self):
        # Exactly at max_speedup → speed_up (ratio <= max)
        result = calculate_alignment(tts_duration=1.15, original_duration=1.0)
        assert result.strategy == "speed_up"
        assert result.tempo == pytest.approx(1.15)

    def test_tts_much_longer_truncates(self):
        # 1.5x exceeds 1.15x max
        result = calculate_alignment(tts_duration=1.5, original_duration=1.0)
        assert result.strategy == "truncate"
        assert result.tempo == pytest.approx(1.15)
        assert result.truncate_to == pytest.approx(1.0)

    def test_tts_just_over_max_truncates(self):
        result = calculate_alignment(tts_duration=1.16, original_duration=1.0)
        assert result.strategy == "truncate"

    def test_zero_tts_duration(self):
        result = calculate_alignment(tts_duration=0.0, original_duration=1.0)
        assert result.strategy == "pad"
        assert result.pad_duration == 0

    def test_zero_original_duration(self):
        result = calculate_alignment(tts_duration=1.0, original_duration=0.0)
        assert result.strategy == "pad"
        assert result.pad_duration == 0

    def test_both_zero(self):
        result = calculate_alignment(tts_duration=0.0, original_duration=0.0)
        assert result.strategy == "pad"

    def test_negative_tts_duration(self):
        result = calculate_alignment(tts_duration=-1.0, original_duration=1.0)
        assert result.strategy == "pad"
        assert result.pad_duration == 0

    def test_negative_original_duration(self):
        result = calculate_alignment(tts_duration=1.0, original_duration=-1.0)
        assert result.strategy == "pad"
        assert result.pad_duration == 0

    def test_custom_max_speedup(self):
        # With max_speedup=1.5, ratio of 1.3 should speed up not truncate
        result = calculate_alignment(tts_duration=1.3, original_duration=1.0, max_speedup=1.5)
        assert result.strategy == "speed_up"
        assert result.tempo == pytest.approx(1.3)

    def test_custom_max_speedup_truncates(self):
        result = calculate_alignment(tts_duration=2.0, original_duration=1.0, max_speedup=1.5)
        assert result.strategy == "truncate"
        assert result.tempo == pytest.approx(1.5)
        assert result.truncate_to == pytest.approx(1.0)

    def test_large_pad(self):
        result = calculate_alignment(tts_duration=0.5, original_duration=5.0)
        assert result.strategy == "pad"
        assert result.pad_duration == pytest.approx(4.5)

    def test_very_small_durations(self):
        result = calculate_alignment(tts_duration=0.01, original_duration=0.02)
        assert result.strategy == "pad"
        assert result.pad_duration == pytest.approx(0.01)


class TestAlignmentResult:
    def test_defaults(self):
        ar = AlignmentResult(strategy="pad")
        assert ar.tempo == 1.0
        assert ar.pad_duration == 0.0
        assert ar.truncate_to == 0.0
