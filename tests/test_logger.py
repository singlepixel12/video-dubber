"""Tests for logger.py — get_logger and StepTracker."""

import logging
import time

from logger import StepTracker, get_logger


class TestGetLogger:
    def test_returns_logger(self):
        log = get_logger("test_logger_1")
        assert isinstance(log, logging.Logger)
        assert log.name == "test_logger_1"

    def test_idempotent_same_name(self):
        log1 = get_logger("test_logger_2")
        log2 = get_logger("test_logger_2")
        assert log1 is log2

    def test_adds_handler_only_once(self):
        name = "test_logger_3"
        # Clear any existing handlers
        logger = logging.getLogger(name)
        logger.handlers.clear()

        log1 = get_logger(name)
        handler_count = len(log1.handlers)
        log2 = get_logger(name)
        assert len(log2.handlers) == handler_count

    def test_default_name(self):
        log = get_logger()
        assert log.name == "dubber"

    def test_log_level_is_info(self):
        log = get_logger("test_logger_4")
        assert log.level == logging.INFO


class TestStepTracker:
    def test_basic_context_manager(self):
        with StepTracker("test_step") as tracker:
            assert tracker.step_name == "test_step"
        assert tracker.end_time > tracker.start_time

    def test_elapsed_property(self):
        with StepTracker("elapsed_test") as tracker:
            time.sleep(0.05)
            assert tracker.elapsed >= 0.04

    def test_add_cost(self):
        with StepTracker("cost_test") as tracker:
            tracker.add_cost(0.5)
            tracker.add_cost(0.3)
        assert tracker.cost == 0.8

    def test_cost_starts_at_zero(self):
        tracker = StepTracker("zero_cost")
        assert tracker.cost == 0.0

    def test_logs_start_message(self, capfd):
        log = get_logger("tracker_log_test")
        with StepTracker("my_step", logger=log):
            pass
        captured = capfd.readouterr()
        assert "[my_step] Starting..." in captured.out

    def test_logs_done_message(self, capfd):
        log = get_logger("tracker_done_test")
        with StepTracker("done_step", logger=log):
            pass
        captured = capfd.readouterr()
        assert "[done_step] Done in" in captured.out

    def test_logs_cost_when_nonzero(self, capfd):
        log = get_logger("tracker_cost_log")
        with StepTracker("cost_step", logger=log) as tracker:
            tracker.add_cost(1.23)
        captured = capfd.readouterr()
        assert "$1.2300" in captured.out

    def test_logs_no_cost_when_zero(self, capfd):
        log = get_logger("tracker_nocost_log")
        with StepTracker("nocost_step", logger=log):
            pass
        captured = capfd.readouterr()
        assert "$" not in captured.out

    def test_logs_error_on_exception(self, capfd):
        log = get_logger("tracker_error_log")
        try:
            with StepTracker("fail_step", logger=log):
                raise ValueError("test error")
        except ValueError:
            pass
        captured = capfd.readouterr()
        assert "[fail_step] FAILED" in captured.out
        assert "ValueError" in captured.out
        assert "test error" in captured.out

    def test_exception_propagates(self):
        with pytest.raises(RuntimeError, match="boom"):
            with StepTracker("propagate_test"):
                raise RuntimeError("boom")

    def test_uses_default_logger(self):
        tracker = StepTracker("default_logger_test")
        assert tracker.logger.name == "dubber"


import pytest
