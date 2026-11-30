# All 49 parts placed: 42.15 × 52.10 mm = 21.96 cm²

**Date:** 2026-11-30
**Board:** `docs/analysis/chip-level-42x52-landfix/hub_chip_level_42x52_full.kicad_pcb`
**Status:** the first candidate that carries the **complete** functional part set.

---

## 0. The result

| | value |
|---|---|
| outline | 42.15 × 52.10 mm = **21.96 cm²** |
| footprints | **50** (v11 has 49; this adds one more) |
| front / back | 20 / 30 |
| DRC `courtyards_overlap` | **0** |
| THT gate A (stdlib) | **PASS** |
| THT gate B (pcbnew) | **PASS** — 15 pads, 0 IMPOSSIBLE, 3 TIGHT |
| vs v11 (57.75 cm²) | **62% smaller** |
| vs v1 (20.14 cm²) | 9% larger |

The five parts missing from every earlier candidate are now present and
**individually confirmed on the saved file**:

```
J_W2    PRESENT   wing socket (ADR-142) - the wing interconnect is COMPLETE
U_CUT2  PRESENT   latched cut driver    - the redundant cut path is RESTORED
U_CUT4  PRESENT
D_BP3   PRESENT   SS24 bypass diode
D_HUB1  PRESENT   SS24 bypass diode
```

## 1. Why this number and not 47.6 mm

A courtyard-based sweep suggested **47.6 mm** was enough — and at that height the
packer *did* place all five. **DRC then found two courtyard overlaps**, on exactly
`U_CUT2↔D_BP2` and `U_CUT4↔U_CUT1`. The cleanup removed the two cut drivers, i.e.
the packer's "fit" was false.

That is the fourth time this session the packer's own overlap count disagreed with
`kicad-cli`. **47.6 mm is withdrawn**; it was never a verified outline. 52 mm is the
height at which DRC — an independent implementation — reports **zero**
courtyard overlaps with all five present.

## 2. Two pcbnew 9.0.9 hazards hit while building this

Both cost real time, both silent or near-silent:

**Mutating the board's shape list while a Python list of shapes is live corrupts the
board.** After removing/adding `Edge.Cuts` graphics, the *next* `GetFootprints()`
**SEGFAULTS** — not the mutation itself, a later innocent read. Reproduced in
isolation. The working pattern is to **mutate the existing edge segments in place**
(`SetStart`/`SetEnd`) rather than create `PCB_SHAPE(board)` or `b.Remove()` during a
live list, and to save/reload between phases.

**`b.Remove()` during `list(b.GetDrawings())` iteration** is safe only after a
save/reload round-trip. Without it, the same segfault appears one call later.

Credit where due: this is the same family as the `Flip()`-before-`Add()` segfault
already recorded. **pcbnew fails quietly, and often not at the call that caused it.**

## 3. What was verified, and how

- **Independent THT check.** Both gates (stdlib text parse and pcbnew) report PASS on
  the saved file, so the supercap joints survived the outline change.
- **Present-parts assertion** on the reloaded board, not on packer bookkeeping.
- **DRC as the authority** for courtyard clean, not the packer's own count.
- **Outline measured** with `GetBoardEdgesBoundingBox()` (42.15 × 52.10), not derived.

## 4. What is still not true

- **Not routed.** Every net unconnected by design (ADR-120 R3).
- **Not order-ready.** ~22 `clearance` / `solder_mask_bridge` / silk items remain
  from the first pack and need individual review.
- **Two radio-module alternatives are absent by design** (`U_C`, `U_E28`, `U5`) —
  v11 carries them as build options; they cannot coexist with U2/U3.
- **3 TIGHT THT pads remain** (`J_PROG` pad 1, `C_CAP2` pads 1 and 2 at +0.72 to
  +0.92 mm). Passing, not clean: these are the tightest iron accesses in the design.
- **The 9.6% larger outline than v1 is a real cost** — this board is bigger than v1
  to carry the complete part set, and that tradeoff was never chosen deliberately.

## 5. Reproduction

```
/usr/bin/python3 docs/analysis/hub-build-52.py        # extend outline, place five
/usr/bin/python3 tracker/hardware/tht_access.py <board>          # gate A
/usr/bin/python3 scripts/tht_solder_access.py <board>            # gate B
kicad-cli pcb drc --severity-all <board>
```
