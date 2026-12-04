"""Byte-denominated quotes and metering (ADR-157).

This is the bridge between the canonical byte counter in ``metering.py`` and the
existing quote/consent/ledger experiments, which still use bare integers
representing "units".

It is additive on purpose: nothing in ``quotes.py``, ``consent.py``,
``ledger.py`` or ``durable_ledger.py`` changes, so the 47 existing tests keep
passing. A caller that wants byte metering uses ``ByteQuote``; a caller that
stays on abstract units uses ``Quote``. Both are legitimate until the abstract
unit is retired.

``ByteQuote`` deliberately keeps the grain inside its identity. A quote at a
100-byte grain is a different offer from one at 1000, even for identical
traffic — consent for one must not silently authorise the other.
"""

from __future__ import annotations

from dataclasses import dataclass, field

from metering import Advertisement, Bytes


def _require_nonnegative_int(value, name):
    if type(value) is not int:
        raise TypeError(f"{name} must be an exact integer, got {type(value).__name__}")
    if value < 0:
        raise ValueError(f"{name} must be nonnegative, got {value}")
    return value


@dataclass(frozen=True)
class ByteQuote:
    """A quote denominated in bytes, with the grain that prices them."""

    id: str
    destination: str
    direction: str
    traffic: Bytes
    advertisement: Advertisement
    expiry: int

    def __post_init__(self):
        for name in ("id", "destination", "direction"):
            value = getattr(self, name)
            if type(value) is not str or not value:
                raise ValueError(f"{name} must be a nonempty string")
        if not isinstance(self.traffic, Bytes):
            raise TypeError(f"traffic must be Bytes, got {type(self.traffic).__name__}")
        if not isinstance(self.advertisement, Advertisement):
            raise TypeError(
                f"advertisement must be an Advertisement, got "
                f"{type(self.advertisement).__name__}"
            )
        _require_nonnegative_int(self.expiry, "expiry")

    @property
    def steps(self) -> int:
        """Whole steps charged for the traffic, rounded up."""
        return self.advertisement.steps_for(self.traffic)

    @property
    def billable(self) -> Bytes:
        """Bytes actually charged: the rounded-up step count expressed in bytes.

        This is the number a ledger should debit. It is >= ``traffic`` and less
        than one step larger, so the rounding is bounded and visible.
        """
        return self.advertisement.bytes_for(self.steps)


def meter(traffic: Bytes, advertisement: Advertisement, *, crossings: int = 1) -> Bytes:
    """Billable bytes for ``traffic`` crossing the wire ``crossings`` times.

    ADR-157 D3: retransmissions are billed per crossing, matching TIP-10 §5 in
    OpenTollGate/tollgate PR #53 — "A frame that crossed the wire twice was paid
    for twice. Implementations MUST NOT deduplicate by content."

    Rounding is applied to the total, not per crossing, so a retry never
    inflates the price by a second partial step.
    """
    if not isinstance(traffic, Bytes):
        raise TypeError(f"traffic must be Bytes, got {type(traffic).__name__}")
    _require_nonnegative_int(crossings, "crossings")
    return advertisement.bytes_for(
        advertisement.steps_for(Bytes(traffic.value * crossings))
    )
