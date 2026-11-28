# Operative outline: 42.05 × 37.99 mm = 15.97 cm²

**Status:** the consolidated number, after two independent corrections landed the
same evening from opposite ends of the problem.
**Date:** 2026-11-28
**Supersedes every earlier figure in this directory for this outline.**

---

## 0. The number, and the two errors that made it

**42.05 × 37.99 mm = 15.97 cm².** Two supercap cells, thin rigid FR-4.

It is the product of two defects found separately, each in a different dimension,
neither visible from the other:

| defect | dimension | found by | effect |
|---|---|---|---|
| width: used the module **body** (39.00) but placed by the **envelope** (39.65) | **X** | PR #589 | 41.4 → 42.05 mm |
| supercap: sized an **SMD chip** that does not exist; real part is a **radial-lead Ø8 × 20 mm cell**, and there are **two** | **Y** | this pass | 34.60 → 37.99 mm |

Neither correction would have surfaced the other. The width error was 0.65 mm and
the height error 3.39 mm, and they were found by different methods on different
faces. **A single-pass review of "the outline" would have caught neither**, because
each looks correct against its own premise.

```
X: 39.65 (envelope, not 39.00 body) + 2 × 1.2 (edge rule) = 42.05 mm
Y: 1.2 + 21.69 (F33 envelope height) + 1.5 (gap) + 10.59 (supercap) + 1.2 = 36.18
   measured pack: 37.99 mm  (the back face, not this stack, is binding)
area = 42.05 × 37.99 = 15.97 cm²
```

---

## 1. Why X grew: body vs envelope

The F33 vendor drawing gives a **39.00 ± 0.5 mm body** and separately calls out a
**0.80 mm pad protrusion** beyond that outline. The measured footprint envelope on
v11 is **39.65 mm**. My floor equation used 39.00 and my edge rule used 1.2 mm, so
the board came out at 41.40 mm — which leaves **(41.40 − 39.65) / 2 = 0.88 mm** per
side against the envelope it actually has to clear. **Below my own 1.2 mm rule.**

Correct equation:
```
39.65 + 2 × 1.2 = 42.05 mm
```
#589 also records an empirical caution that belongs in the record: **on the
committed v11 board, U2's tightest pad is 9.00 mm from a board edge.** The project
has never placed this module closer. 41.4 mm would put a pad 1.90 mm from the edge
— a 4.7× tightening against precedent, on a +33 dBm PA module with the antenna at
that same end. That does not prove 1.2 mm illegal; it means nothing has tested
anything near it, and an "0 overlaps" gate is structurally blind to it.

**Decision: use the envelope rule (42.05 mm).** A gate that cannot see the risk is
not permission to take it.

### Why "leave the fork open" is half right

PR #590 (which corrects #589 on the keep-out) argues the 41.4 vs 42.05 question
should be **left open** because it turns on a fab rule, not arithmetic. That is
right about the fab rule and wrong about where the arithmetic sits. Two separate
questions:

1. **Does 41.4 satisfy the 1.2 mm edge rule against the 39.65 envelope?**
   `(41.40 − 39.65) / 2 = 0.875 mm`. **No.** This is arithmetic and it is settled;
   41.4 fails the rule as written.
2. **Is 1.2 mm the right rule?** Unverified — it awaits the JLCPCB stiffener-inset
   answer. This is the genuine fork.

So the fork is about **the value of the rule**, not about whether 41.4 meets it.
Anyone reading "the fork is open" as "41.4 might be fine under the current rule"
is reading it wrong, and #590's own summary invites that reading by quoting
"0.88 mm on the real 39.65 mm envelope" as though it were a finding rather than a
rule violation.

Operative choice, stated as a decision rather than a discovery: **build to the rule
as written (42.05) until the fab says the rule can be smaller.** If JLCPCB permits
the stiffener flush and allows a ~0.9 mm conductor edge, 41.4 becomes legal — and
at that point the number to re-derive is the *whole floor*, not just the width,
because a smaller edge margin changes both axes.

---

## 2. Why Y grew: the supercap was the wrong part entirely

The placement set sized energy storage as a **7.00 × 2.00 mm SMD chip cell**
(0.14 cm²). That part does not exist in this design.

**Real part:** AVX/KYOCERA **SCC radial-lead cylindrical** supercapacitor,
3.3 F / 2.7 V = **SCCR20B335SRB** — Ø8 mm body, 20 mm case length, **radial lead,
standing 20 mm above the board**. Plan footprint is what v11 already carries:
`CP_Radial_D10.0mm_P5.00mm`, measured courtyard **10.59 × 10.59 = 1.12 cm²**.

**Factor of 8 too small**, and there are **two** of them:
```
ADR-006 (ACCEPTED): 2× AVX SCC 3.3F 2.7V in SERIES = 1.65 F @ 5.4 V
                    + 2× 10 kΩ balancing resistors; mass 2×1.5 g = 3.0 g
ADR-047 §3.1:       C_CAP1 ── SCAP_MID ── C_CAP2  (same string)
v11 board:          carries C_CAP1 and C_CAP2
```

One cell fits 34.60 mm. **Two do not** — the back face needs 37.99 mm.

---

## 3. The sweep, both corrections applied

Front face with the 39.65 × 21.69 envelope; back face with 1 or 2 real cells.

```
 width   cells   front_h   back_h     area
 42.05     1      35.29    32.49   14.84 cm2
 42.05     2      35.29    37.99   15.97 cm2   <- OPERATIVE
 44.00     2      35.29    37.99   16.72 cm2
 48.00     2      35.29    32.49   16.94 cm2
 50.00     2      35.29    32.49   17.65 cm2
```

Note 48 mm: widening to 48 lets the two cells sit side-by-side in one row and the
area **drops back to 16.94** at a larger width — but 16.94 > 15.97, so the narrow
tall board still wins. The minimum is genuinely at the left edge of the sweep.

**15.97 cm² is 21 % below v1 (20.14) and 72 % below v11 (57.75).**

---

## 4. Every number this directory has published, and its status

This is the "multiple values, no winner" defect class. Here is the winner named
explicitly:

| figure | source | status |
|---|---|---|
| 14.66 cm² | first pass (PR #587 era) | **withdrawn** — packer accepted impossible widths, plus mm²/cm² bug |
| 14.32 cm² | `424ca1b1` | **superseded** — wrong supercap class, body-vs-envelope width |
| 17.24 cm² | PR #588 | **superseded** — one-sided reasoning (correct for one face) |
| 18.00 cm² | `hub-area-reduction-rungs.md` | **superseded** — one-sided, same flaw |
| 14.55 cm² | PR #589 | **superseded in X+Y** — correct width fix, still one supercap |
| 15.73 cm² | `hub-findings-supercap-correction.md` | **superseded in X** — correct supercap, wrong width |
| **15.97 cm²** | **this document** | **OPERATIVE** |

Four different numbers came from four genuinely different mistakes, and two of them
(14.55 and 15.73) are each *half right*. That is the pattern to remember: **each
correction was locally correct and globally incomplete**, and the only way to see
it was to apply them together and re-measure.

---

## 5. What the mass looks like now

| board | bare board | + 2× supercap | note |
|---|---|---|---|
| v1 as built 20.14 cm² | 3.59 g @ 0.6 mm | 6.59 g | + all other parts |
| **15.97 cm² @ 0.4 mm** | **2.33 g** | **5.33 g** | + all other parts |
| 15.97 cm² @ 0.6 mm | 2.87 g | 5.87 g | safe figure until 0.4 mm is verified |

**The cell bank is 56 % of that total.** Shrinking 20.14 → 15.97 cm² saves about
1.3 g of laminate and does nothing to the 3.0 g of supercap. **Area reduction has
hit the point where the component term dominates the substrate term** — which
reframes the whole exercise and is the most useful finding of the night.

---

## 6. Decisions taken under standing authority

| # | decision | evidence | rejected | what changes it |
|---|---|---|---|---|
| 1 | **Width rule uses the ENVELOPE (39.65), not the body (39.00)** | vendor drawing's own 0.80 mm pad protrusion; measured 39.65 on v11; 41.4 leaves 0.88 mm vs a 1.2 mm rule | body-based 41.4 mm | a footprint whose pads do not protrude |
| 2 | **Two supercap cells, per ADR-006** | ADR-006 ACCEPTED; ADR-047 §3.1; v11 carries both | one cell (14.84 cm²) | an ADR superseding the bank |
| 3 | **Operative outline 42.05 × 37.99 = 15.97 cm²** | combined sweep; both faces verified 0 overlaps | 14.32 / 14.55 / 15.73 / 17.24 / 18.00 | any further part correction |
| 4 | **Do not tighten against precedent without a test** | v11's tightest module pad is 9.00 mm from an edge; nothing has tested 1.9 mm | treating 1.2 mm as proven because the rule says so | an actual placement + DRC + spatial review at that margin |
| 5 | **The 20 mm supercap height is an enclosure constraint** | radial-lead case, standing; tallest part on the board by far (F33 ≈ 3 mm) | laying it down (datasheet offers radial only) | a different part family |
| 6 | **Any total mass must carry the component caveat** | 3.0 g of cells inside a 2.33 g bare-board figure | quoting bare board as "board mass" | — |

## 7. What is still not established

- **RF corridor depth is bounded (4–12 mm), not determined.** #589 measured that
  the RF pads occupy ~5.9 mm of a 39.65 mm module at one end, so the keep-out is a
  corridor along one edge, not a blanket — at 6 mm depth the back face keeps 86 %
  usable. But the depth depends on the antenna strategy and **no datasheet
  keep-out exists in the repo**, so it is a reservation to be sized from the real
  antenna, not a measured constraint.
- **Locally-solid 50 Ω reference strip** under the ANT end is a separate
  requirement and is not modelled.
- **0.4 mm 4-layer manufacturability** — unverified; quote 0.6 mm.
- **Fab stiffener inset rule** — still an open fork (42.05 vs a wider board).
- **20 mm standing height** vs enclosure volume — unchecked.
- **Nothing routed, nothing DRC'd.** Card `t_887b843e` owns that; it has been told
  the corrected part set and outline.

---

## 8. Reproduce

```
python3 docs/analysis/hub-supercap-correction.py    # supercap cases
git show 98fae8f3 --stat                            # the width correction (#589)
python3 - <<'EOF'
import itertools
E,G=1.2,1.5
F33=("F33",39.65,21.69)
FRONT=[F33,("M10S",9.7,10.1),("MS5611",5.0,3.0),("PWR",12.0,5.0),
       ("SMA1",3.25,7.0),("SMA2",3.25,7.0)]
BACK=[("RP2040",23.5,18.0),("C3",13.2,16.6),("PAS",20,4),
      ("SC1",10.59,10.59),("SC2",10.59,10.59)]
def pack(it,W):
    o=sorted(it,key=lambda p:-(p[1]*p[2])); x=y=E; rh=0
    for n,w,h in o:
        if w+2*E>W: return None
        if x+w+E>W and x>E: y+=rh+G; x=E; rh=0
        x+=w+G; rh=max(rh,h)
    return y+rh+E
def rots(p):
    n,w,h=p; return [(n,w,h)] if abs(w-h)<1e-9 else [(n,w,h),(n,h,w)]
def best(it,W):
    return min((pack(list(c),W) or 9e9) for c in itertools.product(*[rots(p) for p in it]))
W=42.05
print("front",round(best(FRONT,W),2),"back",round(best(BACK,W),2))
print("area %.2f cm2" % (W*max(best(FRONT,W),best(BACK,W))/100))
EOF
```
