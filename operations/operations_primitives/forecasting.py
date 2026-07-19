"""Forecasting: the demand estimates that feed the inventory chapter's
safety-stock formulas. A forecast is only as useful as its error history is
honest; this module produces both the forecast and the error statistics
(MAD, MSE, RMSE, MAPE) needed to judge it, and a std-dev estimate that
inventory.py's safety-stock functions can consume directly.

The RMSE-as-sigma shortcut is a real simplification, not a free lunch: it
assumes forecast errors are unbiased (mean error near zero) and roughly
stationary. A forecast that is consistently high or low (biased) will
still produce a std-dev-shaped number from this shortcut, and that number
will understate the true risk of a stockout in the direction of the bias.
policies.py's forecast_error_gate exists because of exactly this gap.
"""

import math


def moving_average_forecast(history: list, window: int) -> float:
    """The mean of the last `window` periods, as the forecast for the next
    one."""
    if not history:
        raise ValueError("history cannot be empty")
    if window < 1:
        raise ValueError(f"window must be at least 1, got {window}")
    if window > len(history):
        raise ValueError(
            f"window ({window}) exceeds the length of history ({len(history)})"
        )
    return sum(history[-window:]) / window


def exponential_smoothing(history: list, alpha: float, initial_forecast: float) -> list:
    """Simple exponential smoothing: F(t+1) = F(t) + alpha x (D(t) - F(t)).
    Returns the full forecast series, one longer than history (the last
    entry is the forecast for the period AFTER the last observed one)."""
    if not history:
        raise ValueError("history cannot be empty")
    if not 0 < alpha <= 1:
        raise ValueError(f"alpha must be in (0, 1], got {alpha}")
    forecasts = [initial_forecast]
    for actual in history:
        forecast_t = forecasts[-1]
        forecasts.append(forecast_t + alpha * (actual - forecast_t))
    return forecasts


def forecast_errors(history: list, forecasts: list) -> list:
    """actual - forecast for each observed period (forecasts must have at
    least one entry per observed period, i.e. len(forecasts) >= len(history);
    exponential_smoothing's output satisfies this by construction)."""
    if not history:
        raise ValueError("history cannot be empty")
    if len(forecasts) < len(history):
        raise ValueError(
            "forecasts must cover at least every period in history "
            f"({len(forecasts)} given, {len(history)} needed)"
        )
    return [actual - forecasts[i] for i, actual in enumerate(history)]


def mean_absolute_error(errors: list) -> float:
    if not errors:
        raise ValueError("errors cannot be empty")
    return sum(abs(e) for e in errors) / len(errors)


def mean_squared_error(errors: list) -> float:
    if not errors:
        raise ValueError("errors cannot be empty")
    return sum(e * e for e in errors) / len(errors)


def root_mean_squared_error(errors: list) -> float:
    return math.sqrt(mean_squared_error(errors))


def mean_absolute_percentage_error(actuals: list, errors: list) -> float:
    if not actuals:
        raise ValueError("actuals cannot be empty")
    if len(actuals) != len(errors):
        raise ValueError(
            f"actuals and errors must be the same length "
            f"({len(actuals)} vs {len(errors)})"
        )
    if any(a == 0 for a in actuals):
        raise ValueError("MAPE is undefined when an actual value is zero")
    return sum(abs(e) / a for e, a in zip(errors, actuals)) / len(actuals)


def demand_std_dev_from_forecast_errors(errors: list) -> float:
    """RMSE of the forecast errors, used as a working estimate of
    sigma_demand for the safety-stock formulas in inventory.py. See the
    module docstring for the bias caveat this shortcut carries."""
    return root_mean_squared_error(errors)
