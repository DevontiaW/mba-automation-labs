"""Tests for accounting_primitives.abc_costing: the M05 notebook's examples."""

import pytest

from accounting_primitives.abc_costing import Activity, assign_overhead

# Kestrel bookcase lines (M05 running example): standard (high volume)
# vs custom (low volume).
ACTIVITIES = [
    Activity("machining", cost=180_000, driver_total=12_000),   # machine hours
    Activity("setups", cost=90_000, driver_total=150),          # setups
    Activity("inspection", cost=30_000, driver_total=1_000),    # inspection hrs
]
USAGE = {
    "standard": {"machining": 9_600, "setups": 30, "inspection": 400},
    "custom": {"machining": 2_400, "setups": 120, "inspection": 600},
}


class TestActivityRates:
    def test_rates(self):
        rates = {a.name: a.rate for a in ACTIVITIES}
        assert rates["machining"] == pytest.approx(15.00)
        assert rates["setups"] == pytest.approx(600.00)
        assert rates["inspection"] == pytest.approx(30.00)

    def test_zero_driver_rejected(self):
        with pytest.raises(ValueError, match="driver"):
            Activity("empty", cost=100, driver_total=0)


class TestAssignment:
    def test_abc_assignment(self):
        assigned = assign_overhead(ACTIVITIES, USAGE)
        assert assigned["standard"] == pytest.approx(174_000)
        assert assigned["custom"] == pytest.approx(126_000)

    def test_assignment_exhausts_pools(self):
        assigned = assign_overhead(ACTIVITIES, USAGE)
        assert sum(assigned.values()) == pytest.approx(
            sum(a.cost for a in ACTIVITIES)
        )

    def test_unit_overhead_reveals_cross_subsidy(self):
        assigned = assign_overhead(ACTIVITIES, USAGE)
        std_unit = assigned["standard"] / 8_000
        custom_unit = assigned["custom"] / 2_000
        assert std_unit == pytest.approx(21.75)
        assert custom_unit == pytest.approx(63.00)
        # plantwide by machine hours says both lines cost the same per unit:
        plantwide_rate = 300_000 / 12_000
        assert 9_600 * plantwide_rate / 8_000 == pytest.approx(30.00)
        assert 2_400 * plantwide_rate / 2_000 == pytest.approx(30.00)

    def test_unknown_activity_rejected(self):
        with pytest.raises(ValueError, match="unknown"):
            assign_overhead(ACTIVITIES, {"ghost": {"warp drive": 1}})

    def test_overclaimed_pool_rejected(self):
        greedy = {"standard": {"setups": 200}}
        with pytest.raises(ValueError, match="claim"):
            assign_overhead(ACTIVITIES, greedy)
