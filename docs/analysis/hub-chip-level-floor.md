# Chip-level area floor: 41.4 × 34.6 mm = 14.32 cm² — and why flex is rejected

**Status:** measurement + concept placement. **Not routed, not gate-signed.**
**Date:** 2026-11-28
**Supersedes:** the "41.9 × 35.0 = 14.66 cm²" figure quoted earlier the same day. See §1.

---

## 0. The headline

> **CORRECTED 2026-11-28 — the supercap was the wrong part class.** This study
> sized the cell bank as a 7.00 × 2.00 mm SMD chip. The real part is an
> AVX/KYOCERA **SCC radial-lead cylindrical cell** (Ø8 mm body, 20 mm case,
> **standing**), plan area **10.59 × 10.59 mm** — a factor of 8 larger — and
> **ADR-006 specifies two of them in series** (1.65 F @ 5.4 V). With the real
> part the outline is **41.4 × 37.99 mm = 15.73 cm²**, not 14.32. Every figure
> below that depends on the supercap is superseded by
> `hub-findings-supercap-correction.md`. 14.32 cm² closes **only** if one cell is
> used, which contradicts ADR-006.

**The chip-level part set reaches 14.32 cm² with one (invented) cell, or
15.73 cm² with the two real cells — 22 % below v1 and 73 % below v11.**
The flex rejection below does not depend on this and still holds.

**But the flex conclusion does not survive the same arithmetic.** The rigid islands
come to **12.44 cm² on a 14.32 cm² board — 87 %.** The two biggest parts, before
any union:

| part | island (part + 2 × 1.5 mm) |
|---|---|
| LoRa2021F33-2G4 | 42.0 × 24.0 = **10.08 cm²** |
| RP2040-Zero | 26.5 × 21.0 = **5.57 cm²** |
| **two parts alone** | **15.64 cm²** |

Those two islands together are **larger than the whole board**. A "flex board with
local stiffeners" for this part set is a **rigid board with extra process steps**.
Quote **thin rigid FR-4 0.4 mm: 2.05 g**, not a flex number.

That is not a disappointment, it is a cheaper board — one laminate, no stiffener
adhesive, no second process, no bend-radius rules.

---

## 1. Two defects in the earlier packing run

Both are fixed in `hub-chip-level-floor.py`; both are recorded because the earlier
figure was wrong in the same two ways.

**BUG 1 — the packer accepted widths that cannot fit.** The first item in a row
was placed without checking `x + w + EDGE <= W`, so a 39 mm module "fit" into a
38 mm and a 40 mm board. The real floor is `39.00 + 2 × 1.2 = 41.40 mm`, and you
can see the consequence in the sweep: at 40 and 41 mm the height explodes to
49.90 mm because the SMA launches get pushed to their own row, inflating area to
19.96 and 20.46 cm². At 41.4 mm the height drops to 34.60 mm. **A 0.4 mm change in
width nearly halves the board** — that step is the real cliff, not a smooth curve.

**BUG 2 — stiffener area was a sum, not a union.** Summing
`(part + 2 × margin)` per part double-counts margins and ignores that adjacent
islands merge. Rasterised true union, clamped to the board, gives 12.44 cm² where
the naive sum says 13.5+. The difference is what made the earlier report's
stiffener arithmetic optimistic.

The earlier "41.9 × 35.0" came from the buggy packer and the "4.5–5.0 g" band came
from the summing defect. **Both are withdrawn, not revised.** The corrected result
is a *smaller* board and a *lighter* one — the errors happened to push the answer
in the direction of the intuition, which is exactly why they survived review.

---

## 2. The sweep

Minimum width 41.40 mm (39.00 module + 2 × 1.2 mm edge). Both faces packed, free
parts may rotate, edge parts may not.

```
 width   front_h  back_h   need_h    area      island_union
  40.0    49.90   31.40    49.90   19.96 cm2   13.82 cm2 (69%)   <- module does not fit
  41.0    49.90   25.90    49.90   20.46 cm2   14.87 cm2 (73%)   <- module does not fit
  41.4    34.60   25.90    34.60   14.32 cm2   12.44 cm2 (87%)   <- floor
  42.0    34.60   25.90    34.60   14.53 cm2   12.51 cm2 (86%)
  44.0    34.60   25.90    34.60   15.22 cm2   12.53 cm2 (82%)
  46.0    34.60   25.90    34.60   15.92 cm2   12.53 cm2 (79%)
  50.0    34.60   22.40    34.60   17.30 cm2   13.00 cm2 (75%)
```

Note the 40/41 mm rows: they are not "tight", they are **invalid** — the module is
wider than the usable width, so the shelf-packer cannot place it on the same row
as anything and the height balloons. Any future packer must reject those widths
outright rather than report them.

**Height is now set by the front face alone: 34.60 mm.** The back needs only
25.90. So the front's tall stack is the F33 (21.00) plus one sensor/power row
(~12.10). Widening the board beyond 41.4 buys nothing until it is wide enough to
fold that second front row alongside the module — which it never is, because the
module is 39 mm of a 50 mm worst case.

---

## 3. What this part set requires

Relative to v1 as built, the chip-level set gives up three sockets:

| | v1 as built | chip-level | area delta |
|---|---|---|---|
| ESP32-C3 | dev board on 2×8 2.54 socket, 22.52 × 18 | **MINI-1 module**, 13.2 × 16.6 | −2.0 cm² |
| MS5611 | GY-63 breakout, 18 × 14 | **bare MS5611-01BA03**, 5 × 3 | −2.4 cm² |
| MAX-M10S | breakout, 19 × 13 | **bare module**, 9.7 × 10.1 | −1.5 cm² |
| supercap | THT radial D8 | **3.3F SCC, 7 × 2** | −0.5 cm² |

That is a **fab and assembly change**, not a layout change: bare QFN barometer
(reflow, thermal isolation from the board — which the earlier stiffener study
already flagged as U4's actual need), module antenna instead of a breakout's
U.FL, and a different supercap footprint.

**The RP2040-Zero is kept.** It is 5.57 cm² of rigid island, but ADR-026 justifies
it at 1377 vs 838 kbps on the radio path, and removing it does not shrink the
outline — the height is the F33 plus one row either way. It is a firmware/speed
decision, not an area one, and it is out of scope here.

---

## 4. Mass at the corrected floor, one model

`g/cm² = (t_mm/10) × 1.85 + layers × 0.0035 × 8.96 × 0.55`

| board | construction | area | bare mass |
|---|---|---|---|
| v1 as built | FR-4 0.6 mm, 4L | 20.14 cm² | 3.59 g |
| v11 today | FR-4 1.6 mm, 4L | 57.75 cm² | 21.08 g |
| **chip-level floor** | **FR-4 0.4 mm, 4L** | **14.32 cm²** | **2.05 g** |
| chip-level, 0.6 mm | FR-4 0.6 mm, 4L | 14.32 cm² | 2.58 g |
| chip-level, 0.8 mm | FR-4 0.8 mm, 4L | 14.32 cm² | 3.11 g |

**2.05 g at 0.4 mm, against 3.59 g for the existing board and 21.08 g for v11.**
That is a 43 % mass cut against v1 and a 90 % cut against v11, from area and
thickness — no exotic laminate, no stiffener process.

A caveat that belongs in the same breath: **0.4 mm FR-4 4-layer at 41.4 × 34.6 is
a fabrication question, not a settled fact.** Thin FR-4 warps, and JLCPCB's
thin-laminate options and minimum thickness for a 4-layer stack need confirming
before this number is quoted as a build. 0.6 mm (2.58 g) is the safe figure until
that is checked.

---

## 5. Decisions taken under standing authority

| # | decision | evidence | rejected | what changes it |
|---|---|---|---|---|
| 1 | **Flex is rejected** for this part set | islands 12.44 cm² = 87 % of a 14.32 cm² board; F33 + RP2040 islands alone (15.64 cm²) exceed the board | 0.2 mm polyimide + local stiffeners (1.40 g substrate, but the islands make it rigid and add a process) | a part set where islands fall below ~50 % of area |
| 2 | **Thin rigid FR-4 is the recommendation**, 0.4 mm quoted with a 0.6 mm fallback | mass 2.05 g vs 2.58 g; warpage unverified at 0.4 mm | polyimide; 0.8 mm; 1.6 mm | fab confirmation that 0.4 mm 4-layer warps |
| 3 | **41.4 mm is a hard minimum width**, recorded as a cliff not a gradient | at 41.0 mm the height is 49.90 mm (area 20.46); at 41.4 mm it is 34.60 (area 14.32) | any "41 mm is close enough" reading | a narrower module, or edge-mount pads instead of SMA bodies |
| 4 | **RP2040-Zero stays** | ADR-026 (1377 vs 838 kbps); removing it does not reduce the outline | dropping to a single MCU | a firmware decision to accept the C3 radio path |
| 5 | Stiffener area is reported as a **rasterised true union** | sum vs union differ by >1 cm² on the same layout | summing part+margin | — |

## 6. What is NOT established

- **No routing, no DRC, no gate sign-off.** These are rectangles from datasheet
  bodies. ADR-120 R3 requires your sign-off on a placement render before routing,
  and this is the input to that gate, not the gate.
- ~~**RF keep-outs are not modelled.** On a 41.4 × 34.6 board the F33's keep-out
  covers most of the opposite face…~~ **WITHDRAWN 2026-11-28 — the constraint does
  not exist.** The F33 datasheet has no keep-out rule, and the repo already recorded
  that only the E28 has one (`route_v10_astar.py` B17). No E28 is in this part set,
  so there are **zero** keep-outs to model. Evidence and reasoning:
  `hub-rf-keepout-audit.md`. The real defect that audit found is that the **SMA
  launches were placed 3.90 mm off any edge** — the `edge` flag was declared and
  never enforced. Both are now on the bottom edge at y = 27.60; the outline is
  unchanged at 14.32 cm².
- **0.4 mm 4-layer manufacturability is unverified** (see §4).
- Dev-board **height** is ignored; irrelevant to area, so no enclosure claim.
- The bare MS5611 needs **thermal isolation**, not just a footprint — the earlier
  stiffener study established that, and it is a layout task this document does not
  attempt.

---

## 7. Reproduce

```
cd <repo>
python3 docs/analysis/hub-chip-level-floor.py     # prints the sweep, writes the PNG
```

Needs `matplotlib`. The packer is stdlib otherwise. Board census requires
`/usr/bin/python3` with `pcbnew` 9.0.9.

## 8. Render

`docs/analysis/hub-chip-level-floor.png` — front, back, front-with-islands, and the
area/mass bars. Verified with a vision pass: no part box outside the outline, no
island outside the edge, no text outside the figure, bar labels inside the axes.
Two defects were found and fixed that way — a clipped v11 bar and two colliding
SMA labels — which is why the render is checked rather than asserted.
