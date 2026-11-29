# J_HUB_PV: three joints blocked, and they cannot be freed at 42 × 38

**Status:** measured; the fix requires the 46 mm outline. Plus a DRC finding that
was not in any commit message.
**Date:** 2026-11-29

---

## 0. Result

**J_HUB_PV has 3 inaccessible solder joints on the 39-part board, and no
rearrangement at 42 × 38 frees them.** I tried 13 candidate moves of the small
offending parts and 7 moves of the header itself; every one either failed to improve
access or introduced courtyard overlaps.

The reason is structural, not a search failure — see §2.

---

## 1. What is blocked, and why

`J_HUB_PV` is a 1×05 2.54 mm header with its **body on the front**, so all five
joints must be soldered from the **back**. Three back-side parts sit over those pads:

```
J_HUB_PV  pad 1   nearest U7      -0.85 mm   IMPOSSIBLE — body of U7 over this pad
J_HUB_PV  pad 2   nearest U7      -0.28 mm   TIGHT
J_HUB_PV  pad 5   nearest C_MON   +0.80 mm   TIGHT (threshold 1.0 mm)
```

Pads are at **y 25.36, x 19.86…30.02**. With the 1.0 mm threshold the back-side band
**y 24.4…26.4, x 18.0…31.9** must be clear of other bodies.

The three offenders, all small:

```
U7      SOT-23-5     x 17.65..21.84  y 22.65..26.14
HW3     STRING NPTH  x 31.55..34.05  y 22.55..25.05
C_MON   10nF         x 31.65..33.56  y 25.65..26.66
```

## 2. Why it cannot be fixed at 42 × 38

The back face is **packed solid from y 1 to y 36**:

```
y  1..20 : U1, U          y 21..26 : C_BULK, HW2, D_BP1, U_HUB_CVT, HW3, U7,
y 19..22 : H2, HW1, R_DIV2              R_DIV1, H1, HW4, C4, R_BAL1, C_MON, R_BAL2
y 21..23 : C10, C_HF, R_F1  y 27..36 : C_CAP1, C_CAP2, D_HUB2, D_BP2, H3, H4
```

There is **no clear band** anywhere that could host five pads at y 25.36. This is the
same measurement that defeated the caps: at 74 % front / 64 % back occupancy there is
nowhere to move a **joint** to, because a joint needs its *opposite* face clear, and
both faces are full.

**The 46 mm outline is the fix, for the same reason it was for the caps** — it adds the
row of board that gives the far face somewhere to be empty. This is now the **fourth**
independent line of evidence for 46 mm:

1. the height sweep for the full functional part set
2. the supercap THT audit (caps unreachable at 38 mm)
3. this header audit (3 more joints unreachable at 38 mm)
4. all three because 42 × 38 is too full to leave any far face clear

## 3. Search actually run (not asserted)

```
CANDIDATES (small part first)
  C_MON  [(0,+3.0), (0,-3.0), (+2.5,0), (-2.5,0), (0,+3.5)]
  HW3    [(0,+3.5), (0,-3.5), (+3.0,0), (+3.5,0)]
  U7     [(0,-4.0), (0,+4.0), (-4.0,0), (+4.0,0), (0,-5.0)]

RESULT: "no candidate helped" for all three.
```

Then the header itself:

```
dy=+4 -> 7 inaccessible, 4 overlaps        dy=-4 -> 9 inaccessible, 1 overlap
dy=+5 -> 7 inaccessible, 4 overlaps        dy=-6 -> 9 inaccessible, 1 overlap
dy=+6 -> 7 inaccessible, 5 overlaps
dy=+8 -> 9 inaccessible, 5 overlaps
```

Every header move either keeps the count at 7 or worsens it to 9, **and** creates
courtyard overlaps. Recording the searches as run is the point: "no rearrangement
works" is a measurement, not a claim.

## 4. A separate finding: the 39-part board has 29 hard DRC violations

Not part of the header work, but found while measuring it, and **not stated in any
commit message**:

```
kicad-cli pcb drc --severity-all  hub_chip_level_42x38_full.kicad_pcb

total 98 violations | unconnected 0

  silk_over_copper            36     cosmetic
  silk_overlap                19     cosmetic
  solder_mask_bridge          12     HARD
  hole_clearance               9     HARD
  clearance                    8     HARD
  lib_footprint_mismatch       8     HARD (library vs board differs)
  silk_edge_clearance          4     cosmetic
  nonmirrored_text             1     cosmetic
  lib_footprint_issues         1     (library not configured from this cwd)
```

**29 hard violations** — clearance, solder-mask bridges, hole clearance, and 8
library-footprint mismatches. #614 reported "zero courtyard overlaps on either face",
which was true and is a much narrower claim than "the board is clean".

This matters for the same reason the whole night has: **a true number about the wrong
question reads as a verdict.** "0 overlaps" was never a DRC pass.

## 5. Decisions taken under standing authority

| # | decision | evidence | rejected | what changes it |
|---|---|---|---|---|
| 1 | **J_HUB_PV access cannot be fixed at 42 × 38** | 20 candidate moves measured; back packed y1–36, no clear band | forcing a move that creates overlaps | a 46 mm outline |
| 2 | **Do not force a header move that creates overlaps** | every header dy produced 1–5 overlaps | accepting overlaps to gain access | — |
| 3 | **46 mm is now required by four independent measurements** | height sweep, cap THT, header THT, occupancy | 38 mm with SMD supercaps (an ADR-006 change, not evaluated here) | an SMD-bank decision |
| 4 | **The 29 hard DRC items are recorded, not fixed here** | full breakdown above | reporting the board as "clean" | a DRC-clean pass at 46 mm |

## 6. What this does NOT establish

- **The 46 mm board has not been rebuilt with 39 parts.** The existing
  `caps_relocated_demo` is 9 footprints. Whether the full set fits at 42 × 46 with
  every joint accessible is **unmeasured** — and it is the obvious next step.
- The SMD-supercap alternative (ADR-006 BOM change) was **not** evaluated. It would
  remove the two worst offenders (both caps) but not the header.
- No routing, so no track-to-pad claims.

## 7. Reproduce

```
/usr/bin/python3 docs/analysis/fix_j_hub_pv_access.py           # dry run, lists candidates
/usr/bin/python3 docs/analysis/fix_j_hub_pv_access.py --apply   # tries them, measures each

kicad-cli pcb drc --format json --severity-all --output /tmp/d.json \
  docs/analysis/chip-level-42x38-landfix/hub_chip_level_42x38_full.kicad_pcb
```

`fix_j_hub_pv_access.py` reuses `hub-tht-audit.py`'s own `box_of()`/`dist()` helpers
(parsed, not imported — that file is a script that reports on import) so the fixer
cannot disagree with the gate that found the defect.
