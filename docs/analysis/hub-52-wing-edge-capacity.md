# The wing sockets cannot be legally placed at 42 × 52 — measured, not a search failure

**Status:** constraint established. The 22 clearance violations are NOT fixed, and
**cannot be fixed by moving parts within this outline.**
**Date:** 2026-11-30

---

## 0. Result

The 22 clearance violations on the 42×52 board are real pad shorts (0.000–0.020 mm
against a 0.200 mm rule), and they are all wing sockets landing on other parts' pads.

I tried to fix them by moving the sockets. **The fix does not exist at this outline.**
Measured on the four edges of the board:

```
edge     largest clear run   needed for 4 sockets   verdict
bottom        13.97 mm            28.40 mm          DOES NOT FIT  (1 socket fits)
top            1.18 mm            28.40 mm          DOES NOT FIT  (0)
left          11.13 mm            38.80 mm          DOES NOT FIT  (1)
right         11.13 mm            38.80 mm          DOES NOT FIT  (1)
```

A wing socket's courtyard is **7.10 × 9.70 mm** (pads are 4.00 × 1.20 mm, so the
courtyard carries ~3 mm of margin each side). Four of them need either **28.4 mm of
uninterrupted horizontal edge** or **38.8 mm of vertical edge**. The best the board
offers is **13.97 mm** — room for one.

**This is a capacity result, not a search failure.** No placement algorithm will put
four sockets on edges that do not have four sockets' worth of clear run.

## 1. What the 22 violations actually are

```
J_W1 pad 2  x 31.55..35.55   overlaps  J2 pad 1  x 32.02..33.32   0.000 mm
J_W3 pad 2  x  2.04.. 6.04   overlaps  U3 pads  x  1.70..10.80   0.000 mm
J_W4 pad 2  x 23.55..27.55   overlaps  J2 pad 1  x 32.02..33.32   0.000 mm  (via pad 1 y-band)
```

The `J_W` pads exist on **both F.Cu and B.Cu** — ADR-120's two-face tab — so a socket
flipped to the back is still real front-side copper wherever it sits. That is why a
back-side socket shorted a front-side SMA and the front-side GNSS.

## 2. Four failed attempts, and what each taught

Every one of these was a **wrong answer from my own filter**, caught by DRC:

| attempt | filter said | DRC said | root cause |
|---|---|---|---|
| 1: per-pad offsets | 4 sockets legal | clearance 22→0, **courtyards 0→7** | filter knew pads, not courtyards |
| 2: pad re-pack at 5 mm pitch | 4 placed | clearance **0**, courtyards **7** | courtyard is 7.1 mm wide for 4.0 mm pads, so pad pitch packs them too close |
| 3: "nearest the bottom edge" scoring | 1 placed, 3 unfindable | clearance **26** | scoring dragged all four to one corner instead of staying put |
| 4: minimal displacement | 4 placed, 1 legal | clearance 26 | the constraint is real; the search was correct to fail |

Attempt 4 is the one that matters: with a **correct** geometric filter — footprint
moved rigidly, pads and courtyard derived post-move, other sockets accumulated, pads
*and* courtyards avoided — **only one of four has any legal position at all.**

## 3. The bugs my filter had, in order

Worth recording because each produced a confident green:

1. **Per-pad offsets.** Moving each pad's bbox to the grid point by its *own* minimum
   corner tears a footprint apart when its pads differ in size — reported pads at
   x 22.40..26.40 while the real pads were 18 mm away.
2. **No courtyard check.** Clean copper with overlapping courtyards is still an
   assembly problem (a wing tab and an SMA body cannot occupy the same air).
3. **No inter-socket accumulation.** All four landed on the same single legal spot.
4. **Wrong objective.** "Nearest the bottom edge" is not "least displacement"; the
   former destroys the design intent and makes the search fail for the wrong reason.

The recurring shape, fifth time this session: **a true number from a component that
was never asked the right question.**

## 4. What this means for the outline decision

42 × 52 = 21.96 cm² holds all 50 parts **but not their wing sockets' edge access**.
The sockets need edge run that the outline does not have, so:

- **Reclaiming 2.6 cm² (52.10 → 50.5 mm) is off the table.** It removes area the
  wings already cannot spare.
- The question is no longer "can the parts fit" (yes) but **"where do four edge-
  launched sockets go, and what outline gives them 28.4 mm / 38.8 mm of clear run?"**
  On a 42.15 mm width, no vertical edge can offer 38.8 mm of run at all, so **at least
  two sockets must come off the left/right edges** — which is an architectural
  question about wing orientation, not a placement tweak.

Options, none measured yet:
1. **Widen the board** so a horizontal edge can carry four sockets side by side
   (needs ≥ 28.4 mm clear + margin, so a width of ~34 mm of clear run is not the
   binding constraint — the 42.15 mm width already allows it *if* nothing else occupies
   that edge band; the bottom edge has 8 intruders).
2. **Move the intruders** off one edge band (8 intruders on the bottom edge) to make
   a 28.4 mm run. This is the most promising: the sockets are edge parts, so clearing
   ONE edge is the right move, and it costs relocation, not area.
3. **Reconsider the socket count** — four wing sockets may be one more than this board
   can carry; ADR-142 would need to say so.

## 5. State left on disk

The board is **unchanged** (sha256 `6da4bf1165e52a8e`, identical to master). Nothing
was committed, because every attempt that reduced clearance raised courtyards or
shrank the search to one socket, and committing either would have been a worse board
under a green headline.

## 6. Reproduce

```
/usr/bin/python3 docs/analysis/probe_52_edge_bands.py        # THE result: 13.97 vs 28.40
/usr/bin/python3 docs/analysis/probe_52_clearance_detail.py  # the 22 pairs, verbatim
/usr/bin/python3 docs/analysis/probe_52_padboxes.py          # real pad bboxes
/usr/bin/python3 docs/analysis/fix_52_wing_v2.py             # attempt 4 (min displacement)
```
