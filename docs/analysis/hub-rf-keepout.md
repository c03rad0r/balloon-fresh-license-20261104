# RF keep-out on a reduced hub: measured, and the claim refuted

> **STATUS: ANALYSIS, PARTLY SUPERSEDED — read
> `hub-rf-keepout-correction.md` alongside this.**
>
> After this was merged, a parallel audit and a direct datasheet text scan
> established that **the F33 datasheet contains no keep-out rule at all**. The
> "6 mm corridor" in §2 below is therefore a **planning allowance, not a
> specification**, and its 10–24 % cost is conditional on the antenna strategy
> rather than a datasheet input. The conclusion that the keep-out does **not**
> blanket the opposite face, and that the back-side placement is valid, stands.
>
> §4's width fork also stands, but is **conditional**: 41.4 mm is legal only if
> the stiffener may run flush to the board edge. See the correction document.
>
> No outline is frozen and nothing is ordered.
> This is the measurement the chip-level floor study named as "the largest
> unmodelled risk".

---

## 0. Headline

The 41.4 × 34.6 study stated:

> "On a 41.4 × 34.6 board the F33's keep-out covers most of the opposite face,
> which would invalidate part of the back-side placement."

**Both halves of that are wrong, in opposite directions.**

1. **The keep-out does not cover most of the opposite face.** It is a corridor
   at one end, because the RF pads are at one end of the module. It costs
   **10–24 % of one face**, not 62 %.
2. **But 41.4 mm wide is itself not legal.** The study used the module **body**
   (39.00 mm) plus margins; the measured footprint **envelope** is **39.65 mm**.
   At 41.4 mm that leaves **0.88 mm** per side — below the study's own 1.2 mm
   edge rule.

**Corrected width: 42.05 mm** (envelope 39.65 + 2 × 1.2), or **42.65 mm** with the
1.5 mm flex conductor-to-edge figure the consultant review supplied.

---

## 1. Ground truth used

All measured from the committed files, not assumed:

| Quantity | Value | Source |
|---|---|---|
| U2 footprint envelope on v11 | **39.65 × 22.30 mm** | `pcbnew`, 18 pads |
| Module body (vendor callout) | 39.00 ±0.5 × 21.00 ±0.5 mm | NiceRF V1.3, via `F33-LANDPATTERN-VERIFICATION.md` |
| RF pad 9 (ANT) position | x = +15.7156, y = +10.5000 | vendor frame |
| RF pad 10 (ANT-2G4) position | x = +11.7867, y = +10.5000 | vendor frame |
| On the v11 board | pads at x 45.57 / 41.64, both y 30.65 | `pcbnew` |
| Net on pads 9/10 | **empty** — board is unrouted | `pcbnew` |

**The key fact the claim missed:** pads 9 and 10 are **adjacent at the same end**
of the module, 3.93 mm apart. The RF energy is in roughly **5.9 mm of a 39.6 mm
module length** — the other 34 mm is digital/power and carries no antenna
restriction.

## 2. So what the keep-out actually is

The module nearly fills the width (39.65 of 41.40 mm). Its ANT end therefore
faces a **side edge**, and the keep-out is a **vertical corridor along that edge**,
not a blanket over the face.

| Corridor depth | Area | Share of a 14.32 cm² board |
|---|---|---|
| 4 mm | 1.38 cm² | 10 % |
| 6 mm | 2.08 cm² | 14 % |
| 8 mm | 2.77 cm² | 19 % |
| 10 mm | 3.46 cm² | 24 % |
| 12 mm | 4.15 cm² | 29 % |

**Treating the keep-out as the whole module footprint gives 8.84 cm² = 62 % —
an overstatement of roughly 4.3×.**

## 3. Does it invalidate the back-side placement? No.

A back-side part sitting **under** the module is not blocked by the module; it is
on the other side of the laminate. Only the RF corridor constrains both faces,
because the reference plane and keep-out must be clear on every layer.

At a 6 mm corridor: **12.25 of 14.32 cm² remain usable (86 %).**
At 8 mm: **11.56 cm² (81 %).**

**The back-side placement survives.** The claim is refuted, not merely softened.

## 4. But 41.4 mm is too narrow — the real finding

The study's width equation was:

```
39.00 (BODY) + 2 × 1.2 (edge) = 41.40 mm
```

The measured envelope is 39.65 mm, which includes the pad land protrusion the
vendor drawing calls out at 0.80 mm:

| Basis | Width | Note |
|---|---|---|
| body 39.00 + 2×1.2 | 41.40 | **what the study used — 0.88 mm/side on the real envelope** |
| envelope 39.65 + 2×1.2 | **42.05** | honours the study's own edge rule |
| envelope 39.65 + 2×1.5 | 42.65 | the flex conductor-to-edge figure |

This is not a rounding quibble. **The study's own 1.2 mm rule is violated by its
own answer**, because it measured the body and placed by the envelope.

### Empirical precedent, stated as a caution

On the committed v11 board, U2's **tightest pad is 9.00 mm from a board edge**.
The project has never placed this module closer than 9 mm. 41.4 mm would put a
pad **1.90 mm** from the edge — a 4.7× reduction from precedent, on a 2 W PA
module at +33 dBm, with the antenna at that same end.

That does not prove 1.2 mm is illegal. It does mean **nobody has tested a
pad-to-edge distance anywhere near this tight for this module**, and the study's
"0 overlaps ⇒ done" gate cannot see it.

## 5. What this changes

| Item | Before | After |
|---|---|---|
| Floor width | 41.40 mm | **42.05 mm** (42.65 with 1.5 mm flex edge) |
| Keep-out share of face | "most of the opposite face" (62 % assumed) | **10–24 %** |
| Back-side placement | "invalidated" | **survives at 81–86 % usable** |

Area at 42.05 × 34.60 = **14.55 cm²** — still ~75 % below v11's 57.75 and 28 %
below v1's 20.14. The conclusion that the board can be much smaller stands; the
specific 14.32 figure does not.

## 6. What is still NOT modelled

Stated plainly so this is not mistaken for complete:

1. **The corridor depth is bounded, not determined.** I computed 4–12 mm; the
   actual requirement depends on the antenna implementation (external coax via
   the SMA vs a module-fed antenna) and no datasheet keep-out was found in the
   repo. **Pick the antenna strategy, then the depth follows.**
2. **The reference-plane requirement.** A 50 Ω feed needs a **locally solid,
   continuous** reference under it — a hatched plane is not a valid reference.
   That is a strip along the feed, not a corridor, and it is not measured here.
3. **Thermal.** A 2 W PA at the corridor edge with the antenna at that same end
   is the worst case for a thermal/keep-out interaction. Not measured.
4. **41.4 vs 42.05 changes the height question** only if the extra 0.65 mm lets a
   part move; it does not obviously do so. Unverified.

## 7. Reproduction

```
cd <repo>/tracker/hardware
/usr/bin/python3 ../../docs/analysis/hub-f33-rf-pads.py      # RF pad geometry
/usr/bin/python3 ../../docs/analysis/hub-f33-edge-precedent.py  # edge distances on v11
python3 ../../docs/analysis/hub-rf-keepout.py                # the keep-out arithmetic
/home/c08r4d0r/venvs/kicad/bin/python ../../docs/analysis/hub-rf-keepout-figure.py
```

`pcbnew` is in the distro python (`/usr/bin/python3`, 9.0.9); `pcbnew` +
`matplotlib` together are in `/home/c08r4d0r/venvs/kicad`. The arithmetic script
needs neither, so it runs under any python3.


## 8. How this reconciles with the other area documents

Master currently carries three area documents that quote different numbers.
They are not equally valid, and the difference is not stylistic:

| Document | Outline claimed | Status |
|---|---|---|
| `hub-50x50-feasibility.md` (#587) | 50 x 50 rejected | **holds** — parts exceed the interior |
| `hub-chip-level-floor.md` (424ca1b1) | 41.4 x 34.6 = 14.32 cm² | **width basis wrong** — see §4 |
| `hub-area-reduction-rungs.md` (#588) | 45.0 x 40.0 = 18.00 cm² | **conditional on supercap MPN** |
| this document | **42.05 x 34.60 = 14.55 cm²** | minimum width; supercap still open |

The 41.4 vs 42.05 difference is a real defect with a clean cause: body 39.00 used
as the placement width, envelope 39.65 as the actual one. Both documents otherwise
agree that the board can be far smaller than v11.

**The unresolved conflict is the supercap.** #588 established that a real
1 F / 5.5 V part is 4.20-4.41 cm², not the 0.36 cm² placeholder; the chip-level
study used a "3.3F SCC, 7 x 2" part. Until an MPN is chosen, **neither 14.32 nor
14.55 nor 18.00 is a final number.** This is recorded rather than resolved because
resolving it requires a purchasing decision, not a measurement.

## 9. Correction record

| Claim | Where | Status |
|---|---|---|
| "F33 keep-out covers most of the opposite face" | `hub-chip-level-floor.md` §6 | **refuted** — it is a 10–24 % corridor; ANT is at one end |
| "invalidates part of the back-side placement" | same | **refuted** — 81–86 % of the back face stays usable |
| "floor width = 39.00 + 2×1.2 = 41.40 mm" | same | **wrong basis** — 39.00 is the body; envelope is 39.65 → 42.05 mm |
| "14.32 cm²" | same | **superseded** by 14.55 cm² at 42.05 × 34.60 |
