"""Tests for accounting_primitives.tactical: the M08 notebook's examples."""

import pytest

from accounting_primitives.tactical import (
    keep_or_drop,
    make_or_buy,
    sell_or_process_further,
    special_order,
)


class TestSpecialOrder:
    def test_kestrel_hotel_order(self):
        d = special_order(offer_price=34.00, unit_variable_cost=26.00,
                          units=1_000, incremental_fixed=3_000)
        assert d["relevant_revenue"] == pytest.approx(34_000)
        assert d["relevant_cost"] == pytest.approx(29_000)
        assert d["income_effect"] == pytest.approx(5_000)
        assert d["accept"] is True

    def test_opportunity_cost_flips_it(self):
        # Same order, but filling it displaces $6,000 of regular contribution.
        d = special_order(34.00, 26.00, 1_000, incremental_fixed=3_000,
                          opportunity_cost=6_000)
        assert d["income_effect"] == pytest.approx(-1_000)
        assert d["accept"] is False

    def test_zero_units_rejected(self):
        with pytest.raises(ValueError, match="units"):
            special_order(34.00, 26.00, 0)


class TestMakeOrBuy:
    def test_kestrel_drawer_slides(self):
        d = make_or_buy(units=20_000, make_variable_per_unit=4.20,
                        avoidable_fixed=18_000, buy_price_per_unit=4.80)
        assert d["cost_to_make"] == pytest.approx(102_000)
        assert d["cost_to_buy"] == pytest.approx(96_000)
        assert d["advantage_of_buying"] == pytest.approx(6_000)
        assert d["buy"] is True

    def test_unavoidable_fixed_changes_answer(self):
        # If none of the fixed cost is avoidable, making wins.
        d = make_or_buy(20_000, 4.20, 0, 4.80)
        assert d["buy"] is False


class TestKeepOrDrop:
    def test_kestrel_custom_line_kept(self):
        d = keep_or_drop(segment_contribution_margin=54_000,
                         avoidable_fixed=48_000)
        assert d["income_effect_of_dropping"] == pytest.approx(-6_000)
        assert d["keep"] is True

    def test_drop_when_avoidable_exceeds_cm(self):
        d = keep_or_drop(54_000, 60_000)
        assert d["income_effect_of_dropping"] == pytest.approx(6_000)
        assert d["keep"] is False


class TestSellOrProcess:
    def test_kestrel_lumber(self):
        d = sell_or_process_further(sell_now_revenue=12_000,
                                    processed_revenue=18_500,
                                    further_processing_cost=5_200)
        assert d["incremental_revenue"] == pytest.approx(6_500)
        assert d["income_effect_of_processing"] == pytest.approx(1_300)
        assert d["process_further"] is True
