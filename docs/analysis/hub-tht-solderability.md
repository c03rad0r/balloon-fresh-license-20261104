# The supercap joints are not solderable as placed — cross-face THT access

**Status:** defect found and fixed. Corrects `hub-full-placement.md` on master.
**Date:** 2026-11-29
**Found by:** asking whether the cap leads can actually be soldered.

---

## 0. The answer, plainly

**The leads do pass through the board — but the pads were not accessible.**

Both caps are **radial through-hole**, body on the **BACK** face, so the lead passes
through and every joint must be made on the **FRONT**. On master's 42 × 38 board the
front face is occupied exactly where those pads are:

| cap | pad | front-face blocker | clearance from pad edge |
|---|---|---|---|
| C_CAP1 | 1 | **U3** (MAX-M10S) | **−0.80 mm** (pad inside U3's courtyard) |
| C_CAP1 | 2 | **U3** | **−0.80 mm** |
| C_CAP2 | 1 | **D_BP3** | **−0.35 mm** |
| C_CAP2 | 2 | **D_BP3** | **−0.80 mm** |

U3's front courtyard spans **x 0.91–11.59, y 24.09–34.38**. C_CAP1's pads are at
(8.10, 31.49) and (4.89, 31.49) — both well inside it.

## 1. Why every gate missed it

**`courtyards_overlap` is a per-face rule.** The caps' courtyards are on the back;
U3's is on the front. They never appear in the same comparison, so the board passed
with **zero overlaps** and I reported it as clean.

That is the second time this session a gate returned a *true* answer to the *wrong*
question. The first was the 29 "cosmetic" DRC items hiding a 1.8 mm pitch error.

The missing rule is not a DRC rule and cannot be one: a through-hole part's *body*
occupies one face while its *joints* occupy the other, so the two must be checked
**as a pair**, across faces. Nothing in KiCad's rule set expresses that.

## 2. The pads themselves are correct

Worth stating because it was the obvious suspect:

```
pad 1: THT plated   0.70 mm drill   F.Cu=True  B.Cu=True   F.Mask=True  B.Mask=True
pad 2: THT plated   0.70 mm drill   F.Cu=True  B.Cu=True   F.Mask=True  B.Mask=True
annular ring 0.45 mm, pad 1.60 mm square
```

Copper on both faces, **solder mask open on both faces**, 0.45 mm annular ring on a
0.70 mm drill for a 0.6 mm lead. The footprint is right. The **placement** is wrong.

## 3. The fix: move the caps, and it needs the 46 mm board

Relocating is not a nudge — at 42 × 38 **there is no room for both**. Measured, not
guessed: the search found a clear position for C_CAP1 and **none for C_CAP2**.

At **42.15 × 46.10 mm** both fit, and the result is verified:

```
42x38 (merged, as committed)        42x46 (caps relocated)
  C_CAP1 pad 1: BLOCKED by U3 -0.80    C_CAP1 pad 1: clear on the front face
  C_CAP1 pad 2: BLOCKED by U3 -0.80    C_CAP1 pad 2: clear on the front face
  C_CAP2 pad 1: BLOCKED by D_BP3 -0.35 C_CAP2 pad 1: clear on the front face
  C_CAP2 pad 2: BLOCKED by D_BP3 -0.80 C_CAP2 pad 2: clear on the front face
```

New positions: C_CAP1 (14.89, 24.39), C_CAP2 (23.89, 24.39), **both still body-on-
back** with 3.20 mm pitch and 0.70 mm drill unchanged.

## 4. What this means for the numbers

This is the third independent line of evidence pointing at the same conclusion:

1. The **height sweep** said the full functional set needs 46 mm.
2. The **THT audit** says the caps cannot be soldered at 38 mm.
3. Both fail for the same reason — **the 42 × 38 outline is too full**, at 74%/64%
   courtyard occupancy, to leave room for parts whose *far face* must also be clear.

So **16.05 cm² was never a buildable board.** It was a correct pack of top-face
geometry that ignored what through-hole parts need on the other side. The honest
figure is **19.43 cm²** (42.15 × 46.10), still 66% below v11 and 3.6% below v1.

## 5. The new gate

`hub-tht-audit.py` — for every THT footprint, it takes the body face, derives the
required solder face as the opposite, and checks that face for:
- another part's **courtyard** over the pad (assembly exclusion)
- another part's **body** over the pad (physically impossible, not just tight)
- the least clearance from the pad edge to any obstruction

Threshold used: **1.0 mm** clear from pad edge. Below that it flags. This is
conservative for a hand iron and generous for reflow-with-paste; the number is a
policy choice, stated here so it can be argued with.

**It reports 7 inaccessible THT pads on master's board** — the 4 cap pads above plus
`J_HUB_PV` pads 1, 2 and 5 (blocked by U7 at −0.85 mm and C_MON at 0.80 mm).

## 6. Reproduction

```
/usr/bin/python3 docs/analysis/hub-tht-audit.py          # finds all violations
/usr/bin/python3 docs/analysis/hub-cap-relocate.py       # searches for clear positions
/usr/bin/python3 docs/analysis/hub-cap-access-check.py   # proves the result
```

## 7. Not done

- **`J_HUB_PV` is still blocked** (3 pads, by U7 and C_MON). The header is
  edge-mounted and its joint face is the back; that needs the same treatment and is
  not fixed here.
- **No routing.** ADR-120 R3.
- **Not order-ready.**
