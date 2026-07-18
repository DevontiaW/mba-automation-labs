"""Profit planning and flexible budgets (Mowen 8e, Ch. 9).

The master-budget chain (sales -> production -> materials -> labor -> cash)
as composable functions, plus flexible budgets built on cost formulas from
cost_behavior: the fair benchmark for any actual volume.
"""

from .cost_behavior import CostFormula


def production_budget(expected_sales: float, desired_ending_inventory: float,
                      beginning_inventory: float) -> float:
    """Units to produce = expected sales + desired ending − beginning."""
    units = expected_sales + desired_ending_inventory - beginning_inventory
    if units < 0:
        raise ValueError(
            "beginning inventory already exceeds sales plus desired ending "
            "inventory, so production cannot be negative; revisit the plan"
        )
    return units


def materials_purchases_budget(units_to_produce: float,
                               material_per_unit: float,
                               desired_ending_material: float,
                               beginning_material: float) -> float:
    """Material to buy = needed for production + desired ending − beginning."""
    needed = units_to_produce * material_per_unit
    purchases = needed + desired_ending_material - beginning_material
    if purchases < 0:
        raise ValueError(
            "beginning material already covers production plus ending stock, "
            "so purchases cannot be negative; revisit the plan"
        )
    return purchases


def direct_labor_budget(units_to_produce: float, hours_per_unit: float,
                        rate_per_hour: float) -> dict:
    hours = units_to_produce * hours_per_unit
    return {"hours": hours, "cost": hours * rate_per_hour}


def cash_budget(beginning_cash: float, expected_receipts: float,
                expected_disbursements: float) -> dict:
    """Cash available = beginning + receipts; ending = available − disbursements."""
    available = beginning_cash + expected_receipts
    return {
        "cash_available": available,
        "ending_cash": available - expected_disbursements,
    }


def flexible_budget(cost_formulas: dict[str, CostFormula],
                    activity: float) -> dict:
    """What each cost SHOULD be at the actual activity level: the fair
    benchmark. Returns per-line budgeted amounts plus 'total'."""
    lines = {name: f.total(activity) for name, f in cost_formulas.items()}
    lines["total"] = sum(lines.values())
    return lines
