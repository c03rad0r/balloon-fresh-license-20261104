"""Candidate offline quote-consent API, not a normative payment protocol."""
from dataclasses import dataclass
from typing import Callable


def _nonnegative_integer(value, name):
    if type(value) is not int or value < 0:
        raise ValueError(f'{name} must be a nonnegative integer')


@dataclass(frozen=True)
class Quote:
    """Immutable terms; expiry uses the caller's integer clock domain."""

    id: str
    destination: str
    direction: str
    total: int
    expiry: int

    def __post_init__(self):
        for name in ('id', 'destination', 'direction'):
            value = getattr(self, name)
            if type(value) is not str or not value:
                raise ValueError(f'{name} must be a nonempty string')
        _nonnegative_integer(self.total, 'total')
        _nonnegative_integer(self.expiry, 'expiry')


@dataclass(frozen=True)
class Acceptance:
    """Exact accepted terms and explicit ceiling, NOT a reusable spend balance."""

    quote: Quote
    budget: int

    def __post_init__(self):
        _nonnegative_integer(self.budget, 'budget')
        if self.quote.total > self.budget:
            raise ValueError('quote exceeds acceptance budget')


def _check_live(quote: Quote, clock: Callable[[], int]):
    now = clock()
    _nonnegative_integer(now, 'clock value')
    if now >= quote.expiry:
        raise ValueError('quote expired')


def accept(quote: Quote, budget: int, *, clock: Callable[[], int]) -> Acceptance:
    """Record explicit local acceptance only while the terms are live."""
    _check_live(quote, clock)
    return Acceptance(quote, budget)


def authorize(quote: Quote, acceptance: Acceptance, *, clock: Callable[[], int]) -> int:
    """Validate exact terms at one instant and return total; never move funds.

    Budget headroom is not permission to reprice. Equality binds all quote
    fields (including expiry); a copied value is the same quote, not a new ID.
    """
    if quote != acceptance.quote:
        raise ValueError('changed quote requires fresh acceptance')
    _check_live(quote, clock)
    return quote.total
