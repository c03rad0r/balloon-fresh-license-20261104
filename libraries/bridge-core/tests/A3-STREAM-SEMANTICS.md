# A3 stream semantics: loss, reorder, duplicate, timeout

Checklist item A3 asks for "the frame codec's loss / reorder / duplicate /
timeout cases" alongside `tests/host/run_mock_e2e.sh`.

`tests/host/run_mock_e2e.sh` covers end-to-end delivery over a PTY pair, but the
codec itself had no tests that name these four behaviours. This file adds eight
tests that assert what the codec actually does — including two behaviours that
are deliberately weak, pinned so they cannot be "fixed" without a conscious
decision.

## What is asserted

| Case | Behaviour pinned |
|---|---|
| Loss (whole frame) | Neighbours still decode in order; no phantom frame invented |
| Loss (tail bytes) | No error — the stream stalls, then recovers on later traffic |
| Reorder | Delivery order equals **arrival** order; the codec never sorts |
| Reorder (byte-wise) | Byte-by-byte fragmentation yields each frame exactly once |
| Duplicate | Duplicates are delivered **twice** — dedup is the caller's job |
| Timeout | There is no timer; an incomplete frame stalls indefinitely |
| Timeout recovery | Only a fresh decoder clears an abandoned stream |
| Oversize | >2048 rejects at encode and an impossible wire length is skipped |

## Why the weak behaviours are pinned, not fixed

- **No dedup.** The wire layer has no sequence number or dedup table. Anything
  that bills per crossing must not assume the codec suppresses retransmissions —
  that assumption would double-charge or under-charge depending on which side
  was believed to be filtering. Dedup belongs to the caller (or the firmware's
  relay cache).
- **No timeout.** A frame whose declared length never arrives is
  indistinguishable from an idle stream at this layer. Callers own the deadline;
  inventing a timer here would need a clock injection and a policy decision the
  codec has no standing to make.

Both are documented in `README.md` already; these tests make them executable.

## Red/green evidence

Tests were written against the unmodified codec and mutation-tested to prove
they are not vacuous. Two mutations, each applied to a scratch copy:

1. `encode` truncates an oversize payload (u16 wrap) instead of returning `None`
   → `a3_oversize_frame_is_rejected_not_truncated` **FAILED**, other 7 passed.
2. `BridgeDecoder` gains a hidden last-frame signature check that silently drops
   an identical consecutive frame → `a3_duplicate_is_delivered_twice_caller_must_dedup`
   **FAILED**, other 7 passed.

Each mutation failed exactly the test that names that behaviour and no others,
so the suite discriminates rather than merely executing code.

## Gate status

- `cargo test` — **8** new tests pass; 6 existing parity tests still pass.
- `cargo fmt --check` — clean.
- `cargo clippy --tests -- -D warnings` — clean.

## Not covered here

- `tests/host/run_mock_e2e.sh` (20/20) is the end-to-end PTY gate and is run by
  its own bootstrap path, not by this crate's unit tests.
- Hardware behaviour, RF loss patterns and real airtime are out of scope; these
  are host stream-parser semantics only.
