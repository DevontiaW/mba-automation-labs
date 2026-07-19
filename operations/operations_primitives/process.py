"""Process analysis: the three numbers that describe any process (Little's
Law), the resources and bottleneck that set its capacity, and the flow-time
efficiency and line-balancing measures that describe how well the process
uses the time and stations it has.

Every process, whatever it produces, can be described by three measures:
average inventory (or work-in-process), flow rate (throughput), and flow
time. Little's Law ties them together (I = R x T) for any stable system.
Capacity asks a narrower question: how much throughput can a resource, or a
chain of resources, sustain? The slowest resource in the chain (the
bottleneck) sets the ceiling for the whole process.

Guardrails: a flow rate cannot exceed the process's own bottleneck capacity
(that is not a modeling choice, it is what "bottleneck" means), and a
line-balancing or flow-time-efficiency ratio above 100% signals a
measurement error in the inputs, not a real result.
"""

import math
from dataclasses import dataclass


@dataclass(frozen=True)
class Resource:
    """One resource (a station, a machine, a worker) in a process.

    processing_time_minutes: time to process ONE unit at this resource (Tp).
    num_parallel: identical parallel copies of this resource (m); pooling m
    copies multiplies capacity, it does not shorten any single unit's own
    processing time at the resource.
    """

    name: str
    processing_time_minutes: float
    num_parallel: int = 1

    def __post_init__(self):
        if self.processing_time_minutes <= 0:
            raise ValueError(
                f"{self.name}: processing time must be positive, "
                f"got {self.processing_time_minutes}"
            )
        if self.num_parallel < 1:
            raise ValueError(
                f"{self.name}: num_parallel must be at least 1, "
                f"got {self.num_parallel}"
            )

    def capacity_per_hour(self) -> float:
        """c = m / Tp (Tp expressed in hours)."""
        return self.num_parallel * 60.0 / self.processing_time_minutes


@dataclass(frozen=True)
class ProcessLine:
    """A sequence of resources a unit passes through, in order."""

    resources: list

    def __post_init__(self):
        if not self.resources:
            raise ValueError("a process line needs at least one resource")

    def bottleneck(self) -> Resource:
        """The resource with the lowest capacity: it sets the ceiling for
        the whole line's throughput."""
        return min(self.resources, key=lambda r: r.capacity_per_hour())

    def process_capacity_per_hour(self) -> float:
        return self.bottleneck().capacity_per_hour()

    def theoretical_flow_time_minutes(self) -> float:
        """Sum of each resource's own processing time for one unit moving
        through the line in sequence: no waiting, no queueing, just work."""
        return sum(r.processing_time_minutes for r in self.resources)

    def utilization(self, flow_rate_per_hour: float) -> dict:
        """Utilization (rho = R / c) at every resource, for a given actual
        flow rate. A flow rate above the line's own bottleneck capacity is
        not a real operating point (the line cannot sustain it), so it is
        refused rather than silently reported."""
        if flow_rate_per_hour <= 0:
            raise ValueError(
                f"flow rate must be positive, got {flow_rate_per_hour}"
            )
        cap = self.process_capacity_per_hour()
        if flow_rate_per_hour > cap + 1e-9:
            raise ValueError(
                f"flow rate {flow_rate_per_hour:,.3f}/hr exceeds the line's "
                f"own bottleneck capacity {cap:,.3f}/hr: this flow rate "
                "cannot be sustained, it is not a valid operating point"
            )
        return {
            r.name: flow_rate_per_hour / r.capacity_per_hour()
            for r in self.resources
        }


def littles_law_inventory(flow_rate: float, flow_time: float) -> float:
    """I = R x T. Holds for any stable system, on average, regardless of
    what the "units" are (parts, patients, tickets)."""
    if flow_rate <= 0:
        raise ValueError(f"flow rate must be positive, got {flow_rate}")
    if flow_time < 0:
        raise ValueError(f"flow time cannot be negative, got {flow_time}")
    return flow_rate * flow_time


def cycle_time(flow_rate: float) -> float:
    """CT = 1 / R: time between successive outputs, not to be confused with
    flow time (how long one unit takes start to finish)."""
    if flow_rate <= 0:
        raise ValueError(f"flow rate must be positive, got {flow_rate}")
    return 1.0 / flow_rate


def takt_time(available_time: float, demand: float) -> float:
    """The pace production must hit to meet demand exactly: available time
    divided by units of demand, in matching units."""
    if available_time <= 0:
        raise ValueError(f"available time must be positive, got {available_time}")
    if demand <= 0:
        raise ValueError(f"demand must be positive, got {demand}")
    return available_time / demand


def flow_time_efficiency(theoretical_flow_time: float, actual_flow_time: float) -> float:
    """eta = T_theoretical / T_actual. Most of a real flow time is usually
    waiting, not processing; this ratio says how much. A theoretical time
    that exceeds the actual time is not possible (a unit cannot be
    processed faster than the sum of its own processing steps), so that
    input combination is refused rather than reported as > 100%."""
    if theoretical_flow_time <= 0:
        raise ValueError(
            f"theoretical flow time must be positive, got {theoretical_flow_time}"
        )
    if actual_flow_time <= 0:
        raise ValueError(f"actual flow time must be positive, got {actual_flow_time}")
    if theoretical_flow_time > actual_flow_time + 1e-9:
        raise ValueError(
            f"theoretical flow time {theoretical_flow_time:,.4f} exceeds actual "
            f"flow time {actual_flow_time:,.4f}: efficiency cannot exceed 100%, "
            "recheck the inputs"
        )
    return theoretical_flow_time / actual_flow_time


def inventory_turns_from_flow(flow_rate: float, average_inventory: float) -> float:
    """Turns = R / I."""
    if flow_rate <= 0:
        raise ValueError(f"flow rate must be positive, got {flow_rate}")
    if average_inventory <= 0:
        raise ValueError(f"average inventory must be positive, got {average_inventory}")
    return flow_rate / average_inventory


def inventory_turns_from_time(flow_time: float) -> float:
    """Turns = 1 / T: the same fact restated from the time side of
    Little's Law."""
    if flow_time <= 0:
        raise ValueError(f"flow time must be positive, got {flow_time}")
    return 1.0 / flow_time


def line_balancing_efficiency(
    task_times: list, num_stations: int, cycle_time_target: float
) -> float:
    """Efficiency = sum(task times) / (num_stations x cycle time).

    A station cannot finish a task that is longer than the cycle time it is
    being asked to hit; and a line cannot post more than 100% of its own
    work content per station-cycle. Both are refused as infeasible inputs
    rather than silently producing a number above 1.0 or a hidden
    contradiction.
    """
    if not task_times:
        raise ValueError("task_times cannot be empty")
    if any(t <= 0 for t in task_times):
        raise ValueError("task times must all be positive")
    if num_stations < 1:
        raise ValueError(f"num_stations must be at least 1, got {num_stations}")
    if cycle_time_target <= 0:
        raise ValueError(f"cycle time must be positive, got {cycle_time_target}")
    longest = max(task_times)
    if longest > cycle_time_target + 1e-9:
        raise ValueError(
            f"a task of {longest:,.2f} cannot fit inside a cycle time of "
            f"{cycle_time_target:,.2f}: raise the cycle time or split the task"
        )
    total = sum(task_times)
    efficiency = total / (num_stations * cycle_time_target)
    if efficiency > 1.0 + 1e-9:
        raise ValueError(
            f"efficiency {efficiency:.2%} exceeds 100%: {num_stations} stations "
            f"cannot absorb {total:,.2f} of task time at a {cycle_time_target:,.2f} "
            "cycle time, add stations or raise the cycle time"
        )
    return efficiency


def minimum_stations(task_times: list, cycle_time_target: float) -> int:
    """The theoretical floor on stations needed to hit a cycle time: total
    work content divided by cycle time, rounded up. Real assignments almost
    never hit this floor exactly (precedence constraints get in the way),
    which is exactly why line_balancing_efficiency is rarely 100%."""
    if not task_times:
        raise ValueError("task_times cannot be empty")
    if cycle_time_target <= 0:
        raise ValueError(f"cycle time must be positive, got {cycle_time_target}")
    return math.ceil(sum(task_times) / cycle_time_target)
