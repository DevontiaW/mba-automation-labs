"""Tests for accounting_primitives.policies: the P01 notebook's examples."""

import pytest

from accounting_primitives.policies import (
    Policy,
    PolicyEngine,
    adjusting_entry_no_cash,
    balanced_entry,
    fiscal_alignment,
    fit_quality,
    materiality_gate,
    provenance_required,
    relevant_range,
    route_by_confidence,
    variance_investigation,
)


def make_engine():
    e = PolicyEngine()
    e.register(balanced_entry())
    e.register(adjusting_entry_no_cash())
    e.register(provenance_required())
    e.register(materiality_gate(threshold=2_000))
    return e


class TestEngine:
    def test_clean_action_allowed(self):
        e = make_engine()
        d = e.evaluate("post wages accrual", {
            "entry_type": "adjusting", "accounts": ["Wage Expense", "Wages Payable"],
            "debits": 1_300, "credits": 1_300, "amount": 1_300,
            "provenance": "payroll calendar rule, April close",
        })
        assert d.outcome == "allowed" and not d.findings

    def test_block_beats_review(self):
        e = make_engine()
        d = e.evaluate("bad adjustment", {
            "entry_type": "adjusting", "accounts": ["Cash", "Revenue"],
            "debits": 5_000, "credits": 5_000, "amount": 5_000,
            "provenance": "x",
        })
        assert d.outcome == "blocked"
        assert "adjusting-entry-no-cash" in d.findings
        assert "materiality-gate" in d.findings  # still recorded

    def test_review_outcome(self):
        e = make_engine()
        d = e.evaluate("large entry", {
            "entry_type": "regular", "accounts": ["Cash", "Revenue"],
            "debits": 5_000, "credits": 5_000, "amount": 5_000,
            "provenance": "invoice 4471",
        })
        assert d.outcome == "review"

    def test_missing_provenance_blocks(self):
        e = make_engine()
        d = e.evaluate("mystery number", {"debits": 10, "credits": 10, "amount": 10})
        assert d.outcome == "blocked"
        assert "provenance-required" in d.findings

    def test_decision_log_reconstructable(self):
        e = make_engine()
        ctx = {"debits": 10, "credits": 10, "amount": 10, "provenance": "rule-7"}
        e.evaluate("a", ctx)
        assert e.log[0].context_seen == ctx  # what the agent saw, preserved

    def test_duplicate_registration_rejected(self):
        e = make_engine()
        with pytest.raises(ValueError, match="already registered"):
            e.register(balanced_entry())

    def test_bad_severity_rejected(self):
        with pytest.raises(ValueError, match="severity"):
            Policy("p", "d", "fatal", "src", lambda c: [])


class TestIndividualPolicies:
    def test_unbalanced_blocked(self):
        assert balanced_entry().check({"debits": 100, "credits": 90})

    def test_variance_band_needs_both_thresholds(self):
        p = variance_investigation(abs_threshold=1_000, pct_threshold=0.05)
        # big $ but tiny % of standard -> no flag
        assert not p.check({"variance": 1_500, "standard_cost": 100_000})
        # big $ AND big % -> flag
        assert p.check({"variance": 2_250, "standard_cost": 43_200})

    def test_fit_quality(self):
        p = fit_quality(0.70)
        assert not p.check({"r_squared": 0.997})
        assert p.check({"r_squared": 0.42})

    def test_relevant_range(self):
        p = relevant_range(500, 1_300)
        assert not p.check({"activity": 1_000})
        assert p.check({"activity": 2_000})

    def test_fiscal_alignment(self):
        p = fiscal_alignment()
        assert not p.check({"period_ends": ["2025-06-30", "2024-06-30"]})
        assert p.check({"period_ends": ["2025-06-30", "2025-12-31"]})


class TestConfidenceRouting:
    def test_three_lanes(self):
        assert route_by_confidence(0.99) == "auto_post"
        assert route_by_confidence(0.80) == "batch_review"
        assert route_by_confidence(0.40) == "manual_queue"

    def test_bounds_checked(self):
        with pytest.raises(ValueError, match="between"):
            route_by_confidence(1.5)
        with pytest.raises(ValueError, match="exceed"):
            route_by_confidence(0.9, auto_threshold=0.6, review_threshold=0.7)
