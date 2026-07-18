"""Basic manufacturing cost concepts (Mowen 8e, Ch. 2).

Product-cost aggregation (direct materials, direct labor, overhead), prime
and conversion costs, the three manufacturing inventory flows (materials ->
work in process -> finished goods), cost of goods manufactured, cost of
goods sold, and the manufacturer's income statement down to operating income.
"""

from dataclasses import dataclass


@dataclass(frozen=True)
class ManufacturingCosts:
    """One period's manufacturing cost inputs."""

    direct_materials: float
    direct_labor: float
    overhead: float

    def __post_init__(self):
        for field in ("direct_materials", "direct_labor", "overhead"):
            if getattr(self, field) < 0:
                raise ValueError(f"{field} cannot be negative")

    @property
    def total_product_cost(self) -> float:
        return self.direct_materials + self.direct_labor + self.overhead

    @property
    def prime_cost(self) -> float:
        """Direct materials + direct labor: the directly traceable pair."""
        return self.direct_materials + self.direct_labor

    @property
    def conversion_cost(self) -> float:
        """Direct labor + overhead: the cost of turning materials into product."""
        return self.direct_labor + self.overhead

    def unit_product_cost(self, units_produced: float) -> float:
        if units_produced <= 0:
            raise ValueError("units produced must be positive")
        return self.total_product_cost / units_produced


def direct_materials_used(beginning_materials: float, purchases: float,
                          ending_materials: float) -> float:
    """Materials inventory flow: beginning + purchases − ending = used."""
    available = beginning_materials + purchases
    if ending_materials > available:
        raise ValueError(
            f"ending materials ({ending_materials:,.2f}) exceed materials "
            f"available ({available:,.2f}); inventory cannot end with more "
            "than it had"
        )
    return available - ending_materials


def cost_of_goods_manufactured(total_manufacturing_cost: float,
                               beginning_wip: float,
                               ending_wip: float) -> float:
    """Work-in-process flow: manufacturing cost + beginning WIP − ending WIP."""
    available = total_manufacturing_cost + beginning_wip
    if ending_wip > available:
        raise ValueError(
            f"ending WIP ({ending_wip:,.2f}) exceeds costs in process "
            f"({available:,.2f})"
        )
    return available - ending_wip


def cost_of_goods_sold(cogm: float, beginning_finished_goods: float,
                       ending_finished_goods: float) -> float:
    """Finished-goods flow: COGM + beginning FG − ending FG."""
    available = cogm + beginning_finished_goods
    if ending_finished_goods > available:
        raise ValueError(
            f"ending finished goods ({ending_finished_goods:,.2f}) exceed "
            f"goods available for sale ({available:,.2f})"
        )
    return available - ending_finished_goods


def income_statement(sales: float, cogs: float,
                     selling_admin: float) -> dict:
    """Manufacturer's income statement: sales − COGS = gross margin;
    gross margin − selling & administrative expense = operating income."""
    gross_margin = sales - cogs
    return {
        "sales": sales,
        "cost_of_goods_sold": cogs,
        "gross_margin": gross_margin,
        "selling_admin": selling_admin,
        "operating_income": gross_margin - selling_admin,
    }
