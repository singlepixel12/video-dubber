"""Step 02: Separate audio into vocals + background using LALAL.AI API."""

import os
import time

from config import Config
from logger import StepTracker, get_logger
from models import PipelineContext
from utils.audio import validate_audio_file
from utils.costing import estimate_lalal_cost
from utils.ffmpeg import get_duration
from utils.retry import download_file, requests_with_retry

STEP_NAME = "02_separate_audio"

log = get_logger()


def run(ctx: PipelineContext, config: Config, tracker: StepTracker) -> None:
    """Upload audio to LALAL.AI, poll for completion, download vocals + background."""
    validate_audio_file(ctx.extracted_audio)

    vocals_path = os.path.join(ctx.work_dir, "02_vocals.wav")
    background_path = os.path.join(ctx.work_dir, "02_background.wav")

    api_base = config.lalal_api_base
    headers = {"X-License-Key": config.lalal_license_key}

    # Step 1: Upload the audio file
    log.info("Uploading audio to LALAL.AI...")
    with open(ctx.extracted_audio, "rb") as f:
        upload_resp = requests_with_retry(
            "POST",
            f"{api_base}/upload/",
            headers=headers,
            files={"file": ("audio.wav", f, "audio/wav")},
            max_retries=config.max_retries,
            base_delay=config.retry_base_delay,
        )
    upload_data = upload_resp.json()
    file_id = upload_data["id"]
    log.info(f"Uploaded file ID: {file_id}")

    # Step 2: Start the split/demuser process
    log.info("Starting vocal separation...")
    requests_with_retry(
        "POST",
        f"{api_base}/split/",
        headers=headers,
        json={
            "id": file_id,
            "filter": config.lalal_filter_type,
            "stem": "vocals",
        },
        max_retries=config.max_retries,
        base_delay=config.retry_base_delay,
    )

    # Step 3: Poll for completion
    log.info("Polling for separation results...")
    while True:
        time.sleep(config.lalal_poll_interval)
        check_resp = requests_with_retry(
            "POST",
            f"{api_base}/check/",
            headers=headers,
            json={"id": file_id},
            max_retries=config.max_retries,
            base_delay=config.retry_base_delay,
        )
        check_data = check_resp.json()
        task = check_data.get("task", {})
        state = task.get("state", "")

        if state == "error":
            raise RuntimeError(f"LALAL.AI separation failed: {check_data}")
        if state == "success":
            log.info("Separation complete!")
            break
        log.info(f"  Status: {state} (elapsed: {tracker.elapsed:.0f}s)")

    # Step 4: Download results
    result = task.get("result", {})
    vocals_url = result.get("vocals", {}).get("url")
    background_url = result.get("background", {}).get("url")

    if not vocals_url or not background_url:
        raise RuntimeError(f"Missing download URLs in LALAL.AI response: {result}")

    download_file(vocals_url, vocals_path)
    download_file(background_url, background_path)

    # Cost tracking
    duration = get_duration(ctx.extracted_audio, config.ffprobe_path)
    cost = estimate_lalal_cost(duration)
    tracker.add_cost(cost)

    ctx.vocals_audio = vocals_path
    ctx.background_audio = background_path
