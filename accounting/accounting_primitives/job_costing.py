"""Job-order costing and overhead application (Mowen 8e, Ch. 4).

Normal costing: actual direct materials and labor, plus overhead APPLIED
through a predetermined rate (budgeted overhead / budgeted activity). Job
cost accumulation, and the year-end reconciliation of applied vs actual
overhead (over-/underapplied, closed to cost of goods sold when immaterial).
"""

from dataclasses import dataclass


def predetermined_overhead_rate(budgeted_overhead: float,
                                budgeted_activity: float) -> float:
    """Set BEFORE the year from budget figures: overhead / activity driver."""
    if budgeted_activity <= 0:
        raise ValueError("budgeted activity must be positive")
    if budgeted_overhead < 0:
        raise ValueError("budgeted overhead cannot be negative")
    return budgeted_overhead / budgeted_activity


def apply_overhead(rate: float, actual_activity: float) -> float:
    """Overhead applied during the year: predetermined rate × actual activity."""
    if actual_activity < 0:
        raise ValueError("actual activity cannot be negative")
    return rate * actual_activity


@dataclass(frozen=True)
class Job:
    """One job's cost record (a job cost sheet)."""

    name: str
    direct_materials: float
    direct_labor: float
    activity_units: float  # the driver quantity this job consumed (e.g. DLH)

    def __post_init__(self):
        for field in ("direct_materials", "direct_labor", "activity_units"):
            if getattr(self, field) < 0:
                raise ValueError(f"{self.name}: {field} cannot be negative")

    def applied_overhead(self, rate: float) -> float:
        return apply_overhead(rate, self.activity_units)

    def total_cost(self, rate: float) -> float:
        return self.direct_materials + self.direct_labor + self.applied_overhead(rate)

    def unit_cost(self, rate: float, units: float) -> float:
        if units <= 0:
            raise ValueError(f"{self.name}: units must be positive")
        return self.total_cost(rate) / units


def overhead_variance(actual_overhead: float, applied_overhead: float) -> dict:
    """Actual − applied. Positive = UNDERapplied (jobs absorbed too little
    overhead); negative = OVERapplied."""
    variance = actual_overhead - applied_overhead
    return {
        "actual": actual_overhead,
        "applied": applied_overhead,
        "variance": variance,
        "status": ("underapplied" if variance > 0
                   else "overapplied" if variance < 0 else "exact"),
    }


def adjusted_cogs(unadjusted_cogs: float, actual_overhead: float,
                  applied_overhead: float) -> float:
    """Close an immaterial overhead variance to COGS: underapplied overhead
    increases COGS; overapplied decreases it."""
    return unadjusted_cogs + (actual_overhead - applied_overhead)
