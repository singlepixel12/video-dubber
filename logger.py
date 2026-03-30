"""Structured logging and StepTracker context manager."""

import logging
import sys
import time


def get_logger(name: str = "dubber") -> logging.Logger:
    """Get a configured logger."""
    logger = logging.getLogger(name)
    if not logger.handlers:
        handler = logging.StreamHandler(sys.stdout)
        formatter = logging.Formatter(
            "%(asctime)s | %(levelname)-7s | %(message)s",
            datefmt="%H:%M:%S",
        )
        handler.setFormatter(formatter)
        logger.addHandler(handler)
        logger.setLevel(logging.INFO)
    return logger


class StepTracker:
    """Context manager that tracks step execution time and cost."""

    def __init__(self, step_name: str, logger: logging.Logger | None = None):
        self.step_name = step_name
        self.logger = logger or get_logger()
        self.start_time: float = 0
        self.end_time: float = 0
        self.cost: float = 0.0

    def __enter__(self) -> "StepTracker":
        self.start_time = time.time()
        self.logger.info(f"[{self.step_name}] Starting...")
        return self

    def __exit__(self, exc_type, exc_val, exc_tb) -> None:
        self.end_time = time.time()
        elapsed = self.end_time - self.start_time
        if exc_type:
            self.logger.error(
                f"[{self.step_name}] FAILED after {elapsed:.1f}s — {exc_type.__name__}: {exc_val}"
            )
        else:
            cost_str = f" (${self.cost:.4f})" if self.cost > 0 else ""
            self.logger.info(f"[{self.step_name}] Done in {elapsed:.1f}s{cost_str}")

    def add_cost(self, amount: float) -> None:
        """Add cost incurred during this step."""
        self.cost += amount

    @property
    def elapsed(self) -> float:
        """Seconds elapsed since step started."""
        return time.time() - self.start_time
