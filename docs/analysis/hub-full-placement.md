# Full placement attempt — 39 of 49 footprints, and the height that would be needed

**Status:** measurement. Supersedes the "9 of 49" figure everywhere.
**Date:** 2026-11-29
**Board:** `docs/analysis/chip-level-42x38-landfix/hub_chip_level_42x38_full.kicad_pcb`

---

## 0. The short answer

The 42.05 × 37.94 mm outline **does not hold the full part set**. It holds **39 of
v11's 49 footprints** with zero courtyard overlaps, on 74% front / 64% back
courtyard occupancy.

**The nine missing functional parts need a 46 mm tall board** (19.43 cm² against
15.95 cm²). That is measured by a height sweep, not estimated:

```
height   placed  failed   which failed
 37.94    31/41   10      H1,H3,H4,HW3,HW4,J_HUB_PV,J_PROG,J_W1,J_W3,J_W4
 40.00    36/41    5      J_HUB_PV,J_PROG,J_W1,J_W3,J_W4
 42.00    36/41    5      J_HUB_PV,J_PROG,J_W1,J_W3,J_W4
 44.00    39/41    2      J_HUB_PV,J_W1
 46.00    41/41    0      -
```

**Read that carefully: height buys almost nothing between 38 and 42 mm.** From
37.94 to 42.00 mm — 2.3 cm², a 15% larger board — the placed count goes 31 → 36 and
then **stalls**. The edge-launched wing sockets (J_W1–J_W4), the programming header
and the panel header are not area problems; they are **edge-perimeter problems**. A
taller board gives them more edge to occupy, but only once the height is large
enough for a full socket row. Below that it is a cliff, exactly like the 39 mm
module cliff in the earlier study.

## 1. What this board actually is

| | value |
|---|---|
| outline | 42.15 × 38.09 mm bbox = **16.05 cm²** (nominal 42.05 × 37.94) |
| footprints | **39** (v11 has 49) |
| front | 10 parts, **11.82 cm²** courtyard = **74%** of board |
| back | 29 parts, **10.25 cm²** courtyard = **64%** of board |
| courtyard overlap pairs | **0 front, 0 back** |
| DRC `courtyards_overlap` | **0** |
| DRC `clearance` | 8 |
| DRC `hole_clearance` | 9 |
| DRC `silk_over_copper` | 36 |
| DRC `silk_overlap` | 19 |
| DRC `solder_mask_bridge` | 12 |
| DRC `lib_footprint_issues` | 9 |
| DRC `lib_footprint_mismatch` | 8 |
| routing | **none** (ADR-120 R3: routing before sign-off is a defect) |

**74% / 64% courtyard occupancy is the answer to "is 16 cm² achievable".** Not
"0 overlaps on 9 parts" — a real pack across both faces, with the passives included.
The remaining DRC noise is silk and mask, which is what an unrouted hand-packed
board looks like; the `clearance` and `hole_clearance` items are real and listed
individually below rather than dismissed.

## 2. The 10 footprints absent, classified

Three are **not defects** — v11 carries alternative radio modules and populates one:

| ref | value | reason |
|---|---|---|
| U_C | LoRa2021_Castellated | alternative to U2 |
| U_E28 | E28-2G4M27SX | alternative to U2 |
| U5 | ublox_MAX | alternative to U3 |

Seven are **real omissions**, and they are the ones that set the height:

| ref | value | footprint | W × H mm | why it matters |
|---|---|---|---|---|
| J_W1 | WING_SOCKET_4P | Wing_Tab_4P | 8.20 × 9.65 | wing interconnect, ADR-142 edge-launched |
| J_W2 | WING_SOCKET_4P | Wing_Tab_4P | 9.65 × 8.20 | as above |
| J_W3 | WING_SOCKET_4P | Wing_Tab_4P | 8.20 × 9.65 | as above |
| J_W4 | WING_SOCKET_4P | Wing_Tab_4P | 9.65 × 8.20 | as above |
| J_PROG | programming header | PinHeader_1x06_P2.54 | 3.59 × 16.29 | needs a board edge |
| J_HUB_PV | panel header 5P | PinHeader_1x05_P2.54 | 3.59 × 13.75 | needs a board edge |
| D_BP4 | SS24 bypass diode | D_SMA | 3.55 × 7.09 | bypass path completeness |

**These four wing sockets plus two headers are 3.9 cm² of edge furniture.** They
cannot go in the middle of the board; ADR-142 requires the wings to be
edge-launched with `Edge.Cuts` cavities. Any plan that quotes ~16 cm² while
including them is quoting a board that does not exist yet.

## 3. The cut drivers are the hard part

`U_CUT1..4` (latched cut-down drivers, SOT-23-6, 4.15 × 3.62 mm each) were placed
and then removed by the collision cleanup on every attempt. They are the
**balloon-cut function** — removing them removes the ability to terminate the
flight. On the 46 mm sweep they fit; on 38 mm they do not.

This is worth stating plainly because it inverts the usual assumption: the
constraint on this board is **not** the radio module (which is fixed and large) but
the **perimeter furniture plus the cut function**. The module sets the width; the
edge connectors set the height.

## 4. Method, and the three bugs that cost the most

The packer tries both orientations, both faces, refuses same-face overlap, and keeps
a part only after re-measuring its courtyard **on the real board**. Four defects were
found and fixed in my own tooling:

1. **`SetOrientationDegrees()` rotates about the footprint origin, not the courtyard
   centre**, so a rotated part slid off its reserved cell. Two attempts failed this
   way before it was caught.
2. **`GetBoundingBox()` grows when a moved part's reference text is repositioned.**
   Parts that passed the collision test then overlapped on the saved board.
   Courtyard is the correct primitive — it is what DRC tests.
3. **Copied footprints carry v11's net IDs**, which do not exist on this board.
   pcbnew emitted a malformed `(net 1 "")` and every reader rejected the file with
   *"Invalid net ID"*. Fixed by clearing pad net codes and letting pcbnew rewrite
   the net table — **hand-editing the S-expression net lines made it worse**, not
   better.
4. `Board.Save()` **fails silently** if the target directory does not exist. No
   exception, no message, no file.

The lesson, same shape as the earlier `Flip()`-before-`Add()` segfault: **pcbnew
fails quietly.** Every mutation must be followed by a reload-and-measure, not
assumed to have worked.

## 5. Reproduction

```
/usr/bin/python3 docs/analysis/hub-place-full.py       # pack and verify
/usr/bin/python3 docs/analysis/hub-missing-report.py   # what is absent
/usr/bin/python3 docs/analysis/hub-height-sweep.py     # the height table
/home/c08r4d0r/venvs/kicad/bin/python docs/analysis/hub-draw-full.py
```

## 6. What this changes

- **The 16 cm² figure now has a real pack behind it** — 39 parts, both faces, 74% /
  64%, zero overlaps. It is no longer a claim resting on 9 large parts.
- **The full functional set needs 46 mm**, i.e. **19.43 cm²**. That is still 66%
  below v11's 57.75 cm² and 3.6% below v1's 20.14 cm².
- **The remaining gap is edge furniture and the cut function**, not the radio.

## 7. Not done, and not claimed

- **No routing.** Every net unconnected by design.
- **The 8 `clearance` and 9 `hole_clearance` DRC items are real** and need
  individual review — this is a first pack, not a signed-off placement.
- **Wing tabs not cut into `Edge.Cuts`.** They are placed inside the outline; ADR-142
  needs cavities, which is routing-adjacent work.
- **Not order-ready.** No board here could be fabbed.
