"""Tests for models.py — Segment and PipelineContext dataclasses."""

import json
import os

from models import PipelineContext, Segment


class TestSegment:
    def test_original_duration(self):
        seg = Segment(index=0, start=1.0, end=3.5)
        assert seg.original_duration == 2.5

    def test_original_duration_zero(self):
        seg = Segment(index=0, start=2.0, end=2.0)
        assert seg.original_duration == 0.0

    def test_defaults(self):
        seg = Segment(index=0, start=0.0, end=1.0)
        assert seg.speaker == ""
        assert seg.original_text == ""
        assert seg.translated_text == ""
        assert seg.gender == ""
        assert seg.voice_id == ""
        assert seg.tts_audio_path == ""
        assert seg.tts_duration == 0.0
        assert seg.aligned_audio_path == ""
        assert seg.aligned_duration == 0.0

    def test_to_dict(self):
        seg = Segment(index=1, start=0.5, end=2.0, speaker="speaker_0")
        d = seg.to_dict()
        assert d["index"] == 1
        assert d["start"] == 0.5
        assert d["end"] == 2.0
        assert d["speaker"] == "speaker_0"

    def test_from_dict(self):
        data = {
            "index": 2,
            "start": 1.0,
            "end": 3.0,
            "speaker": "speaker_1",
            "original_text": "hello",
            "translated_text": "hi",
            "gender": "male",
            "voice_id": "v1",
            "tts_audio_path": "/tmp/tts.wav",
            "tts_duration": 1.8,
            "aligned_audio_path": "/tmp/aligned.wav",
            "aligned_duration": 2.0,
        }
        seg = Segment.from_dict(data)
        assert seg.index == 2
        assert seg.original_text == "hello"
        assert seg.tts_duration == 1.8

    def test_round_trip(self):
        seg = Segment(
            index=0, start=0.5, end=2.0, speaker="speaker_0",
            original_text="test", translated_text="test_en",
            gender="female", voice_id="v1",
            tts_audio_path="/a.wav", tts_duration=1.3,
            aligned_audio_path="/b.wav", aligned_duration=1.5,
        )
        restored = Segment.from_dict(seg.to_dict())
        assert restored.index == seg.index
        assert restored.start == seg.start
        assert restored.end == seg.end
        assert restored.speaker == seg.speaker
        assert restored.original_text == seg.original_text
        assert restored.translated_text == seg.translated_text
        assert restored.gender == seg.gender
        assert restored.voice_id == seg.voice_id
        assert restored.tts_audio_path == seg.tts_audio_path
        assert restored.tts_duration == seg.tts_duration
        assert restored.aligned_audio_path == seg.aligned_audio_path
        assert restored.aligned_duration == seg.aligned_duration


class TestPipelineContext:
    def test_defaults(self):
        ctx = PipelineContext()
        assert ctx.input_video == ""
        assert ctx.source_language == "ko"
        assert ctx.work_dir == ""
        assert ctx.completed_steps == []
        assert ctx.segments == []
        assert ctx.total_cost == 0.0

    def test_to_dict(self):
        ctx = PipelineContext(
            input_video="/tmp/video.mp4",
            source_language="zh",
            completed_steps=["01_extract_audio"],
            total_cost=0.5,
        )
        d = ctx.to_dict()
        assert d["input_video"] == "/tmp/video.mp4"
        assert d["source_language"] == "zh"
        assert d["completed_steps"] == ["01_extract_audio"]
        assert d["total_cost"] == 0.5

    def test_to_dict_with_segments(self):
        ctx = PipelineContext(
            segments=[Segment(index=0, start=0.0, end=1.0, speaker="s0")],
        )
        d = ctx.to_dict()
        assert len(d["segments"]) == 1
        assert d["segments"][0]["speaker"] == "s0"

    def test_from_dict(self):
        data = {
            "input_video": "/v.mp4",
            "source_language": "ja",
            "work_dir": "/work",
            "completed_steps": ["01_extract_audio", "02_separate_audio"],
            "extracted_audio": "/a.wav",
            "vocals_audio": "",
            "background_audio": "",
            "segments": [{"index": 0, "start": 0.0, "end": 1.0, "speaker": "",
                          "original_text": "", "translated_text": "", "gender": "",
                          "voice_id": "", "tts_audio_path": "", "tts_duration": 0.0,
                          "aligned_audio_path": "", "aligned_duration": 0.0}],
            "stitched_audio": "",
            "mixed_audio": "",
            "output_video": "",
            "total_cost": 1.23,
        }
        ctx = PipelineContext.from_dict(data)
        assert ctx.source_language == "ja"
        assert len(ctx.completed_steps) == 2
        assert len(ctx.segments) == 1
        assert ctx.total_cost == 1.23

    def test_from_dict_missing_keys_uses_defaults(self):
        ctx = PipelineContext.from_dict({})
        assert ctx.input_video == ""
        assert ctx.source_language == "ko"
        assert ctx.segments == []
        assert ctx.total_cost == 0.0

    def test_round_trip(self):
        ctx = PipelineContext(
            input_video="/v.mp4",
            source_language="ko",
            work_dir="/work",
            completed_steps=["01_extract_audio"],
            extracted_audio="/a.wav",
            vocals_audio="/v.wav",
            background_audio="/b.wav",
            segments=[
                Segment(index=0, start=0.0, end=1.0, speaker="speaker_0"),
                Segment(index=1, start=1.0, end=2.0, speaker="speaker_1"),
            ],
            stitched_audio="/s.wav",
            mixed_audio="/m.wav",
            output_video="/o.mp4",
            total_cost=0.75,
        )
        restored = PipelineContext.from_dict(ctx.to_dict())
        assert restored.input_video == ctx.input_video
        assert len(restored.segments) == 2
        assert restored.segments[1].speaker == "speaker_1"
        assert restored.total_cost == ctx.total_cost

    def test_save_and_load(self, work_dir):
        ctx = PipelineContext(
            work_dir=work_dir,
            input_video="test.mp4",
            source_language="zh",
            completed_steps=["01_extract_audio"],
            segments=[Segment(index=0, start=0.0, end=1.0, speaker="s0")],
            total_cost=0.42,
        )
        ctx.save()

        state_path = os.path.join(work_dir, "pipeline_state.json")
        assert os.path.isfile(state_path)

        loaded = PipelineContext.load(work_dir)
        assert loaded.input_video == "test.mp4"
        assert loaded.source_language == "zh"
        assert loaded.completed_steps == ["01_extract_audio"]
        assert len(loaded.segments) == 1
        assert loaded.total_cost == 0.42

    def test_save_creates_valid_json(self, work_dir):
        ctx = PipelineContext(work_dir=work_dir)
        ctx.save()
        state_path = os.path.join(work_dir, "pipeline_state.json")
        with open(state_path, "r", encoding="utf-8") as f:
            data = json.load(f)
        assert isinstance(data, dict)
        assert "segments" in data

    def test_empty_segments_round_trip(self):
        ctx = PipelineContext(segments=[])
        d = ctx.to_dict()
        assert d["segments"] == []
        restored = PipelineContext.from_dict(d)
        assert restored.segments == []

    def test_completed_steps_list_independence(self):
        """Ensure completed_steps default factory creates independent lists."""
        ctx1 = PipelineContext()
        ctx2 = PipelineContext()
        ctx1.completed_steps.append("step1")
        assert ctx2.completed_steps == []
