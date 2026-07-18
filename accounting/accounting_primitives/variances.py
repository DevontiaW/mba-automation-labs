"""Standard costing and variance analysis (Mowen 8e, Ch. 10).

The four core input variances, in the chapter's sign convention:
POSITIVE = UNFAVORABLE (actual exceeded standard), NEGATIVE = FAVORABLE.

  MPV = (AP − SP) × AQ        materials price
  MUV = (AQ − SQ) × SP        materials usage
  LRV = (AR − SR) × AH        labor rate
  LEV = (AH − SH) × SR        labor efficiency
"""


def standard_quantity(units_produced: float, quantity_per_unit: float) -> float:
    """SQ/SH: the input quantity the standards ALLOW for actual output."""
    if units_produced < 0 or quantity_per_unit < 0:
        raise ValueError("units and quantity per unit cannot be negative")
    return units_produced * quantity_per_unit


def materials_price_variance(actual_price: float, standard_price: float,
                             actual_quantity: float) -> float:
    return (actual_price - standard_price) * actual_quantity


def materials_usage_variance(actual_quantity: float, standard_quantity: float,
                             standard_price: float) -> float:
    return (actual_quantity - standard_quantity) * standard_price


def labor_rate_variance(actual_rate: float, standard_rate: float,
                        actual_hours: float) -> float:
    return (actual_rate - standard_rate) * actual_hours


def labor_efficiency_variance(actual_hours: float, standard_hours: float,
                              standard_rate: float) -> float:
    return (actual_hours - standard_hours) * standard_rate


def label(variance: float) -> str:
    """The chapter's F/U tag for a variance in this sign convention."""
    if variance > 0:
        return "U"
    if variance < 0:
        return "F"
    return "N"
