"""Tests for operations_primitives.process: the O02-O04 notebooks' examples,
locked in as the library's ground truth."""

import math

import pytest

from operations_primitives.process import (
    ProcessLine,
    Resource,
    cycle_time,
    flow_time_efficiency,
    inventory_turns_from_flow,
    inventory_turns_from_time,
    line_balancing_efficiency,
    littles_law_inventory,
    minimum_stations,
    takt_time,
)

# Larkspur Cycle Works: the frame-assembly line, four stations in sequence.
CUTTING_WELDING = Resource("Cutting & Welding", processing_time_minutes=45, num_parallel=2)
PAINTING = Resource("Painting", processing_time_minutes=60, num_parallel=1)
WHEEL_BUILDING = Resource("Wheel-Building", processing_time_minutes=30, num_parallel=2)
FINAL_ASSEMBLY = Resource("Final Assembly", processing_time_minutes=40, num_parallel=1)
LINE = ProcessLine([CUTTING_WELDING, PAINTING, WHEEL_BUILDING, FINAL_ASSEMBLY])


class TestResource:
    def test_capacity_per_hour_single(self):
        assert PAINTING.capacity_per_hour() == pytest.approx(1.0)

    def test_capacity_per_hour_pooled(self):
        assert CUTTING_WELDING.capacity_per_hour() == pytest.approx(2.6666667, rel=1e-6)
        assert WHEEL_BUILDING.capacity_per_hour() == pytest.approx(4.0)

    def test_nonpositive_processing_time_rejected(self):
        with pytest.raises(ValueError, match="processing time"):
            Resource("ghost", processing_time_minutes=0)

    def test_zero_parallel_rejected(self):
        with pytest.raises(ValueError, match="num_parallel"):
            Resource("ghost", processing_time_minutes=10, num_parallel=0)


class TestProcessLine:
    def test_bottleneck_is_painting(self):
        assert LINE.bottleneck().name == "Painting"

    def test_process_capacity_is_bottleneck_capacity(self):
        assert LINE.process_capacity_per_hour() == pytest.approx(1.0)

    def test_theoretical_flow_time(self):
        # 45 + 60 + 30 + 40 minutes of pure processing, in sequence.
        assert LINE.theoretical_flow_time_minutes() == pytest.approx(175.0)

    def test_utilization_at_bottleneck_flow_rate(self):
        util = LINE.utilization(1.0)
        assert util["Painting"] == pytest.approx(1.0)
        assert util["Cutting & Welding"] == pytest.approx(0.375)
        assert util["Wheel-Building"] == pytest.approx(0.25)
        assert util["Final Assembly"] == pytest.approx(2 / 3)

    def test_flow_rate_above_capacity_refused(self):
        with pytest.raises(ValueError, match="bottleneck capacity"):
            LINE.utilization(1.25)

    def test_empty_line_rejected(self):
        with pytest.raises(ValueError, match="at least one resource"):
            ProcessLine([])


class TestLittlesLaw:
    def test_wip_inventory(self):
        # R = 1 bike/hr (the line's own bottleneck rate), average flow
        # time (including waiting and paint curing) = 24 hours.
        assert littles_law_inventory(flow_rate=1.0, flow_time=24.0) == pytest.approx(24.0)

    def test_negative_flow_time_rejected(self):
        with pytest.raises(ValueError, match="flow time"):
            littles_law_inventory(flow_rate=1.0, flow_time=-1)

    def test_nonpositive_flow_rate_rejected(self):
        with pytest.raises(ValueError, match="flow rate"):
            littles_law_inventory(flow_rate=0, flow_time=5)


class TestCycleAndTakt:
    def test_cycle_time(self):
        assert cycle_time(1.0) == pytest.approx(1.0)

    def test_takt_time_matches_bottleneck_at_capacity_demand(self):
        # 480-minute day, demand of 8 bikes -> takt = 60 min, exactly the
        # painting station's own cycle time: no slack.
        assert takt_time(available_time=480, demand=8) == pytest.approx(60.0)

    def test_takt_time_tighter_than_bottleneck_at_higher_demand(self):
        takt = takt_time(available_time=480, demand=10)
        assert takt == pytest.approx(48.0)
        assert takt < PAINTING.processing_time_minutes  # can't be met as-is


class TestFlowTimeEfficiency:
    def test_efficiency_value(self):
        theoretical_hr = LINE.theoretical_flow_time_minutes() / 60
        eff = flow_time_efficiency(theoretical_hr, actual_flow_time=24.0)
        assert eff == pytest.approx(0.12152778, rel=1e-6)

    def test_theoretical_exceeding_actual_refused(self):
        with pytest.raises(ValueError, match="cannot exceed 100%"):
            flow_time_efficiency(theoretical_flow_time=10, actual_flow_time=5)


class TestInventoryTurns:
    def test_turns_from_flow(self):
        assert inventory_turns_from_flow(flow_rate=1.0, average_inventory=24.0) == pytest.approx(1 / 24)

    def test_turns_from_time(self):
        assert inventory_turns_from_time(flow_time=24.0) == pytest.approx(1 / 24)

    def test_both_forms_agree(self):
        assert inventory_turns_from_flow(1.0, 24.0) == pytest.approx(
            inventory_turns_from_time(24.0)
        )


class TestLineBalancing:
    # Final-assembly sub-line: five stations, a 15-minute target cycle time.
    TASKS = [15, 12, 10, 13, 10]

    def test_efficiency(self):
        eff = line_balancing_efficiency(self.TASKS, num_stations=5, cycle_time_target=15)
        assert eff == pytest.approx(0.8)

    def test_minimum_stations(self):
        assert minimum_stations(self.TASKS, cycle_time_target=15) == 4

    def test_task_longer_than_cycle_time_refused(self):
        with pytest.raises(ValueError, match="cannot fit"):
            line_balancing_efficiency([20, 5], num_stations=2, cycle_time_target=15)

    def test_too_few_stations_refused(self):
        with pytest.raises(ValueError, match="exceeds 100%"):
            line_balancing_efficiency(self.TASKS, num_stations=2, cycle_time_target=15)

    def test_empty_tasks_rejected(self):
        with pytest.raises(ValueError, match="cannot be empty"):
            line_balancing_efficiency([], num_stations=1, cycle_time_target=10)
