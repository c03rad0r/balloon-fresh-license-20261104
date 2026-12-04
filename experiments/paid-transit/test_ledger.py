"""Offline debit contract; no settlement or concurrency claims."""
from dataclasses import FrozenInstanceError, replace
import unittest

from consent import Quote, accept, authorize
import ledger
from quotes import quote_chain


class LedgerTests(unittest.TestCase):
    def setUp(self):
        self.quote = Quote('q1', 'exit', 'outbound', 6, 100)
        self.clock = lambda: 90
        self.accepted = accept(self.quote, 10, clock=self.clock)

    def transaction(self, **changes):
        return ledger.Transaction(**dict(id='tx1', amount=6, quote=self.quote) | changes)

    def debit(self, book, transaction=None, **changes):
        args = dict(acceptance=self.accepted, clock=self.clock) | changes
        return book.debit(transaction or self.transaction(), **args)

    def test_exact_exhaustion_and_identical_retry(self):
        book = ledger.Ledger(6)
        receipt = self.debit(book)
        self.assertEqual(book.balance, 0)
        self.assertEqual(receipt.balance_after, 0)
        self.assertEqual(receipt.transaction, self.transaction())
        self.assertIs(self.debit(book, replace(self.transaction()), clock=lambda: 100), receipt)
        self.assertEqual(book.balance, 0)
        with self.assertRaises(FrozenInstanceError):
            receipt.balance_after = 6
        with self.assertRaises(FrozenInstanceError):
            receipt.transaction.amount = 0

    def test_checks_are_not_debits(self):
        book = ledger.Ledger(12)
        for _ in range(3):
            self.assertEqual(authorize(self.quote, self.accepted, clock=self.clock), 6)
        self.assertEqual(book.balance, 12)
        first = self.debit(book)
        self.debit(book, self.transaction(id='tx2'))
        self.assertEqual(book.balance, 0)
        self.assertIs(self.debit(book), first)
        self.assertEqual(first.balance_after, 6)

    def test_conflicting_id_rejects_without_mutation(self):
        book = ledger.Ledger(12)
        receipt = self.debit(book)
        for changes in ({'amount': 5}, {'quote': replace(self.quote, id='q2')},
                        {'quote': replace(self.quote, expiry=101)}):
            with self.subTest(changes=changes), self.assertRaisesRegex(ValueError, 'conflict'):
                self.debit(book, self.transaction(**changes))
            self.assertEqual(book.balance, 6)
        self.assertIs(self.debit(book), receipt)

    def test_rejected_consent_expiry_and_amount_are_atomic(self):
        for quote, amount, clock in (
            (replace(self.quote, destination='other'), 6, self.clock),
            (self.quote, 6, lambda: 100),
            (self.quote, 5, self.clock),
        ):
            with self.subTest(quote=quote, amount=amount):
                book = ledger.Ledger(6)
                with self.assertRaises(ValueError):
                    self.debit(book, self.transaction(quote=quote, amount=amount), clock=clock)
                self.assertEqual(book.balance, 6)
                self.debit(book)  # failure did not reserve the ID
                self.assertEqual(book.balance, 0)

    def test_conservation_one_three_five_hops(self):
        for costs in ([2], [2, 3, 1], [1, 2, 3, 4, 5]):
            for exit_fee in (0, 7):
                rows = quote_chain(costs, exit_fee)
                total = rows[0][0]
                payer = ledger.Ledger(total)
                quote = replace(self.quote, total=total)
                tx = self.transaction(amount=total, quote=quote)
                accepted = accept(quote, total, clock=self.clock)
                self.debit(payer, tx, acceptance=accepted)
                retained = []
                for index, (incoming, cost, downstream) in enumerate(rows):
                    hop = ledger.Ledger(incoming)
                    q = replace(quote, id=f'hop-{index}', total=downstream)
                    t = self.transaction(id=f'forward-{index}', amount=downstream, quote=q)
                    a = accept(q, downstream, clock=self.clock)
                    receipt = self.debit(hop, t, acceptance=a)
                    self.assertIs(self.debit(hop, t, acceptance=a), receipt)
                    self.assertEqual(hop.balance, cost)
                    retained.append(hop.balance)
                self.assertEqual(payer.balance + sum(retained) + exit_fee, total)

    def test_validation_and_read_only_balance(self):
        for bad in (-1, True, 1.5, '6', None):
            with self.subTest(bad=bad):
                with self.assertRaises(ValueError):
                    ledger.Ledger(bad)
                with self.assertRaises(ValueError):
                    self.transaction(amount=bad)
        for bad in ('', None, 1, True):
            with self.assertRaises(ValueError):
                self.transaction(id=bad)
        with self.assertRaises(ValueError):
            self.transaction(quote='q1')
        book = ledger.Ledger(0)
        with self.assertRaises(AttributeError):
            book.balance = 6
        zero = replace(self.quote, total=0)
        self.debit(book, self.transaction(amount=0, quote=zero),
                   acceptance=accept(zero, 0, clock=self.clock))
        self.assertEqual(book.balance, 0)

    def test_insufficient_credit_does_not_reserve_id(self):
        book = ledger.Ledger(5)
        with self.assertRaisesRegex(ValueError, 'insufficient'):
            self.debit(book)
        self.assertEqual(book.balance, 5)
        cheaper = replace(self.quote, total=5)
        self.debit(book, self.transaction(amount=5, quote=cheaper),
                   acceptance=accept(cheaper, 5, clock=self.clock))
        self.assertEqual(book.balance, 0)
