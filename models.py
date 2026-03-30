"""PipelineContext and Segment dataclasses for the dubbing pipeline."""

import json
from dataclasses import dataclass, field
from pathlib import Path


@dataclass
class Segment:
    """A single speech segment with timing, text, and audio info."""

    index: int
    start: float  # seconds
    end: float  # seconds
    speaker: str = ""  # e.g. "speaker_0"
    original_text: str = ""
    translated_text: str = ""
    gender: str = ""  # "male" or "female"
    voice_id: str = ""
    tts_audio_path: str = ""
    tts_duration: float = 0.0
    aligned_audio_path: str = ""
    aligned_duration: float = 0.0

    @property
    def original_duration(self) -> float:
        return self.end - self.start

    def to_dict(self) -> dict:
        return {
            "index": self.index,
            "start": self.start,
            "end": self.end,
            "speaker": self.speaker,
            "original_text": self.original_text,
            "translated_text": self.translated_text,
            "gender": self.gender,
            "voice_id": self.voice_id,
            "tts_audio_path": self.tts_audio_path,
            "tts_duration": self.tts_duration,
            "aligned_audio_path": self.aligned_audio_path,
            "aligned_duration": self.aligned_duration,
        }

    @classmethod
    def from_dict(cls, data: dict) -> "Segment":
        return cls(**data)


@dataclass
class PipelineContext:
    """Shared state across all pipeline steps."""

    input_video: str = ""
    source_language: str = "ko"
    work_dir: str = ""
    completed_steps: list[str] = field(default_factory=list)

    # Step 01
    extracted_audio: str = ""

    # Step 02
    vocals_audio: str = ""
    background_audio: str = ""

    # Step 03 + 04 + 05 + 06 + 07
    segments: list[Segment] = field(default_factory=list)

    # Step 08
    stitched_audio: str = ""

    # Step 09
    mixed_audio: str = ""

    # Step 10
    output_video: str = ""

    # Cost tracking
    total_cost: float = 0.0

    def to_dict(self) -> dict:
        return {
            "input_video": self.input_video,
            "source_language": self.source_language,
            "work_dir": self.work_dir,
            "completed_steps": self.completed_steps,
            "extracted_audio": self.extracted_audio,
            "vocals_audio": self.vocals_audio,
            "background_audio": self.background_audio,
            "segments": [s.to_dict() for s in self.segments],
            "stitched_audio": self.stitched_audio,
            "mixed_audio": self.mixed_audio,
            "output_video": self.output_video,
            "total_cost": self.total_cost,
        }

    @classmethod
    def from_dict(cls, data: dict) -> "PipelineContext":
        segments = [Segment.from_dict(s) for s in data.get("segments", [])]
        return cls(
            input_video=data.get("input_video", ""),
            source_language=data.get("source_language", "ko"),
            work_dir=data.get("work_dir", ""),
            completed_steps=data.get("completed_steps", []),
            extracted_audio=data.get("extracted_audio", ""),
            vocals_audio=data.get("vocals_audio", ""),
            background_audio=data.get("background_audio", ""),
            segments=segments,
            stitched_audio=data.get("stitched_audio", ""),
            mixed_audio=data.get("mixed_audio", ""),
            output_video=data.get("output_video", ""),
            total_cost=data.get("total_cost", 0.0),
        )

    def save(self) -> None:
        """Save pipeline state to JSON in work_dir."""
        state_path = Path(self.work_dir) / "pipeline_state.json"
        state_path.write_text(json.dumps(self.to_dict(), indent=2), encoding="utf-8")

    @classmethod
    def load(cls, work_dir: str) -> "PipelineContext":
        """Load pipeline state from JSON in work_dir."""
        state_path = Path(work_dir) / "pipeline_state.json"
        data = json.loads(state_path.read_text(encoding="utf-8"))
        return cls.from_dict(data)
