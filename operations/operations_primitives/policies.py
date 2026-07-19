"""The policy engine: the governance layer for an agentic operations
system.

Operations invariants are almost all STATISTICAL, not exact, and that is
the whole reason this module exists. Little's Law holds on long-run
averages, not on any single observation. A safety-stock number is a
probability statement (it targets a service level, it does not guarantee
one). A queueing result (Wq, Lq, L) is only as good as the model it
assumes (M/M/1 is not M/M/s is not a general G/G/1 approximation). An
agent that reports any of these as a bare number, without the assumption
that makes it true, is making a stronger claim than the math supports.

This engine is a fresh, self-contained copy of the same pattern used
elsewhere in this repo's sibling lab (named, sourced policies; three
severities; a reconstructable decision log); it does not import from that
lab, by design, so this one stays runnable on its own.

Severities:
  block   the action must not proceed (invariant violated)
  review  proceed only through a human-review queue
  info    recorded in the decision log, no gate
"""

from dataclasses import dataclass, field
from typing import Callable


@dataclass(frozen=True)
class Policy:
    """One named rule. check(context) returns finding strings (empty = pass)."""

    name: str
    description: str
    severity: str  # block | review | info
    source: str    # the chapter/concept the rule distills
    check: Callable[[dict], list]

    def __post_init__(self):
        if self.severity not in ("block", "review", "info"):
            raise ValueError(f"{self.name}: severity must be block/review/info")


@dataclass
class Decision:
    """A reconstructable record of one evaluation."""

    action: str
    context_seen: dict
    findings: dict = field(default_factory=dict)   # policy name -> [findings]
    outcome: str = "allowed"                        # allowed | review | blocked

    def summary(self) -> str:
        flagged = ", ".join(self.findings) or "none"
        return f"{self.action}: {self.outcome.upper()} (policies triggered: {flagged})"


class PolicyEngine:
    def __init__(self):
        self.policies: list = []
        self.log: list = []

    def register(self, policy: Policy) -> None:
        if any(p.name == policy.name for p in self.policies):
            raise ValueError(f"policy {policy.name!r} already registered")
        self.policies.append(policy)

    def evaluate(self, action: str, context: dict) -> Decision:
        decision = Decision(action=action, context_seen=dict(context))
        worst = "allowed"
        for policy in self.policies:
            findings = policy.check(context)
            if findings:
                decision.findings[policy.name] = list(findings)
                if policy.severity == "block":
                    worst = "blocked"
                elif policy.severity == "review" and worst != "blocked":
                    worst = "review"
        decision.outcome = worst
        self.log.append(decision)
        return decision


def route_by_confidence(confidence: float, auto_threshold: float = 0.95,
                        review_threshold: float = 0.70) -> str:
    """The industry-standard human-in-the-loop split: high-confidence work
    posts automatically, mid-confidence batches for review, low-confidence
    queues for manual handling."""
    if not 0.0 <= confidence <= 1.0:
        raise ValueError("confidence must be between 0 and 1")
    if auto_threshold <= review_threshold:
        raise ValueError("auto threshold must exceed review threshold")
    if confidence >= auto_threshold:
        return "auto_post"
    if confidence >= review_threshold:
        return "batch_review"
    return "manual_queue"


# --------------------------------------------------------------- policies


def queueing_stability_required() -> Policy:
    """O07/O08: a queueing metric (Wq, Lq, L, W) is only defined when
    utilization is strictly below 1. Context: {'rho': float}"""
    def check(ctx):
        rho = ctx.get("rho")
        if rho is not None and rho >= 1:
            return [f"utilization rho={rho:.3f} >= 1: the queue is unstable, "
                    "no steady-state metric exists to report"]
        return []
    return Policy("queueing-stability-required",
                  "Queueing metrics require utilization strictly below 1",
                  "block", "O07/O08 / M/M/1 and M/M/s stability condition", check)


def model_type_disclosed() -> Policy:
    """O07/O08: a queueing result must say which model produced it
    (M/M/1, M/M/s, or a G/G/1 approximation); the same rho and Ts can
    imply very different waits depending on the model.
    Context: {'model': str-or-missing}"""
    def check(ctx):
        if ctx.get("result_type") == "queueing" and not ctx.get("model"):
            return ["no model disclosed: M/M/1, M/M/s, and G/G/1 give "
                    "different answers from the same rho, state which was used"]
        return []
    return Policy("model-type-disclosed",
                  "Queueing results must disclose which model produced them",
                  "review", "O07/O08 / model dependence of queueing results", check)


def demand_variance_disclosed() -> Policy:
    """O05/O06: any safety-stock or service-level claim must carry the
    demand-variance assumption it rests on. Context:
    {'claim_type': str, 'sigma_demand': float-or-missing}"""
    def check(ctx):
        if ctx.get("claim_type") == "safety_stock" and ctx.get("sigma_demand") is None:
            return ["no demand-variance (sigma_demand) disclosed: a safety-stock "
                    "figure without its variance assumption cannot be audited"]
        return []
    return Policy("demand-variance-disclosed",
                  "Safety-stock claims must disclose their demand-variance assumption",
                  "block", "O05 / safety stock as a probability statement", check)


def service_level_definition_stated() -> Policy:
    """O05/O06: cycle service level (probability of no stockout in a
    replenishment cycle) and fill rate (fraction of demand met from stock)
    are different numbers for the same policy; a bare "98% service level"
    is ambiguous. Context: {'service_level_type': str-or-missing}"""
    def check(ctx):
        if ctx.get("claim_type") == "service_level" and not ctx.get("service_level_type"):
            return ["service level type not stated: cycle service level and "
                    "fill rate are different numbers, say which one this is"]
        return []
    return Policy("service-level-definition-stated",
                  "Service-level claims must state cycle-service-level vs fill-rate",
                  "review", "O05 / CSL vs fill rate distinction", check)


def relevant_range(low: float, high: float) -> Policy:
    """O02-O06: linear process, capacity, and EOQ-style formulas only hold
    inside the range of activity they were estimated from.
    Context: {'activity': float}"""
    def check(ctx):
        a = ctx.get("activity")
        if a is not None and not (low <= a <= high):
            return [f"activity {a:,.2f} outside the relevant range "
                    f"[{low:,.2f}, {high:,.2f}]: extrapolation, flag it"]
        return []
    return Policy("relevant-range",
                  "Predictions outside the estimation range are flagged",
                  "review", "O02-O06 / linear-model relevant range", check)


def forecast_error_gate(max_mape: float) -> Policy:
    """O09: a forecast-based planning number needs an accuracy check
    before it is trusted for downstream decisions (e.g. as a
    sigma_demand input to safety stock). Context: {'mape': float}"""
    def check(ctx):
        mape = ctx.get("mape")
        if mape is not None and mape > max_mape:
            return [f"MAPE {mape:.1%} exceeds the {max_mape:.1%} threshold: "
                    "this forecast is not accurate enough to plan from yet"]
        return []
    return Policy("forecast-error-gate",
                  "Forecasts must clear an accuracy threshold before planning use",
                  "review", "O09 / forecast-error accountability", check)


def steady_state_required() -> Policy:
    """O02: Little's Law and the long-run averages built on it describe a
    STABLE system observed over a representative window; a transient
    ramp-up or ramp-down period is not that. Context:
    {'system_state': 'steady'|'transient'|missing}"""
    def check(ctx):
        if ctx.get("system_state") == "transient":
            return ["system flagged as transient (ramp-up/ramp-down): "
                    "Little's Law averages assume a stable, steady-state system"]
        return []
    return Policy("steady-state-required",
                  "Long-run process averages require a steady-state system",
                  "block", "O02 / Little's Law steady-state assumption", check)
