"""Tests for utils/costing.py — per-API cost estimators."""

import pytest

from utils.costing import (
    estimate_deepgram_cost,
    estimate_deepl_cost,
    estimate_elevenlabs_cost,
    estimate_lalal_cost,
    format_cost_summary,
)


class TestEstimateLalalCost:
    def test_one_minute(self):
        assert estimate_lalal_cost(60.0) == pytest.approx(0.30)

    def test_two_minutes(self):
        assert estimate_lalal_cost(120.0) == pytest.approx(0.60)

    def test_zero(self):
        assert estimate_lalal_cost(0.0) == 0.0

    def test_30_seconds(self):
        assert estimate_lalal_cost(30.0) == pytest.approx(0.15)


class TestEstimateDeepgramCost:
    def test_one_minute(self):
        assert estimate_deepgram_cost(60.0) == pytest.approx(0.0059)

    def test_zero(self):
        assert estimate_deepgram_cost(0.0) == 0.0

    def test_ten_minutes(self):
        assert estimate_deepgram_cost(600.0) == pytest.approx(0.059)


class TestEstimateDeeplCost:
    def test_one_million_chars(self):
        assert estimate_deepl_cost(1_000_000) == pytest.approx(25.0)

    def test_zero(self):
        assert estimate_deepl_cost(0) == 0.0

    def test_thousand_chars(self):
        assert estimate_deepl_cost(1000) == pytest.approx(0.025)


class TestEstimateElevenlabsCost:
    def test_one_thousand_chars(self):
        assert estimate_elevenlabs_cost(1000) == pytest.approx(0.30)

    def test_zero(self):
        assert estimate_elevenlabs_cost(0) == 0.0

    def test_500_chars(self):
        assert estimate_elevenlabs_cost(500) == pytest.approx(0.15)


class TestFormatCostSummary:
    def test_single_entry(self):
        result = format_cost_summary({"step1": 0.30})
        assert "step1: $0.3000" in result
        assert "TOTAL: $0.3000" in result

    def test_multiple_entries(self):
        costs = {"step1": 0.30, "step2": 0.0059, "step3": 0.025}
        result = format_cost_summary(costs)
        assert "step1: $0.3000" in result
        assert "step2: $0.0059" in result
        assert "step3: $0.0250" in result
        assert "TOTAL: $0.3309" in result

    def test_empty_dict(self):
        result = format_cost_summary({})
        assert "TOTAL: $0.0000" in result

    def test_zero_costs(self):
        result = format_cost_summary({"a": 0.0, "b": 0.0})
        assert "TOTAL: $0.0000" in result
