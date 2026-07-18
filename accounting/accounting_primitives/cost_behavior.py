"""Cost behavior and forecasting (Mowen 8e, Ch. 3).

Represents any cost as a linear formula (fixed + variable rate x activity)
and estimates that formula from observed data two ways: the high-low method
(the chapter's two-point technique) and least-squares regression (all
points, with R-squared to grade the fit).
"""

from dataclasses import dataclass


@dataclass(frozen=True)
class CostFormula:
    """Total cost = fixed + variable_rate × activity (within the relevant
    range the data came from; the formula extrapolates linearly)."""

    fixed: float
    variable_rate: float

    def total(self, activity: float) -> float:
        if activity < 0:
            raise ValueError("activity cannot be negative")
        return self.fixed + self.variable_rate * activity

    def describe(self) -> str:
        return f"Total cost = ${self.fixed:,.2f} + ${self.variable_rate:,.2f} per unit of activity"


def high_low(points: list[tuple[float, float]]) -> CostFormula:
    """Estimate a cost formula from the HIGHEST- and LOWEST-ACTIVITY points.

    points: (activity, total_cost) observations. The high and low points are
    chosen by ACTIVITY level, not by cost: the classic trap.
    """
    if len(points) < 2:
        raise ValueError("high-low needs at least two observations")
    lo = min(points, key=lambda p: p[0])
    hi = max(points, key=lambda p: p[0])
    if hi[0] == lo[0]:
        raise ValueError(
            "all observations share one activity level, so no slope can be "
            "estimated; vary the activity or use engineering estimates"
        )
    rate = (hi[1] - lo[1]) / (hi[0] - lo[0])
    fixed = hi[1] - rate * hi[0]
    return CostFormula(fixed=fixed, variable_rate=rate)


def least_squares(points: list[tuple[float, float]]) -> tuple[CostFormula, float]:
    """Fit the cost formula to ALL observations; returns (formula, r_squared).

    Same output shape as high_low, better use of the data: this is the
    method an automated system should prefer when it has the observations.
    """
    n = len(points)
    if n < 2:
        raise ValueError("regression needs at least two observations")
    xs = [p[0] for p in points]
    ys = [p[1] for p in points]
    mean_x = sum(xs) / n
    mean_y = sum(ys) / n
    sxx = sum((x - mean_x) ** 2 for x in xs)
    if sxx == 0:
        raise ValueError(
            "all observations share one activity level, so no slope can be "
            "estimated; vary the activity or use engineering estimates"
        )
    sxy = sum((x - mean_x) * (y - mean_y) for x, y in points)
    rate = sxy / sxx
    fixed = mean_y - rate * mean_x
    sst = sum((y - mean_y) ** 2 for y in ys)
    r_squared = 1.0 if sst == 0 else (rate * rate * sxx) / sst
    return CostFormula(fixed=fixed, variable_rate=rate), r_squared
