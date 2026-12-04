"""Closes the error/edge paths left uncovered by the first metering pass."""

import unittest

from metering import (
    Advertisement,
    Bytes,
    UnitMismatch,
    from_advertisement,
    round_up_to_step,
)
from paid_bytes import ByteQuote


class TestBytesOperators(unittest.TestCase):
    def test_subtraction(self):
        self.assertEqual(Bytes(500) - Bytes(200), Bytes(300))

    def test_subtraction_below_zero_rejected(self):
        with self.assertRaises(ValueError):
            Bytes(100) - Bytes(300)

    def test_subtraction_type_error(self):
        with self.assertRaises(UnitMismatch):
            Bytes(100) - 5

    def test_ordering(self):
        self.assertTrue(Bytes(1) < Bytes(2))
        self.assertFalse(Bytes(2) < Bytes(1))

    def test_ordering_type_error(self):
        with self.assertRaises(UnitMismatch):
            Bytes(1) < 2

    def test_repr_is_debuggable(self):
        self.assertEqual(repr(Bytes(42)), "Bytes(42)")


class TestRoundUpEdges(unittest.TestCase):
    def test_rejects_negative_value(self):
        with self.assertRaises(ValueError):
            round_up_to_step(-1, 100)

    def test_rejects_negative_step(self):
        with self.assertRaises(ValueError):
            round_up_to_step(10, -100)

    def test_rejects_zero_step(self):
        with self.assertRaises(ValueError):
            round_up_to_step(10, 0)

    def test_rejects_non_integer(self):
        with self.assertRaises(TypeError):
            round_up_to_step(1.5, 100)
        with self.assertRaises(TypeError):
            round_up_to_step(10, True)


class TestAdvertisementEdges(unittest.TestCase):
    def test_steps_for_rejects_non_bytes(self):
        adv = Advertisement(metric="bytes", step_size=100)
        with self.assertRaises(UnitMismatch):
            adv.steps_for(1500)

    def test_bytes_for_rejects_negative(self):
        adv = Advertisement(metric="bytes", step_size=100)
        with self.assertRaises(ValueError):
            adv.bytes_for(-1)

    def test_bytes_for_rejects_non_integer(self):
        adv = Advertisement(metric="bytes", step_size=100)
        with self.assertRaises(TypeError):
            adv.bytes_for(1.5)

    def test_advertisement_cannot_be_added(self):
        adv = Advertisement(metric="bytes", step_size=100)
        with self.assertRaises(UnitMismatch):
            adv + Bytes(1)


class TestParseEdges(unittest.TestCase):
    def test_malformed_tag_length(self):
        with self.assertRaises(ValueError):
            from_advertisement([["metric", "bytes", "extra"]])

    def test_non_decimal_step_size(self):
        with self.assertRaises(ValueError):
            from_advertisement([["metric", "bytes"], ["step_size", "many"]])

    def test_extra_tags_ignored(self):
        adv = from_advertisement(
            [["metric", "bytes"], ["step_size", "100"], ["price_per_step", "1"]]
        )
        self.assertEqual(adv.step_size, 100)


class TestByteQuoteValidation(unittest.TestCase):
    def test_rejects_empty_id(self):
        with self.assertRaises(ValueError):
            ByteQuote("", "bs", "uplink", Bytes(1), Advertisement("bytes", 1), 10)

    def test_rejects_non_bytes_traffic(self):
        with self.assertRaises(TypeError):
            ByteQuote("q", "bs", "uplink", 100, Advertisement("bytes", 1), 10)

    def test_rejects_non_advertisement(self):
        with self.assertRaises(TypeError):
            ByteQuote("q", "bs", "uplink", Bytes(100), {"metric": "bytes"}, 10)

    def test_rejects_negative_expiry(self):
        with self.assertRaises(ValueError):
            ByteQuote("q", "bs", "uplink", Bytes(1), Advertisement("bytes", 1), -1)


class TestMeterEdges(unittest.TestCase):
    def test_meter_rejects_non_bytes_traffic(self):
        from metering import Advertisement
        from paid_bytes import meter

        with self.assertRaises(TypeError):
            meter(100, Advertisement("bytes", 100))

    def test_meter_rejects_non_integer_crossings(self):
        from metering import Advertisement
        from paid_bytes import meter

        with self.assertRaises(TypeError):
            meter(Bytes(10), Advertisement("bytes", 100), crossings=1.5)


if __name__ == "__main__":
    unittest.main()
