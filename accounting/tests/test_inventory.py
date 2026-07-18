"""Tests for accounting_primitives.inventory: the F07 notebook's examples."""

import pytest

from accounting_primitives.inventory import (
    Lot,
    days_sales_in_inventory,
    fifo,
    gross_profit_percentage,
    inventory_turnover,
    lcnrv,
    lifo,
    weighted_average,
)

# Solara green-bean lots (F07 running example): 1,500 kg available, $13,500.
LOTS = [Lot(400, 8.50), Lot(600, 9.00), Lot(500, 9.40)]
SOLD = 900


class TestMethods:
    def test_fifo(self):
        r = fifo(LOTS, SOLD)
        assert r["cogs"] == pytest.approx(7_900)
        assert r["ending_inventory"] == pytest.approx(5_600)
        assert r["ending_units"] == pytest.approx(600)

    def test_lifo(self):
        r = lifo(LOTS, SOLD)
        assert r["cogs"] == pytest.approx(8_300)
        assert r["ending_inventory"] == pytest.approx(5_200)

    def test_weighted_average(self):
        r = weighted_average(LOTS, SOLD)
        assert r["cogs"] == pytest.approx(8_100)   # 900 × $9.00 blended
        assert r["ending_inventory"] == pytest.approx(5_400)

    def test_conservation_across_methods(self):
        available = sum(l.cost for l in LOTS)
        for method in (fifo, lifo, weighted_average):
            r = method(LOTS, SOLD)
            assert r["cogs"] + r["ending_inventory"] == pytest.approx(available)

    def test_rising_prices_ordering(self):
        # with rising costs: FIFO lowest COGS, LIFO highest, average between
        assert (fifo(LOTS, SOLD)["cogs"]
                < weighted_average(LOTS, SOLD)["cogs"]
                < lifo(LOTS, SOLD)["cogs"])

    def test_overselling_rejected(self):
        with pytest.raises(ValueError, match="exceed"):
            fifo(LOTS, 2_000)


class TestLCNRV:
    def test_item_by_item(self):
        r = lcnrv([(2_000, 1_850), (3_600, 4_000)])
        assert r["carrying_value"] == pytest.approx(5_450)
        assert r["write_down"] == pytest.approx(150)


class TestRatios:
    def test_gross_profit_pct(self):
        assert gross_profit_percentage(13_500, 8_100) == pytest.approx(0.40)

    def test_turnover_days(self):
        t = inventory_turnover(8_100, 5_400)
        assert t == pytest.approx(1.5)
        assert days_sales_in_inventory(t) == pytest.approx(243.33, abs=0.01)
