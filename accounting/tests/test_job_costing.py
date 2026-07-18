"""Tests for accounting_primitives.job_costing: the M04 notebook's examples."""

import pytest

from accounting_primitives.job_costing import (
    Job,
    adjusted_cogs,
    apply_overhead,
    overhead_variance,
    predetermined_overhead_rate,
)

# Kestrel Woodworks custom-cabinet shop (M04 running example).
RATE = predetermined_overhead_rate(budgeted_overhead=240_000,
                                   budgeted_activity=12_000)  # per DLH
MARLOWE = Job("Marlowe kitchen", direct_materials=8_400, direct_labor=6_250,
              activity_units=250)


class TestPredeterminedRate:
    def test_rate(self):
        assert RATE == pytest.approx(20.00)

    def test_zero_activity_rejected(self):
        with pytest.raises(ValueError, match="activity"):
            predetermined_overhead_rate(100_000, 0)


class TestJobCosting:
    def test_applied_overhead(self):
        assert MARLOWE.applied_overhead(RATE) == pytest.approx(5_000)

    def test_total_cost(self):
        assert MARLOWE.total_cost(RATE) == pytest.approx(19_650)

    def test_unit_cost(self):
        assert MARLOWE.unit_cost(RATE, 15) == pytest.approx(1_310)

    def test_negative_component_rejected(self):
        with pytest.raises(ValueError, match="negative"):
            Job("bad", direct_materials=-1, direct_labor=0, activity_units=0)


class TestOverheadVariance:
    def test_underapplied(self):
        applied = apply_overhead(RATE, 12_100)
        v = overhead_variance(actual_overhead=247_000, applied_overhead=applied)
        assert applied == pytest.approx(242_000)
        assert v["variance"] == pytest.approx(5_000)
        assert v["status"] == "underapplied"

    def test_overapplied(self):
        v = overhead_variance(actual_overhead=240_000, applied_overhead=242_000)
        assert v["status"] == "overapplied"

    def test_underapplied_increases_cogs(self):
        assert adjusted_cogs(890_000, 247_000, 242_000) == pytest.approx(895_000)

    def test_overapplied_decreases_cogs(self):
        assert adjusted_cogs(890_000, 240_000, 242_000) == pytest.approx(888_000)
