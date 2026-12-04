"""Deterministic inclusive quotes; integer units, not payment settlement."""


def quote_chain(costs, exit_fee=0):
    """Return (inclusive quote, retained cost, downstream quote) per hop.

    costs must be a nonempty iterable of nonnegative exact Python integers.
    exit_fee is an optional terminal service charge. No rounding or floating
    point is permitted. Booleans are rejected despite being int subclasses.
    """
    costs = list(costs)
    if not costs:
        raise ValueError('at least one transport hop is required')
    if any(type(value) is not int or value < 0 for value in [*costs, exit_fee]):
        raise ValueError('costs and exit fee must be nonnegative integers')
    downstream = exit_fee
    rows = []
    for cost in reversed(costs):
        rows.append((cost + downstream, cost, downstream))
        downstream += cost
    return list(reversed(rows))
