"""Step 05: Translate segments to English using DeepL."""

import deepl

from config import Config
from logger import StepTracker, get_logger
from models import PipelineContext
from utils.costing import estimate_deepl_cost

STEP_NAME = "05_translate"

log = get_logger()

BATCH_SIZE = 50


def run(ctx: PipelineContext, config: Config, tracker: StepTracker) -> None:
    """Batch translate all segment texts to English."""
    if not ctx.segments:
        log.warning("No segments to translate!")
        return

    translator = deepl.Translator(config.deepl_api_key)

    # Batch translate in groups of BATCH_SIZE
    total_chars = 0
    for batch_start in range(0, len(ctx.segments), BATCH_SIZE):
        batch = ctx.segments[batch_start : batch_start + BATCH_SIZE]
        texts = [seg.original_text for seg in batch]
        total_chars += sum(len(t) for t in texts)

        log.info(
            f"Translating batch {batch_start // BATCH_SIZE + 1} "
            f"({len(batch)} segments)..."
        )

        results = translator.translate_text(
            texts,
            target_lang="EN-US",
        )

        for seg, result in zip(batch, results):
            seg.translated_text = result.text

    log.info(f"Translated {len(ctx.segments)} segments ({total_chars} chars)")

    # Cost tracking
    cost = estimate_deepl_cost(total_chars)
    tracker.add_cost(cost)
