"""Tests for accounting_primitives.assets: the F08 notebook's examples."""

import pytest

from accounting_primitives.assets import (
    acquisition_cost,
    disposal,
    double_declining_schedule,
    revise_straight_line,
    straight_line,
    units_of_production,
)

# Kestrel's CNC router (F08 running example):
# $45,000 price + $2,500 delivery + $4,500 install = $52,000 cost,
# salvage $4,000, life 4 years, 96,000 machine-hours total.
COST, SALVAGE, LIFE = 52_000, 4_000, 4


class TestAcquisition:
    def test_capitalized_cost(self):
        assert acquisition_cost(45_000, 2_500, 4_500) == pytest.approx(COST)

    def test_negative_rejected(self):
        with pytest.raises(ValueError, match="negative"):
            acquisition_cost(45_000, -1)


class TestDepreciation:
    def test_straight_line(self):
        assert straight_line(COST, SALVAGE, LIFE) == pytest.approx(12_000)

    def test_units_of_production(self):
        assert units_of_production(COST, SALVAGE, 96_000, 15_000) == pytest.approx(7_500)

    def test_ddb_schedule_floors_at_salvage(self):
        sched = double_declining_schedule(COST, SALVAGE, LIFE)
        assert sched == pytest.approx([26_000, 13_000, 6_500, 2_500])
        assert sum(sched) == pytest.approx(COST - SALVAGE)  # never below salvage

    def test_salvage_at_or_above_cost_rejected(self):
        with pytest.raises(ValueError, match="salvage"):
            straight_line(10_000, 10_000, 5)


class TestRevisionAndDisposal:
    def test_prospective_revision(self):
        # After 2 SL years: book = 52,000 − 24,000 = 28,000.
        # New salvage 2,800, 3 years remain.
        assert revise_straight_line(28_000, 2_800, 3) == pytest.approx(8_400)

    def test_disposal_gain(self):
        d = disposal(book_value=19_600, proceeds=21_000)
        assert d["gain_loss"] == pytest.approx(1_400)
        assert d["type"] == "gain"

    def test_disposal_loss(self):
        assert disposal(19_600, 18_000)["type"] == "loss"
