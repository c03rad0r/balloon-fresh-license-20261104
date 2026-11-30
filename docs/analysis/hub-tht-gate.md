# THT solder-access gate — the check no other gate in this repo could make

**Status:** infrastructure. Blocking in CI and in the pre-commit hook.
**Date:** 2026-11-29
**Gate:** `tracker/hardware/tht_access.py`
**Tests:** `tests/test_tht_access.py`

---

## 0. The defect this exists to catch

A radial through-hole part has no choice about where its joint goes. The body sits
on one face; the lead passes through; **the solder is made on the other face**. So
what decides whether a part can be assembled is not its own courtyard — it is what
occupies the **far face at each pad**.

Measured on the 42 × 38 candidate board, 2026-11-29:

| part | pad | blocker on the joint face | clearance |
|---|---|---|---|
| C_CAP1 | 1, 2 | **U3** (MAX-M10S) — pad inside the body | −0.80 mm |
| C_CAP2 | 1, 2 | **D_BP3** | −0.35 / −0.80 mm |
| J_HUB_PV | 1, 2, 5 | **U7**, **C_MON** | −0.85 / −0.28 / 0.80 mm |

DRC reported **zero courtyard overlaps** on that board. It was unbuildable.

## 1. Why no existing gate could catch it

`courtyards_overlap` is a **per-face** rule. The caps' courtyards are on the back,
U3's is on the front, so the two are **never compared at all**. The question — *is
the face opposite the part's own face clear?* — was not asked by any tool in the
repo, in KiCad, or in DRC.

This is the same family as two earlier failures on this project: 29 "cosmetic" DRC
items hiding a 1.8 mm pitch error, and a land gate that reported FAIL because it
could not run. In each case a gate gave a **true answer to the wrong question**.

## 2. What the gate does

For every plated through-hole pad it derives the required solder face as the
opposite of the body's face, then tests that face for:

- **IMPOSSIBLE** — another part's physical **body** covers the pad. No iron, no
  paste, no reflow profile fixes it. **This is the blocking verdict.**
- **TIGHT** — the pad is clear of all bodies, but another part's **courtyard** is
  within `TIGHT_MM = 1.0`. Courtyards carry deliberate margin, so this is a
  hand-access warning. **Reported, never blocking.**

The 1.0 mm threshold is a policy choice, stated as a number so it can be argued with:
conservative for a hand iron, generous for paste-and-reflow.

**`np_thru_hole` pads are excluded.** A mounting or string hole is drilled, not
soldered. Including them produced false IMPOSSIBLE verdicts for the tether holes
against U2 and J1 — noise that teaches people to ignore a gate.

## 3. Why it parses text instead of using pcbnew

A `.kicad_pcb` is S-expression text. Pad positions, sizes, drills, fab-layer body
outlines and courtyard rectangles are all parseable with the **standard library**.

That makes the gate **unskippable**: no KiCad bindings, no `skipif`, no
`continue-on-error`. Compare with the footprint-land gate, which hardcoded
`/usr/bin/python3`, found no `pcbnew` on CI, and reported **FAIL — "could not be
loaded"** on every PR for weeks while proving nothing.

### Exit codes are distinct

| code | meaning |
|---|---|
| 0 | every plated THT pad is clear of other parts' bodies |
| 1 | at least one IMPOSSIBLE — the defect is present |
| 2 | REFUSED — the file could not be read |

Conflating 1 and 2 is what made a broken environment look like a content failure.

## 4. The gate is proven able to fail

`tests/test_tht_access.py` — **6 tests**, both directions plus a parser cross-check:

| test | asserts |
|---|---|
| `test_red_control_reports_impossible` | the known-defective 42×38 board exits **1** and names **C_CAP1 / U3** specifically |
| `test_green_control_passes` | the 42×46 board exits **0** with no IMPOSSIBLE |
| `test_mounting_holes_are_not_counted` | H1–H4, HW1–HW4 are never audited |
| `test_refuses_on_unparseable_input` | a non-board file exits **2**, not 0 and not 1 |
| `test_text_parse_matches_kicad` | where `pcbnew` exists, the text parse reproduces KiCad's pad coordinates |
| `test_gate_file_exists` | anchors the repo path rather than assuming it |

### The parser cross-check

A hand-written parser that disagrees with KiCad is worse than useless. Measured
against `pcbnew` on both control boards:

```
footprints: pcbnew 45, gate 45        side disagreements: none
worst pad delta    : 0.000 mm
worst court delta  : 0.020 mm
VERDICT: AGREES
```

The 0.020 mm courtyard delta is the **stroke width**: a courtyard drawn as a
1.82 × 0.92 rect with a 0.05 mm stroke occupies more than its centreline. Including
it also errs in the safe direction — a slightly larger exclusion can only add
warnings, never hide a violation.

The pad delta is 0.000 mm; a residual 0.01 mm difference on one footprint is integer
nanometre rounding (`32.495` stored as `32.49` vs `32.50`), so the cross-check
compares with a 0.02 mm tolerance and says so.

### Mutation test

Neutering the audit (`thru = []`) makes `test_red_control_reports_impossible` fail
with `assert 0 == 1`. Restored, 5 pass. The suite fails when the gate stops working.

## 5. Where it runs

**CI** — `.github/workflows/test.yml`, a blocking step before the pad audit:

```
- name: THT solder-access gate (blocking)
- name: THT gate self-test (proves the gate CAN fail)
```

**Pre-commit** — `scripts/git-hooks/pre-commit-board-gates.py`, on any staged
`.kicad_pcb`, following that hook's existing conventions. Verified both ways:

```
red   staging a defective board  -> "board-gates: FAIL THT SOLDER ACCESS", exit 1
green staging the 42x46 board    -> "board-gates: THT solder-access gate passes"
```

Because the gate needs no KiCad, it never has to be bypassed with
`BOARD_GATES_ALLOW_MISSING_KICAD=1` — unlike the DRC gates beside it.

## 6. Doctrine this encodes

The operator asked for mistakes like this to be caught in future as version-
controlled infrastructure. The general rule:

> **A gate must be proven able to FAIL before its PASS is trusted.**

Every gate ships with a RED control carrying the real defect and a GREEN control
that must pass; a gate that cannot run must REFUSE (exit 2), never FAIL and never
pass silently; a self-reporting tool is never its own gate — here the packer
reported zero overlaps while DRC, an independent implementation, found six.

This file and `tracker/hardware/tht_access.py` are the durable form of that lesson.
**AGENTS.md Rule 7** now carries the same rule (added 2026-11-29 with operator
approval), so a future agent meets it on its first read of the repo.

## 7. Reproduction

```
python3 tracker/hardware/tht_access.py <board.kicad_pcb>
python3 -m pytest tests/test_tht_access.py -v            # 5 passed, 1 skipped, no pcbnew
/usr/bin/python3 -m pytest tests/test_tht_access.py -v   # 6 passed, with pcbnew
```
