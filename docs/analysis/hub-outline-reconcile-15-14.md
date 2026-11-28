# Reconciliation: 15.14 vs 15.85 cm²

**Status:** reconciliation record. Master carries two operative figures for the same
board, merged minutes apart. This names which is better and why.
**Date:** 2026-11-28

---

## 0. What is on master

| Commit | Claim | Method |
|---|---|---|
| `caf1ff8a` (#593, mine) | **42.05 × 37.69 = 15.85 cm²** | 1-D row stack, front face only |
| `df0c1e57` (parallel) | **42.06 × 35.99 = 15.14 cm²** | 2-D sweep, both faces, sensitivity over land patterns |

They differ by **0.71 cm² (4.7 %)**. Both cannot be operative.

**The parallel result is the better one and should be adopted.** The reasons are
structural, not a matter of taste:

1. **It computes both faces and takes the binding one.** Mine stacks rows on the
   front and never asks whether the back is taller. Theirs measures front 35.29 and
   back 35.99 and reports that the back binds by 0.70 mm — so the board is balanced
   and neither face has harvestable slack. That is a stronger statement than mine
   can make.
2. **It sweeps the land pattern rather than assuming one.** Three candidate lands
   (Ø8/P3.5 real, Ø10/P5.0 as on v11, hypothetical flat 8×20) with the area
   consequence of each: 15.14 / 15.98 / 15.86. Mine assumed one and moved on.
3. **It reports sensitivity in width.** At 43.06 mm the back drops to 30.49 mm. Mine
   has no sensitivity analysis at all.
4. **It places the caps in their own 8.59 mm row on the back**, which is a real
   2-D arrangement. I placed them "inside the 12.10 sensor row", which is a
   plausibility argument rather than a placement.

## 1. Where we agree, and this is the part that matters

Both analyses independently reached the **same substantive conclusions**, which is
the strongest evidence either is right:

| Finding | Mine (#593) | Parallel (`df0c1e57`) |
|---|---|---|
| The part is **radial THT, so it stands**; flat is impossible | **yes** | **yes** |
| The "flat 8 × 20" footprint **does not exist** for 3.3 F | **yes** | **yes** |
| v11's `CP_Radial_D10.0mm_P5.00mm` **mismatches** the Ø8/P3.2–3.5 part | **yes** | **yes** |
| **D8 land is the correct and smaller choice** | yes | **yes, with the measured Δ** |
| Width is **~42.05 mm** from the 39.65 envelope + 2 × 1.2 | **yes** | **yes** |
| The choice is **not** worth 1.92 cm² of board area | **yes** | **yes** |
| Height above board is **~20 mm plus lead standoff** | yes | **yes** |
| Flat is only available as a **lug/weld format** ADR-006 does not cite | **yes** | **yes** |

**Every answer to the three questions asked is the same in both.** Only the
outline's height differs, because only that depends on the packing method.

## 2. Operative value

**Adopt `42.06 × 35.99 = 15.14 cm²`.**

Reasons: it is the two-face measurement; it is the version with a land-pattern
sweep and a width sensitivity; and its own Δ table explains the v11-vs-correct
comparison (0.84 cm²) that mine leaves implicit.

**My 15.85 cm² is withdrawn as operative but retained as a cross-check.** It
agrees to within 4.7 %, which for two independently written packers is a
consistency result rather than a coincidence — and it is the *conservative* figure,
so anything sized at 37.69 mm tall is safe against a 35.99 mm board.

## 3. What neither has done

Stated so this is not mistaken for a validated layout:

- **No actual placement exists.** 15.14 and 15.85 are both packer outputs against
  a part list. Neither has 49 footprints placed with zero overlaps, DRC, and
  renders. That was `worker-pcb`'s task and it started from a premise (14.32 cm²,
  then 41.4 mm) that has since been withdrawn — **its output should not be trusted
  without re-running against 42.06 × 35.99 with the D8 land.**
- **The footprint still has not been changed.** The land pattern defect is
  documented in both analyses but the board still carries
  `CP_Radial_D10.0mm_P5.00mm`.
- **Enclosure height is unchecked.** Two Ø8 cans standing ~20 mm plus lead
  standoff set the payload's internal height; nobody has confirmed the enclosure
  clears it.

## 4. The lesson, recorded once

Four operative area figures were published for this board in one evening:
14.32, 15.97, 15.85, 15.14. Each was arithmetic-correct and each rested on a
premise the next pass found wrong — body vs envelope, D10 vs D8, flat vs standing,
one face vs two.

**The numbers moved because the *premises* moved, and every premise was
measureable from a file already in the repo.** The cheap control that would have
stopped most of it: before computing an outline, print the footprint's library id
and pad pitch next to the part number from the datasheet. `CP_Radial_D10.0mm_P5.00mm`
against `SCCR20B335SRB` fails that check in one line.

## 5. Correction record

| Claim | Where | Status |
|---|---|---|
| 15.85 cm² operative | my #593 | **withdrawn as operative**, kept as conservative cross-check |
| 15.14 cm² operative | `df0c1e57` | **adopted** |
| "caps sit inside the 12.10 sensor row" | my #593 | **replaced** by a real 8.59 mm back-side row |
| upright / flat impossible / D8 land / 42.05 width | both | **agreed, stands** |

## 6. Reproduction

```
cd tracker/hardware
/usr/bin/python3 ../../docs/analysis/hub-supercap-landpattern.py   # footprint vs datasheet
/usr/bin/python3 ../../docs/analysis/hub-supercap-orientation.py   # two-face sweep
/usr/bin/python3 ../../docs/analysis/hub-face-bounds.py            # which face binds
```
