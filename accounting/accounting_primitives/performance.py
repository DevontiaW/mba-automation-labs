"""Performance evaluation and decentralization (Mowen 8e, Ch. 11).

Investment-center metrics: return on investment (with its margin × turnover
decomposition), residual income, and economic value added.
"""


def average_operating_assets(beginning_assets: float,
                             ending_assets: float) -> float:
    if beginning_assets < 0 or ending_assets < 0:
        raise ValueError("operating assets cannot be negative")
    return (beginning_assets + ending_assets) / 2


def roi(operating_income: float, avg_operating_assets: float) -> float:
    """Return on investment: operating income / average operating assets."""
    if avg_operating_assets <= 0:
        raise ValueError("average operating assets must be positive")
    return operating_income / avg_operating_assets


def margin(operating_income: float, sales: float) -> float:
    """Operating income per sales dollar."""
    if sales <= 0:
        raise ValueError("sales must be positive")
    return operating_income / sales


def turnover(sales: float, avg_operating_assets: float) -> float:
    """Sales generated per dollar of operating assets."""
    if avg_operating_assets <= 0:
        raise ValueError("average operating assets must be positive")
    return sales / avg_operating_assets


def residual_income(operating_income: float, minimum_rate: float,
                    avg_operating_assets: float) -> float:
    """Income above the required return: OI − (minimum rate × assets).
    Fixes ROI's incentive flaw: any project clearing the hurdle adds RI."""
    return operating_income - minimum_rate * avg_operating_assets


def economic_value_added(after_tax_operating_income: float,
                         cost_of_capital_pct: float,
                         total_capital_employed: float) -> float:
    """EVA: after-tax operating income − (cost of capital × capital employed)."""
    return after_tax_operating_income - cost_of_capital_pct * total_capital_employed
