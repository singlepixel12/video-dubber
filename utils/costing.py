"""Per-API cost estimators."""


def estimate_lalal_cost(duration_seconds: float) -> float:
    """Estimate LALAL.AI cost. Flat rate per file on their license plans."""
    # LALAL.AI uses a license/credit model — approximately $0.30 per minute
    return (duration_seconds / 60.0) * 0.30


def estimate_deepgram_cost(duration_seconds: float) -> float:
    """Estimate Deepgram cost. Nova-3 with diarization: ~$0.0059/min."""
    return (duration_seconds / 60.0) * 0.0059


def estimate_deepl_cost(char_count: int) -> float:
    """Estimate DeepL cost. Free tier: $0. Pro: $25/1M chars."""
    # Free tier has 500K chars/month — assume free for MVP
    return (char_count / 1_000_000) * 25.0


def estimate_elevenlabs_cost(char_count: int) -> float:
    """Estimate ElevenLabs cost. ~$0.30 per 1K characters."""
    return (char_count / 1000) * 0.30


def format_cost_summary(costs: dict[str, float]) -> str:
    """Format a cost summary dict into a readable string."""
    lines = []
    total = 0.0
    for name, cost in costs.items():
        lines.append(f"  {name}: ${cost:.4f}")
        total += cost
    lines.append(f"  TOTAL: ${total:.4f}")
    return "\n".join(lines)
