"""Trusted, sequential, in-memory prepaid candidate; not payment settlement."""
from dataclasses import dataclass
from typing import Callable

from consent import Acceptance, Quote, authorize


def _nonnegative_integer(value, name):
    if type(value) is not int or value < 0:
        raise ValueError(f'{name} must be a nonnegative integer')


@dataclass(frozen=True)
class Transaction:
    """Ledger-local ID bound to an exact amount and every immutable quote term."""

    id: str
    amount: int
    quote: Quote

    def __post_init__(self):
        if type(self.id) is not str or not self.id:
            raise ValueError('transaction id must be a nonempty string')
        _nonnegative_integer(self.amount, 'amount')
        if type(self.quote) is not Quote:
            raise ValueError('quote must be a Quote')


@dataclass(frozen=True)
class Receipt:
    """Historical balance after this commit, not necessarily today's balance."""

    transaction: Transaction
    balance_after: int


class Ledger:
    """Single-owner offline balance. No persistence, locks, or authentication.

    Only committed IDs are reserved. An identical committed retry returns its
    original receipt without checking consent or time again: it moves no funds.
    New IDs always require current exact-term consent and sufficient balance.
    """

    def __init__(self, balance: int):
        _nonnegative_integer(balance, 'balance')
        self._balance = balance
        self._receipts: dict[str, Receipt] = {}

    @property
    def balance(self) -> int:
        return self._balance

    def debit(self, transaction: Transaction, acceptance: Acceptance, *,
              clock: Callable[[], int]) -> Receipt:
        prior = self._receipts.get(transaction.id)
        if prior is not None:
            if prior.transaction != transaction:
                raise ValueError('transaction id conflict')
            return prior
        amount = authorize(transaction.quote, acceptance, clock=clock)
        if transaction.amount != amount:
            raise ValueError('amount must equal authorized quote total')
        if amount > self._balance:
            raise ValueError('insufficient credit')
        receipt = Receipt(transaction, self._balance - amount)
        # All ordinary validation precedes mutation; not crash/concurrency atomic.
        self._receipts[transaction.id] = receipt
        self._balance = receipt.balance_after
        return receipt
