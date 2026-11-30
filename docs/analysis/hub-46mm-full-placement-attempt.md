# The 46 mm board can hold every part — the placer's PASS was the bug

**Status:** measured. A 50-footprint board (all 49 parts + one) exists, passes both THT
gates, and is **not** fit to ship: it creates 6 courtyard overlaps.
**Date:** 2026-11-30

---

## 0. Result

`hub-place-46.py` reports **"placed 41 of 41"** and writes a board with **50
footprints**. Both THT solder-access gates **PASS** on it.

**All of that is true and the board is worse than the one it would replace.** DRC
finds **6 courtyard overlaps** that the committed 45-part board does not have:

```
J_W2   <-> J_VCC      U_CUT2 <-> D_BP3      D_BP3   <-> U_CUT4
U_CUT4 <-> D_HUB1     D_HUB1 <-> U_CUT1     D_HUB1  <-> U_CUT3
```

So the four parts #616 recorded as "STILL UNPLACED — AND THAT IS BAD" (`J_W2`,
`U_CUT2`, `U_CUT4`, `D_BP3`, `D_HUB1`) **do fit in area terms**. They were never a
space problem. The placer put them somewhere illegal and called it a success.

## 1. Why the placer's own check missed it

`hub-place-46.py` tests overlap against `kept`, a list of **already-placed**
footprints, and tests it **per side**:

```python
for oref, obox in kept.items():
    ofp = board.FindFootprintByReference(oref)
    if ofp is fp:            continue
    if ("back" if ofp.IsFlipped() else "front") != side:   continue
    if hits(loc, obox):      clash = oref; break
```

A part is added to `kept` only after it passes. The consequence: a part that is
**flipped to the back after failing the front** is checked against `kept` — but if it
collides with a footprint that was placed on the back *before it*, the loop does catch
it… unless the earlier occupant was itself added to `kept` under the front pass and the
side comparison uses the **source footprint's** `IsFlipped()`, read through
`FindFootprintByReference` on the *live board*, where flipped copies carry flipped
state. The measured outcome is that six pairs pass the check and fail DRC.

The exact defect matters less than the shape: **the placer's overlap test and DRC
disagree, and the placer was treated as the verdict.** This is the same class as the
rest of the week — a true-looking green from the component that is supposed to detect
the problem.

## 2. The measurement that settles "does it fit"

Per-side courtyard occupancy, clipped to the outline, on the **committed** 45-part
board:

```
board 42.15 x 46.10 = 1943.1 mm2
front: 18 footprints, 66.9 % occupied, largest free rectangle 21.0 x 7.5 mm (158 mm2)
back:  27 footprints, 68.1 % occupied, largest free rectangle 10.5 x 17.0 mm (178 mm2)
```

Adding the five missing parts takes the back to **74.0 %** and the largest free
rectangle to 170 mm² — i.e. **there is room in aggregate but not in the shapes
available**. A 178 mm² hole that is 10.5 × 17.0 mm cannot take four parts that each want
to sit beside a connector or a diode they belong to. Aggregate free area is the wrong
test; AGENTS.md §1b already says so ("largest empty rectangle **outside intended
reservations**", "a reservation is not waste, but its size must be justified").

## 3. What this does NOT establish

- **It does not establish that 42 × 46 is too small.** It establishes that *this
  placer*, with *this ordering*, cannot place them legally. A different ordering (the
  wing sockets are edge parts and belong on the edge, not wherever a 0.5 mm grid finds
  a gap) may well fit.
- **The 46 mm board does not hold 45 parts by necessity.** #616's number is one
  packing, not a floor.
- **No DRC claim is made about copper.** Both boards are netless placement-only, so
  `clearance` / `solder_mask_bridge` counts are artifacts (measured earlier: 0 pads
  with a net, 0 tracks, 0 zones). Only `courtyards_overlap` is meaningful here, and it
  is meaningful precisely because it is a geometric check on real courtyard outlines.

## 4. Reproduce

```
# the placer's input lived in /tmp and was LOST on reboot (tmpfs).
# It now reads the tracked copy:
BASE = "docs/analysis/chip-level-42x46-landfix/caps_relocated_demo.kicad_pcb"

/usr/bin/python3 docs/analysis/hub-place-46.py          # -> /tmp/regen46.kicad_pcb
/usr/bin/python3 docs/analysis/probe_side_occupancy.py /tmp/regen46.kicad_pcb
kicad-cli pcb drc --format json --severity-all \
    --output /tmp/regen46_drc.json /tmp/regen46.kicad_pcb
```

## 5. The durable lesson

`/tmp` is tmpfs. A generator whose **input** lives in `/tmp` cannot be re-run after a
reboot — this one could not, and the committed board was treated as reproducible output
of a script that no longer had its input. That is why the SOUL rule exists ("never put
worktrees in /tmp"), and it applies to generator inputs too, not only to worktrees.

Second lesson, from the same hour: **"placed N of N" is a completeness claim, not a
correctness claim.** The count was right, the placement was not, and the two gates that
passed were both asking a different question.
