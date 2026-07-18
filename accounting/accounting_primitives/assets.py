"""Operating assets: capitalization, depreciation, disposals (DeFond 3e, Ch. 8).

Acquisition cost (capitalize everything needed to get the asset ready for
use), three depreciation methods, mid-life estimate revisions (applied
prospectively), and disposal gains/losses.
"""


def acquisition_cost(purchase_price: float, *capitalizable_costs: float) -> float:
    """Everything reasonable and necessary to ready the asset for use is
    capitalized (delivery, installation, testing); repairs after use
    begins are expenses, not cost."""
    costs = (purchase_price, *capitalizable_costs)
    if any(c < 0 for c in costs):
        raise ValueError("costs cannot be negative")
    return sum(costs)


def _check(cost: float, salvage: float):
    if cost <= 0:
        raise ValueError("cost must be positive")
    if salvage < 0 or salvage >= cost:
        raise ValueError("salvage must be non-negative and below cost")


def straight_line(cost: float, salvage: float, life_years: float) -> float:
    """Annual depreciation: (cost − salvage) / life."""
    _check(cost, salvage)
    if life_years <= 0:
        raise ValueError("life must be positive")
    return (cost - salvage) / life_years


def units_of_production(cost: float, salvage: float, total_units: float,
                        period_units: float) -> float:
    """Depreciation that follows usage: rate per unit × units this period."""
    _check(cost, salvage)
    if total_units <= 0 or period_units < 0:
        raise ValueError("unit counts must be positive")
    return (cost - salvage) / total_units * period_units


def double_declining_schedule(cost: float, salvage: float,
                              life_years: int) -> list[float]:
    """Accelerated: (2 / life) × beginning book value each year, floored so
    book value never drops below salvage. Salvage is the floor, not part of
    the rate: the classic DDB trap."""
    _check(cost, salvage)
    if life_years <= 0:
        raise ValueError("life must be positive")
    rate = 2 / life_years
    book = cost
    schedule = []
    for _ in range(life_years):
        dep = min(book * rate, book - salvage)
        schedule.append(dep)
        book -= dep
    return schedule


def revise_straight_line(book_value: float, new_salvage: float,
                         remaining_years: float) -> float:
    """Estimate revisions apply PROSPECTIVELY: depreciate remaining book
    value over remaining life. No restatement of past years."""
    if new_salvage < 0 or new_salvage >= book_value:
        raise ValueError("new salvage must be non-negative and below book value")
    if remaining_years <= 0:
        raise ValueError("remaining life must be positive")
    return (book_value - new_salvage) / remaining_years


def disposal(book_value: float, proceeds: float) -> dict:
    """Gain (proceeds above book value) or loss on disposal."""
    if book_value < 0 or proceeds < 0:
        raise ValueError("amounts cannot be negative")
    diff = proceeds - book_value
    return {
        "gain_loss": diff,
        "type": "gain" if diff > 0 else "loss" if diff < 0 else "none",
    }
