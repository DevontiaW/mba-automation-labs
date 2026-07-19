"""Tests for operations_primitives.inventory: the O05/O06 notebooks'
examples, locked in as the library's ground truth."""

import math

import pytest

from operations_primitives.inventory import (
    average_inventory,
    eoq,
    eoq_total_cost,
    optimal_service_level_critical_ratio,
    orders_per_year,
    reorder_point_deterministic,
    reorder_point_with_safety_stock,
    safety_stock_combined_uncertainty,
    safety_stock_demand_uncertainty,
    total_cost_of_ownership,
    z_from_service_level,
)

# Larkspur Cycle Works: brake-pad sets in the parts warehouse.
ANNUAL_DEMAND = 7_200
ORDER_COST = 40.0
UNIT_COST = 18.0
HOLDING_RATE = 0.25
HOLDING_COST = UNIT_COST * HOLDING_RATE  # 4.50 / unit / year


class TestEOQ:
    def test_eoq_value(self):
        assert eoq(ANNUAL_DEMAND, ORDER_COST, HOLDING_COST) == pytest.approx(357.77087640, rel=1e-6)

    def test_nonpositive_inputs_rejected(self):
        with pytest.raises(ValueError, match="annual demand"):
            eoq(0, ORDER_COST, HOLDING_COST)
        with pytest.raises(ValueError, match="order cost"):
            eoq(ANNUAL_DEMAND, 0, HOLDING_COST)
        with pytest.raises(ValueError, match="holding cost"):
            eoq(ANNUAL_DEMAND, ORDER_COST, 0)

    def test_orders_per_year(self):
        q = 358
        assert orders_per_year(ANNUAL_DEMAND, q) == pytest.approx(20.11173184, rel=1e-6)


class TestEOQTotalCost:
    """The tradeoff-only total is what EOQ optimizes; adding unit_cost
    reveals how much larger the item's full annual spend actually is (see
    BUILD_NOTES_for-essay.md)."""

    def test_tradeoff_total_without_purchase_cost(self):
        result = eoq_total_cost(ANNUAL_DEMAND, 358, ORDER_COST, HOLDING_COST)
        assert result["ordering_cost"] == pytest.approx(804.46927374, rel=1e-6)
        assert result["holding_cost"] == pytest.approx(805.5, rel=1e-6)
        assert result["tradeoff_total"] == pytest.approx(1_609.96927374, rel=1e-6)
        assert result["purchase_cost"] is None
        assert result["grand_total"] is None

    def test_grand_total_dwarfs_tradeoff_total(self):
        result = eoq_total_cost(ANNUAL_DEMAND, 358, ORDER_COST, HOLDING_COST, unit_cost=UNIT_COST)
        assert result["purchase_cost"] == pytest.approx(129_600.0)
        assert result["grand_total"] == pytest.approx(131_209.96927374, rel=1e-6)
        # The purchase cost is roughly 80x the ordering+holding tradeoff:
        # a "total cost" that silently drops it is not a small rounding gap.
        assert result["purchase_cost"] / result["tradeoff_total"] > 50

    def test_negative_unit_cost_rejected(self):
        with pytest.raises(ValueError, match="unit cost"):
            eoq_total_cost(ANNUAL_DEMAND, 358, ORDER_COST, HOLDING_COST, unit_cost=-1)


class TestReorderPoint:
    def test_deterministic(self):
        assert reorder_point_deterministic(demand_per_period=140, lead_time_periods=3) == pytest.approx(420)

    def test_negative_inputs_rejected(self):
        with pytest.raises(ValueError, match="demand per period"):
            reorder_point_deterministic(-1, 3)
        with pytest.raises(ValueError, match="lead time"):
            reorder_point_deterministic(140, -1)


class TestZFromServiceLevel:
    def test_97_percent(self):
        assert z_from_service_level(0.97) == pytest.approx(1.88079361, rel=1e-6)

    def test_boundary_values_rejected(self):
        with pytest.raises(ValueError, match="strictly between 0 and 1"):
            z_from_service_level(0.0)
        with pytest.raises(ValueError, match="strictly between 0 and 1"):
            z_from_service_level(1.0)


class TestSafetyStockDemandOnly:
    def test_value(self):
        z = z_from_service_level(0.97)
        ss = safety_stock_demand_uncertainty(z, sigma_demand_per_period=25, lead_time_periods=3)
        assert ss == pytest.approx(81.44075220, rel=1e-6)

    def test_rop_with_safety_stock(self):
        z = z_from_service_level(0.97)
        ss = safety_stock_demand_uncertainty(z, 25, 3)
        rop = reorder_point_with_safety_stock(mean_demand_per_period=140, lead_time_mean=3, safety_stock=ss)
        assert rop == pytest.approx(501.44075220, rel=1e-6)

    def test_nonpositive_lead_time_rejected(self):
        with pytest.raises(ValueError, match="lead_time_periods"):
            safety_stock_demand_uncertainty(1.88, 25, 0)


class TestSafetyStockCombinedUncertainty:
    """Same demand uncertainty as above, plus a lead time that also
    varies (sigma_L=0.6 weeks): lead-time variability more than doubles
    the safety stock even though its own sigma looks modest."""

    def test_value(self):
        z = z_from_service_level(0.97)
        ss = safety_stock_combined_uncertainty(
            z, mean_demand_per_period=140, sigma_demand_per_period=25,
            lead_time_mean=3, sigma_lead_time=0.6,
        )
        assert ss == pytest.approx(177.74245928, rel=1e-6)

    def test_dominates_demand_only_case(self):
        z = z_from_service_level(0.97)
        demand_only = safety_stock_demand_uncertainty(z, 25, 3)
        combined = safety_stock_combined_uncertainty(z, 140, 25, 3, 0.6)
        assert combined > 2 * demand_only

    def test_zero_lead_time_variance_matches_demand_only(self):
        z = z_from_service_level(0.97)
        combined = safety_stock_combined_uncertainty(z, 140, 25, 3, sigma_lead_time=0.0)
        demand_only = safety_stock_demand_uncertainty(z, 25, 3)
        assert combined == pytest.approx(demand_only)


class TestOptimalServiceLevel:
    def test_critical_ratio(self):
        holding_cost_week = HOLDING_COST / 52
        cr = optimal_service_level_critical_ratio(shortage_cost_per_unit_period=30, holding_cost_per_unit_period=holding_cost_week)
        assert cr == pytest.approx(0.99712368, rel=1e-6)
        assert z_from_service_level(cr) == pytest.approx(2.76155761, rel=1e-6)

    def test_both_costs_zero_rejected(self):
        with pytest.raises(ValueError, match="cannot both be zero"):
            optimal_service_level_critical_ratio(0, 0)


class TestAverageInventory:
    def test_value(self):
        z = z_from_service_level(0.97)
        ss = safety_stock_combined_uncertainty(z, 140, 25, 3, 0.6)
        assert average_inventory(order_quantity=358, safety_stock=ss) == pytest.approx(356.74245928, rel=1e-6)


class TestTotalCostOfOwnership:
    def test_sums_three_buckets(self):
        assert total_cost_of_ownership(100, 20, 5) == pytest.approx(125)

    def test_negative_component_rejected(self):
        with pytest.raises(ValueError, match="risk_costs"):
            total_cost_of_ownership(100, 20, -1)
