"""Tests for config.py — Config, load_config, validate_config."""

import os
from unittest.mock import patch

from config import Config, load_config, validate_config

import pytest


class TestLoadConfig:
    def test_loads_api_keys_from_env(self, monkeypatch):
        monkeypatch.setenv("LALAL_LICENSE_KEY", "lalal-key-123")
        monkeypatch.setenv("DEEPGRAM_API_KEY", "dg-key-456")
        monkeypatch.setenv("DEEPL_API_KEY", "deepl-key-789")
        monkeypatch.setenv("ELEVENLABS_API_KEY", "el-key-012")
        monkeypatch.delenv("FFMPEG_PATH", raising=False)

        with patch("config.load_dotenv"):
            config = load_config()

        assert config.lalal_license_key == "lalal-key-123"
        assert config.deepgram_api_key == "dg-key-456"
        assert config.deepl_api_key == "deepl-key-789"
        assert config.elevenlabs_api_key == "el-key-012"

    def test_missing_keys_default_to_empty(self, monkeypatch):
        monkeypatch.delenv("LALAL_LICENSE_KEY", raising=False)
        monkeypatch.delenv("DEEPGRAM_API_KEY", raising=False)
        monkeypatch.delenv("DEEPL_API_KEY", raising=False)
        monkeypatch.delenv("ELEVENLABS_API_KEY", raising=False)
        monkeypatch.delenv("FFMPEG_PATH", raising=False)

        with patch("config.load_dotenv"), \
             patch("config.shutil.which", return_value=None):
            config = load_config()

        assert config.lalal_license_key == ""
        assert config.deepgram_api_key == ""

    def test_ffmpeg_path_from_env(self, monkeypatch):
        monkeypatch.setenv("FFMPEG_PATH", "/custom/bin/ffmpeg")
        monkeypatch.delenv("LALAL_LICENSE_KEY", raising=False)
        monkeypatch.delenv("DEEPGRAM_API_KEY", raising=False)
        monkeypatch.delenv("DEEPL_API_KEY", raising=False)
        monkeypatch.delenv("ELEVENLABS_API_KEY", raising=False)

        with patch("config.load_dotenv"):
            config = load_config()

        assert config.ffmpeg_path == "/custom/bin/ffmpeg"
        assert config.ffprobe_path == os.path.join("/custom/bin", "ffprobe")

    def test_ffmpeg_path_from_env_no_directory(self, monkeypatch):
        monkeypatch.setenv("FFMPEG_PATH", "ffmpeg")
        monkeypatch.delenv("LALAL_LICENSE_KEY", raising=False)
        monkeypatch.delenv("DEEPGRAM_API_KEY", raising=False)
        monkeypatch.delenv("DEEPL_API_KEY", raising=False)
        monkeypatch.delenv("ELEVENLABS_API_KEY", raising=False)

        with patch("config.load_dotenv"):
            config = load_config()

        assert config.ffmpeg_path == "ffmpeg"
        assert config.ffprobe_path == "ffprobe"

    def test_ffmpeg_discovered_via_which(self, monkeypatch):
        monkeypatch.delenv("FFMPEG_PATH", raising=False)
        monkeypatch.delenv("LALAL_LICENSE_KEY", raising=False)
        monkeypatch.delenv("DEEPGRAM_API_KEY", raising=False)
        monkeypatch.delenv("DEEPL_API_KEY", raising=False)
        monkeypatch.delenv("ELEVENLABS_API_KEY", raising=False)

        def mock_which(name):
            return f"/usr/bin/{name}" if name in ("ffmpeg", "ffprobe") else None

        with patch("config.load_dotenv"), \
             patch("config.shutil.which", side_effect=mock_which):
            config = load_config()

        assert config.ffmpeg_path == "/usr/bin/ffmpeg"
        assert config.ffprobe_path == "/usr/bin/ffprobe"


class TestValidateConfig:
    def test_valid_config_no_errors(self):
        config = Config(
            lalal_license_key="key",
            deepgram_api_key="key",
            deepl_api_key="key",
            elevenlabs_api_key="key",
            ffmpeg_path="ffmpeg",
            ffprobe_path="ffprobe",
        )
        with patch("config.shutil.which", return_value="/usr/bin/ffmpeg"), \
             patch("config.os.path.isfile", return_value=True):
            errors = validate_config(config)
        assert errors == []

    def test_missing_ffmpeg(self):
        config = Config(ffmpeg_path="nonexistent_ffmpeg", ffprobe_path="nonexistent_ffprobe")
        with patch("config.shutil.which", return_value=None), \
             patch("config.os.path.isfile", return_value=False):
            errors = validate_config(config)
        assert any("FFmpeg not found" in e for e in errors)
        assert any("FFprobe not found" in e for e in errors)

    def test_missing_api_keys_all_steps(self):
        config = Config(ffmpeg_path="ffmpeg", ffprobe_path="ffprobe")
        with patch("config.shutil.which", return_value="/usr/bin/ffmpeg"):
            errors = validate_config(config)
        assert any("LALAL_LICENSE_KEY" in e for e in errors)
        assert any("DEEPGRAM_API_KEY" in e for e in errors)
        assert any("DEEPL_API_KEY" in e for e in errors)
        assert any("ELEVENLABS_API_KEY" in e for e in errors)

    def test_validate_specific_steps_only(self):
        config = Config(
            deepgram_api_key="key",
            ffmpeg_path="ffmpeg",
            ffprobe_path="ffprobe",
        )
        with patch("config.shutil.which", return_value="/usr/bin/ffmpeg"):
            errors = validate_config(config, steps=["03_transcribe"])
        # Should only flag missing keys for step 03 (Deepgram is set)
        assert not any("DEEPGRAM_API_KEY" in e for e in errors)
        # Should NOT flag missing LALAL key since step 02 isn't requested
        assert not any("LALAL_LICENSE_KEY" in e for e in errors)

    def test_validate_step_02_only(self):
        config = Config(ffmpeg_path="ffmpeg", ffprobe_path="ffprobe")
        with patch("config.shutil.which", return_value="/usr/bin/ffmpeg"):
            errors = validate_config(config, steps=["02_separate_audio"])
        assert any("LALAL_LICENSE_KEY" in e for e in errors)
        assert not any("DEEPGRAM_API_KEY" in e for e in errors)
        assert not any("DEEPL_API_KEY" in e for e in errors)
        assert not any("ELEVENLABS_API_KEY" in e for e in errors)


class TestConfigDefaults:
    def test_default_values(self):
        config = Config()
        assert config.audio_sample_rate == 44100
        assert config.audio_channels == 1
        assert config.max_speedup == 1.15
        assert config.background_volume == 0.35
        assert config.max_retries == 3
        assert config.retry_base_delay == 1.0
        assert config.deepgram_model == "nova-3"
        assert config.lalal_poll_interval == 5
        assert config.lalal_filter_type == 2
