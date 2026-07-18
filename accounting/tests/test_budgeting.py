"""Tests for accounting_primitives.budgeting: the M09 notebook's examples."""

import pytest

from accounting_primitives.budgeting import (
    cash_budget,
    direct_labor_budget,
    flexible_budget,
    materials_purchases_budget,
    production_budget,
)
from accounting_primitives.cost_behavior import CostFormula


class TestMasterBudgetChain:
    def test_production_budget(self):
        assert production_budget(expected_sales=16_000,
                                 desired_ending_inventory=2_000,
                                 beginning_inventory=1_600) == pytest.approx(16_400)

    def test_materials_purchases(self):
        assert materials_purchases_budget(units_to_produce=16_400,
                                          material_per_unit=0.5,
                                          desired_ending_material=800,
                                          beginning_material=650) == pytest.approx(8_350)

    def test_direct_labor(self):
        d = direct_labor_budget(units_to_produce=16_400, hours_per_unit=0.05,
                                rate_per_hour=22.00)
        assert d["hours"] == pytest.approx(820)
        assert d["cost"] == pytest.approx(18_040)

    def test_cash_budget(self):
        d = cash_budget(beginning_cash=12_500, expected_receipts=268_000,
                        expected_disbursements=259_300)
        assert d["cash_available"] == pytest.approx(280_500)
        assert d["ending_cash"] == pytest.approx(21_200)

    def test_negative_production_rejected(self):
        with pytest.raises(ValueError, match="negative"):
            production_budget(1_000, 100, 5_000)


class TestFlexibleBudget:
    def test_solara_flexible_matches_m01_benchmark(self):
        # The M01 overture's flexible benchmark, now derived properly.
        formulas = {
            "variable costs": CostFormula(fixed=0, variable_rate=10.80),
            "fixed costs": CostFormula(fixed=86_400, variable_rate=0),
        }
        fb = flexible_budget(formulas, activity=14_200)
        assert fb["variable costs"] == pytest.approx(153_360)
        assert fb["fixed costs"] == pytest.approx(86_400)
        assert fb["total"] == pytest.approx(239_760)
        # implied income at $18: sales 255,600 − 239,760 = 15,840 (M01's number)
        assert 18.00 * 14_200 - fb["total"] == pytest.approx(15_840)

    def test_flexes_with_activity(self):
        formulas = {"maintenance": CostFormula(fixed=7_120, variable_rate=24.00)}
        assert flexible_budget(formulas, 1_000)["total"] == pytest.approx(31_120)
        assert flexible_budget(formulas, 1_200)["total"] == pytest.approx(35_920)
