"""Step 04: Assign speakers to male/female voices."""

import json
import os

from config import Config
from logger import StepTracker, get_logger
from models import PipelineContext

STEP_NAME = "04_assign_speakers"

log = get_logger()


def run(ctx: PipelineContext, config: Config, tracker: StepTracker) -> None:
    """Map speaker labels to male/female voices. Saves editable speaker_map.json."""
    speaker_map_path = os.path.join(ctx.work_dir, "speaker_map.json")

    # Collect unique speakers
    speakers = sorted(set(seg.speaker for seg in ctx.segments))
    log.info(f"Found {len(speakers)} unique speakers: {speakers}")

    # Check for existing speaker map (user may have edited it)
    if os.path.isfile(speaker_map_path):
        log.info(f"Loading existing speaker map: {speaker_map_path}")
        with open(speaker_map_path, "r", encoding="utf-8") as f:
            speaker_map = json.load(f)
    else:
        # Round-robin assignment: first speaker = female, second = male, etc.
        speaker_map = {}
        for i, speaker in enumerate(speakers):
            gender = "female" if i % 2 == 0 else "male"
            speaker_map[speaker] = {
                "gender": gender,
                "voice_id": config.female_voice_id if gender == "female" else config.male_voice_id,
            }

        # Save for user editing
        with open(speaker_map_path, "w", encoding="utf-8") as f:
            json.dump(speaker_map, f, indent=2)
        log.info(f"Saved speaker map to: {speaker_map_path}")
        log.info("Edit this file and re-run with --resume to change voice assignments.")

    # Apply mapping to segments
    for seg in ctx.segments:
        mapping = speaker_map.get(seg.speaker, {})
        seg.gender = mapping.get("gender", "female")
        seg.voice_id = mapping.get("voice_id", config.female_voice_id)

    for speaker, mapping in speaker_map.items():
        log.info(f"  {speaker} → {mapping['gender']} ({mapping['voice_id'][:8]}...)")
