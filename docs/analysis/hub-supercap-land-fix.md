# Supercap land pattern: fixed, and the board re-verified

> **SUPERSEDED 2026-11-29 by `hub-supercap-land-resolved.md`.** This document chose
> `CP_Radial_D8.0mm_P3.50mm` as "the nearest canonical KiCad part", relying on
> 0.3 mm of lead splay on a 0.6 mm lead. The exact land
> `CP_Radial_D8.0mm_P3.20mm_SCC` (pitch 3.200, drill 0.700) was already on master
> when this merged, so the "KiCad has none" premise had expired. The board has been
> swapped to P3.20 and re-verified from disk (sha256 `15917fdd617e`). **The 3.50
> land stays in the tree only as a forbidden substitution; the gate
> `check_footprint_matches_part.py` rejects it.**

**Status:** fix applied to a derived board. The v11 board file is NOT modified.
**Date:** 2026-11-28
**Supersedes:** the supercap finding in `hub-supercap-settled.md` §2 (the diagnosis
was right; the land it proposed did not exist).

---

## 0. Headline

The supercap land pattern defect is **fixed on a derived board**, and the fix is
verified mechanically rather than asserted.

| | before | after |
|---|---|---|
| footprint | `CP_Radial_D8.0mm_P5.00mm` | **`CP_Radial_D8.0mm_P3.50mm`** |
| pad pitch | **5.00 mm** | **3.50 mm** |
| pad size | 2.00 mm (from the D10 land) | **1.60 mm** |
| drill | **1.00 mm** | **0.80 mm** |
| footprint bbox | 10.64 × 10.64 | **8.74 × 8.55** |
| DRC `courtyards_overlap` | n/a | **0** |
| DRC `silk_overlap` | n/a | **0** (was 84 with a bad flip) |
| overlapping footprint pairs | 0 | **0** (both faces) |

Board: `docs/analysis/chip-level-42x38-landfix/hub_chip_level_42x38_landfixed.kicad_pcb`
SHA256 `ae7a9b022f51c13d33b135b9e76a465d4664a9d795a0cb250a6cba2d20592295`
(NOT under `tracker/hardware/output/`, which is gitignored — a board placed there
would not survive a clone, so the verified artifact is committed under
`docs/analysis/` where other analysis boards already live.)

## 1. Why 3.50 and not 3.20

The datasheet gives the SCCR20B335SRB a nominal **3.2 mm** lead pitch. **KiCad has
no Ø8 / P3.2 footprint** — the library offers P2.50, P3.50, P3.80 and P5.00 for a
Ø8 body. `CP_Radial_D8.0mm_P3.50mm` is the nearest canonical land and is the one
the parallel analysis independently identified as "real".

The 0.3 mm difference is taken up by lead bend on a 0.6 mm lead over a 20 mm body,
which is normal for radial electrolytic/supercap packages. **The check that
matters is not the nominal pitch but whether the lead will reach the hole**, and
3.50 mm with 1.60 mm pads and 0.80 mm drills will accept a 0.6 mm lead at 3.20 mm
spacing with visible lead splay.

If a fabricator or a later part revision demands a literal 3.20 mm pitch, the
correct action is to author a custom footprint pair at P3.20 rather than reuse
P3.50 — recorded as an open option, not done here.

## 2. What the first attempt got wrong

Worth recording because both failure modes were **silent**:

1. **`FOOTPRINT.Flip()` segfaults if called before the footprint is added to a
   board.** Python exits 139 with no traceback. The fix is to `board.Add(fp)` first,
   then call `Flip()`.
2. **Setting `SetLayer(B_Cu)` is not a flip.** It moves the pads to the back but
   leaves `F.Courtyard`, `F.Silkscreen` and `F.Fab` on the **front**, so DRC then
   reports a front-face `courtyards_overlap` against U3 — a defect introduced by
   the fix itself, and one that *looks* like a real layout collision. The correct
   flip mirrors every layer, which is what `Flip()` does.

The first attempt produced `courtyards_overlap: 1` and 84 `silk_overlap` items.
The corrected approach produces **zero of both**.

## 3. Verification (mechanical, not asserted)

```
footprint layers after fix:  C_CAP1  B.Courtyard, B.Fab, B.Silkscreen  flipped=True
                             C_CAP2  B.Courtyard, B.Fab, B.Silkscreen  flipped=True
pad pitch measured:          3.50 mm both   (was 5.00)
overlapping pairs:           front 0 of 5, back 0 of 4
outline:                     42.15 x 38.09 mm = 16.05 cm²
DRC:                         12 silk_over_copper, 6 lib_footprint_issues,
                             4 silk_edge_clearance, 1 nonmirrored_text_on_back
                             → 0 courtyard, 0 clearance, 0 unconnected
```

## 4. What is still wrong with this board

**It is not order-ready, and the land fix does not change that.** Two reasons, both
independent of the supercap:

1. **9 of 49 footprints.** The board carries F33, MAX-M10S, MS5611, 2× SMA,
   RP2040-Zero, ESP32-C3-MINI-1 and the 2 supercaps. It has **no** passives —
   no decoupling, no ADR-006 balancing resistors, no BAT54, no TPS7A02, no
   `J_PROG`/`J_HUB_PV`/`J_VCC`/`J_W1–W4`. `0 overlaps` at 9 parts is a weak result.
2. **No routing.** Every net is unconnected by design (ADR-120 R3), which is why
   `unconnected_items` reads 0 — there is nothing to connect yet.

The 6 `lib_footprint_issues` are worth reading individually on the next pass:
that is exactly where a land-pattern error hides, and this board has now had two.

## 5. Reproduction

```
cd /tmp
git -C <repo> show origin/chip-level-placement:tracker/hardware/output/chip_level_42x38/hub_chip_level_42x38_placed.kicad_pcb > placed.kicad_pcb
/usr/bin/python3 docs/analysis/hub-supercap-land-swap.py \
    placed.kicad_pcb out.kicad_pcb /usr/share/kicad/footprints/Capacitor_THT.pretty
kicad-cli pcb drc --severity-all --output drc.rpt out.kicad_pcb
/usr/bin/python3 docs/analysis/verify-placed-board.py out.kicad_pcb
```

## 6. Correction record

| Claim | Status |
|---|---|
| "fix the land to Ø8 / P3.2 / drill 0.7" | **P3.2 does not exist in the library**; P3.50/1.60/0.80 used and verified |
| `CP_Radial_D8.0mm_P5.00mm` will not seat | **true** — 5.00 vs 3.2–3.5 nominal |
| "D8 correction is enough" (worker gate) | **false** — the pitch was the defect |
| "0 overlap" is meaningful at 9 parts | **weak** — stated as a limitation, not a result |
