"""Tests for utils/audio.py — get_wav_duration and validate_audio_file."""

import os

import pytest

from utils.audio import get_wav_duration, validate_audio_file


class TestGetWavDuration:
    def test_one_second_wav(self, sample_wav):
        duration = get_wav_duration(sample_wav)
        assert 0.99 <= duration <= 1.01

    def test_half_second_wav(self, sample_short_wav):
        duration = get_wav_duration(sample_short_wav)
        assert 0.49 <= duration <= 0.51

    def test_two_second_wav(self, sample_long_wav):
        duration = get_wav_duration(sample_long_wav)
        assert 1.99 <= duration <= 2.01

    def test_nonexistent_file_raises(self):
        with pytest.raises(FileNotFoundError):
            get_wav_duration("/nonexistent/file.wav")


class TestValidateAudioFile:
    def test_valid_file(self, sample_wav):
        validate_audio_file(sample_wav)  # Should not raise

    def test_missing_file_raises(self):
        with pytest.raises(FileNotFoundError, match="Audio file not found"):
            validate_audio_file("/nonexistent/audio.wav")

    def test_empty_file_raises(self, tmp_path):
        empty = str(tmp_path / "empty.wav")
        with open(empty, "wb") as f:
            pass  # Create empty file
        with pytest.raises(ValueError, match="Audio file is empty"):
            validate_audio_file(empty)

    def test_nonempty_file_passes(self, tmp_path):
        nonempty = str(tmp_path / "nonempty.wav")
        with open(nonempty, "wb") as f:
            f.write(b"\x00" * 100)
        validate_audio_file(nonempty)  # Should not raise
