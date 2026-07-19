"""Tests for operations_primitives.queueing: the O07/O08 notebooks'
examples, locked in as the library's ground truth."""

import pytest

from operations_primitives.queueing import (
    MM1Queue,
    MMsQueue,
    compare_pooling,
    kingman_wait_time_approx,
    optimal_server_count,
    safety_capacity,
)

# Larkspur Cycle Works: the walk-in repair counter, one mechanic on a
# normal day (M/M/1), and the spring tune-up rush with several mechanics
# sharing one queue (M/M/s).
NORMAL_DAY = MM1Queue(arrival_rate=3.0, service_rate=4.0)
SPRING_RUSH_LAMBDA = 9.0
MECHANIC_RATE = 4.0


class TestMM1Queue:
    def test_rho(self):
        assert NORMAL_DAY.rho == pytest.approx(0.75)

    def test_p0(self):
        assert NORMAL_DAY.p0() == pytest.approx(0.25)

    def test_L(self):
        assert NORMAL_DAY.L() == pytest.approx(3.0)

    def test_Lq(self):
        assert NORMAL_DAY.Lq() == pytest.approx(2.25)

    def test_W_in_hours(self):
        assert NORMAL_DAY.W() == pytest.approx(1.0)

    def test_Wq_in_hours(self):
        assert NORMAL_DAY.Wq() == pytest.approx(0.75)

    def test_unstable_metrics_refused(self):
        overloaded = MM1Queue(arrival_rate=5.0, service_rate=4.0)
        with pytest.raises(ValueError, match="unstable"):
            overloaded.Wq()

    def test_nonpositive_rates_rejected(self):
        with pytest.raises(ValueError, match="arrival rate"):
            MM1Queue(arrival_rate=0, service_rate=4.0)
        with pytest.raises(ValueError, match="service rate"):
            MM1Queue(arrival_rate=3.0, service_rate=0)


class TestMMsQueue:
    def test_spring_rush_three_mechanics(self):
        q = MMsQueue(SPRING_RUSH_LAMBDA, MECHANIC_RATE, num_servers=3)
        assert q.rho == pytest.approx(0.75)
        assert q.Wq() == pytest.approx(0.18925234, rel=1e-6)
        assert q.L() == pytest.approx(3.95327103, rel=1e-6)

    def test_spring_rush_four_mechanics(self):
        q = MMsQueue(SPRING_RUSH_LAMBDA, MECHANIC_RATE, num_servers=4)
        assert q.rho == pytest.approx(0.5625)
        assert q.Wq() == pytest.approx(0.03445397, rel=1e-6)
        assert q.L() == pytest.approx(2.56008570, rel=1e-6)

    def test_two_mechanics_unstable(self):
        # a = 9/4 = 2.25 Erlangs; 2 servers cannot keep rho below 1.
        q = MMsQueue(SPRING_RUSH_LAMBDA, MECHANIC_RATE, num_servers=2)
        assert q.rho >= 1
        with pytest.raises(ValueError, match="unstable"):
            q.Wq()

    def test_num_servers_must_be_positive_int(self):
        with pytest.raises(ValueError, match="num_servers"):
            MMsQueue(9.0, 4.0, num_servers=0)


class TestKingman:
    def test_matches_hand_computation(self):
        # rho=0.8, Ca^2=1 (Poisson arrivals), Cs^2=0.25 (steadier service
        # than exponential), 12-minute mean service time.
        wq = kingman_wait_time_approx(rho=0.8, ca_squared=1.0, cs_squared=0.25,
                                      mean_service_time=12 / 60)
        assert wq == pytest.approx(0.5)  # hours

    def test_reducing_service_variability_cuts_wait(self):
        exponential_service = kingman_wait_time_approx(0.8, 1.0, 1.0, 12 / 60)
        steadier_service = kingman_wait_time_approx(0.8, 1.0, 0.25, 12 / 60)
        assert steadier_service < exponential_service
        assert exponential_service == pytest.approx(0.8)

    def test_rho_out_of_range_rejected(self):
        with pytest.raises(ValueError, match="rho"):
            kingman_wait_time_approx(rho=1.0, ca_squared=1, cs_squared=1, mean_service_time=1)


class TestSafetyCapacity:
    def test_positive_cushion(self):
        assert safety_capacity(capacity=10, average_demand=8) == pytest.approx(2)

    def test_negative_shortfall_allowed(self):
        assert safety_capacity(capacity=8, average_demand=10) == pytest.approx(-2)

    def test_negative_capacity_rejected(self):
        with pytest.raises(ValueError, match="capacity"):
            safety_capacity(capacity=-1, average_demand=5)


class TestComparePooling:
    def test_pooling_reduces_wait_at_four_mechanics(self):
        result = compare_pooling(SPRING_RUSH_LAMBDA, MECHANIC_RATE, num_servers=4)
        assert result["separate_Wq"] == pytest.approx(0.32142857, rel=1e-6)
        assert result["pooled_Wq"] == pytest.approx(0.03445397, rel=1e-6)
        assert result["wait_time_reduction"] == pytest.approx(0.89280988, rel=1e-6)
        assert result["pooled_Wq"] < result["separate_Wq"]

    def test_single_server_rejected(self):
        with pytest.raises(ValueError, match="at least 2 servers"):
            compare_pooling(9.0, 4.0, num_servers=1)


class TestOptimalServerCount:
    def test_three_mechanics_is_cheapest(self):
        result = optimal_server_count(
            SPRING_RUSH_LAMBDA, MECHANIC_RATE,
            cost_per_server=28.0, cost_per_unit_in_system=15.0,
        )
        assert result["best"]["num_servers"] == 3
        assert result["best"]["total_cost"] == pytest.approx(143.29906542, rel=1e-6)

    def test_table_is_monotonic_in_labor_cost(self):
        result = optimal_server_count(
            SPRING_RUSH_LAMBDA, MECHANIC_RATE,
            cost_per_server=28.0, cost_per_unit_in_system=15.0,
        )
        labor_costs = [row["labor_cost"] for row in result["table"]]
        assert labor_costs == sorted(labor_costs)
