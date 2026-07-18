"""Tests for accounting_primitives.ratios: the F09/F12 notebooks' examples."""

import pytest

from accounting_primitives.ratios import (
    asset_turnover,
    common_size,
    current_ratio,
    debt_to_equity,
    horizontal_change,
    profit_margin,
    quick_ratio,
    return_on_assets,
    return_on_equity,
    times_interest_earned,
    working_capital,
)


class TestLiquidity:
    def test_current_quick_wc(self):
        assert current_ratio(96_000, 40_000) == pytest.approx(2.4)
        assert quick_ratio(60_000, 40_000) == pytest.approx(1.5)
        assert working_capital(96_000, 40_000) == pytest.approx(56_000)


class TestSolvency:
    def test_debt_to_equity(self):
        assert debt_to_equity(150_000, 250_000) == pytest.approx(0.6)

    def test_times_interest_earned(self):
        assert times_interest_earned(48_000, 6_000) == pytest.approx(8.0)


class TestProfitability:
    def test_margin_turnover_roa_identity(self):
        m = profit_margin(35_000, 500_000)
        t = asset_turnover(500_000, 400_000)
        assert m == pytest.approx(0.07)
        assert t == pytest.approx(1.25)
        assert m * t == pytest.approx(return_on_assets(35_000, 400_000))

    def test_roe(self):
        assert return_on_equity(35_000, 250_000) == pytest.approx(0.14)


class TestTrendAndCommonSize:
    def test_horizontal(self):
        r = horizontal_change(prior=450_000, current=500_000)
        assert r["change"] == pytest.approx(50_000)
        assert r["pct_change"] == pytest.approx(1 / 9)

    def test_zero_base_rejected(self):
        with pytest.raises(ValueError, match="zero"):
            horizontal_change(0, 100)

    def test_common_size(self):
        cs = common_size({"cogs": 300_000, "operating expenses": 120_000},
                         base=500_000)
        assert cs["cogs"] == pytest.approx(0.60)
        assert cs["operating expenses"] == pytest.approx(0.24)
