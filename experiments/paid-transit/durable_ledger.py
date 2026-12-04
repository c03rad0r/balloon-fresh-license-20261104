"""SQLite-backed trusted offline test credit; not Cashu or authentication."""
from contextlib import closing
from dataclasses import asdict
import json
from pathlib import Path
import sqlite3

from consent import authorize
from ledger import Receipt, Transaction, _nonnegative_integer


class SQLiteLedger:
    """One balance per local DB, with ledger-local committed transaction IDs.

    Initial balance seeds only a new database; reopening never replenishes it.
    Connections are operation-local. Lock contention raises OperationalError
    after timeout seconds; callers may retry the exact transaction.
    """

    def __init__(self, path, balance: int, *, timeout=5.0):
        _nonnegative_integer(balance, 'balance')
        self.path = str(Path(path).resolve())
        self.timeout = timeout
        with closing(self._connect()) as db, db:
            db.execute('BEGIN IMMEDIATE')
            db.execute('CREATE TABLE IF NOT EXISTS balance '
                       '(id INTEGER PRIMARY KEY CHECK(id=1), value TEXT NOT NULL)')
            db.execute('CREATE TABLE IF NOT EXISTS receipts '
                       '(id TEXT PRIMARY KEY, terms TEXT NOT NULL, balance_after TEXT NOT NULL)')
            db.execute('INSERT OR IGNORE INTO balance VALUES (1, ?)', (str(balance),))

    def _connect(self):
        db = sqlite3.connect(self.path, timeout=self.timeout)
        db.execute('PRAGMA synchronous=FULL')
        return db

    @property
    def balance(self) -> int:
        with closing(self._connect()) as db:
            return int(db.execute('SELECT value FROM balance WHERE id=1').fetchone()[0])

    def debit(self, transaction: Transaction, acceptance, *, clock, checkpoint=None) -> Receipt:
        """Atomic debit and receipt. Retry committed IDs before rechecking consent.

        Optional trusted test hook receives before_commit (both writes pending)
        and after_commit (durable commit returned, response not returned). Hook
        exceptions after commit are ambiguous responses: retry the same ID.
        Never use hooks for external side effects or reentrant ledger calls.
        """
        terms = json.dumps(asdict(transaction), sort_keys=True, ensure_ascii=True)
        with closing(self._connect()) as db:
            with db:
                db.execute('BEGIN IMMEDIATE')
                prior = db.execute('SELECT terms, balance_after FROM receipts WHERE id=?',
                                   (transaction.id,)).fetchone()
                if prior is not None:
                    if prior[0] != terms:
                        raise ValueError('transaction id conflict')
                    return Receipt(transaction, int(prior[1]))
                amount = authorize(transaction.quote, acceptance, clock=clock)
                if transaction.amount != amount:
                    raise ValueError('amount must equal authorized quote total')
                balance = int(db.execute('SELECT value FROM balance WHERE id=1').fetchone()[0])
                if amount > balance:
                    raise ValueError('insufficient credit')
                receipt = Receipt(transaction, balance - amount)
                db.execute('UPDATE balance SET value=? WHERE id=1', (str(receipt.balance_after),))
                db.execute('INSERT INTO receipts VALUES (?, ?, ?)',
                           (transaction.id, terms, str(receipt.balance_after)))
                if checkpoint is not None:
                    checkpoint('before_commit')
            if checkpoint is not None:
                checkpoint('after_commit')
            return receipt
