"""Tests for accounting_primitives.costing: the M02 notebook's examples."""

import pytest

from accounting_primitives.costing import (
    ManufacturingCosts,
    cost_of_goods_manufactured,
    cost_of_goods_sold,
    direct_materials_used,
    income_statement,
)

# Kestrel Woodworks: the M02 notebook's running example.
KESTREL = ManufacturingCosts(direct_materials=120_000, direct_labor=60_000,
                             overhead=90_000)


class TestProductCost:
    def test_total_product_cost(self):
        assert KESTREL.total_product_cost == pytest.approx(270_000)

    def test_unit_product_cost(self):
        assert KESTREL.unit_product_cost(9_000) == pytest.approx(30.00)

    def test_prime_and_conversion(self):
        assert KESTREL.prime_cost == pytest.approx(180_000)
        assert KESTREL.conversion_cost == pytest.approx(150_000)

    def test_prime_plus_conversion_double_counts_labor(self):
        # A known identity: prime + conversion = total + direct labor.
        assert KESTREL.prime_cost + KESTREL.conversion_cost == pytest.approx(
            KESTREL.total_product_cost + KESTREL.direct_labor
        )

    def test_negative_input_rejected(self):
        with pytest.raises(ValueError, match="negative"):
            ManufacturingCosts(direct_materials=-1, direct_labor=0, overhead=0)

    def test_zero_units_rejected(self):
        with pytest.raises(ValueError, match="units"):
            KESTREL.unit_product_cost(0)


class TestInventoryFlows:
    def test_direct_materials_used(self):
        assert direct_materials_used(15_000, 123_000, 18_000) == pytest.approx(120_000)

    def test_cogm(self):
        assert cost_of_goods_manufactured(270_000, 27_000, 22_500) == pytest.approx(274_500)

    def test_cogs(self):
        assert cost_of_goods_sold(274_500, 33_000, 40_500) == pytest.approx(267_000)

    def test_ending_inventory_cannot_exceed_available(self):
        with pytest.raises(ValueError, match="exceed"):
            direct_materials_used(1_000, 2_000, 4_000)
        with pytest.raises(ValueError, match="exceed"):
            cost_of_goods_manufactured(10_000, 1_000, 12_000)
        with pytest.raises(ValueError, match="exceed"):
            cost_of_goods_sold(10_000, 1_000, 12_000)


class TestIncomeStatement:
    def test_kestrel_statement(self):
        stmt = income_statement(sales=489_500, cogs=267_000, selling_admin=130_000)
        assert stmt["gross_margin"] == pytest.approx(222_500)
        assert stmt["operating_income"] == pytest.approx(92_500)
