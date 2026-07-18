"""Activity-based costing (Mowen 8e, Ch. 5).

Overhead assigned by what each product actually consumes: pool overhead
into activities, compute an activity rate per driver unit, and charge each
product for its driver usage. Includes the plantwide-rate comparison that
exposes cross-subsidy distortion.
"""

from dataclasses import dataclass


@dataclass(frozen=True)
class Activity:
    """One overhead activity pool."""

    name: str
    cost: float
    driver_total: float  # total driver units expected across all products

    def __post_init__(self):
        if self.cost < 0:
            raise ValueError(f"{self.name}: cost cannot be negative")
        if self.driver_total <= 0:
            raise ValueError(f"{self.name}: driver total must be positive")

    @property
    def rate(self) -> float:
        """Activity rate: pooled cost per driver unit."""
        return self.cost / self.driver_total


def assign_overhead(activities: list[Activity],
                    usage: dict[str, dict[str, float]]) -> dict[str, float]:
    """Assign each activity's cost to products by driver usage.

    usage: {product: {activity_name: driver_units_consumed}}
    Returns {product: overhead_assigned}. Raises if a product names an
    unknown activity or if total claimed usage exceeds an activity's driver
    total.
    """
    by_name = {a.name: a for a in activities}
    for product, consumption in usage.items():
        unknown = set(consumption) - set(by_name)
        if unknown:
            raise ValueError(f"{product}: unknown activities {sorted(unknown)}")
    for name, activity in by_name.items():
        claimed = sum(c.get(name, 0.0) for c in usage.values())
        if claimed > activity.driver_total * (1 + 1e-9):
            raise ValueError(
                f"{name}: products claim {claimed:,.1f} driver units but the "
                f"pool only has {activity.driver_total:,.1f}"
            )
    return {
        product: sum(by_name[name].rate * units
                     for name, units in consumption.items())
        for product, consumption in usage.items()
    }
