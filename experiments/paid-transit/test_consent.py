"""Offline candidate consent semantics; no settlement or network calls."""
from dataclasses import FrozenInstanceError, replace
import unittest

from consent import Quote, Acceptance, accept, authorize


class ConsentTest(unittest.TestCase):
    def setUp(self):
        self.now = 90
        self.clock = lambda: self.now
        self.quote = Quote('q1', 'exit-a', 'outbound', 6, 100)

    def test_unchanged_accepted_quote_succeeds(self):
        accepted = accept(self.quote, budget=10, clock=self.clock)
        self.assertEqual(accepted, Acceptance(self.quote, 10))
        self.assertEqual(authorize(replace(self.quote), accepted, clock=self.clock), 6)

    def test_expiry_boundary_at_acceptance(self):
        for now in (99, 100, 101):
            self.now = now
            if now < 100:
                self.assertEqual(accept(self.quote, 6, clock=self.clock).quote, self.quote)
            else:
                with self.assertRaisesRegex(ValueError, 'expired'):
                    accept(self.quote, 6, clock=self.clock)

    def test_expiry_boundary_at_authorization(self):
        accepted = accept(self.quote, 6, clock=self.clock)
        for now in (99, 100, 101):
            self.now = now
            if now < 100:
                self.assertEqual(authorize(self.quote, accepted, clock=self.clock), 6)
            else:
                with self.assertRaisesRegex(ValueError, 'expired'):
                    authorize(self.quote, accepted, clock=self.clock)

    def test_changes_require_fresh_acceptance_even_with_budget_headroom(self):
        accepted = accept(self.quote, 100, clock=self.clock)
        for change in ({'total': 7}, {'total': 5}, {'direction': 'inbound'},
                       {'destination': 'exit-b'}, {'id': 'q2'}, {'expiry': 110}):
            with self.subTest(change=change):
                replacement = replace(self.quote, **change)
                with self.assertRaisesRegex(ValueError, 'fresh acceptance'):
                    authorize(replacement, accepted, clock=self.clock)
                fresh = accept(replacement, 100, clock=self.clock)
                self.assertEqual(authorize(replacement, fresh, clock=self.clock), replacement.total)

    def test_replacement_does_not_resurrect_expired_acceptance(self):
        accepted = accept(self.quote, 10, clock=self.clock)
        self.now = 100
        replacement = replace(self.quote, id='q2', expiry=110)
        with self.assertRaisesRegex(ValueError, 'fresh acceptance'):
            authorize(replacement, accepted, clock=self.clock)
        fresh = accept(replacement, 10, clock=self.clock)
        self.assertEqual(authorize(replacement, fresh, clock=self.clock), 6)

    def test_explicit_budget_is_required_and_cannot_be_exceeded(self):
        with self.assertRaises(TypeError):
            accept(self.quote, clock=self.clock)
        with self.assertRaisesRegex(ValueError, 'budget'):
            accept(self.quote, 5, clock=self.clock)
        with self.assertRaisesRegex(ValueError, 'budget'):
            Acceptance(self.quote, 5)
        zero = replace(self.quote, total=0)
        self.assertEqual(authorize(zero, accept(zero, 0, clock=self.clock), clock=self.clock), 0)

    def test_quote_and_acceptance_are_immutable(self):
        accepted = accept(self.quote, 6, clock=self.clock)
        for obj, name, value in ((self.quote, 'total', 7), (accepted, 'budget', 7),
                                 (accepted, 'quote', replace(self.quote, id='q2'))):
            with self.assertRaises(FrozenInstanceError):
                setattr(obj, name, value)

    def test_integer_fields_reject_invalid_values(self):
        for value in (-1, True, 1.5, '6', None):
            with self.subTest(value=value):
                for field in ('total', 'expiry'):
                    with self.assertRaises(ValueError):
                        replace(self.quote, **{field: value})
                with self.assertRaises(ValueError):
                    accept(self.quote, value, clock=self.clock)
                with self.assertRaises(ValueError):
                    accept(self.quote, 6, clock=lambda: value)
                accepted = accept(self.quote, 6, clock=self.clock)
                with self.assertRaises(ValueError):
                    authorize(self.quote, accepted, clock=lambda: value)

    def test_identity_fields_require_nonempty_strings(self):
        for field in ('id', 'destination', 'direction'):
            for value in ('', None, 1, []):
                with self.subTest(field=field, value=value):
                    with self.assertRaises(ValueError):
                        replace(self.quote, **{field: value})


if __name__ == '__main__':
    unittest.main()
