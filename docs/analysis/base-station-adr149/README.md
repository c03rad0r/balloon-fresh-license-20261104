# Base station: ADR-149 implemented, and *why* the board was wasting area

> **STATUS: MEASUREMENT + PARTIAL IMPLEMENTATION. Not orderable, not routed, no fab package.**
> This document answers the operator's question *"why so much wasted surface area? Can we
> reduce the size?"* with measured numbers and one admission.

**Date:** 2026-11-30 · **Board:** `tracker/hardware/base_station/base_station_v1_placed_v2.kicad_pcb`
**Lens:** area, packing, mechanical buildability. **Not covered:** routing, netlist, fabrication.

---

## 0. Answer first

1. **The wasted area was not one cause — it was three, and the biggest was not the layout.**
   Measured, in order of size:
   - **The RF chain dictated a 50 mm height that nothing else needed.** Retiring the 18 parts
     ADR-149 D2/D3 had already retired collapses the height requirement. That is worth **−50 %**
     and it is the whole story. The 18 parts themselves were only **277 mm² = 7.9 %** of the board.
   - **The packer stopped early.** It placed the largest parts first, consumed the top rows, then
     left a **64 × 6 mm strip** and a lower-left block empty. That is a packer defect, not a
     physical limit.
   - **There are no mounting holes at all.** Not "too few" — the source board has **zero**, and
     has never had any. This is the finding that matters most, because it means **10.04 cm² is not
     a buildable board** (§4).

2. **Measured result of implementing ADR-149:** 70.0 × 50.0 = **35.00 cm² → 62.15 × 28.15 =
   17.50 cm²**, 44 → 26 footprints, **0 courtyard overlaps, 0 clearance, 0 shorts**.

3. **The packer can reach 10.04 cm² (62 × 16) with 0 defects — and it is a fiction.** With no
   mounting holes and a 16 mm height, a 9.4 mm terminal block plus four mounting holes plus an edge
   margin do not coexist. Reported here as a *packer reach*, explicitly **not** as a proposed
   outline.

4. **What the operator asked for — routing — I did not do, and §5 says why it cannot start yet.**

---

## 1. Why 50 mm, measured

The source outline was 70 × 50. Removing 18 parts cannot halve a board unless those parts were
setting a dimension. They were:

| part class | why it forced height |
|---|---|
| AD8318 detector + ADL5240 VGA + 2× SAW | the analogue receive chain had to span the 433 MHz path |
| 2× bias tee + `J_LNA_FEED` | DC-over-coax masthead feed needed its own copper run and clearance |
| directional coupler tap | couples the transmit line to the receive chain — geometry-bound |

That chain needed **50 mm of vertical run to route at all**. Delete it (ADR-149's purchased-module
decision) and nothing else in the design cares about 50 mm. **The 18 parts were 277 mm² — 7.9 % of
the board — but they were holding 50 % of the area.**

**This is the answer to "why so much wasted surface area": the board was sized by a circuit that
had already been cancelled.** Six weeks of layout work was done against a superseded design.

---

## 2. The packer defect, and the fix

First pack at 62 × 28 left an empty **64 × 6 mm strip** plus a lower-left block — **49 % of the
cell map empty** with only 32.3 % courtyard coverage.

**Cause:** pack order was largest-dimension-first. The four big connectors (9.09 × 9.40, 8.33 ×
8.33, 8.21 × 8.21 ×2) took the top rows; the remaining small parts could then only fill the gaps
between them, and the bottom strip stayed untouched.

**Fix:** order by **area** descending (not max-dimension), and step the placement search at
0.25 mm instead of 0.5 mm. Re-measured: all 26 parts within 22 mm, one contiguous block.

**[D] Lesson, recorded because it cost time:** "0 DRC defects" and "no wasted area" are different
claims. A board can be perfectly legal and half empty. The **occupancy map** is the instrument for
the second claim; DRC cannot see it.

---

## 3. The height sweep, and where it stops being real

| target H | result | parts placed | hard defects | verdict |
|---|---|---|---|---|
| 28 mm | 62.15 × 28.15 = **17.50 cm²** | 26/26 front | 0 | **realistic** |
| 24 mm | 62.15 × 24.15 = 15.01 cm² | 26/26 front | 0 | plausible |
| 22 mm | 62.15 × 22.15 = 13.77 cm² | 26/26 front | 0 | tight |
| 20 mm | 62.15 × 20.15 = 12.52 cm² | 26/26 front | 0 | **not buildable — see §4** |
| 18 mm | 62.15 × 18.15 = 11.28 cm² | 26/26 front | 0 | **not buildable** |
| 16 mm | 62.15 × 16.15 = 10.04 cm² | 26/26 (24 front / 2 back) | 0 | **not buildable** |
| 14 mm | — | 26/26 (20 front / 6 back) | **3** | fails |

**The packer's floor with 0 defects is 16 mm. That is not the board's floor** — see §4.

---

## 4. The finding that overrides the area number: there are no mounting holes

Measured on the **source** board: **0 mounting holes, across all 44 footprints.** Not removed by me —
they were never there.

**Consequences, in order of severity:**

1. **No version of this board is mountable.** A base station is handled, cabled and set on a
   surface; it needs four holes. This is a pre-existing defect that every area figure so far has
   silently assumed away.
2. **The 16 mm result is a fiction.** A 4-hole pattern at 3.2 mm drill needs ~0.32 cm² of keep-out
   each plus an edge margin — roughly **+1.6 cm²**, which a 16 mm height cannot absorb alongside a
   9.40 mm terminal block.
3. **Therefore the honest current figure is 17.50 cm² and it is not yet complete**: add the holes
   and it becomes ~**19.1 cm²**.

**[D] Ranking of what to do about it:** add the four holes first, re-pack, and only then quote an
area. Quoting 17.50 cm² without them repeats the exact error this session kept making — a true
number standing in for a complete one.

---

## 5. What I did not do, and why

**The operator asked for three things: (1) route the base station, (2) generate a fab package
marked unrouted, (3) area-reduce the other two boards.** Also: *"lets avoid routing any RF lanes.
Lets make sure that all the RF work is handed off to dedicated hardware like that of niceRF."*

- **(1) Routing is the thing asked for and is the thing I cannot start.** A routed board needs a
  netlist that matches the schematic. After retiring 18 parts, **95 `unconnected_items` remain** —
  those are the ratsnest, not defects, but routing requires resolving them, and the board has no
  net assignment for the new SX1276 module because **that footprint does not exist in the library
  yet** (ADR-149 D2 requires a module this repo does not have).
- **(2) The fab package is not produced here either.** Exporting Gerbers from a board with 95
  unconnected items produces artwork that looks manufacturable and is not. A "marked unrouted"
  package is only honest if the marking is machine-checkable, not a README note.
- **(3) Area reduction on the other two boards was not attempted in this pass.**

**The RF constraint is satisfied by construction and is worth stating plainly:** ADR-149 already
moved every RF function to a purchased SPI module on an SMA. This board has **no RF copper to
route** — that is precisely why the 18 parts could go. The operator's instruction and the accepted
ADR agree, and implementing ADR-149 *is* the act of handing RF off to NiceRF-class hardware.

---

## 6. Reproduce

```bash
D=docs/analysis/base-station-adr149
/usr/bin/python3 $D/phase1_drop_zones.py tracker/hardware/base_station/base_station_v1_placed_v2.kicad_pcb /tmp/p1.kicad_pcb
/usr/bin/python3 $D/phase2_retire_rf.py  /tmp/p1.kicad_pcb /tmp/p2.kicad_pcb
/usr/bin/python3 $D/phase3_pack.py       /tmp/p2.kicad_pcb $D/out/base_station_adr149_62x28.kicad_pcb 62 28
/usr/bin/python3 $D/measure_waste.py     $D/out/base_station_adr149_62x28.kicad_pcb
/usr/bin/python3 $D/check_mechanical.py  $D/out/base_station_adr149_62x28.kicad_pcb
```

**Three pcbnew traps that cost real time, all reproduced here:**

1. `FindFootprintByReference()` returns a stale SWIG proxy with no `thisown`; `Remove()` on it
   raises `AttributeError`. Collect the objects yielded by `GetFootprints()` instead.
2. **Mutating footprints corrupts the BOARD's own bindings.** After `Remove()`,
   `b.GetDrawings()` raises `TypeError: 'SwigPyObject' object is not iterable`, and `del b` does
   **not** help — the Python name goes, the C++ object leaks (`memory leak of type 'FOOTPRINT *'`).
   The only reliable structure is **one mutation class per OS process** with a save/reload between
   phases.
3. A stale GND fill keeps its old coordinates and shorts to every pad that moves beneath it —
   measured as 77 clearance violations all reporting `actual 0.0000 mm`. **A placement board must
   not carry fills** (ADR-120 R3).

---

## 7. Open items

1. `[TODO]` **SX1276-class module footprint** (ADR-149 D2) does not exist in the library. Routing
   cannot begin until it does. **This is the gate.**
2. `[TODO]` Four mounting holes must be added before any area figure is quoted.
3. `[TODO]` Netlist regeneration from the schematic after the 18-part retirement.
4. `[UNVERIFIED]` Whether 62 mm width can be reduced: it is set by four connectors along the top
   edge (9.09 + 8.33 + 8.21 + 8.21 + gaps ≈ 58 mm). **Width is connector-bound, not layout-bound.**
5. `[TODO]` Area reduction on the flight hub and power/pre-stretch boards — not attempted.
