"""Real-file SQLite contract tests; test credit only."""
from dataclasses import replace
import importlib.util
from pathlib import Path
import tempfile
import unittest

from consent import Quote, accept
from ledger import Transaction


class DurableTests(unittest.TestCase):
    def setUp(self):
        self.assertIsNotNone(importlib.util.find_spec('durable_ledger'),
                             'SQLite ledger implementation is missing')
        from durable_ledger import SQLiteLedger
        self.Ledger = SQLiteLedger
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.path = Path(self.tmp.name) / 'credit.db'
        self.q = Quote('q', 'exit', 'out', 6, 100)
        self.tx = Transaction('tx', 6, self.q)
        self.a = accept(self.q, 9, clock=lambda: 90)

    def debit(self, book, tx=None, **kw):
        return book.debit(tx or self.tx, kw.pop('acceptance', self.a),
                          clock=kw.pop('clock', lambda: 90), **kw)

    def test_restart_and_historical_retry(self):
        book = self.Ledger(self.path, 12)
        first = self.debit(book)
        self.debit(book, replace(self.tx, id='second'))
        reopened = self.Ledger(self.path, 999)
        self.assertEqual(reopened.balance, 0)
        self.assertEqual(self.debit(reopened, acceptance=None, clock=lambda: 200), first)
        self.assertEqual(first.balance_after, 6)

    def test_conflict_binds_every_term(self):
        book = self.Ledger(self.path, 12)
        first = self.debit(book)
        changes = [replace(self.tx, amount=5)]
        for field, value in [('id', 'other'), ('destination', 'other'),
                             ('direction', 'in'), ('total', 5), ('expiry', 101)]:
            changes.append(replace(self.tx, quote=replace(self.q, **{field: value})))
        for tx in changes:
            with self.assertRaisesRegex(ValueError, 'conflict'):
                self.debit(book, tx)
        self.assertEqual(book.balance, 6)
        self.assertEqual(self.debit(book), first)

    def test_rejections_do_not_reserve_id(self):
        book = self.Ledger(self.path, 5)
        for kw in [{}, {'clock': lambda: 100},
                   {'tx': replace(self.tx, amount=5)},
                   {'tx': replace(self.tx, quote=replace(self.q, destination='new'))}]:
            with self.assertRaises(ValueError):
                self.debit(book, **kw)
            self.assertEqual(book.balance, 5)
        q = replace(self.q, total=5)
        self.debit(book, Transaction('tx', 5, q), acceptance=accept(q, 5, clock=lambda: 90))
        self.assertEqual(book.balance, 0)

    def test_hook_exception_before_commit_rolls_back(self):
        book = self.Ledger(self.path, 12)
        def fail(stage):
            raise RuntimeError(stage)
        with self.assertRaisesRegex(RuntimeError, 'before_commit'):
            self.debit(book, checkpoint=fail)
        self.assertEqual(book.balance, 12)
        stages = []
        self.assertEqual(self.debit(book, checkpoint=stages.append).balance_after, 6)
        self.assertEqual(stages, ['before_commit', 'after_commit'])

    def test_hook_exception_after_commit_is_recoverable(self):
        book = self.Ledger(self.path, 12)
        def fail(stage):
            if stage == 'after_commit':
                raise RuntimeError(stage)
        with self.assertRaisesRegex(RuntimeError, 'after_commit'):
            self.debit(book, checkpoint=fail)
        self.assertEqual(book.balance, 6)
        self.assertEqual(self.debit(book).balance_after, 6)

    def test_invalid_initial_balance(self):
        for bad in [-1, True, 1.5, '6', None]:
            with self.assertRaises(ValueError):
                self.Ledger(self.path, bad)

    def test_arbitrary_precision_and_zero(self):
        book = self.Ledger(self.path, 2**80)
        q = replace(self.q, total=0)
        r = self.debit(book, Transaction('zero', 0, q), acceptance=accept(q, 0, clock=lambda: 90))
        self.assertEqual(r.balance_after, 2**80)
