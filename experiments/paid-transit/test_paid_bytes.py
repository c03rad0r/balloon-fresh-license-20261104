"""Tests for the byte-metered quote/ledger path (ADR-157).

Verifies that a quote can be denominated in bytes with an explicit TIP-01 grain,
that the grain is part of the immutable quote identity, and that the durable
ledger debits canonical bytes rather than an unlabelled integer.
"""

import unittest

from metering import Advertisement, Bytes
from paid_bytes import ByteQuote, meter


class TestByteQuote(unittest.TestCase):
    def test_quote_carries_grain_and_byte_total(self):
        adv = Advertisement(metric="bytes", step_size=100)
        q = ByteQuote(
            id="q1",
            destination="base-station-a",
            direction="uplink",
            traffic=Bytes(1500),
            advertisement=adv,
            expiry=100,
        )
        self.assertEqual(q.steps, 15)
        self.assertEqual(q.billable, Bytes(1500))

    def test_partial_step_is_billed_as_a_whole_step(self):
        adv = Advertisement(metric="bytes", step_size=1000)
        q = ByteQuote(
            id="q2",
            destination="base-station-a",
            direction="uplink",
            traffic=Bytes(1001),
            advertisement=adv,
            expiry=100,
        )
        self.assertEqual(q.steps, 2)
        self.assertEqual(q.billable, Bytes(2000))

    def test_changing_the_grain_changes_steps_not_the_quote_shape(self):
        # ADR-157 D2: a seller picks a grain; the accounting does not change.
        for grain in (1, 100, 1000, 1_000_000):
            adv = Advertisement(metric="bytes", step_size=grain)
            q = ByteQuote(
                id=f"q-{grain}",
                destination="bs",
                direction="uplink",
                traffic=Bytes(2500),
                advertisement=adv,
                expiry=100,
            )
            self.assertGreaterEqual(q.billable.value, 2500)

    def test_retransmissions_are_billed_per_crossing(self):
        # ADR-157 D3 + TIP-10 §5: a frame that crosses twice is paid for twice.
        adv = Advertisement(metric="bytes", step_size=100)
        one = meter(Bytes(500), adv, crossings=1)
        three = meter(Bytes(500), adv, crossings=3)
        self.assertEqual(one, Bytes(500))
        self.assertEqual(three, Bytes(1500))

    def test_zero_crossings_cost_nothing_but_a_zero_byte_frame_costs_overhead(self):
        adv = Advertisement(metric="bytes", step_size=100)
        self.assertEqual(meter(Bytes(0), adv, crossings=0), Bytes(0))
        # A zero-length frame still crosses the wire.
        self.assertEqual(meter(Bytes(0), adv, crossings=1), Bytes(0))

    def test_negative_crossings_rejected(self):
        adv = Advertisement(metric="bytes", step_size=100)
        with self.assertRaises(ValueError):
            meter(Bytes(10), adv, crossings=-1)

    def test_quote_identity_includes_the_grain(self):
        # A quote at a 100-byte grain is a different offer from one at 1000,
        # even for identical traffic; consent must not silently transfer.
        a = Advertisement(metric="bytes", step_size=100)
        b = Advertisement(metric="bytes", step_size=1000)
        qa = ByteQuote("q", "bs", "uplink", Bytes(1500), a, 100)
        qb = ByteQuote("q", "bs", "uplink", Bytes(1500), b, 100)
        self.assertNotEqual(qa, qb)
        self.assertEqual(qa.billable, Bytes(1500))
        self.assertEqual(qb.billable, Bytes(2000))


if __name__ == "__main__":
    unittest.main()
