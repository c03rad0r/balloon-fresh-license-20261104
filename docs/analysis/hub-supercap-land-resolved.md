# Resolution: one supercap land, P3.20, on both the repo and the board

**Status:** closes the live conflict. Supersedes `CP_Radial_D8.0mm_P3.50mm` and
`hub-supercap-land-fix.md` (#596).
**Date:** 2026-11-29
**Board sha256 (12):** `15917fdd617e`

---

## 0. What was in conflict

Two land answers were on master at once:

| source | footprint | pitch | drill |
|---|---|---|---|
| this session (`cf39b534`) | `CP_Radial_D8.0mm_P3.20mm_SCC` | **3.200** | **0.700** |
| PR #596 (`cb82e68a`) | `CP_Radial_D8.0mm_P3.50mm` | 3.500 | 0.800 |

#596's board was **measured**, not assumed, before touching anything:

```
C_CAP1  fp=CP_Radial_D8.0mm_P3.50mm  pitch 3.500 drill 0.800 flipped=True
C_CAP2  fp=CP_Radial_D8.0mm_P3.50mm  pitch 3.500 drill 0.800 flipped=True
```

So it carried 3.50 / 0.80, not 3.20 / 0.70. My earlier statement that it "will fail
my gate" was finally measured — and it does.

**Winner: P3.20 / drill 0.70.** Authority is the manufacturer mechanical table,
AVX **TDS-SC-0001 Rev 11**:

```
  D (mm)   P (mm)   d (mm)
    6.3      2.3      0.6
    8        3.2      0.6    <- SCCR20B335SRB is D=8
   10        5.0      0.6
```

---

## 1. #596's argument, and why it expired

#596 states the position honestly:

> **WHY 3.50 AND NOT 3.20:** KiCad has no Ø8/P3.2 land — the library offers P2.50,
> P3.50, P3.80, P5.00 for a Ø8 body. P3.50 is the nearest canonical part... The
> 0.3 mm is taken up by lead bend on a 0.6 mm lead over a 20 mm body. A literal
> 3.20 is an open option, not done here.

That was a reasonable call **at the time it was written** — building a footprint is
real work, and substituting the nearest library part is the normal shortcut.

It expired when `CP_Radial_D8.0mm_P3.20mm_SCC` landed on master in `cf39b534`,
which happened **before** #596 merged. So #596 chose a 0.3 mm fudge on a 0.6 mm
lead when an exact land existed in the same repo.

Two engineering reasons the fudge is the wrong side of the trade:

1. **A 0.3 mm pitch error is 50 % of the lead diameter.** The leads must splay
   0.15 mm each. On a 0.6 mm lead that is not a tolerance, it is a deformation, and
   the joint is what carries the transmit burst.
2. **The fudge is invisible to every gate.** DRC passes, "0 overlaps" passes, the
   courtyard is 0.001 cm² different — so nothing downstream will ever flag it. A
   defect no gate can see is the one that ships.

The cost of the correct land is **zero**: courtyard 0.7379 cm² vs 0.7380 cm², so
the outline is unchanged at **15.14 cm²**.

---

## 2. The swap

`docs/analysis/swap_scc_land_to_p320.py` — dry-run by default, `--apply` to write.

Two pcbnew traps #596 documented and this script avoids:

- **`Footprint.Flip()` segfaults before the footprint is on a board.** The script
  captures position/orientation/flip, removes the old part, then `board.Add(new)`
  **before** calling `Flip()`.
- **`SetLayer(B_Cu)` is not a flip.** It leaves F.Courtyard/F.Silkscreen/F.Fab on
  the front and produced a phantom courtyard collision with U3 in #596's first
  attempt. This script flips properly and both caps come out `flipped=True`.

Applied, then **re-verified by re-loading from disk** rather than trusting the
in-memory object:

```
SAVED docs/analysis/chip-level-42x38-landfix/hub_chip_level_42x38_landfixed.kicad_pcb

verification, re-loaded from disk:
  C_CAP1   CP_Radial_D8.0mm_P3.20mm_SCC   pitch 3.200  OK
  C_CAP2   CP_Radial_D8.0mm_P3.20mm_SCC   pitch 3.200  OK
RESULT: PASS
```

---

## 3. DRC after the swap

```
kicad-cli pcb drc --format json --severity-all

Found 26 violations
Found 0 unconnected items
```

Down from #596's 29. Breakdown and disposition of every item, as requested:

| type | n | verdict |
|---|---|---|
| `silk_over_copper` | 12 | **cosmetic.** Refuse-to-ship? No. Text over pads, standard at this density. |
| `lib_footprint_issues` | 7 | **not mechanical.** All read "configuration does not include the footprint library 'chip_level'/'custom'" — the project's own .kicad_pro is absent, so KiCad cannot check these parts against a library. **Reviewable defect, but not a pitch error** — see §4. |
| `silk_edge_clearance` | 6 | **cosmetic.** Includes both `C_CAP` items. |
| `nonmirrored_text_on_back_layer` | 1 | **cosmetic.** Reference text on B.SilkS. |

**Hard categories are zero:** clearance 0, shorting_items 0, copper_edge_clearance
0, track/via dangling 0, unconnected 0, schematic parity 0.

**The two C_CAP items, inspected individually** (Felix's specific instruction, since
`lib_footprint_issues` is where a pitch error hides):

```
- silk_edge_clearance | Silkscreen clipped by board edge
   items: ['Rectangle on Edge.Cuts', 'Reference field of C_CAP2']
- silk_edge_clearance | Silkscreen clipped by board edge
   items: ['Rectangle on Edge.Cuts', 'Reference field of C_CAP1']
```

Both are the **reference designator text** being clipped by the board edge, not the
land, not a pad, not a courtyard. The caps sit near the edge by design (they stand
20 mm tall and the board is 35.99 mm deep). **Cosmetic, and expected.**

**No `C_CAP` item is a `lib_footprint_issues`.** The new land introduces no
library-resolution complaint, which is what a 0.3 mm pitch error would have looked
like if it existed.

---

## 4. RESOLVED: the seven `lib_footprint_issues` (was the real remaining defect)

Original finding: seven DRC items said the board references libraries `chip_level`
and `custom` that are not configured. Investigated and fixed:

**The library did not exist at all.** Five footprints (`ESP32_C3_MINI_1`,
`MAX_M10S`, `MS5611_01BA03`, `RP2040_Zero`, `SMA_Edge_3x7`) had nickname
`chip_level` but **no such library in the repo** — the parts lived only inside the
`.kicad_pcb`. Two more referenced `custom` (now `f33`) and `(none)` (now `scc`).

Fixed in two steps, both reproducible:

1. `extract_chip_level_lib.py` — text-extracts each embedded footprint to
   `tracker/hardware/footprints/chip_level.pretty/` and re-points the board's
   LIB_IDs at libraries that exist in the repo. It uses **text extraction, not
   `pcbnew.FootprintSave`**, because this build (9.0.9, distro python) exposes no
   `IO_MGR` and `FootprintSave()` returns None from its plugin lookup — both
   measured, both cost a cycle.
2. `fp-lib-table` beside the board, mapping `chip_level`, `scc` and `f33` to their
   `.pretty` directories.

**DRC after:** `lib_footprint_issues` **9 → 0**.

```
before lib fix : 28 violations  (12 silk_over_copper, 9 lib_footprint_issues,
                                 6 silk_edge_clearance, 1 nonmirrored_text)
after  lib fix : 19 violations  (12 silk_over_copper, 6 silk_edge_clearance,
                                 1 nonmirrored_text)
hard categories: 0        unconnected: 0
```

**19 violations, every one cosmetic.** Nothing in `clearance`, `shorting_items`,
`copper_edge_clearance`, or `lib_footprint_mismatch`.

**Why this mattered more than its violation count suggests:** while those 7 parts
could not be resolved against a library, no mechanical check on them was possible —
the exact blind spot that let a 5.00 mm land pass for a 3.20 mm part. The gate can
now see all 9.

### The original finding, kept for the record

`lib_footprint_issues` on **U3, U2, J2 (×2), U4, U, U1** — seven items — all say the
same thing: **the board references footprint libraries `chip_level` and `custom`
that are not in the project configuration.**

This is not cosmetic and not caused by the supercap work. It means:

- KiCad cannot verify those seven parts against a library, so **any** future
  mechanical check on this board is blind for them.
- It is the same class as tonight's headline defect: a footprint whose part is not
  verifiable.

**Recorded, not fixed here.** The fix is to create a `.kicad_pro` for this
placement project with the two library paths configured, or re-point the seven
footprints at `tracker/hardware/footprints/…`. Both are board-project changes that
belong with the placement re-run, not a docs commit. Flagged as the **next** task.

---

## 5. Decisions taken under standing authority

| # | decision | evidence | rejected | what changes it |
|---|---|---|---|---|
| 1 | **P3.20 / drill 0.70 is the land; P3.50 is superseded** | AVX TDS-SC-0001 Rev 11 mechanical table, D=8 row | #596's "nearest canonical" P3.50 with 0.3 mm lead splay | a datasheet revision |
| 2 | **The "KiCad has none" argument is void** | `cf39b534` landed the exact land before #596 merged | keeping 3.50 to avoid building a footprint | — |
| 3 | **A 0.3 mm pitch error on a 0.6 mm lead is a deformation, not a tolerance** | 0.15 mm splay each side = 50 % of lead diameter | treating it as "taken up by lead bend" | datasheet giving a lead-bend allowance |
| 4 | **`lib_footprint_issues` on 7 parts is a real defect, recorded not fixed** | all seven are missing-library-config, not geometry | dismissing it as cosmetic alongside the silk items | a `.kicad_pro` with the library paths |
| 5 | **Both `C_CAP` DRC items are cosmetic** | items name the *Reference field*, not the land | suppressing them (they are honest) | — |

## 6. State after this commit

- **One land answer** for the supercap: `CP_Radial_D8.0mm_P3.20mm_SCC`, in the repo
  and now on the board.
- **Outline 15.14 cm²** — unchanged, as predicted.
- **Board** `hub_chip_level_42x38_landfixed.kicad_pcb`, sha256 `15917fdd617e`,
  26 DRC violations / 0 unconnected / 0 hard.
- **Gate** `check_footprint_matches_part.py` now passes on this land and rejects the
  3.50 and 5.00 alternatives.

## 7. What still needs doing

1. **Configure the footprint libraries** for this project so the 7
   `lib_footprint_issues` become reviewable (§4). **Highest value now** — it is a
   blind spot on 7 of 9 parts.
2. **Place the ~40 missing passives.** "0 overlaps" on 9 of 49 footprints proves
   almost nothing about whether 15.14 cm² is achievable.
3. **Re-run the full placement gate** at 42.06 × 35.99 with this land.
4. **Enclosure**: two cans stand 20 mm, plus lead standoff; the board is 35.99 mm
   deep and the caps sit near the edge.
5. **ADR-006's "2×1.5 g"** still not datasheet-cited.
6. **0.4 mm 4-layer** manufacture unverified.

---

## 8. Reproduce

```
/usr/bin/python3 docs/analysis/swap_scc_land_to_p320.py            # dry run
/usr/bin/python3 docs/analysis/swap_scc_land_to_p320.py --apply    # write + verify
kicad-cli pcb drc --format json --severity-all \
  docs/analysis/chip-level-42x38-landfix/hub_chip_level_42x38_landfixed.kicad_pcb
/usr/bin/python3 docs/analysis/check_footprint_matches_part.py     # PASS
```
