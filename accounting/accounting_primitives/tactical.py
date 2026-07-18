"""Tactical decision making and relevant analysis (Mowen 8e, Ch. 8).

Each decision helper compares alternatives on RELEVANT amounts only: future
costs and revenues that differ between the alternatives. Sunk costs and
unavoidable costs never enter. Every helper returns the full comparison,
not just a verdict: the numbers are the audit trail.
"""


def special_order(offer_price: float, unit_variable_cost: float, units: float,
                  incremental_fixed: float = 0.0,
                  opportunity_cost: float = 0.0) -> dict:
    """Accept a one-time order at a special price?

    Relevant: the order's revenue, its variable costs, any fixed cost incurred
    only for this order, and any contribution given up (opportunity_cost) if
    capacity is not idle. Existing fixed costs are irrelevant; they happen
    either way.
    """
    if units <= 0:
        raise ValueError("units must be positive")
    revenue = offer_price * units
    relevant_cost = unit_variable_cost * units + incremental_fixed + opportunity_cost
    effect = revenue - relevant_cost
    return {
        "relevant_revenue": revenue,
        "relevant_cost": relevant_cost,
        "income_effect": effect,
        "accept": effect > 0,
    }


def make_or_buy(units: float, make_variable_per_unit: float,
                avoidable_fixed: float, buy_price_per_unit: float) -> dict:
    """Make a component in-house or buy it? Relevant cost to make = variable
    cost + fixed costs AVOIDED by buying. Unavoidable fixed costs stay out."""
    if units <= 0:
        raise ValueError("units must be positive")
    cost_to_make = make_variable_per_unit * units + avoidable_fixed
    cost_to_buy = buy_price_per_unit * units
    return {
        "cost_to_make": cost_to_make,
        "cost_to_buy": cost_to_buy,
        "advantage_of_buying": cost_to_make - cost_to_buy,
        "buy": cost_to_buy < cost_to_make,
    }


def keep_or_drop(segment_contribution_margin: float,
                 avoidable_fixed: float) -> dict:
    """Drop a segment? Dropping loses its contribution margin and saves only
    the AVOIDABLE fixed costs. Allocated common costs are irrelevant; they
    survive the segment."""
    effect_of_dropping = avoidable_fixed - segment_contribution_margin
    return {
        "cm_lost_if_dropped": segment_contribution_margin,
        "fixed_saved_if_dropped": avoidable_fixed,
        "income_effect_of_dropping": effect_of_dropping,
        "keep": effect_of_dropping < 0,
    }


def sell_or_process_further(sell_now_revenue: float,
                            processed_revenue: float,
                            further_processing_cost: float) -> dict:
    """Sell at split-off or process further? Joint costs already incurred are
    sunk; only the incremental revenue and further processing cost matter."""
    incremental_revenue = processed_revenue - sell_now_revenue
    effect = incremental_revenue - further_processing_cost
    return {
        "incremental_revenue": incremental_revenue,
        "further_processing_cost": further_processing_cost,
        "income_effect_of_processing": effect,
        "process_further": effect > 0,
    }
