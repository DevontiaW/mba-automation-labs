"""The double-entry engine (DeFond 3e, Ch. 1 & 3).

Accounts with normal balances, journal entries that REFUSE to post
unbalanced, a ledger, and a trial balance. Everything downstream of this
(adjusting entries, statements, every balance the other modules consume)
rests on the invariant enforced here: debits equal credits, always.
"""

from dataclasses import dataclass, field

ACCOUNT_TYPES = {
    # type: normal balance side
    "asset": "debit",
    "contra-asset": "credit",
    "expense": "debit",
    "dividend": "debit",
    "liability": "credit",
    "equity": "credit",
    "revenue": "credit",
}


@dataclass(frozen=True)
class Account:
    name: str
    type: str

    def __post_init__(self):
        if self.type not in ACCOUNT_TYPES:
            raise ValueError(
                f"{self.name}: unknown account type {self.type!r} "
                f"(expected one of {sorted(ACCOUNT_TYPES)})"
            )

    @property
    def normal_side(self) -> str:
        return ACCOUNT_TYPES[self.type]


@dataclass(frozen=True)
class Line:
    """One side of an entry: a debit OR a credit to one account."""

    account: Account
    debit: float = 0.0
    credit: float = 0.0

    def __post_init__(self):
        if self.debit < 0 or self.credit < 0:
            raise ValueError(f"{self.account.name}: amounts cannot be negative")
        if (self.debit > 0) == (self.credit > 0):
            raise ValueError(
                f"{self.account.name}: a line must be exactly one of "
                "debit or credit"
            )


@dataclass(frozen=True)
class JournalEntry:
    description: str
    lines: tuple

    def __init__(self, description: str, lines):
        object.__setattr__(self, "description", description)
        object.__setattr__(self, "lines", tuple(lines))
        if len(self.lines) < 2:
            raise ValueError(f"{description!r}: an entry needs at least two lines")
        debits = sum(l.debit for l in self.lines)
        credits = sum(l.credit for l in self.lines)
        if abs(debits - credits) > 1e-9:
            raise ValueError(
                f"{description!r}: unbalanced entry (debits {debits:,.2f} "
                f"vs credits {credits:,.2f}). Refused, not 'fixed'."
            )

    @property
    def total(self) -> float:
        return sum(l.debit for l in self.lines)


class Ledger:
    """Posts entries; answers balances and the trial balance."""

    def __init__(self):
        self.entries: list[JournalEntry] = []
        self._debits: dict[Account, float] = {}
        self._credits: dict[Account, float] = {}

    def post(self, entry: JournalEntry) -> None:
        self.entries.append(entry)
        for line in entry.lines:
            self._debits[line.account] = self._debits.get(line.account, 0.0) + line.debit
            self._credits[line.account] = self._credits.get(line.account, 0.0) + line.credit

    def balance(self, account: Account) -> float:
        """Balance on the account's NORMAL side (positive = normal)."""
        net_debit = self._debits.get(account, 0.0) - self._credits.get(account, 0.0)
        return net_debit if account.normal_side == "debit" else -net_debit

    def trial_balance(self) -> dict:
        """Every account's balance placed on its debit/credit column; the
        two columns must total the same or the ledger is corrupt."""
        rows = {}
        for account in {a for e in self.entries for l in e.lines for a in [l.account]}:
            bal = self.balance(account)
            side = account.normal_side if bal >= 0 else (
                "credit" if account.normal_side == "debit" else "debit")
            rows[account.name] = {"debit": abs(bal) if side == "debit" else 0.0,
                                  "credit": abs(bal) if side == "credit" else 0.0}
        total_debits = sum(r["debit"] for r in rows.values())
        total_credits = sum(r["credit"] for r in rows.values())
        return {
            "accounts": rows,
            "total_debits": total_debits,
            "total_credits": total_credits,
            "balanced": abs(total_debits - total_credits) < 1e-9,
        }


def debit(account: Account, amount: float) -> Line:
    return Line(account, debit=amount)


def credit(account: Account, amount: float) -> Line:
    return Line(account, credit=amount)
