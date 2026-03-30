"""Tests for 04_assign_speakers.py — speaker assignment logic."""

import importlib
import json
import os

import pytest

from config import Config
from logger import StepTracker
from models import PipelineContext, Segment

step_04 = importlib.import_module("04_assign_speakers")


class TestAssignSpeakers:
    def test_single_speaker_female(self, work_dir, mock_config):
        segments = [
            Segment(index=0, start=0.0, end=1.0, speaker="speaker_0"),
        ]
        ctx = PipelineContext(work_dir=work_dir, segments=segments)
        tracker = StepTracker("04_assign_speakers")

        with tracker:
            step_04.run(ctx, mock_config, tracker)

        assert ctx.segments[0].gender == "female"
        assert ctx.segments[0].voice_id == mock_config.female_voice_id

    def test_two_speakers_alternating(self, work_dir, mock_config):
        segments = [
            Segment(index=0, start=0.0, end=1.0, speaker="speaker_0"),
            Segment(index=1, start=1.5, end=2.5, speaker="speaker_1"),
        ]
        ctx = PipelineContext(work_dir=work_dir, segments=segments)
        tracker = StepTracker("04_assign_speakers")

        with tracker:
            step_04.run(ctx, mock_config, tracker)

        assert ctx.segments[0].gender == "female"
        assert ctx.segments[1].gender == "male"
        assert ctx.segments[0].voice_id == mock_config.female_voice_id
        assert ctx.segments[1].voice_id == mock_config.male_voice_id

    def test_three_speakers_round_robin(self, work_dir, mock_config):
        segments = [
            Segment(index=0, start=0.0, end=1.0, speaker="speaker_0"),
            Segment(index=1, start=1.0, end=2.0, speaker="speaker_1"),
            Segment(index=2, start=2.0, end=3.0, speaker="speaker_2"),
        ]
        ctx = PipelineContext(work_dir=work_dir, segments=segments)
        tracker = StepTracker("04_assign_speakers")

        with tracker:
            step_04.run(ctx, mock_config, tracker)

        assert ctx.segments[0].gender == "female"  # speaker_0 → even index
        assert ctx.segments[1].gender == "male"     # speaker_1 → odd index
        assert ctx.segments[2].gender == "female"   # speaker_2 → even index

    def test_creates_speaker_map_json(self, work_dir, mock_config):
        segments = [
            Segment(index=0, start=0.0, end=1.0, speaker="speaker_0"),
            Segment(index=1, start=1.0, end=2.0, speaker="speaker_1"),
        ]
        ctx = PipelineContext(work_dir=work_dir, segments=segments)
        tracker = StepTracker("04_assign_speakers")

        with tracker:
            step_04.run(ctx, mock_config, tracker)

        map_path = os.path.join(work_dir, "speaker_map.json")
        assert os.path.isfile(map_path)
        with open(map_path, "r", encoding="utf-8") as f:
            speaker_map = json.load(f)
        assert "speaker_0" in speaker_map
        assert "speaker_1" in speaker_map
        assert speaker_map["speaker_0"]["gender"] == "female"
        assert speaker_map["speaker_1"]["gender"] == "male"

    def test_existing_speaker_map_override(self, work_dir, mock_config):
        # Pre-create speaker map with custom assignments
        map_path = os.path.join(work_dir, "speaker_map.json")
        custom_map = {
            "speaker_0": {"gender": "male", "voice_id": "custom_male_voice"},
            "speaker_1": {"gender": "female", "voice_id": "custom_female_voice"},
        }
        with open(map_path, "w", encoding="utf-8") as f:
            json.dump(custom_map, f)

        segments = [
            Segment(index=0, start=0.0, end=1.0, speaker="speaker_0"),
            Segment(index=1, start=1.0, end=2.0, speaker="speaker_1"),
        ]
        ctx = PipelineContext(work_dir=work_dir, segments=segments)
        tracker = StepTracker("04_assign_speakers")

        with tracker:
            step_04.run(ctx, mock_config, tracker)

        assert ctx.segments[0].gender == "male"
        assert ctx.segments[0].voice_id == "custom_male_voice"
        assert ctx.segments[1].gender == "female"
        assert ctx.segments[1].voice_id == "custom_female_voice"

    def test_unknown_speaker_defaults_to_female(self, work_dir, mock_config):
        # Speaker not in map falls back to default
        map_path = os.path.join(work_dir, "speaker_map.json")
        custom_map = {
            "speaker_0": {"gender": "male", "voice_id": "v1"},
        }
        with open(map_path, "w", encoding="utf-8") as f:
            json.dump(custom_map, f)

        segments = [
            Segment(index=0, start=0.0, end=1.0, speaker="speaker_0"),
            Segment(index=1, start=1.0, end=2.0, speaker="speaker_99"),  # Not in map
        ]
        ctx = PipelineContext(work_dir=work_dir, segments=segments)
        tracker = StepTracker("04_assign_speakers")

        with tracker:
            step_04.run(ctx, mock_config, tracker)

        assert ctx.segments[0].gender == "male"
        assert ctx.segments[1].gender == "female"  # Default
        assert ctx.segments[1].voice_id == mock_config.female_voice_id

    def test_no_cost(self, work_dir, mock_config):
        ctx = PipelineContext(
            work_dir=work_dir,
            segments=[Segment(index=0, start=0.0, end=1.0, speaker="speaker_0")],
        )
        tracker = StepTracker("04_assign_speakers")

        with tracker:
            step_04.run(ctx, mock_config, tracker)

        assert tracker.cost == 0.0

    def test_empty_segments(self, work_dir, mock_config):
        ctx = PipelineContext(work_dir=work_dir, segments=[])
        tracker = StepTracker("04_assign_speakers")

        with tracker:
            step_04.run(ctx, mock_config, tracker)

        map_path = os.path.join(work_dir, "speaker_map.json")
        assert os.path.isfile(map_path)

    def test_same_speaker_multiple_segments(self, work_dir, mock_config):
        segments = [
            Segment(index=0, start=0.0, end=1.0, speaker="speaker_0"),
            Segment(index=1, start=1.0, end=2.0, speaker="speaker_0"),
            Segment(index=2, start=2.0, end=3.0, speaker="speaker_0"),
        ]
        ctx = PipelineContext(work_dir=work_dir, segments=segments)
        tracker = StepTracker("04_assign_speakers")

        with tracker:
            step_04.run(ctx, mock_config, tracker)

        # All segments should have same gender
        for seg in ctx.segments:
            assert seg.gender == "female"
            assert seg.voice_id == mock_config.female_voice_id
