"""Inventory costing (DeFond 3e, Ch. 7).

Periodic FIFO, LIFO, and weighted-average from purchase lots; lower of cost
or net realizable value; and the inventory efficiency ratios. Every method
returns COGS and ending inventory together; they must sum to cost of goods
available, and the functions assert it.
"""

from dataclasses import dataclass


@dataclass(frozen=True)
class Lot:
    """One purchase layer, in acquisition order."""

    units: float
    unit_cost: float

    def __post_init__(self):
        if self.units <= 0 or self.unit_cost < 0:
            raise ValueError("lots need positive units and non-negative cost")

    @property
    def cost(self) -> float:
        return self.units * self.unit_cost


def _consume(layers: list[Lot], units_sold: float) -> float:
    """Cost of pulling units_sold from layers in the given order."""
    remaining = units_sold
    cogs = 0.0
    for lot in layers:
        take = min(lot.units, remaining)
        cogs += take * lot.unit_cost
        remaining -= take
        if remaining <= 0:
            break
    return cogs


def _method(lots: list[Lot], units_sold: float, order: list[Lot]) -> dict:
    available_units = sum(l.units for l in lots)
    available_cost = sum(l.cost for l in lots)
    if units_sold < 0:
        raise ValueError("units sold cannot be negative")
    if units_sold > available_units:
        raise ValueError(
            f"units sold ({units_sold:,.0f}) exceed units available "
            f"({available_units:,.0f})"
        )
    cogs = _consume(order, units_sold)
    result = {
        "cogs": cogs,
        "ending_inventory": available_cost - cogs,
        "ending_units": available_units - units_sold,
    }
    assert abs(result["cogs"] + result["ending_inventory"] - available_cost) < 1e-6
    return result


def fifo(lots: list[Lot], units_sold: float) -> dict:
    """First-in, first-out: oldest costs flow to COGS."""
    return _method(lots, units_sold, list(lots))


def lifo(lots: list[Lot], units_sold: float) -> dict:
    """Last-in, first-out (periodic): newest costs flow to COGS."""
    return _method(lots, units_sold, list(reversed(lots)))


def weighted_average(lots: list[Lot], units_sold: float) -> dict:
    """Periodic weighted average: one blended unit cost for everything."""
    available_units = sum(l.units for l in lots)
    if available_units <= 0:
        raise ValueError("no inventory available")
    avg = sum(l.cost for l in lots) / available_units
    blended = [Lot(available_units, avg)]
    return _method(blended, units_sold, blended)


def lcnrv(items: list[tuple[float, float]]) -> dict:
    """Lower of cost or net realizable value, item by item.
    items: (cost, nrv) pairs. Returns carrying value and the write-down."""
    carrying = sum(min(cost, nrv) for cost, nrv in items)
    total_cost = sum(cost for cost, _ in items)
    return {"carrying_value": carrying, "write_down": total_cost - carrying}


def gross_profit_percentage(sales: float, cogs: float) -> float:
    if sales <= 0:
        raise ValueError("sales must be positive")
    return (sales - cogs) / sales


def inventory_turnover(cogs: float, average_inventory: float) -> float:
    if average_inventory <= 0:
        raise ValueError("average inventory must be positive")
    return cogs / average_inventory


def days_sales_in_inventory(turnover: float, days: int = 365) -> float:
    if turnover <= 0:
        raise ValueError("turnover must be positive")
    return days / turnover
