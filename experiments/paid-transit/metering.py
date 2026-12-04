"""Canonical byte counter and the TollGate metric/step_size boundary.

ADR-157 decided that balloon transport bills **bytes**, not time, and that the
grain is expressed with TollGate's existing TIP-01 fields rather than by
inventing a new type:

    ["metric", "bytes"]
    ["step_size", "100"]        # a hundred-byte grain
    ["step_size", "1000000"]    # a megabyte grain

So there are two representations and only two:

* ``Bytes``          — the canonical internal unit. Every counter, ledger entry
                       and quote total is an exact integer count of bytes.
* ``Advertisement``  — the wire-facing grain. A metric plus a step size.

Conversion happens only at the advertisement boundary. Nothing inside the
accounting knows or cares what grain is being quoted, which is what makes
"insert a number" a one-line change instead of a code change.

Two deliberate constraints:

* Time is **not** representable here. ``Advertisement`` refuses
  ``metric="milliseconds"``. TIP-01 permits it for other sellers; ADR-157 D1
  forbids it for balloon transport, and a type that cannot express the
  forbidden thing is better than a comment asking people not to use it.
* Mixing units raises ``UnitMismatch``. ``Bytes(3) + Advertisement(...)`` is an
  error, because "3" means 3 bytes in one and 3 steps in the other.

Rounding is in the seller's favour — a partial step is billed as a whole step.
Under-billing a fraction is a silent compounding loss; over-quoting by less than
one step is visible to the buyer in the quote.
"""

from __future__ import annotations

from dataclasses import dataclass


class UnitMismatch(TypeError):
    """Raised when a byte count and a step count are combined without conversion."""


def _require_nonnegative_int(value, name):
    # bool is an int subclass and would silently pass as 0/1; reject it.
    if type(value) is not int:
        raise TypeError(f"{name} must be an exact integer, got {type(value).__name__}")
    if value < 0:
        raise ValueError(f"{name} must be nonnegative, got {value}")
    return value


@dataclass(frozen=True)
class Bytes:
    """An exact byte count. The canonical internal unit."""

    value: int

    def __post_init__(self):
        _require_nonnegative_int(self.value, "Bytes")

    def __add__(self, other):
        if isinstance(other, Bytes):
            return Bytes(self.value + other.value)
        raise UnitMismatch(
            f"cannot add {type(other).__name__} to Bytes; convert it explicitly"
        )

    def __sub__(self, other):
        if isinstance(other, Bytes):
            return Bytes(self.value - other.value)
        raise UnitMismatch(
            f"cannot subtract {type(other).__name__} from Bytes; convert it explicitly"
        )

    def __lt__(self, other):
        if isinstance(other, Bytes):
            return self.value < other.value
        raise UnitMismatch(f"cannot compare Bytes with {type(other).__name__}")

    def __repr__(self):
        return f"Bytes({self.value})"


def round_up_to_step(value: int, step: int) -> int:
    """Smallest multiple of ``step`` that is >= ``value``. Exact integer maths."""
    _require_nonnegative_int(value, "value")
    _require_nonnegative_int(step, "step")
    if step == 0:
        raise ValueError("step must be positive")
    return ((value + step - 1) // step) * step


@dataclass(frozen=True)
class Advertisement:
    """The wire-facing grain: TollGate TIP-01 ``metric`` plus ``step_size``."""

    metric: str
    step_size: int

    def __post_init__(self):
        if self.metric != "bytes":
            raise ValueError(
                f"ADR-157 D1 bills balloon transport in bytes; "
                f"got metric={self.metric!r}"
            )
        if type(self.step_size) is not int:
            raise TypeError(
                f"step_size must be an exact integer, got {type(self.step_size).__name__}"
            )
        if self.step_size <= 0:
            raise ValueError(f"step_size must be positive, got {self.step_size}")

    def steps_for(self, amount: Bytes) -> int:
        """Whole steps to charge for ``amount``, rounded up. Seller's favour."""
        if not isinstance(amount, Bytes):
            raise UnitMismatch(f"expected Bytes, got {type(amount).__name__}")
        return (amount.value + self.step_size - 1) // self.step_size

    def bytes_for(self, steps: int) -> Bytes:
        """Bytes represented by ``steps`` steps."""
        _require_nonnegative_int(steps, "steps")
        return Bytes(steps * self.step_size)

    def __add__(self, other):
        raise UnitMismatch(
            "an Advertisement is a price grain, not a quantity; "
            "convert with steps_for()/bytes_for() instead"
        )


def advertise(adv: Advertisement) -> list[list[str]]:
    """Emit the TIP-01 tags. This is where a number is inserted; nothing else changes."""
    return [["metric", adv.metric], ["step_size", str(adv.step_size)]]


def from_advertisement(tags) -> Advertisement:
    """Parse TIP-01 tags into an Advertisement. Missing or non-bytes => ValueError."""
    fields = {}
    for tag in tags:
        if len(tag) != 2:
            raise ValueError(f"malformed advertisement tag: {tag!r}")
        fields[tag[0]] = tag[1]
    if "metric" not in fields:
        raise ValueError("advertisement is missing the metric field")
    if "step_size" not in fields:
        raise ValueError("advertisement is missing the step_size field")
    try:
        step = int(fields["step_size"])
    except (TypeError, ValueError) as exc:
        raise ValueError(f"step_size is not a decimal integer: {fields['step_size']!r}") from exc
    return Advertisement(metric=fields["metric"], step_size=step)
