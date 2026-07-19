"""Queueing: safety capacity's math. A queue is what happens when arrivals
and service both vary and a resource runs close to its capacity; these
models turn "how busy are we" into "how long do people wait."

Two exactly-solvable models anchor everything else:

- M/M/1: one server, Poisson arrivals, exponential service. The simplest
  case, and the one every other model is compared against.
- M/M/s (Erlang C): s identical parallel servers sharing one queue.

Neither model is "the truth"; both assume a specific arrival and service
process (memoryless / exponential). Kingman's approximation relaxes that
assumption to any arrival and service variability (a G/G/1 system),
trading exactness for generality. A queueing claim that does not say which
of these it used is a claim the policy layer should flag (see
policies.py: model_type_disclosed).

Every model here shares one hard constraint: utilization (rho) must be
strictly below 1. At or above 1, arrivals outpace service and the queue
grows without bound; there is no steady state to report, so metrics that
assume one (Lq, Wq, W, L) raise instead of returning a number.
"""

import math
from dataclasses import dataclass


@dataclass(frozen=True)
class MM1Queue:
    """One server, Poisson arrivals (rate lambda), exponential service
    (rate mu). Rates must share a time unit (e.g. both per hour)."""

    arrival_rate: float
    service_rate: float

    def __post_init__(self):
        if self.arrival_rate <= 0:
            raise ValueError(f"arrival rate must be positive, got {self.arrival_rate}")
        if self.service_rate <= 0:
            raise ValueError(f"service rate must be positive, got {self.service_rate}")

    @property
    def rho(self) -> float:
        return self.arrival_rate / self.service_rate

    def _require_stable(self):
        if self.rho >= 1:
            raise ValueError(
                f"utilization rho={self.rho:.4f} >= 1: the queue is unstable "
                "(arrivals outpace service), there is no steady state to report"
            )

    def p0(self) -> float:
        """Probability the system is empty."""
        self._require_stable()
        return 1 - self.rho

    def L(self) -> float:
        """Expected number in the system (waiting + in service)."""
        self._require_stable()
        return self.rho / (1 - self.rho)

    def Lq(self) -> float:
        """Expected number waiting in queue (not counting the one in service)."""
        self._require_stable()
        return self.rho ** 2 / (1 - self.rho)

    def W(self) -> float:
        """Expected time in the system."""
        self._require_stable()
        return 1.0 / (self.service_rate - self.arrival_rate)

    def Wq(self) -> float:
        """Expected wait time in queue (not counting service time)."""
        self._require_stable()
        return self.arrival_rate / (self.service_rate * (self.service_rate - self.arrival_rate))


@dataclass(frozen=True)
class MMsQueue:
    """s identical parallel servers sharing one queue (Erlang C model).
    arrival_rate is the TOTAL arrival rate across all servers."""

    arrival_rate: float
    service_rate: float
    num_servers: int

    def __post_init__(self):
        if self.arrival_rate <= 0:
            raise ValueError(f"arrival rate must be positive, got {self.arrival_rate}")
        if self.service_rate <= 0:
            raise ValueError(f"service rate must be positive, got {self.service_rate}")
        if self.num_servers < 1:
            raise ValueError(f"num_servers must be at least 1, got {self.num_servers}")

    @property
    def offered_load(self) -> float:
        """a = lambda / mu, in Erlangs: the minimum number of servers a
        stable system could ever need."""
        return self.arrival_rate / self.service_rate

    @property
    def rho(self) -> float:
        return self.offered_load / self.num_servers

    def _require_stable(self):
        if self.rho >= 1:
            raise ValueError(
                f"utilization rho={self.rho:.4f} >= 1 with {self.num_servers} "
                f"server(s): the queue is unstable, add servers or reduce load"
            )

    def p0(self) -> float:
        """Probability every server is idle."""
        self._require_stable()
        a, s, rho = self.offered_load, self.num_servers, self.rho
        sum_terms = sum(a ** n / math.factorial(n) for n in range(s))
        last_term = (a ** s / math.factorial(s)) * (1 / (1 - rho))
        return 1 / (sum_terms + last_term)

    def erlang_c(self) -> float:
        """Probability an arrival must wait (the Erlang C formula)."""
        self._require_stable()
        a, s, rho = self.offered_load, self.num_servers, self.rho
        last_term = (a ** s / math.factorial(s)) * (1 / (1 - rho))
        return last_term * self.p0()

    def Lq(self) -> float:
        self._require_stable()
        return self.erlang_c() * self.rho / (1 - self.rho)

    def Wq(self) -> float:
        self._require_stable()
        return self.Lq() / self.arrival_rate

    def W(self) -> float:
        self._require_stable()
        return self.Wq() + 1 / self.service_rate

    def L(self) -> float:
        self._require_stable()
        return self.arrival_rate * self.W()


def kingman_wait_time_approx(
    rho: float, ca_squared: float, cs_squared: float, mean_service_time: float
) -> float:
    """Kingman's VUT (variability-utilization-time) approximation for a
    general G/G/1 queue: Wq ~= ((Ca^2 + Cs^2) / 2) x (rho / (1 - rho)) x Ts.

    Ca^2 and Cs^2 are the squared coefficients of variation of the
    interarrival times and service times. Setting both to 1 (Poisson
    arrivals, exponential service) reproduces the exact M/M/1 Wq; this
    formula's value is in every OTHER case, where reducing variability
    (not just adding capacity) is itself a lever on wait time.
    """
    if not 0 < rho < 1:
        raise ValueError(f"rho must be strictly between 0 and 1, got {rho}")
    if ca_squared < 0 or cs_squared < 0:
        raise ValueError("squared coefficients of variation cannot be negative")
    if mean_service_time <= 0:
        raise ValueError(f"mean service time must be positive, got {mean_service_time}")
    return ((ca_squared + cs_squared) / 2) * (rho / (1 - rho)) * mean_service_time


def safety_capacity(capacity: float, average_demand: float) -> float:
    """Safety capacity = capacity - average demand: the cushion (or, if
    negative, the shortfall) between what a resource can sustain and what
    it is actually asked to do on average."""
    if capacity < 0:
        raise ValueError(f"capacity cannot be negative, got {capacity}")
    if average_demand < 0:
        raise ValueError(f"average demand cannot be negative, got {average_demand}")
    return capacity - average_demand


def compare_pooling(arrival_rate_total: float, service_rate: float, num_servers: int) -> dict:
    """Compares s independent M/M/1 queues (each fed an even 1/s share of
    the total arrivals) against one pooled M/M/s queue with the same total
    capacity. Pooling never increases average wait, and usually cuts it
    sharply, because an idle server in the pooled queue can help ANY
    waiting customer, not just the ones assigned to it."""
    if num_servers < 2:
        raise ValueError(f"pooling comparison needs at least 2 servers, got {num_servers}")
    lam_each = arrival_rate_total / num_servers
    separate = MM1Queue(lam_each, service_rate)
    pooled = MMsQueue(arrival_rate_total, service_rate, num_servers)
    wq_sep, wq_pool = separate.Wq(), pooled.Wq()
    reduction = (wq_sep - wq_pool) / wq_sep if wq_sep > 0 else 0.0
    return {
        "separate_Wq": wq_sep,
        "pooled_Wq": wq_pool,
        "wait_time_reduction": reduction,
        "separate_rho": separate.rho,
        "pooled_rho": pooled.rho,
    }


def optimal_server_count(
    arrival_rate: float,
    service_rate: float,
    cost_per_server: float,
    cost_per_unit_in_system: float,
    max_servers_to_check: int = 20,
) -> dict:
    """Sweeps server counts from the minimum stable count upward and
    returns the one that minimizes total hourly cost: labor
    (servers x cost_per_server) plus the cost of customers/units sitting in
    the system (L x cost_per_unit_in_system). More servers always reduces
    the second term and always raises the first; the minimum is where
    those two curves cross."""
    if cost_per_server <= 0:
        raise ValueError(f"cost_per_server must be positive, got {cost_per_server}")
    if cost_per_unit_in_system <= 0:
        raise ValueError(
            f"cost_per_unit_in_system must be positive, got {cost_per_unit_in_system}"
        )
    a = arrival_rate / service_rate
    min_stable_s = math.floor(a) + 1
    results = []
    for s in range(max(min_stable_s, 1), max(min_stable_s, 1) + max_servers_to_check):
        q = MMsQueue(arrival_rate, service_rate, s)
        if q.rho >= 1:
            continue
        labor = s * cost_per_server
        holding = q.L() * cost_per_unit_in_system
        results.append({"num_servers": s, "labor_cost": labor,
                         "in_system_cost": holding, "total_cost": labor + holding})
    if not results:
        raise ValueError(
            f"no stable server count found within {max_servers_to_check} servers "
            f"of the minimum ({min_stable_s})"
        )
    best = min(results, key=lambda r: r["total_cost"])
    return {"best": best, "table": results}
