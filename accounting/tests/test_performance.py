"""Tests for accounting_primitives.performance: the M11 notebook's examples."""

import pytest

from accounting_primitives.performance import (
    average_operating_assets,
    economic_value_added,
    margin,
    residual_income,
    roi,
    turnover,
)

# Solara's two divisions (M11 running example):
# Cafés:     OI 96,000 · sales 800,000 · assets 560,000 -> 640,000
# Wholesale: OI 55,000 · sales 500,000 · avg assets 440,000


class TestROI:
    def test_cafes_roi(self):
        avg = average_operating_assets(560_000, 640_000)
        assert avg == pytest.approx(600_000)
        assert roi(96_000, avg) == pytest.approx(0.16)

    def test_margin_times_turnover_identity(self):
        avg = 600_000
        m = margin(96_000, 800_000)
        t = turnover(800_000, avg)
        assert m == pytest.approx(0.12)
        assert t == pytest.approx(4 / 3)
        assert m * t == pytest.approx(roi(96_000, avg))

    def test_wholesale_roi(self):
        assert roi(55_000, 440_000) == pytest.approx(0.125)

    def test_zero_assets_rejected(self):
        with pytest.raises(ValueError, match="assets"):
            roi(1_000, 0)


class TestResidualIncome:
    def test_divisional_ri_at_10_pct(self):
        assert residual_income(96_000, 0.10, 600_000) == pytest.approx(36_000)
        assert residual_income(55_000, 0.10, 440_000) == pytest.approx(11_000)

    def test_ri_fixes_the_roi_incentive(self):
        # A $100,000 project returning 14%: café manager's ROI falls
        # (14% < 16%), but RI rises because 14% clears the 10% hurdle.
        base_roi = roi(96_000, 600_000)
        with_project_roi = roi(96_000 + 14_000, 700_000)
        assert with_project_roi < base_roi  # ROI says decline
        base_ri = residual_income(96_000, 0.10, 600_000)
        with_project_ri = residual_income(110_000, 0.10, 700_000)
        assert with_project_ri > base_ri  # RI says accept


class TestEVA:
    def test_solara_eva(self):
        assert economic_value_added(72_000, 0.09, 600_000) == pytest.approx(18_000)
