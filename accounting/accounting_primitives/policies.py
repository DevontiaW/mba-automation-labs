"""The policy engine: the governance layer for an agentic accounting system.

This is the practicum thread made concrete: every rule the lesson notebooks
distilled ("adjusting entries never touch cash", "materiality is
firm-specific", "gate forecasts on fit quality") becomes a named, sourced,
testable Policy. An agent proposes an action with a context dict; the
engine returns which policies passed, which flagged it for review, and
which BLOCK it outright, plus a reconstructable decision record (what the
agent saw, what was decided, who must review), per COSO-style guidance on
AI internal control.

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
    source: str    # the chapter/framework the rule distills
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
        self.policies: list[Policy] = []
        self.log: list[Decision] = []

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


def adjusting_entry_no_cash() -> Policy:
    """F03: adjusting entries align books with reality; cash never moves.
    Context: {'entry_type': 'adjusting', 'accounts': ['Cash', ...]}"""
    def check(ctx):
        if ctx.get("entry_type") == "adjusting" and any(
                a.strip().lower() == "cash" for a in ctx.get("accounts", [])):
            return ["adjusting entry touches Cash: misclassified; "
                    "a cash movement is a regular transaction"]
        return []
    return Policy("adjusting-entry-no-cash",
                  "Adjusting entries must not touch cash",
                  "block", "F03 / DeFond Ch. 3", check)


def balanced_entry() -> Policy:
    """F03: debits must equal credits in any proposed entry.
    Context: {'debits': float, 'credits': float}"""
    def check(ctx):
        d, c = ctx.get("debits"), ctx.get("credits")
        if d is not None and c is not None and abs(d - c) > 1e-9:
            return [f"unbalanced: debits {d:,.2f} vs credits {c:,.2f}"]
        return []
    return Policy("balanced-entry", "Debits must equal credits",
                  "block", "F03 / double-entry invariant", check)


def provenance_required() -> Policy:
    """COSO-style AI control: every proposed figure carries where it came
    from. Context: {'provenance': str-or-missing}"""
    def check(ctx):
        if not ctx.get("provenance"):
            return ["no provenance: what inputs and rule produced this figure?"]
        return []
    return Policy("provenance-required",
                  "Every figure carries its source and rule",
                  "block", "F04 / COSO AI internal-control guidance", check)


def materiality_gate(threshold: float) -> Policy:
    """F04: only material amounts join the exception queue.
    Context: {'amount': float}"""
    def check(ctx):
        amount = abs(ctx.get("amount", 0.0))
        if amount >= threshold:
            return [f"amount {amount:,.2f} meets materiality threshold "
                    f"{threshold:,.2f}: human review"]
        return []
    return Policy("materiality-gate",
                  "Material amounts require human review",
                  "review", "F04 / DeFond Ch. 4", check)


def variance_investigation(abs_threshold: float, pct_threshold: float) -> Policy:
    """M10: management by exception (investigate a variance only past an
    absolute AND relative band). Context: {'variance': float, 'standard_cost': float}"""
    def check(ctx):
        v = abs(ctx.get("variance", 0.0))
        base = abs(ctx.get("standard_cost", 0.0))
        if base and v >= abs_threshold and v / base >= pct_threshold:
            return [f"variance {v:,.2f} exceeds {abs_threshold:,.0f} and "
                    f"{pct_threshold:.0%} of standard: investigate"]
        return []
    return Policy("variance-investigation",
                  "Variances beyond the materiality band join the work queue",
                  "review", "M10 / Mowen Ch. 10", check)


def fit_quality(min_r_squared: float = 0.70) -> Policy:
    """M03: don't forecast from a cost formula that doesn't fit.
    Context: {'r_squared': float}"""
    def check(ctx):
        r2 = ctx.get("r_squared")
        if r2 is not None and r2 < min_r_squared:
            return [f"R² {r2:.2f} below {min_r_squared:.2f}: find a better "
                    "activity driver before forecasting"]
        return []
    return Policy("fit-quality",
                  "Cost formulas must fit before they forecast",
                  "review", "M03 / Mowen Ch. 3", check)


def fiscal_alignment() -> Policy:
    """F12 / comparability doctrine: cross-company comparisons need
    aligned periods: 'FY2025' spans different twelve-month windows for a
    June-FYE filer and a December-FYE filer. Promoted from A01 (where it
    first fired on P&G vs Colgate) once a second notebook (A02) needed
    the same check, the LESSON -> CODE -> LIBRARY rule in practice.
    Context: {'period_ends': [str, ...]} (each an ISO 'YYYY-MM-DD')"""
    def check(ctx):
        ends = ctx.get("period_ends", [])
        months = set(e[5:7] for e in ends)
        if len(months) > 1:
            return [f"fiscal year-ends differ ({', '.join(sorted(ends))}) - "
                    "'same FY' spans different twelve-month windows"]
        return []
    return Policy("fiscal-alignment", "Cross-company comparisons need aligned periods",
                  "review", "F12 / comparability doctrine", check)


def relevant_range(low: float, high: float) -> Policy:
    """M03/M07: linear cost formulas only hold inside the range they were
    estimated from. Context: {'activity': float}"""
    def check(ctx):
        a = ctx.get("activity")
        if a is not None and not (low <= a <= high):
            return [f"activity {a:,.0f} outside the relevant range "
                    f"[{low:,.0f}, {high:,.0f}]: extrapolation, flag it"]
        return []
    return Policy("relevant-range",
                  "Predictions outside the estimation range are flagged",
                  "review", "M03/M07 / Mowen Ch. 3 & 7", check)
