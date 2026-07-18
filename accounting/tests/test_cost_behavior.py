"""Tests for accounting_primitives.cost_behavior: the M03 notebook's examples."""

import pytest

from accounting_primitives.cost_behavior import CostFormula, high_low, least_squares

# Kestrel Woodworks maintenance cost vs machine hours (M03 running example).
POINTS = [
    (500, 19_400),
    (700, 23_500),
    (900, 29_000),
    (1_100, 33_100),
    (1_300, 38_600),
]


class TestCostFormula:
    def test_total(self):
        f = CostFormula(fixed=7_400, variable_rate=24.00)
        assert f.total(1_000) == pytest.approx(31_400)

    def test_pure_fixed_and_pure_variable(self):
        assert CostFormula(fixed=5_000, variable_rate=0).total(999) == pytest.approx(5_000)
        assert CostFormula(fixed=0, variable_rate=3).total(10) == pytest.approx(30)

    def test_negative_activity_rejected(self):
        with pytest.raises(ValueError, match="activity"):
            CostFormula(fixed=1, variable_rate=1).total(-1)


class TestHighLow:
    def test_kestrel_formula(self):
        f = high_low(POINTS)
        assert f.variable_rate == pytest.approx(24.00)
        assert f.fixed == pytest.approx(7_400)

    def test_high_low_selected_by_activity_not_cost(self):
        # Add a point whose COST is highest but activity is mid-range;
        # the formula must not change (high/low are picked by activity).
        noisy = POINTS + [(900, 40_000)]
        f = high_low(noisy)
        assert f.variable_rate == pytest.approx(24.00)
        assert f.fixed == pytest.approx(7_400)

    def test_needs_two_activity_levels(self):
        with pytest.raises(ValueError, match="one activity level"):
            high_low([(100, 5_000), (100, 6_000)])

    def test_needs_two_points(self):
        with pytest.raises(ValueError, match="two observations"):
            high_low([(100, 5_000)])


class TestLeastSquares:
    def test_kestrel_regression(self):
        f, r2 = least_squares(POINTS)
        assert f.variable_rate == pytest.approx(24.00)
        assert f.fixed == pytest.approx(7_120)
        assert r2 == pytest.approx(0.9975, abs=1e-4)

    def test_perfect_line_r_squared_is_one(self):
        line = [(x, 1_000 + 5 * x) for x in (10, 20, 30, 40)]
        f, r2 = least_squares(line)
        assert f.fixed == pytest.approx(1_000)
        assert f.variable_rate == pytest.approx(5)
        assert r2 == pytest.approx(1.0)

    def test_methods_disagree_on_intercept_here(self):
        # High-low uses 2 points; regression uses all 5: same slope by
        # construction of this data, different fixed-cost estimate.
        hl = high_low(POINTS)
        ls, _ = least_squares(POINTS)
        assert hl.variable_rate == pytest.approx(ls.variable_rate)
        assert hl.fixed != pytest.approx(ls.fixed)
