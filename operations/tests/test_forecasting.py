"""Tests for operations_primitives.forecasting: the O09 notebook's demand
forecast for finished bikes, locked in as the library's ground truth."""

import pytest

from operations_primitives.forecasting import (
    demand_std_dev_from_forecast_errors,
    exponential_smoothing,
    forecast_errors,
    mean_absolute_error,
    mean_absolute_percentage_error,
    mean_squared_error,
    moving_average_forecast,
    root_mean_squared_error,
)

# Larkspur Cycle Works: eight weeks of finished-bike demand.
HISTORY = [58, 63, 55, 70, 66, 72, 61, 75]
ALPHA = 0.3
INITIAL_FORECAST = 60


class TestExponentialSmoothing:
    def test_forecast_series(self):
        forecasts = exponential_smoothing(HISTORY, ALPHA, INITIAL_FORECAST)
        assert len(forecasts) == len(HISTORY) + 1
        assert forecasts[0] == 60
        assert forecasts[1] == pytest.approx(59.4)
        assert forecasts[-1] == pytest.approx(67.61606652, rel=1e-6)

    def test_alpha_out_of_range_rejected(self):
        with pytest.raises(ValueError, match="alpha"):
            exponential_smoothing(HISTORY, 0.0, 60)
        with pytest.raises(ValueError, match="alpha"):
            exponential_smoothing(HISTORY, 1.5, 60)

    def test_empty_history_rejected(self):
        with pytest.raises(ValueError, match="cannot be empty"):
            exponential_smoothing([], 0.3, 60)


class TestForecastErrors:
    def test_errors(self):
        forecasts = exponential_smoothing(HISTORY, ALPHA, INITIAL_FORECAST)
        errors = forecast_errors(HISTORY, forecasts)
        assert errors[0] == pytest.approx(-2.0)
        assert errors[-1] == pytest.approx(10.5484764, rel=1e-6)
        assert len(errors) == len(HISTORY)

    def test_forecasts_shorter_than_history_rejected(self):
        with pytest.raises(ValueError, match="must cover"):
            forecast_errors(HISTORY, [60, 59.4])


class TestErrorStatistics:
    ERRORS = forecast_errors(HISTORY, exponential_smoothing(HISTORY, ALPHA, INITIAL_FORECAST))

    def test_mae(self):
        assert mean_absolute_error(self.ERRORS) == pytest.approx(6.27604805, rel=1e-6)

    def test_mse(self):
        assert mean_squared_error(self.ERRORS) == pytest.approx(49.61697097, rel=1e-6)

    def test_rmse(self):
        assert root_mean_squared_error(self.ERRORS) == pytest.approx(7.04393150, rel=1e-6)

    def test_mape(self):
        mape = mean_absolute_percentage_error(HISTORY, self.ERRORS)
        assert mape == pytest.approx(0.09380596, rel=1e-6)

    def test_demand_std_dev_estimate_equals_rmse(self):
        assert demand_std_dev_from_forecast_errors(self.ERRORS) == pytest.approx(
            root_mean_squared_error(self.ERRORS)
        )

    def test_empty_errors_rejected(self):
        with pytest.raises(ValueError, match="cannot be empty"):
            mean_absolute_error([])

    def test_mape_zero_actual_rejected(self):
        with pytest.raises(ValueError, match="MAPE is undefined"):
            mean_absolute_percentage_error([0, 5], [1, 1])


class TestMovingAverage:
    def test_four_week_window(self):
        assert moving_average_forecast(HISTORY, window=4) == pytest.approx(68.5)

    def test_window_larger_than_history_rejected(self):
        with pytest.raises(ValueError, match="exceeds the length"):
            moving_average_forecast(HISTORY, window=20)

    def test_window_must_be_at_least_one(self):
        with pytest.raises(ValueError, match="at least 1"):
            moving_average_forecast(HISTORY, window=0)
