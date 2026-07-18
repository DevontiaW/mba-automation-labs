"""Tests for accounting_primitives.receivables: the F06 notebook's examples."""

import pytest

from accounting_primitives.receivables import (
    aging_bad_debt_expense,
    aging_required_allowance,
    ar_turnover,
    collection_period_days,
    net_realizable_value,
    pct_of_sales_bad_debt,
    write_off,
)

# Solara wholesale AR (F06 running example).
BUCKETS = [
    (42_000, 0.01),   # current
    (11_000, 0.05),   # 1-30 past due
    (6_500, 0.12),    # 31-60
    (3_200, 0.30),    # 61+
]


class TestPctOfSales:
    def test_expense(self):
        assert pct_of_sales_bad_debt(180_000, 0.015) == pytest.approx(2_700)

    def test_rate_bounds(self):
        with pytest.raises(ValueError, match="loss rate"):
            pct_of_sales_bad_debt(100, 1.5)


class TestAging:
    def test_required_allowance(self):
        assert aging_required_allowance(BUCKETS) == pytest.approx(2_710)

    def test_expense_with_credit_balance(self):
        assert aging_bad_debt_expense(2_710, 800) == pytest.approx(1_910)

    def test_expense_with_debit_balance(self):
        # a debit balance (passed negative) increases the expense
        assert aging_bad_debt_expense(2_710, -300) == pytest.approx(3_010)

    def test_bucket_validation(self):
        with pytest.raises(ValueError, match="rates"):
            aging_required_allowance([(1_000, 1.2)])


class TestWriteOff:
    def test_nrv_unchanged(self):
        before = net_realizable_value(62_700, 2_710)
        after = write_off(62_700, 2_710, 2_400)
        assert after["net_realizable_value"] == pytest.approx(before)
        assert after["gross_ar"] == pytest.approx(60_300)
        assert after["allowance"] == pytest.approx(310)

    def test_cannot_exceed_gross(self):
        with pytest.raises(ValueError, match="more than gross"):
            write_off(1_000, 500, 2_000)


class TestRatios:
    def test_turnover_and_collection(self):
        t = ar_turnover(180_000, 30_000)
        assert t == pytest.approx(6.0)
        assert collection_period_days(t) == pytest.approx(60.83, abs=0.01)
