# ADR-157 — Byte-metered billing for balloon transport, with the unit pluggable

- **Status:** accepted (operator instruction, 2026-12-04)
- **Date:** 2026-12-04
- **Relates:** TIP-10 (wire-byte metering, OpenTollGate/tollgate PR #53), TIP-09 (session
  scope, PR #52), ADR-001 (TollGate business logic over LR2021)

---

## 1. Context

A balloon sells transport to a neighbour — in practice a base station, occasionally
another balloon. Four pricing questions were left open deliberately while the
mechanisms were built offline. Three of them are now decided; they were blocking the
shape of the accounting code, not the price.

**What is already built and tested** (merged, `experiments/paid-transit`):

- recursive inclusive quotes — each hop quotes own cost plus downstream, `[2,3,1] → [6,4,1]`
- immutable quote identity bound to destination, direction, total and expiry
- explicit acceptance required before any debit; changed terms need fresh consent
- in-memory ledger: debit exactly once, identical-id replay returns the historical
  receipt, conflicting id rejects
- durable SQLite ledger: atomic debit+receipt, process-kill-before-commit rollback,
  process-kill-after-commit replay without double debit, writer locking

None of that depends on a price. What it *does* depend on is **what is counted**.

## 2. Decisions

**D1 — The billable unit is BYTES, not time.** Time-based billing is rejected. Bytes
are what the seller actually spends (airtime, and therefore duty-cycle budget and
battery), and what the buyer can reason about. A time-metered link bills the buyer
for the seller's slow link.

**D2 — The unit is `metric = "bytes"` with a chosen `step_size`. TollGate already
defines this; we adopt it rather than invent a parallel scheme.**

TIP-01 (`OpenTollGate/tollgate`) carries exactly the two fields needed:

```
["metric", "<value>"]      // `milliseconds` or `bytes`
["step_size", "<value>"]   // the grain: how many units per step
```

So a hundred-byte grain is `metric=bytes, step_size=100`; a megabyte grain is
`metric=bytes, step_size=1000000`. **No protocol extension is required for D2** — the
pluggable grain is already specified, and TIP-02's `price_per_step` prices one step.
This is why D5 is a hard constraint: the correct move was to read the spec, not to
design a type.

Internally the implementation keeps one canonical representation — an integer count of
**bytes** — and converts at the advertisement boundary. That gives exact arithmetic
(`3 KB + 2 MB` cannot be silently mis-added), lets a seller change grain by changing
one number, and keeps the buyer-facing value comparable across sellers quoting in
different grains.

If `metric = "milliseconds"` remains in the spec, it stays available for other
sellers; D1 only forbids *us* from choosing it for balloon transport.

**D3 — Retransmissions ARE billed, per crossing.** A frame that crosses the wire twice
costs twice. This matches TIP-10 §5 (`OpenTollGate/tollgate` PR #53): *"A frame that
crossed the wire twice was paid for twice… Implementations MUST NOT deduplicate by
content."* Rationale: the seller pays airtime for both crossings, and passing cost
through is the stated policy. It also means the codec must **not** silently dedup —
pinned as a test in `bridge-core/tests/a3_stream_semantics.rs`.

**D4 — This is a policy slot, not a price.** No numbers are fixed here. The ADR
constrains the *shape* so prices can be set per-counterparty later without a protocol
change.

**D5 — Compatibility with TollGate TIP-10 is a hard constraint.** A balloon seller
must be able to price a session in a way an existing TollGate implementation can
verify. Where TIP-10 specifies behavior (per-crossing charging, no content dedup),
this ADR follows it rather than inventing a parallel scheme.

## 3. What this does NOT decide

- **How much a byte costs.** Operator, per counterparty, later.
- **Whether the grain is enforced.** A seller may quote in megabytes while metering
  in bytes internally; rounding policy is the seller's, and must be stated in the
  quote.
- **Credit windows and loss limits** (P3). Still open: how much a hop may be in
  arrears before it stops forwarding.
- **Reverse-direction and ACK charging** (P4). TIP-10 charges per crossing, which
  implies the return path is billable, but no text states who pays for ACKs. Raised
  on PR #53 as an open gap rather than decided here.
- **Failed-delivery accounting.** A frame that crosses and is dropped is billed under
  D3 with no remedy. Whether that is acceptable, or needs a refund path, is open and
  also raised on PR #53.

## 4. Consequences

- The offline experiments use bare integers. They need one canonical byte counter
  plus conversion at the advertisement boundary so a seller can re-quote in a different
  `step_size` without touching accounting logic. Small, testable change.
- Per-crossing billing makes the **no-dedup** property load-bearing rather than
  incidental. The A3 stream-semantics tests already pin it; a future change that adds
  dedup must now fail a test and be an explicit decision.
- A flaky link bills more for the same delivery. That is the accepted consequence of
  passing costs through; it should be visible in any buyer-facing quote so it is not
  a surprise.
- Nothing here requires hardware. All of it is verifiable in the offline experiments.

## 5. Alternatives rejected

**Time-based billing.** Rejected: bills the buyer for the seller's link quality, and a
duty-cycle-limited FLRC link makes wall-clock time a poor proxy for cost.

**A new bespoke `BillableUnit` enum.** Rejected after checking the spec: TIP-01 already
carries `metric` + `step_size`, which expresses every grain we need. Inventing a parallel
type would have been a second source of truth for a solved problem.

**Content deduplication to avoid double-billing retries.** Rejected explicitly by D3
and by TIP-10 §5. It would also require the codec to keep state it currently does not,
for a policy the seller has stated they do not want.
