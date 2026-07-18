"""Tests for accounting_primitives.journal: the F03 notebook's examples."""

import pytest

from accounting_primitives.journal import (
    Account,
    JournalEntry,
    Ledger,
    credit,
    debit,
)

CASH = Account("Cash", "asset")
AR = Account("Accounts Receivable", "asset")
PREPAID = Account("Prepaid Insurance", "asset")
UNEARNED = Account("Unearned Revenue", "liability")
WAGES_PAYABLE = Account("Wages Payable", "liability")
REVENUE = Account("Sales Revenue", "revenue")
WAGE_EXP = Account("Wage Expense", "expense")
INS_EXP = Account("Insurance Expense", "expense")


class TestStructure:
    def test_unknown_account_type_rejected(self):
        with pytest.raises(ValueError, match="unknown account type"):
            Account("Mystery", "vibes")

    def test_two_sided_line_rejected(self):
        with pytest.raises(ValueError, match="exactly one"):
            debit(CASH, 0)  # neither side set

    def test_unbalanced_entry_refused(self):
        with pytest.raises(ValueError, match="unbalanced"):
            JournalEntry("bad", [debit(CASH, 100), credit(REVENUE, 90)])

    def test_single_line_entry_refused(self):
        with pytest.raises(ValueError, match="two lines"):
            JournalEntry("half", [debit(CASH, 100)])


class TestPostingAndBalances:
    def _ledger(self):
        lg = Ledger()
        lg.post(JournalEntry("cash sales", [debit(CASH, 42_000), credit(REVENUE, 42_000)]))
        lg.post(JournalEntry("on account", [debit(AR, 9_000), credit(REVENUE, 9_000)]))
        lg.post(JournalEntry("collections", [debit(CASH, 5_500), credit(AR, 5_500)]))
        lg.post(JournalEntry("pay wages", [debit(WAGE_EXP, 8_200), credit(CASH, 8_200)]))
        return lg

    def test_balances(self):
        lg = self._ledger()
        assert lg.balance(CASH) == pytest.approx(39_300)
        assert lg.balance(AR) == pytest.approx(3_500)
        assert lg.balance(REVENUE) == pytest.approx(51_000)
        assert lg.balance(WAGE_EXP) == pytest.approx(8_200)

    def test_trial_balance_balances(self):
        tb = self._ledger().trial_balance()
        assert tb["balanced"]
        assert tb["total_debits"] == pytest.approx(tb["total_credits"])
        assert tb["total_debits"] == pytest.approx(51_000)


class TestAdjustingEntries:
    def test_deferral_and_accrual_pattern(self):
        lg = Ledger()
        # deferral: 6 months of insurance paid in advance, 1 month expires
        lg.post(JournalEntry("prepay insurance",
                             [debit(PREPAID, 3_600), credit(CASH, 3_600)]))
        lg.post(JournalEntry("adjust: 1 month expires",
                             [debit(INS_EXP, 600), credit(PREPAID, 600)]))
        # accrual: wages earned by staff, unpaid at month end
        lg.post(JournalEntry("adjust: accrue wages",
                             [debit(WAGE_EXP, 1_300), credit(WAGES_PAYABLE, 1_300)]))
        # unearned: gift cards sold, some redeemed
        lg.post(JournalEntry("sell gift cards",
                             [debit(CASH, 2_000), credit(UNEARNED, 2_000)]))
        lg.post(JournalEntry("adjust: cards redeemed",
                             [debit(UNEARNED, 750), credit(REVENUE, 750)]))

        assert lg.balance(PREPAID) == pytest.approx(3_000)
        assert lg.balance(INS_EXP) == pytest.approx(600)
        assert lg.balance(WAGES_PAYABLE) == pytest.approx(1_300)
        assert lg.balance(UNEARNED) == pytest.approx(1_250)
        assert lg.balance(REVENUE) == pytest.approx(750)
        assert lg.trial_balance()["balanced"]
