"""Orchestrator — CLI entry point for the video dubbing pipeline."""

import argparse
import os
import sys
import time
from datetime import datetime

from config import load_config, validate_config
from logger import StepTracker, get_logger
from models import PipelineContext
from utils.costing import format_cost_summary

import importlib

log = get_logger()

# Pipeline steps in order
STEPS = [
    ("01_extract_audio", "01_extract_audio"),
    ("02_separate_audio", "02_separate_audio_lalal"),
    ("03_transcribe", "03_transcribe_deepgram"),
    ("04_assign_speakers", "04_assign_speakers"),
    ("05_translate", "05_translate_deepl"),
    ("06_tts", "06_tts_elevenlabs"),
    ("07_align_segments", "07_align_segments"),
    ("08_stitch_audio", "08_stitch_audio"),
    ("09_mix_audio", "09_mix_audio_ffmpeg"),
    ("10_mux_video", "10_mux_video_ffmpeg"),
]


def find_latest_work_dir(input_video: str) -> str | None:
    """Find the most recent work directory for a given input video."""
    base_name = os.path.splitext(os.path.basename(input_video))[0]
    work_root = os.path.join(os.path.dirname(os.path.abspath(__file__)), "work")
    if not os.path.isdir(work_root):
        return None

    # Find directories matching this video's name
    candidates = []
    for d in os.listdir(work_root):
        if d.startswith(base_name + "_"):
            full = os.path.join(work_root, d)
            if os.path.isdir(full) and os.path.isfile(os.path.join(full, "pipeline_state.json")):
                candidates.append(full)

    if not candidates:
        return None

    # Return most recently modified
    return max(candidates, key=os.path.getmtime)


def create_work_dir(input_video: str) -> str:
    """Create a timestamped work directory."""
    base_name = os.path.splitext(os.path.basename(input_video))[0]
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    work_dir = os.path.join(
        os.path.dirname(os.path.abspath(__file__)),
        "work",
        f"{base_name}_{timestamp}",
    )
    os.makedirs(work_dir, exist_ok=True)
    return work_dir


def main() -> None:
    parser = argparse.ArgumentParser(
        description="AI Video Dubbing Pipeline — translate and dub video dialogue"
    )
    parser.add_argument("input_video", help="Path to input MP4 video")
    parser.add_argument(
        "--language", "-l",
        default="ko",
        choices=["ko", "zh", "ja", "auto"],
        help="Source language (default: ko)",
    )
    parser.add_argument(
        "--resume", "-r",
        action="store_true",
        help="Resume from last checkpoint",
    )
    args = parser.parse_args()

    # Validate input file
    if not os.path.isfile(args.input_video):
        log.error(f"Input file not found: {args.input_video}")
        sys.exit(1)

    input_video = os.path.abspath(args.input_video)

    # Load and validate config
    config = load_config()
    errors = validate_config(config)
    if errors:
        log.error("Configuration errors:")
        for err in errors:
            log.error(f"  - {err}")
        sys.exit(1)

    # Set up pipeline context
    if args.resume:
        work_dir = find_latest_work_dir(input_video)
        if work_dir:
            log.info(f"Resuming from: {work_dir}")
            ctx = PipelineContext.load(work_dir)
        else:
            log.warning("No previous run found, starting fresh")
            work_dir = create_work_dir(input_video)
            ctx = PipelineContext(
                input_video=input_video,
                source_language=args.language,
                work_dir=work_dir,
            )
    else:
        work_dir = create_work_dir(input_video)
        ctx = PipelineContext(
            input_video=input_video,
            source_language=args.language,
            work_dir=work_dir,
        )

    log.info(f"Input: {input_video}")
    log.info(f"Language: {ctx.source_language}")
    log.info(f"Work dir: {ctx.work_dir}")
    log.info(f"{'='*60}")

    # Run pipeline steps
    pipeline_start = time.time()
    step_costs: dict[str, float] = {}

    for step_name, module_name in STEPS:
        # Skip completed steps on resume
        if step_name in ctx.completed_steps:
            log.info(f"[{step_name}] Skipping (already completed)")
            continue

        # Import and run the step module
        module = importlib.import_module(module_name)
        tracker = StepTracker(step_name, log)

        try:
            with tracker:
                module.run(ctx, config, tracker)
        except Exception as e:
            log.error(f"Pipeline failed at step '{step_name}': {e}")
            # Save state so we can resume
            ctx.save()
            log.info(f"State saved. Resume with: python main.py {input_video} --resume")
            sys.exit(1)

        # Mark step complete and save state
        ctx.completed_steps.append(step_name)
        ctx.total_cost += tracker.cost
        step_costs[step_name] = tracker.cost
        ctx.save()

    # Summary
    elapsed = time.time() - pipeline_start
    log.info(f"{'='*60}")
    log.info(f"Pipeline complete in {elapsed:.1f}s")
    log.info(f"Output: {ctx.output_video}")
    log.info(f"Cost breakdown:\n{format_cost_summary(step_costs)}")


if __name__ == "__main__":
    main()
