"""Spawned processes and real SQLite files, never physical power-loss tests."""
from dataclasses import replace
import multiprocessing
import sqlite3

import unittest
import test_durable_ledger


def worker(path, pipe, stage, txid):
    from durable_ledger import SQLiteLedger
    from consent import Quote, accept
    from ledger import Transaction
    q = Quote('q', 'exit', 'out', 6, 100)
    def hook(point):
        if point == stage:
            pipe.send(point)
            if not pipe.poll(10):
                raise TimeoutError('parent did not release checkpoint')
            pipe.recv()
    try:
        book = SQLiteLedger(path, 12)
        pipe.send('ready')
        if not pipe.poll(10):
            raise TimeoutError('parent did not start debit')
        pipe.recv()
        receipt = book.debit(Transaction(txid, 6, q), accept(q, 9, clock=lambda: 90),
                             clock=lambda: 90, checkpoint=hook)
        pipe.send(('receipt', receipt.balance_after))
    except Exception as exc:
        pipe.send(('error', str(exc)))
    finally:
        pipe.close()


class ProcessTests(unittest.TestCase):
    setUp = test_durable_ledger.DurableTests.setUp
    debit = test_durable_ledger.DurableTests.debit

    def start_worker(self, stage, txid='tx'):
        ctx = multiprocessing.get_context('spawn')
        parent, child = ctx.Pipe()
        proc = ctx.Process(target=worker, args=(self.path, child, stage, txid))
        proc.start()
        child.close()
        def cleanup():
            if proc.is_alive():
                proc.kill()
            proc.join(5)
            parent.close()
        self.addCleanup(cleanup)
        self.assertEqual(self.recv(parent), 'ready')
        parent.send('start')
        return proc, parent

    def recv(self, pipe):
        self.assertTrue(pipe.poll(10), 'worker checkpoint timed out')
        return pipe.recv()

    def test_kill_before_commit_rolls_back_both(self):
        book = self.Ledger(self.path, 12)
        proc, pipe = self.start_worker('before_commit')
        self.assertEqual(self.recv(pipe), 'before_commit')
        proc.kill()
        proc.join(5)
        self.assertFalse(proc.is_alive())
        reopened = self.Ledger(self.path, 999)
        self.assertEqual(reopened.balance, 12)
        self.assertEqual(self.debit(reopened).balance_after, 6)

    def test_kill_after_commit_before_response_replays(self):
        self.Ledger(self.path, 12)
        proc, pipe = self.start_worker('after_commit')
        self.assertEqual(self.recv(pipe), 'after_commit')
        proc.kill()
        proc.join(5)
        self.assertFalse(proc.is_alive())
        reopened = self.Ledger(self.path, 999)
        self.assertEqual(reopened.balance, 6)
        self.assertEqual(self.debit(reopened, acceptance=None, clock=lambda: 100).balance_after, 6)
        self.assertEqual(reopened.balance, 6)

    def test_writer_lock_has_bounded_timeout_and_retry(self):
        book = self.Ledger(self.path, 12, timeout=0.1)
        proc, pipe = self.start_worker('before_commit')
        self.assertEqual(self.recv(pipe), 'before_commit')
        with self.assertRaisesRegex(sqlite3.OperationalError, 'locked'):
            self.debit(book, replace(self.tx, id='second'))
        pipe.send('release')
        self.assertEqual(self.recv(pipe), ('receipt', 6))
        proc.join(5)
        self.assertEqual(proc.exitcode, 0)
        self.assertEqual(self.debit(book).balance_after, 6)
        self.assertEqual(self.debit(book, replace(self.tx, id='second')).balance_after, 0)
