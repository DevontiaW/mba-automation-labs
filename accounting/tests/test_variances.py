"""Tests for accounting_primitives.variances: the M10 notebook's examples."""

import pytest

from accounting_primitives.variances import (
    label,
    labor_efficiency_variance,
    labor_rate_variance,
    materials_price_variance,
    materials_usage_variance,
    standard_quantity,
)

# Kestrel chair standards (M10 running example):
# oak: 8 board-feet per chair @ $4.50/bf · labor: 2 DLH per chair @ $21.00
# Actual for 1,200 chairs: 10,100 bf @ $4.35 (all used) · 2,520 DLH @ $21.75


class TestStandardQuantities:
    def test_sq_and_sh(self):
        assert standard_quantity(1_200, 8) == pytest.approx(9_600)
        assert standard_quantity(1_200, 2) == pytest.approx(2_400)


class TestMaterialsVariances:
    def test_price_variance_favorable(self):
        mpv = materials_price_variance(4.35, 4.50, 10_100)
        assert mpv == pytest.approx(-1_515)
        assert label(mpv) == "F"

    def test_usage_variance_unfavorable(self):
        muv = materials_usage_variance(10_100, 9_600, 4.50)
        assert muv == pytest.approx(2_250)
        assert label(muv) == "U"


class TestLaborVariances:
    def test_rate_variance(self):
        lrv = labor_rate_variance(21.75, 21.00, 2_520)
        assert lrv == pytest.approx(1_890)
        assert label(lrv) == "U"

    def test_efficiency_variance(self):
        lev = labor_efficiency_variance(2_520, 2_400, 21.00)
        assert lev == pytest.approx(2_520)
        assert label(lev) == "U"

    def test_textbook_example_from_chapter(self):
        # LEV = (5.5 − 4.0) × $10 = $15 U: the chapter's own illustration.
        assert labor_efficiency_variance(5.5, 4.0, 10.0) == pytest.approx(15)


class TestConventions:
    def test_zero_is_neither(self):
        assert label(0.0) == "N"

    def test_total_decomposition(self):
        # Total flexible-budget variance for materials = MPV + MUV.
        actual_cost = 4.35 * 10_100
        standard_cost = 4.50 * 9_600
        mpv = materials_price_variance(4.35, 4.50, 10_100)
        muv = materials_usage_variance(10_100, 9_600, 4.50)
        assert actual_cost - standard_cost == pytest.approx(mpv + muv)

    def test_negative_inputs_rejected(self):
        with pytest.raises(ValueError, match="negative"):
            standard_quantity(-1, 8)
