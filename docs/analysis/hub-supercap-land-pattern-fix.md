# Supercap land pattern: pitch is 3.2 mm, and the gate that makes this class of error impossible

**Status:** fixes the highest-value defect on the board, and adds the control that
would have prevented it.
**Date:** 2026-11-28
**Supersedes:** the land-pattern conclusion in `hub-supercap-settled.md` §1, which
said `CP_Radial_D8.0mm_P3.50mm`. That was **wrong on pitch**.

---

## 0. I had the pitch wrong, and PR #593 had it right

My earlier finding said the correct footprint was `CP_Radial_D8.0mm_P3.50mm`, based
on a distributor page quoting "Lead Spacing 0.138 in (3.50 mm)".

The **manufacturer's mechanical table** says otherwise:

```
KYOCERA AVX  TDS-SC-0001 | Rev 11
MECHANICAL SPECIFICATIONS

   D (mm)    P (mm)    d (mm)
    6.3       2.3       0.6
    8         3.2       0.6      <- SCCR20B335SRB is D=8
   10         5.0       0.6
   12.5       5.5       0.6
   16         7.3       0.8
   18         8.0       0.8
```

**For D=8: P = 3.2 mm, lead diameter d = 0.6 mm.**

#593 stated 3.2 mm and I called it wrong. **It was right and I was wrong.** The
distributor's 3.50 mm is a sourcing-grade rounding of the same part; a **land
pattern must come from the mechanical table**, not from a distributor listing.

This is the third time tonight that a number from a secondary source beat a number
from the primary one, in my own work. The pattern is consistent enough to state as
a rule:

> **Land patterns are built from the manufacturer's mechanical table. A distributor
> page, a KiCad library part, and a prior board are all secondary sources.**

---

## 1. The footprint

KiCad has **no** D8 / P3.2 part — the library has `CP_Radial_D8.0mm_P3.50mm`. So the
land must be built, and it now lives in the repo:

`tracker/hardware/footprints/scc/CP_Radial_D8.0mm_P3.20mm_SCC.kicad_mod`

```
pitch      3.200 mm   (datasheet 3.20)          PASS
drill      0.700 mm   (lead 0.60, band 0.65-1.05) PASS
pad        1.600 mm   round
courtyard  8.590 x 8.590 mm = 0.7379 cm²
body       D8, case L=20 mm (vertical when mounted)
descr      names SCCR20B335SRB and both rejected alternatives
```

Measured from the file with `pcbnew.FootprintLoad`, not asserted from the source
text.

**Drill is 0.70 mm, not the 0.80 mm KiCad's D8/P3.50 part uses** — the datasheet
lead is 0.6 mm and a 0.8 mm hole on a 0.6 mm lead is a sloppy joint on a part that
carries the transmit burst.

### What is still wrong on the boards

| board | footprint | status |
|---|---|---|
| `hub_board_v11_stage1` (master) | `CP_Radial_D10.0mm_P5.00mm` | **still wrong** — D10 can, 5.00 pitch. Both cells DNP so nothing is lost yet. |
| PR #592 branch | `CP_Radial_D8.0mm_P5.00mm` | **still wrong** — right can, 5.00 pitch. Will not seat. |
| this repo | `CP_Radial_D8.0mm_P3.20mm_SCC` | correct |

The v11 board file is **not** edited by this commit. It is the flight board and a
footprint swap there is a board change that belongs with the placement re-run, not
a docs commit. Recorded here so it cannot be forgotten.

---

## 2. The gate

`docs/analysis/check_footprint_matches_part.py`, tests in
`tests/test_footprint_matches_part.py`.

It compares **lands to datasheet mechanical data, keyed by MPN** — never footprint
to footprint. For each registered part it checks pitch (tolerance 0.05 mm), drill
(must accept the lead, 0.05–0.45 mm over), and courtyard (must contain the can).

**Both directions are asserted, because a gate that cannot fail is not a gate:**

```
GREEN   /usr/bin/python3 docs/analysis/check_footprint_matches_part.py
          pass  pitch 3.200 (datasheet 3.20)
          pass  drill 0.70 (lead 0.60)
          pass  courtyard 8.59 x 8.59 (contains D8.0)
          RESULT: PASS

RED     FOOTPRINT_GATE_CONTROL=1 /usr/bin/python3 docs/analysis/check_footprint_matches_part.py
          FAIL  pitch 5.000 (datasheet 3.20, off by 1.800)
          RESULT: FAIL
```

`FOOTPRINT_GATE_CONTROL=1` swaps the registry to v11's D10/P5.00 land — the exact
defect — and the gate must reject it. If someone weakens the pitch check, that
control goes green and the test fails.

**Why DRC never caught this**, and cannot: DRC validates a land against copper
rules. It does not know which part a footprint is *meant to receive*. A 5.00 mm
pitch land is perfectly legal copper for a part with 3.20 mm leads, and the board
is unbuildable. The check has to be a **BOM-level** comparison, which is what this
is.

---

## 3. Where the anchor bug in my own gate hid

First run of the gate failed with "file missing" for a file that existed. The
`REPO` anchor was `docs/analysis/../../..` — three levels — which resolves to
`~/worktrees`, one above the repo. **A wrong path anchor turns every check into
"missing", which reads like a missing file, not a broken gate.**

Fixed by anchoring to the correct depth **and asserting it**:

```python
REPO = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
assert os.path.isdir(os.path.join(REPO, "tracker", "hardware")), \
    "REPO anchored wrong: %s has no tracker/hardware" % REPO
```

The assert is the point. Without it the gate would have reported a clean PASS on a
repo it never looked at — the same failure shape as a vacuous green.

---

## 4. Effect on the outline

The courtyard is **0.7379 cm²** per cell, versus:
- 1.121 cm² for v11's D10/P5.00 (as committed)
- 0.738 cm² for the D8/P3.50 variant I wrongly endorsed earlier

So the outline figure **does not change from 15.14 cm²** — the D8/P3.20 land has
effectively the same courtyard as the D8/P3.50 one (both are 8 + 2×0.25 pad + 2×0.5
courtyard, and the 0.3 mm pitch difference is absorbed inside the 8 mm body
circle). **15.14 cm² stands**, and the pitch fix is free in area terms.

What changes is **assembly**: the board can now actually receive the part.

---

## 5. Decisions taken under standing authority

| # | decision | evidence | rejected | what changes it |
|---|---|---|---|---|
| 1 | **P = 3.2 mm, d = 0.6 mm for SCCR20B335SRB** | AVX TDS-SC-0001 Rev 11 mechanical table, D=8 row | 3.50 mm from a distributor listing (my earlier answer, #593's correction was right) | a datasheet revision |
| 2 | **Build the land; do not use `CP_Radial_D8.0mm_P3.50mm`** | KiCad has no D8/P3.2 part; 3.50 is 0.30 mm wide | substituting the nearest library part | KiCad adding one |
| 3 | **Drill 0.70 mm** | lead 0.6 mm; 0.80 is sloppy on a burst-current part | KiCad's 0.80 | a reflow profile requiring more paste volume |
| 4 | **Do not edit `hub_board_v11_stage1` in this commit** | a footprint swap on the flight board belongs with the placement re-run and its DRC/renders | patching the board from a docs commit | the placement card being re-run |
| 5 | **Gate compares lands to datasheet data, both directions asserted** | the defect passed every existing gate | a one-way check | — |
| 6 | **Anchor assertions in every path-resolving script** | a wrong anchor made the gate report "missing" and would have passed vacuously | trusting relative paths | — |

## 6. What still needs doing

- **v11 and PR #592 both still carry the wrong land.** The re-run must use
  `CP_Radial_D8.0mm_P3.20mm_SCC`.
- **Place the ~40 missing passives** and re-run the gate — until then "0 overlaps"
  on 9 of 49 footprints says almost nothing.
- **Review the 29 cosmetic DRC items individually.** `lib_footprint_issues` on a
  hand-made footprint is exactly where the next pitch error hides.
- **Enclosure: ~21 mm** for two standing Ø8 cans plus lead standoff.
- ADR-006's "2×1.5 g" mass is still not datasheet-cited.
- 0.4 mm 4-layer manufacture unverified.

---

## 7. Reproduce

```
/usr/bin/python3 docs/analysis/check_footprint_matches_part.py            # PASS
FOOTPRINT_GATE_CONTROL=1 /usr/bin/python3 docs/analysis/check_footprint_matches_part.py   # FAIL (by design)
/usr/bin/python3 tests/test_footprint_matches_part.py                     # 3 passed

# the datasheet row this rests on
grep -A8 'MECHANICAL SPECIFICATIONS' <avx-scc-datasheet>.txt | head -12
```
