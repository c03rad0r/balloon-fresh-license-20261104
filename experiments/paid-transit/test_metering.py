"""Tests for the canonical byte counter and TollGate metric/step_size boundary."""

import unittest

from metering import (
    Advertisement,
    Bytes,
    UnitMismatch,
    advertise,
    from_advertisement,
    round_up_to_step,
)


class TestCanonicalBytes(unittest.TestCase):
    def test_bytes_are_the_canonical_internal_unit(self):
        # ADR-157 D2: internally one representation, an integer count of bytes.
        b = Bytes(1500)
        self.assertEqual(b.value, 1500)

    def test_negative_and_float_rejected(self):
        for bad in (-1, 1.5, "100", True, None):
            with self.assertRaises((ValueError, TypeError)):
                Bytes(bad)

    def test_addition_is_bytes_plus_bytes(self):
        self.assertEqual(Bytes(100) + Bytes(250), Bytes(350))

    def test_mixed_unit_addition_is_a_type_error(self):
        # ADR-157 D2: "3 KB + 2 MB is a type error unless converted explicitly".
        adv = Advertisement(metric="bytes", step_size=1000)
        with self.assertRaises(UnitMismatch):
            Bytes(3) + adv  # no implicit promotion from a step count
        with self.assertRaises(UnitMismatch):
            adv + Bytes(3)


class TestStepConversion(unittest.TestCase):
    def test_hundred_byte_grain_maps_to_steps(self):
        adv = Advertisement(metric="bytes", step_size=100)
        self.assertEqual(adv.steps_for(Bytes(1000)), 10)
        self.assertEqual(adv.steps_for(Bytes(0)), 0)

    def test_megabyte_grain_maps_to_steps(self):
        adv = Advertisement(metric="bytes", step_size=1_000_000)
        self.assertEqual(adv.steps_for(Bytes(3_000_000)), 3)

    def test_partial_step_rounds_up_so_the_seller_is_not_shorted(self):
        # Billing rounds in the seller's favour: 150 bytes at a 100-byte grain
        # is 2 steps, never 1. Under-billing a fraction is a silent loss that
        # compounds; over-quoting by less than one step is visible in the quote.
        adv = Advertisement(metric="bytes", step_size=100)
        self.assertEqual(adv.steps_for(Bytes(150)), 2)
        self.assertEqual(adv.steps_for(Bytes(101)), 2)
        self.assertEqual(adv.steps_for(Bytes(99)), 1)

    def test_step_size_must_be_positive_integer(self):
        for bad in (0, -100, 1.5, "100", True):
            with self.assertRaises((ValueError, TypeError)):
                Advertisement(metric="bytes", step_size=bad)

    def test_metric_must_be_bytes_for_this_adr(self):
        # D1 forbids time for balloon transport. Other sellers may use
        # milliseconds; this type refuses to represent it so we cannot
        # accidentally quote in the forbidden unit.
        with self.assertRaises(ValueError):
            Advertisement(metric="milliseconds", step_size=60000)


class TestRoundTrip(unittest.TestCase):
    def test_bytes_survive_an_advertisement_round_trip_exactly(self):
        adv = Advertisement(metric="bytes", step_size=100)
        for raw in (0, 100, 1000, 12300):
            steps = adv.steps_for(Bytes(raw))
            back = adv.bytes_for(steps)
            self.assertGreaterEqual(back.value, raw)
            self.assertLess(back.value - raw, adv.step_size)

    def test_round_trip_is_exact_on_a_step_boundary(self):
        adv = Advertisement(metric="bytes", step_size=1000)
        self.assertEqual(adv.bytes_for(adv.steps_for(Bytes(5000))), Bytes(5000))


class TestAdvertisementWireForm(unittest.TestCase):
    def test_advertise_emits_tip01_metric_and_step_size(self):
        # TIP-01: ["metric", "<value>"] and ["step_size", "<value>"]. This is
        # the boundary where a number is inserted; nothing else changes.
        adv = Advertisement(metric="bytes", step_size=100)
        wire = advertise(adv)
        self.assertIn(["metric", "bytes"], wire)
        self.assertIn(["step_size", "100"], wire)

    def test_from_advertisement_parses_the_same_form(self):
        adv = Advertisement(metric="bytes", step_size=1000)
        self.assertEqual(from_advertisement(advertise(adv)), adv)

    def test_from_advertisement_rejects_missing_fields(self):
        with self.assertRaises(ValueError):
            from_advertisement([["metric", "bytes"]])
        with self.assertRaises(ValueError):
            from_advertisement([["step_size", "100"]])

    def test_from_advertisement_rejects_non_bytes_metric(self):
        with self.assertRaises(ValueError):
            from_advertisement([["metric", "milliseconds"], ["step_size", "60000"]])


class TestChangingGrainNeedsNoAccountingChange(unittest.TestCase):
    def test_same_traffic_different_grains_both_price_the_traffic(self):
        # The whole point of D2: a seller changes one number, not the code.
        traffic = Bytes(2500)
        for grain in (1, 100, 1000, 1_000_000):
            adv = Advertisement(metric="bytes", step_size=grain)
            steps = adv.steps_for(traffic)
            self.assertGreaterEqual(adv.bytes_for(steps).value, traffic.value)


class TestRoundUpHelper(unittest.TestCase):
    def test_round_up_to_step(self):
        self.assertEqual(round_up_to_step(0, 100), 0)
        self.assertEqual(round_up_to_step(1, 100), 100)
        self.assertEqual(round_up_to_step(100, 100), 100)
        self.assertEqual(round_up_to_step(101, 100), 200)


if __name__ == "__main__":
    unittest.main()
