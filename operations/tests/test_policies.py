"""Tests for operations_primitives.policies: the P01 notebook's examples."""

import pytest

from operations_primitives.policies import (
    Policy,
    PolicyEngine,
    demand_variance_disclosed,
    forecast_error_gate,
    model_type_disclosed,
    queueing_stability_required,
    relevant_range,
    route_by_confidence,
    service_level_definition_stated,
    steady_state_required,
)


def make_engine():
    e = PolicyEngine()
    e.register(queueing_stability_required())
    e.register(model_type_disclosed())
    e.register(demand_variance_disclosed())
    e.register(service_level_definition_stated())
    return e


class TestEngine:
    def test_clean_queueing_claim_allowed(self):
        e = make_engine()
        d = e.evaluate("report spring-rush wait time", {
            "result_type": "queueing", "model": "M/M/s (Erlang C, s=4)", "rho": 0.5625,
        })
        assert d.outcome == "allowed" and not d.findings

    def test_block_beats_review(self):
        e = make_engine()
        d = e.evaluate("report an unstable queue with no model stated", {
            "result_type": "queueing", "rho": 1.2,
        })
        assert d.outcome == "blocked"
        assert "queueing-stability-required" in d.findings
        assert "model-type-disclosed" in d.findings  # still recorded

    def test_review_outcome_for_undisclosed_model(self):
        e = make_engine()
        d = e.evaluate("wait-time claim, model unstated", {
            "result_type": "queueing", "model": None, "rho": 0.6,
        })
        assert d.outcome == "review"
        assert "model-type-disclosed" in d.findings

    def test_missing_demand_variance_blocks(self):
        e = make_engine()
        d = e.evaluate("safety stock number with no variance stated", {
            "claim_type": "safety_stock", "sigma_demand": None,
        })
        assert d.outcome == "blocked"
        assert "demand-variance-disclosed" in d.findings

    def test_decision_log_reconstructable(self):
        e = make_engine()
        ctx = {"result_type": "queueing", "model": "M/M/1", "rho": 0.5}
        e.evaluate("a", ctx)
        assert e.log[0].context_seen == ctx  # what the agent saw, preserved

    def test_duplicate_registration_rejected(self):
        e = make_engine()
        with pytest.raises(ValueError, match="already registered"):
            e.register(queueing_stability_required())

    def test_bad_severity_rejected(self):
        with pytest.raises(ValueError, match="severity"):
            Policy("p", "d", "fatal", "src", lambda c: [])


class TestIndividualPolicies:
    def test_queueing_stability_required(self):
        p = queueing_stability_required()
        assert not p.check({"rho": 0.9})
        assert p.check({"rho": 1.0})

    def test_model_type_disclosed(self):
        p = model_type_disclosed()
        assert not p.check({"result_type": "queueing", "model": "M/M/1"})
        assert p.check({"result_type": "queueing", "model": None})
        assert not p.check({"result_type": "inventory"})  # rule is scoped to queueing claims

    def test_demand_variance_disclosed(self):
        p = demand_variance_disclosed()
        assert not p.check({"claim_type": "safety_stock", "sigma_demand": 25})
        assert p.check({"claim_type": "safety_stock", "sigma_demand": None})

    def test_service_level_definition_stated(self):
        p = service_level_definition_stated()
        assert not p.check({"claim_type": "service_level", "service_level_type": "cycle service level"})
        assert p.check({"claim_type": "service_level", "service_level_type": None})

    def test_relevant_range(self):
        p = relevant_range(500, 1_300)
        assert not p.check({"activity": 1_000})
        assert p.check({"activity": 2_000})

    def test_forecast_error_gate(self):
        p = forecast_error_gate(max_mape=0.10)
        assert not p.check({"mape": 0.06})
        assert p.check({"mape": 0.15})

    def test_steady_state_required(self):
        p = steady_state_required()
        assert not p.check({"system_state": "steady"})
        assert p.check({"system_state": "transient"})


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
