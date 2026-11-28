# RF keep-out: the constraint is not in the datasheet, and the width fork is real

**Status:** measurement and correction, supersedes part of `hub-rf-keepout.md` (my
own #589) and merges with `hub-rf-keepout-audit.md`.
**Date:** 2026-11-28

---

## 0. What I got wrong in #589

I wrote that the F33 keep-out is "a 6 mm corridor at one end", computed its cost
at 10–24 % of the face, and presented that as a measurement. **The 6 mm depth was
my own prudent allowance, not a specification.** I verified the datasheet myself
after a parallel audit claimed there is no keep-out rule at all:

```
pdftotext docs/f33-module/LoRa2021F33-2G4-datasheet-v1.1.pdf
  -> 12,115 chars extracted (real text layer, not a scan)
  -> keyword scan for keep-out|clearance|forbid|avoid|must not|do not|antenna
  -> 4 hits, ALL of them pin descriptions:
       "9  ANT      Sub-GHz Antenna Port, External 50Ω Antenna"
       "10 ANT-2G4  2.4 GHz Antenna Port, External 50Ω Antenna"
```

**There is no keep-out, no clearance and no "avoid placing" rule in the
datasheet.** The only antenna guidance is that both ports take an *external 50 Ω
antenna*. So:

- my "corridor" is a **planning allowance**, correctly sized for a coaxial launch
  but **not traceable to any vendor requirement**
- the parallel audit's stronger claim — "there is no F33 keep-out" — is **correct**
  and I should have established it before publishing a number

The practical conclusion survives, and is in fact strengthened: the keep-out is
**not** a blanket over the opposite face, and the back-side placement is valid.
What changes is that its *cost* is not 10–24 % of a specified corridor — it is
**zero to whatever the antenna strategy requires**, and that is a design choice,
not a datasheet input.

## 1. What remains true and useful from #589

The width defect is independent of the keep-out question and stands:

| Basis | Width | Verdict |
|---|---|---|
| body 39.00 + 2 × 1.2 | 41.40 mm | **0.88 mm on the real 39.65 mm envelope** |
| envelope 39.65 + 2 × 1.2 | 42.05 mm | honours the 1.2 mm edge rule |
| envelope 39.65 + 2 × 1.5 | 42.65 mm | flex conductor-to-edge figure |

Measured envelope 39.65 × 22.30 mm, 18 pads, from `pcbnew` on v11. The chip-level
study's equation used the **body** (39.00) and then placed by the **envelope**, so
its own 1.2 mm rule is violated by 0.32 mm per side.

## 2. The width fork is real, and it is the last open geometry question

The reconciliation document (`hub-area-reconciliation.md`, `4db5c2b7`) adopts
**41.4 × 34.6 = 14.32 cm²** as operative and states the fork explicitly:

> "**The stiffener island is clipped to the outline**, not given a free 1.5 mm
> margin … island at 1.5 mm margin is 42.00 mm > 41.4 mm outline."
> "**Fab stiffener inset rule** — the 41.4 vs 42.0 mm fork above is unresolved."

That is the same fork my measurement found from the other direction: **an island
that needs a margin does not fit an outline sized with no margin.** Both readings
land on ~42 mm when the margin is honoured.

**So the disagreement is not arithmetic — it is whether the stiffener may be
clipped flush to the board edge.** Resolving it needs a fab rule, not another
measurement:

- **If JLCPCB permits the stiffener flush with the outline** (or inset ≤ 0.45 mm):
  keep 41.4 mm, and the 0.88 mm envelope-to-edge is the accepted consequence.
- **If a stiffener inset is required**: the outline must be **≥ 42.0 mm**, giving
  42.0 × 34.6 = 14.53 cm² or 42.05 × 34.6 = 14.55 cm².

I am not going to declare a winner without that rule. The honest statement is:
**41.4 mm is valid only if the stiffener is allowed to run flush to the edge.**

## 3. Empirical caution, kept from #589

On committed v11, U2's tightest pad sits **9.00 mm** from a board edge — the
project has never placed this module closer. 41.4 mm would put a pad **1.90 mm**
from the edge, a 4.7× reduction, on a 2 W PA at +33 dBm. That is not disqualifying;
it is untested. An "0 overlaps" gate cannot see it, and neither can a DRC rule that
has no minimum set.

## 4. What is now settled, and what is not

| Question | Answer |
|---|---|
| Is there an F33 keep-out in the datasheet? | **No** — verified against 12,115 chars of extracted text |
| Does the keep-out blanket the opposite face? | **No** — and the earlier "62 %" was treating the module footprint as the keep-out |
| Is the back-side placement valid? | **Yes** |
| Is 41.4 mm wide legal? | **Only if the stiffener may sit flush to the edge** — unresolved |
| What settles it? | a JLCPCB stiffener-inset rule; **not a measurement** |

## 5. Correction record

| Claim | Where | Status |
|---|---|---|
| "RF keep-out is a 6 mm corridor at one end" | my #589 | **downgraded** — a planning allowance, not a spec; no datasheet rule exists |
| "costs 10–24 % of the face" | my #589 | **conditional** on the antenna strategy chosen, not a datasheet input |
| "there is no F33 keep-out" | `hub-rf-keepout-audit.md` | **confirmed** by direct PDF text scan |
| "41.4 mm is too narrow" | my #589 | **conditional** — true only if a stiffener inset is required |
| "14.32 cm² operative" | `hub-area-reconciliation.md` | **holds**, conditional on the stiffener running flush |

## 6. Reproduction

```
pdftotext docs/f33-module/LoRa2021F33-2G4-datasheet-v1.1.pdf - | \
  grep -iE "keep.?out|clearance|forbid|avoid|must not|do not|antenna"
cd tracker/hardware && /usr/bin/python3 ../../docs/analysis/hub-f33-rf-pads.py
```
