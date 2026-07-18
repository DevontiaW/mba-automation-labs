"""Tests for accounting_primitives.cvp: the M07_cvp notebook's examples,
locked in as the library's ground truth."""

import math

import pytest

from accounting_primitives.cvp import (
    CostStructure,
    ProductLine,
    break_even_by_product,
    break_even_packages,
    break_even_sales_multi,
    overall_cm_ratio,
    package_contribution_margin,
    package_revenue,
)

# Solara Coffee Roasters: the notebook's running example.
SOLARA = CostStructure(price=18.00, unit_variable_cost=10.80, fixed_cost=86_400)


class TestMargins:
    def test_contribution_margin_per_unit(self):
        assert SOLARA.contribution_margin == pytest.approx(7.20)

    def test_ratios_sum_to_one(self):
        assert SOLARA.contribution_margin_ratio == pytest.approx(0.40)
        assert SOLARA.variable_cost_ratio == pytest.approx(0.60)
        assert SOLARA.contribution_margin_ratio + SOLARA.variable_cost_ratio == pytest.approx(1.0)


class TestIncomeStatement:
    def test_statement_at_15000_units(self):
        stmt = SOLARA.contribution_income_statement(15_000)
        assert stmt["sales"] == pytest.approx(270_000)
        assert stmt["variable_costs"] == pytest.approx(162_000)
        assert stmt["contribution_margin"] == pytest.approx(108_000)
        assert stmt["operating_income"] == pytest.approx(21_600)

    def test_operating_income_matches_statement(self):
        assert SOLARA.operating_income(15_000) == pytest.approx(21_600)


class TestBreakEven:
    def test_break_even_units(self):
        assert SOLARA.break_even_units() == pytest.approx(12_000)

    def test_break_even_sales(self):
        assert SOLARA.break_even_sales() == pytest.approx(216_000)

    def test_unit_and_dollar_forms_agree(self):
        assert SOLARA.break_even_units() * SOLARA.price == pytest.approx(
            SOLARA.break_even_sales()
        )

    def test_income_is_zero_at_break_even(self):
        assert SOLARA.operating_income(SOLARA.break_even_units()) == pytest.approx(0)

    def test_negative_margin_refuses_break_even(self):
        upside_down = CostStructure(price=10, unit_variable_cost=12, fixed_cost=1_000)
        with pytest.raises(ValueError, match="contribution margin"):
            upside_down.break_even_units()


class TestTargetIncome:
    def test_units_for_target(self):
        assert SOLARA.units_for_target_income(36_000) == pytest.approx(17_000)

    def test_sales_for_target(self):
        assert SOLARA.sales_for_target_income(36_000) == pytest.approx(306_000)

    def test_target_is_break_even_plus(self):
        extra = 36_000 / SOLARA.contribution_margin
        assert SOLARA.units_for_target_income(36_000) == pytest.approx(
            SOLARA.break_even_units() + extra
        )

    def test_profit_change_from_sales_change(self):
        assert SOLARA.profit_change_from_sales_change(27_000) == pytest.approx(10_800)


class TestRisk:
    def test_margin_of_safety(self):
        assert SOLARA.margin_of_safety_units(15_000) == pytest.approx(3_000)
        assert SOLARA.margin_of_safety_sales(15_000) == pytest.approx(54_000)
        assert SOLARA.margin_of_safety_ratio(15_000) == pytest.approx(0.20)

    def test_degree_of_operating_leverage(self):
        assert SOLARA.degree_of_operating_leverage(15_000) == pytest.approx(5.0)

    def test_dol_predicts_income_change(self):
        # 10% more sales at DOL 5.0 -> 50% more operating income.
        base = SOLARA.operating_income(15_000)
        lifted = SOLARA.operating_income(16_500)
        assert (lifted - base) / base == pytest.approx(0.50)

    def test_dol_undefined_at_break_even(self):
        with pytest.raises(ValueError, match="break-even"):
            SOLARA.degree_of_operating_leverage(12_000)


# Solara's two-product mix: 3 bags of beans per 1 bottle of cold brew.
BAGS = ProductLine("bean bags", price=18.00, unit_variable_cost=10.80, mix_units=3)
BREW = ProductLine("cold brew", price=12.00, unit_variable_cost=8.40, mix_units=1)
MIX = [BAGS, BREW]
MIX_FIXED = 100_800


class TestMultipleProducts:
    def test_package_values(self):
        assert package_revenue(MIX) == pytest.approx(66.00)
        assert package_contribution_margin(MIX) == pytest.approx(25.20)

    def test_break_even_packages(self):
        assert break_even_packages(MIX, MIX_FIXED) == pytest.approx(4_000)

    def test_break_even_by_product(self):
        by_product = break_even_by_product(MIX, MIX_FIXED)
        assert by_product["bean bags"] == pytest.approx(12_000)
        assert by_product["cold brew"] == pytest.approx(4_000)

    def test_break_even_sales_multi(self):
        assert break_even_sales_multi(MIX, MIX_FIXED) == pytest.approx(264_000)

    def test_ratio_and_package_forms_agree(self):
        packages = break_even_packages(MIX, MIX_FIXED)
        assert packages * package_revenue(MIX) == pytest.approx(
            break_even_sales_multi(MIX, MIX_FIXED)
        )

    def test_overall_cm_ratio_between_product_ratios(self):
        ratio = overall_cm_ratio(MIX)
        assert 0.30 < ratio < 0.40  # cold brew 30%, bags 40%

    def test_zero_mix_units_rejected(self):
        with pytest.raises(ValueError, match="mix units"):
            ProductLine("ghost", price=10, unit_variable_cost=5, mix_units=0)

    def test_whole_unit_reporting_uses_ceil(self):
        # 4,000.0 packages is already sellable; a fractional answer rounds UP.
        assert math.ceil(break_even_packages(MIX, MIX_FIXED + 1)) == 4_001
