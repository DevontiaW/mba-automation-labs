"""Inventory: the economic order quantity trade-off (ordering cost against
holding cost) and the safety-stock trade-off (stockout risk against holding
cost), plus the reorder point that ties an order quantity to when to place
the next order.

A note on the EOQ total-cost formula, because getting it wrong is easy and
consequential: the classic EOQ objective is

    Total relevant cost(Q) = (D/Q) x S + (Q/2) x H

and minimizing THIS is what produces Q* = sqrt(2DS/H). The item's own
purchase cost (D x C, annual demand times unit cost) does not depend on Q,
so it never affects the optimum and course formula sheets often drop it.
But D x C is very often the largest dollar figure attached to the item; a
"total cost" that silently omits it is correct for FINDING Q*, and can be
wildly misleading as a statement of what the item actually costs per year.
eoq_total_cost() below returns both pieces separately so a caller cannot
report one number thinking it means the other (see
BUILD_NOTES_for-essay.md for the discrepancy this guards against).

Safety stock: this module carries two versions of the same idea, because
real supply chains carry both kinds of uncertainty and they do not trade
off the same way. safety_stock_demand_uncertainty assumes lead time is
fixed and only demand varies. safety_stock_combined_uncertainty adds
lead-time variability on top; because the mu_demand^2 x sigma_leadtime^2
term is scaled by the SQUARE of mean demand, lead-time uncertainty
dominates safety stock requirements far faster than demand uncertainty
does as either grows (see the O05 notebook for a worked comparison).
"""

import math
from statistics import NormalDist


def eoq(annual_demand: float, order_cost: float, holding_cost_per_unit: float) -> float:
    """EOQ = sqrt(2DS / H)."""
    if annual_demand <= 0:
        raise ValueError(f"annual demand must be positive, got {annual_demand}")
    if order_cost <= 0:
        raise ValueError(f"order cost must be positive, got {order_cost}")
    if holding_cost_per_unit <= 0:
        raise ValueError(
            f"holding cost per unit must be positive, got {holding_cost_per_unit}"
        )
    return math.sqrt(2 * annual_demand * order_cost / holding_cost_per_unit)


def eoq_total_cost(
    annual_demand: float,
    order_quantity: float,
    order_cost: float,
    holding_cost_per_unit: float,
    unit_cost: float = None,
) -> dict:
    """Ordering and holding cost at a given order quantity, kept separate
    from the item's purchase cost (see module docstring). Pass unit_cost
    to also see the item's full annual spend; omit it to see only the
    Q-dependent trade-off that EOQ optimizes."""
    if annual_demand <= 0:
        raise ValueError(f"annual demand must be positive, got {annual_demand}")
    if order_quantity <= 0:
        raise ValueError(f"order quantity must be positive, got {order_quantity}")
    if order_cost < 0:
        raise ValueError(f"order cost cannot be negative, got {order_cost}")
    if holding_cost_per_unit <= 0:
        raise ValueError(
            f"holding cost per unit must be positive, got {holding_cost_per_unit}"
        )
    ordering = (annual_demand / order_quantity) * order_cost
    holding = (order_quantity / 2) * holding_cost_per_unit
    tradeoff_total = ordering + holding
    purchase = None
    if unit_cost is not None:
        if unit_cost < 0:
            raise ValueError(f"unit cost cannot be negative, got {unit_cost}")
        purchase = annual_demand * unit_cost
    return {
        "ordering_cost": ordering,
        "holding_cost": holding,
        "tradeoff_total": tradeoff_total,
        "purchase_cost": purchase,
        "grand_total": tradeoff_total + purchase if purchase is not None else None,
    }


def orders_per_year(annual_demand: float, order_quantity: float) -> float:
    if annual_demand <= 0:
        raise ValueError(f"annual demand must be positive, got {annual_demand}")
    if order_quantity <= 0:
        raise ValueError(f"order quantity must be positive, got {order_quantity}")
    return annual_demand / order_quantity


def reorder_point_deterministic(demand_per_period: float, lead_time_periods: float) -> float:
    """ROP = d x L, with no safety stock: valid only when both demand and
    lead time are effectively constant."""
    if demand_per_period < 0:
        raise ValueError(f"demand per period cannot be negative, got {demand_per_period}")
    if lead_time_periods < 0:
        raise ValueError(f"lead time cannot be negative, got {lead_time_periods}")
    return demand_per_period * lead_time_periods


def z_from_service_level(service_level: float) -> float:
    """The z-value for a target cycle service level, via the exact inverse
    normal CDF. Service level must be a probability strictly between 0 and
    1: a 0% or 100% target has no finite z (see BUILD_NOTES_for-essay.md
    for how the source calculator's own hand-rolled approximation of this
    function compares to the exact value used here)."""
    if not 0 < service_level < 1:
        raise ValueError(
            f"service level must be strictly between 0 and 1, got {service_level}"
        )
    return NormalDist().inv_cdf(service_level)


def safety_stock_demand_uncertainty(
    z: float, sigma_demand_per_period: float, lead_time_periods: float
) -> float:
    """SS = z x sigma_d x sqrt(L). Assumes lead time is fixed; only demand
    varies period to period."""
    if sigma_demand_per_period < 0:
        raise ValueError(
            f"sigma_demand_per_period cannot be negative, got {sigma_demand_per_period}"
        )
    if lead_time_periods <= 0:
        raise ValueError(f"lead_time_periods must be positive, got {lead_time_periods}")
    return z * sigma_demand_per_period * math.sqrt(lead_time_periods)


def safety_stock_combined_uncertainty(
    z: float,
    mean_demand_per_period: float,
    sigma_demand_per_period: float,
    lead_time_mean: float,
    sigma_lead_time: float,
) -> float:
    """SS = z x sqrt(L x sigma_d^2 + mu_d^2 x sigma_L^2). Adds lead-time
    variability to demand variability. The mu_d^2 x sigma_L^2 term is
    scaled by the SQUARE of mean demand, which is why lead-time
    variability (a longer, less reliable supplier lead time) tends to
    dominate safety-stock requirements once it appears at all, even when
    its own coefficient of variation looks modest next to demand's."""
    if mean_demand_per_period < 0:
        raise ValueError(
            f"mean_demand_per_period cannot be negative, got {mean_demand_per_period}"
        )
    if sigma_demand_per_period < 0:
        raise ValueError(
            f"sigma_demand_per_period cannot be negative, got {sigma_demand_per_period}"
        )
    if lead_time_mean <= 0:
        raise ValueError(f"lead_time_mean must be positive, got {lead_time_mean}")
    if sigma_lead_time < 0:
        raise ValueError(f"sigma_lead_time cannot be negative, got {sigma_lead_time}")
    variance = (
        lead_time_mean * sigma_demand_per_period ** 2
        + mean_demand_per_period ** 2 * sigma_lead_time ** 2
    )
    return z * math.sqrt(variance)


def reorder_point_with_safety_stock(
    mean_demand_per_period: float, lead_time_mean: float, safety_stock: float
) -> float:
    """ROP = mu_d x L + SS."""
    if mean_demand_per_period < 0:
        raise ValueError(
            f"mean_demand_per_period cannot be negative, got {mean_demand_per_period}"
        )
    if lead_time_mean < 0:
        raise ValueError(f"lead_time_mean cannot be negative, got {lead_time_mean}")
    if safety_stock < 0:
        raise ValueError(f"safety_stock cannot be negative, got {safety_stock}")
    return mean_demand_per_period * lead_time_mean + safety_stock


def optimal_service_level_critical_ratio(
    shortage_cost_per_unit_period: float, holding_cost_per_unit_period: float
) -> float:
    """Critical ratio = shortage cost / (shortage cost + holding cost per
    period): the cost-minimizing cycle service level to target, given the
    cost of a stockout against the cost of carrying one more unit. A cheap
    stockout next to an expensive unit to hold argues for a LOW service
    level; the reverse argues for a high one."""
    if shortage_cost_per_unit_period < 0:
        raise ValueError(
            f"shortage_cost_per_unit_period cannot be negative, "
            f"got {shortage_cost_per_unit_period}"
        )
    if holding_cost_per_unit_period < 0:
        raise ValueError(
            f"holding_cost_per_unit_period cannot be negative, "
            f"got {holding_cost_per_unit_period}"
        )
    denom = shortage_cost_per_unit_period + holding_cost_per_unit_period
    if denom <= 0:
        raise ValueError("shortage cost and holding cost cannot both be zero")
    return shortage_cost_per_unit_period / denom


def average_inventory(order_quantity: float, safety_stock: float) -> float:
    """Average inventory = Q/2 + SS: cycle stock plus the buffer held
    against uncertainty."""
    if order_quantity <= 0:
        raise ValueError(f"order_quantity must be positive, got {order_quantity}")
    if safety_stock < 0:
        raise ValueError(f"safety_stock cannot be negative, got {safety_stock}")
    return order_quantity / 2 + safety_stock


def total_cost_of_ownership(
    purchase_price: float, transaction_costs: float, risk_costs: float
) -> float:
    """TCO = purchase price + transaction costs + risk costs: a sourcing
    decision's real cost is rarely just the unit price on the quote."""
    if purchase_price < 0:
        raise ValueError(f"purchase_price cannot be negative, got {purchase_price}")
    if transaction_costs < 0:
        raise ValueError(f"transaction_costs cannot be negative, got {transaction_costs}")
    if risk_costs < 0:
        raise ValueError(f"risk_costs cannot be negative, got {risk_costs}")
    return purchase_price + transaction_costs + risk_costs
