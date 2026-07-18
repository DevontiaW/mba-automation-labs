"""Financial statement analysis (DeFond 3e, Ch. 12, plus the ratio LOs of
Ch. 8 and Ch. 9).

Liquidity, solvency, and profitability ratios, plus horizontal (trend) and
vertical (common-size) analysis helpers.
"""


def _positive(name: str, value: float):
    if value <= 0:
        raise ValueError(f"{name} must be positive")


# --- liquidity ---------------------------------------------------------------

def current_ratio(current_assets: float, current_liabilities: float) -> float:
    _positive("current liabilities", current_liabilities)
    return current_assets / current_liabilities


def quick_ratio(quick_assets: float, current_liabilities: float) -> float:
    """Quick assets = cash + short-term investments + net receivables
    (inventory and prepaids excluded; they are not cash-soon)."""
    _positive("current liabilities", current_liabilities)
    return quick_assets / current_liabilities


def working_capital(current_assets: float, current_liabilities: float) -> float:
    return current_assets - current_liabilities


# --- solvency ----------------------------------------------------------------

def debt_to_equity(total_liabilities: float, total_equity: float) -> float:
    _positive("total equity", total_equity)
    return total_liabilities / total_equity


def times_interest_earned(operating_income: float,
                          interest_expense: float) -> float:
    _positive("interest expense", interest_expense)
    return operating_income / interest_expense


# --- profitability -----------------------------------------------------------

def profit_margin(net_income: float, sales: float) -> float:
    _positive("sales", sales)
    return net_income / sales


def asset_turnover(sales: float, average_total_assets: float) -> float:
    _positive("average total assets", average_total_assets)
    return sales / average_total_assets


def return_on_assets(net_income: float, average_total_assets: float) -> float:
    _positive("average total assets", average_total_assets)
    return net_income / average_total_assets


def return_on_equity(net_income: float, average_equity: float) -> float:
    _positive("average equity", average_equity)
    return net_income / average_equity


# --- trend and common-size ----------------------------------------------------

def horizontal_change(prior: float, current: float) -> dict:
    """Trend analysis: dollar and percent change vs the prior period."""
    if prior == 0:
        raise ValueError("prior-period base of zero; percent change undefined")
    change = current - prior
    return {"change": change, "pct_change": change / abs(prior)}


def common_size(items: dict, base: float) -> dict:
    """Vertical analysis: every line as a share of the base (sales for the
    income statement, total assets for the balance sheet)."""
    _positive("base", base)
    return {name: value / base for name, value in items.items()}
