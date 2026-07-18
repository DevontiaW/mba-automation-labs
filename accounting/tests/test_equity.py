"""Tests for accounting_primitives.equity: the F10 notebook's examples."""

import pytest

from accounting_primitives.equity import (
    allocate_dividends,
    issue_common,
    stock_split,
    treasury_purchase,
    treasury_reissue,
)


class TestIssuance:
    def test_issue_above_par(self):
        r = issue_common(shares=20_000, par=1.00, price=14.00)
        assert r["cash"] == pytest.approx(280_000)
        assert r["common_stock"] == pytest.approx(20_000)
        assert r["apic"] == pytest.approx(260_000)

    def test_below_par_rejected(self):
        with pytest.raises(ValueError, match="at or above par"):
            issue_common(1_000, 5.00, 4.00)


class TestTreasury:
    def test_purchase_at_cost(self):
        assert treasury_purchase(1_500, 16.00) == pytest.approx(24_000)

    def test_reissue_above_cost_hits_apic_never_income(self):
        r = treasury_reissue(shares=600, cost_per_share=16.00, price=19.00)
        assert r["cash"] == pytest.approx(11_400)
        assert r["treasury_stock_reduction"] == pytest.approx(9_600)
        assert r["apic_treasury"] == pytest.approx(1_800)


class TestSplit:
    def test_two_for_one(self):
        r = stock_split(shares_outstanding=20_000, ratio=2, par=1.00)
        assert r["new_shares"] == pytest.approx(40_000)
        assert r["new_par"] == pytest.approx(0.50)
        assert r["total_par_unchanged"] == pytest.approx(20_000)


class TestDividendAllocation:
    # 5,000 preferred shares, $50 par, 6% cumulative -> $15,000/year.
    def test_arrears_paid_first(self):
        r = allocate_dividends(total_declared=40_000, preferred_shares=5_000,
                               preferred_par=50, preferred_rate=0.06,
                               years_in_arrears=1, cumulative=True)
        assert r["preferred"] == pytest.approx(30_000)  # arrears + current
        assert r["common"] == pytest.approx(10_000)
        assert r["preferred_still_in_arrears"] == pytest.approx(0)

    def test_declared_less_than_preferred_due(self):
        r = allocate_dividends(25_000, 5_000, 50, 0.06,
                               years_in_arrears=1, cumulative=True)
        assert r["preferred"] == pytest.approx(25_000)
        assert r["common"] == pytest.approx(0)
        assert r["preferred_still_in_arrears"] == pytest.approx(5_000)

    def test_noncumulative_ignores_arrears(self):
        r = allocate_dividends(40_000, 5_000, 50, 0.06,
                               years_in_arrears=3, cumulative=False)
        assert r["preferred"] == pytest.approx(15_000)  # current year only
        assert r["common"] == pytest.approx(25_000)
