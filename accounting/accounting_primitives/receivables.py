"""Accounts receivable and the allowance method (DeFond 3e, Ch. 6).

Estimating bad debt two ways: percentage of credit sales (income-statement
view) and aging of receivables (balance-sheet view), plus write-offs (which
never touch income) and the AR efficiency ratios.
"""


def pct_of_sales_bad_debt(net_credit_sales: float, loss_rate: float) -> float:
    """Income-statement method: expense = credit sales × loss rate. The
    existing allowance balance is IGNORED: this method estimates the
    period's expense directly."""
    if not 0 <= loss_rate < 1:
        raise ValueError("loss rate must be a fraction between 0 and 1")
    if net_credit_sales < 0:
        raise ValueError("credit sales cannot be negative")
    return net_credit_sales * loss_rate


def aging_required_allowance(buckets: list[tuple[float, float]]) -> float:
    """Balance-sheet method, step 1: required ENDING allowance =
    Σ (bucket balance × bucket loss rate)."""
    for balance, rate in buckets:
        if balance < 0:
            raise ValueError("bucket balances cannot be negative")
        if not 0 <= rate <= 1:
            raise ValueError("bucket rates must be between 0 and 1")
    return sum(balance * rate for balance, rate in buckets)


def aging_bad_debt_expense(required_allowance: float,
                           existing_allowance: float) -> float:
    """Balance-sheet method, step 2: expense = required ending allowance −
    existing allowance CREDIT balance. Pass a debit balance as negative
    (write-offs overshot the estimate), which INCREASES the expense."""
    if required_allowance < 0:
        raise ValueError("required allowance cannot be negative")
    return required_allowance - existing_allowance


def write_off(gross_ar: float, allowance: float, amount: float) -> dict:
    """Write off a specific uncollectible account: AR and allowance both
    fall; net realizable value (and income) do NOT change."""
    if amount <= 0:
        raise ValueError("write-off amount must be positive")
    if amount > gross_ar:
        raise ValueError("cannot write off more than gross receivables")
    return {
        "gross_ar": gross_ar - amount,
        "allowance": allowance - amount,
        "net_realizable_value": (gross_ar - amount) - (allowance - amount),
    }


def net_realizable_value(gross_ar: float, allowance: float) -> float:
    return gross_ar - allowance


def ar_turnover(net_credit_sales: float, average_ar: float) -> float:
    if average_ar <= 0:
        raise ValueError("average receivables must be positive")
    return net_credit_sales / average_ar


def collection_period_days(turnover: float, days: int = 365) -> float:
    if turnover <= 0:
        raise ValueError("turnover must be positive")
    return days / turnover
