# 50 x 50 mm feasibility — v1 part set, and the stiffener islands at that size

**Status:** measurement + concept placement. **Not routed, not gate-signed.**
**Date:** 2026-11-28
**Method owner:** this document; both scripts are reproducible, see §7.

---

## 0. The headline, before any detail

**A 50 x 50 mm outline holds the v1 part set with 6.5 mm of headroom to spare —
and it is 24 % LARGER than the board we already have.**

| outline | area | vs v1 as built |
|---|---|---|
| v1 as built (`hub_board_v1_4layer`) | 50.15 x 40.15 = **20.14 cm²** | — |
| 50 x 50 (this study) | **25.00 cm²** | **+24 %** |
| v11 today (`hub_board_v11_stage1`) | 72.10 x 80.10 = **57.75 cm²** | +187 % |

So the 50 x 50 question, taken literally, **increases** area over what was already
built. It is a useful *feasibility* answer — it proves the part set fits a square
envelope with real edge-mounted connectors — but it is not an area-reduction
target. The reduction target is what v1 already achieved, and the open question
is whether the v11 part set can reach it (§4: at this density, no).

A second correction that changes the framing: **the v11 flight board has no SMA
launches at all.** A census of all 49 footprints found zero `SMA*`, `U.FL*` or
`ANT*` parts. Antennas attach at the radio modules. The "do U2 + ESP32 + two SMA
launches coexist" question is therefore a question about the **v1 part set**,
which does have `J1`/`J2` (SMA edge-mount). Both are answered below.

---

## 1. What was measured, and from where

| quantity | source | value |
|---|---|---|
| v1 outline / layers | `pcbnew.LoadBoard` on `hub_board_v1_4layer.kicad_pcb` | 50.15 x 40.15 mm, 4 Cu, 30 fp, 0 back-side parts |
| v1 front courtyard sum | same | **8.85 cm²** (44 % of one face) |
| v11 outline / layers | `pcbnew.LoadBoard` on `hub_board_v11_stage1.kicad_pcb` (sha256 `09ae5819…`) | 72.10 x 80.10 mm, 4 Cu, 49 fp |
| v11 front / back courtyard | same | **22.94 / 10.97 cm²**, union 33.91 cm² (59 %) |
| F33 module body | vendor datasheet §9 + `LoRa2021F33_2G4.kicad_mod` | **39.00 x 21.00 mm** |
| ESP32-C3 dev board | repo footprint `descr` | 22.52 x 18.00 mm, on a 2x8 2.54 mm socket |
| RP2040-Zero | Waveshare | **23.5 x 18 mm** |
| MAX-M10S die | u-blox datasheet | 9.7 x 10.1 mm |
| MS5611-01BA03 die | AMSYS/TE datasheet | 5.0 x 3.0 x 1.0 mm |

The v1 board carries **zero parts on the back**. Every square millimetre quoted
for v1 is a single-sided number; the whole second side is unused.

Two footnotes that matter for any later packer:

- The v1 `U1` RP2040-Zero **header overhangs the board edge by 4.75 mm** already.
  The as-built outline is not even clean.
- The v1 `U2` land pattern is the **bare LoRa2021** (19.81 x 14.98 mm), not the F33.
  The F33 is the f33 variant's part. Any "keep the module" plan at v1 geometry has
  to fit a part **2.6x larger by area** than the one v1 was laid out for.

---

## 2. Does the v1 part set fit 50 x 50? Yes.

Shelf-pack, both faces, real bodies, 1.5 mm part gap, 1.2 mm edge keep-out.
Edge-mounted SMAs are never rotated and are pinned to an edge.

```
front bodies 14.23 cm2 | back bodies 8.92 cm2

outline   area   need_h  limit  fits   stiff    mass
50x50    25.00   43.90    50.0  YES   20.38   4.03 g
46x50    23.00   47.40    50.0  YES   20.38   3.83 g
44x50    22.00   47.40    50.0  YES   20.38   3.73 g
50x56    28.00   43.90    56.0  YES   20.38   4.32 g
56x50    28.00   42.90    50.0  YES   20.38   4.32 g
```

Front face needs 43.90 mm of the 50 mm available; back needs 35.00 mm. **Headroom
6.5 mm on the front, 15 mm on the back.**

### The SMA coexistence check

`J1` (SMA-433) + `J2` (SMA-2G4) occupy `3.25 x 7.00` each. Pinned to the right
edge they span **8.00 mm of the 50 mm edge, leaving 42.00 mm spare.** They coexist
with the 39 mm module trivially, because they are on a *different* edge — the
module takes the bottom edge and the launches take the right.

That is the structural answer: **on a 50 x 50 envelope the 39 mm module consumes
78 % of one edge, so both SMA launches must go on an adjacent edge.** If they were
forced onto the same edge the total would be 39 + 3.25 + 3.25 + gaps = 47 mm of
50 mm — it would fit with 3 mm to spare, but with no room for the coax bodies to
sit flush. Adjacent edges is the only clean arrangement.

---

## 3. The stiffener islands at 50 x 50

Rigid islands are required under everything that cannot flex: the F33 module, the
dev-board sockets, the SMA launches, the through-hole supercap.

Summing `(part + 2 x 1.5 mm)` per part **over-counts**, because adjacent parts'
margins merge. Both numbers are reported:

| | front | back | total |
|---|---|---|---|
| sum of part+margin | 11.33 | 12.13 | 23.46 cm² |
| **true union (rasterised, 0.05 mm)** | 10.87 | 11.37 | **22.24 cm²** |
| difference (merged margins) | | | 1.22 cm² |

**22.24 cm² of rigid island on a 25.00 cm² board is 89 % of the board.** At that
point the "flex board with local stiffeners" construction has stopped being flex:
you are stiffening nearly the whole surface. This is the strongest argument
against a 50 x 50 flex board with this part set — not the mass, the *category*.

For comparison, the earlier f33 study gave 14.7 cm² of stiffener on a 41.45 cm²
board (35 %). The ratio, not the absolute, is what decides whether flex pays.

---

## 4. The v11 part set does NOT fit 50 x 50

Same packer, v11 census, four wing sockets included as edge-pinned:

```
front bodies 17.18 cm2 | back bodies 10.26 cm2

outline   area   need_h  limit  fits   stiff    mass
50x50    25.00   66.97    50.0  NO    36.72   5.23 g
46x50    23.00   70.56    50.0  NO    36.72   5.04 g
50x56    28.00   66.97    56.0  NO    36.72   5.53 g
56x50    28.00   62.40    50.0  NO    36.72   5.53 g
```

**67 mm of height needed against 50 mm available.** The reason is concrete and
worth naming: the four radio sites alone are `39.7 + 20.5 + 20.5 + 22.2` mm of
part width — on the two faces they need 3 rows, and the two 10.59 mm supercaps
plus the ESP32-S3-WROOM add a fourth. There is no arrangement that reaches 50 mm
without removing parts, and ADR-119 fixes the radio count at four.

The wing sockets coexist fine (40.20 mm of a 50 mm edge, 9.80 mm spare), so the
edge constraints are not what fails — the part count is.

**Conclusion: 50 x 50 is a v1-part-set envelope, not a v11 envelope.** Shrinking
v11 to a square 50 mm requires an ADR-level part decision (fewer radio sites),
which is out of scope here and is not recommended on this evidence.

---

## 5. Mass at each outline, one model

`g/cm² = (t_mm/10)*1.85 + layers*0.0035*8.96*0.55` (FR-4 1.85, 35 µm Cu, 55 %
coverage); flex adds stiffener at 0.074 g/cm² plus 0.08 g adhesive.

| board | construction | area | bare mass |
|---|---|---|---|
| v11 today | FR-4 1.6 mm, 4L | 57.75 cm² | **21.08 g** |
| v1 as built | FR-4 0.6 mm, 4L | 20.14 cm² | **3.63 g** |
| 50 x 50 (this layout) | 0.2 mm polyimide + 22.24 cm² islands | 25.00 cm² | **4.16 g** |

**The 50 x 50 flex board is HEAVIER than the v1 board that already exists.** 4.16 g
against 3.63 g. Losing 10 cm² of area but adding 22 cm² of rigid island is a net
mass loss. That kills the intuitive "flex + local stiffeners" plan for this part
set at this size, and it is measured, not estimated.

The only configuration in which flex wins here is one where the rigid island area
drops below roughly `(area_rigid_substrate - area_flex_substrate) / 0.074` cm² — at
25 cm² that is ~11 cm² of islands. We measured 22.24. To get there, the dev-board
sockets have to go (§6).

---

## 6. What would actually reduce area, in order of leverage

Measured, not proposed:

1. **Put parts on the back.** v1 has 0.00 cm² of back-side parts. This is free
   area that is already paid for. The v11 board already does this (10.97 cm²).
2. **Replace the dev boards with modules.** The ESP32-C3 dev board is 22.52 x 18 =
   4.10 cm² on a 2.54 mm socket; the ESP32-C3-MINI-1 is 13.2 x 16.6 = **2.19 cm²**
   mounted directly. The RP2040-Zero is 23.5 x 18 = 4.23 cm²; there is no module
   equivalent, but the socket footprint is what forces the rigid island.
   GY-63 breakout 18 x 14 = 2.52 cm² vs the MS5611 die 5 x 3 = **0.15 cm²**.
3. **Then** substrate. Copper is the floor: on 4 layers the copper alone is
   ~0.069 g/cm² regardless of dielectric.

Note what is **not** on this list: the F33 module. It is 39 x 21 mm and it is
kept by operator decision (2026-11-28). It is 78 % of one board edge and it sets
the minimum outline at 42 x 24 mm on its own.

---

## 7. Reproduce

```
cd <repo>
python3 docs/analysis/hub-area-floor.py        # needs matplotlib-free; pure maths
python3 docs/analysis/hub-50x50-layout.py      # writes hub-50x50-layout.png
```

Board census (requires the distro python, `pcbnew` 9.0.9):

```
/usr/bin/python3 -c 'import pcbnew; print(pcbnew.Version())'
```

`hub-area-floor.py` is dependency-free (stdlib + `itertools`) so it runs under any
interpreter. `hub-50x50-layout.py` needs `matplotlib` and therefore runs under the
project python, not `/usr/bin/python3`.

---

## 8. Decisions taken under standing authority

| # | decision | evidence | rejected alternative | what would change it |
|---|---|---|---|---|
| 1 | 50 x 50 is recorded as a **feasibility** answer, not an area target | v1 measures 20.14 cm²; 50 x 50 is 25.00 cm² (+24 %) | quoting 50 x 50 as a reduction | a part-set change that lets a smaller outline work |
| 2 | SMA launches go on an **adjacent** edge to the module | 39 + 3.25 + 3.25 = 45.5 mm of one 50 mm edge leaves no room for coax bodies | all three on one edge | a shorter module, or right-angle launches |
| 3 | Stiffener area is reported as a **rasterised true union**, not a sum | sum 23.46 vs union 22.24 cm² on the same layout | summing part+margin | — |
| 4 | **Flex is rejected** for a 50 x 50 board with the v1 part set | 22.24 cm² of islands on 25.00 cm² = 89 % rigid; mass 4.16 g vs 3.63 g rigid FR-4 | flex + local islands | island area below ~11 cm², i.e. sockets removed |
| 5 | The v11 part set is **not** shrunk to 50 mm | needs 66.97 mm of height at 50 mm width | forcing it | an ADR superseding ADR-119's four radio sites |

## 9. What is NOT established

- No routing, no DRC, no gate sign-off. These are rectangles.
- The back-side placement is a **suggestion**, not a placement: it ignores the
  v11 rule that nothing may sit under a through-hole land (§1b of `AGENTS.md`),
  because the v1 part set's THT parts are few and their positions are free.
- Dev-board **height** is ignored. Both the C3 dev board and the RP2040-Zero are
  ~3-5 mm tall on 2.54 mm sockets, which matters for enclosure volume but not for
  area. No enclosure claim is made here.
- ~~RF keep-outs are not modelled. On a 50 x 50 board the F33's keep-out covers most
  of the opposite face…~~ **WITHDRAWN 2026-11-28 — no such keep-out exists.** The F33
  datasheet has no keep-out rule and the repo records that only the E28 has one
  (`route_v10_astar.py` B17, which also records that treating the F33 courtyard as a
  keep-out blocked every F33 net). See `hub-rf-keepout-audit.md`. The back-side
  suggestion stands on area grounds; it is not invalidated by an RF rule.
