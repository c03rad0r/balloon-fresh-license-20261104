# Verification of the operative outline, and the RF keep-out finding

**Status:** measurement. Third-party verification of `hub-operative-outline.md`
(`3b5fba5a`), plus the consolidated record of the RF keep-out work.
**Date:** 2026-11-28

---

## 0. Headline

I was asked to verify the two commits that landed while I worked, because master
had carried three different wrong area numbers in one evening.

**`hub-operative-outline.md` is substantially better sourced than its
predecessors** — it cites ADR-006 and ADR-047, which check out (ADR-006 does say
2× AVX SCC 3.3F 2.7V in series, 1.65 F @ 5.4 V, 3.0 g). But verification finds
**three defects**, one of which changes the number:

1. **The document contradicts itself by 0.89 mm.** Its stated front-side stack is
   `1.2 + 21.69 + 1.5 + 10.59 + 1.2 = 36.18 mm`, but its own sweep table lists
   `front_h = 35.29` for the same case. Both cannot be right.
2. **The supercap orientation is unstated and it is worth 1.92 cm².** A Ø8 × 20 mm
   radial cell standing **upright** costs 0.64 cm² of board per cell; laid **flat**
   it costs 1.60 cm². Two cells: **1.28 cm² vs 3.20 cm² — a 2.5× difference.**
   The 37.99 mm height only arises if the cells lie flat. The measured v11 pads
   (10.81 × 10.55 mm, 2 THT each) are consistent with **upright** cells.
3. **The ADR-006 supercap is not in stock form.** v11 carries `C_CAP1`/`C_CAP2` at
   ~10.8 × 10.6 mm THT, which matches ADR-006's two cells. v1 carries a single
   `1F 5.5V` at 5.0 × 1.5 mm — a different part entirely. Any outline derived from
   v1's supercap is derived from a part the current design does not use.

**Verdict: 15.97 cm² is arithmetic-correct as 42.05 × 37.99, but 37.99 is not yet
established.** It depends on a supercap orientation nobody has chosen. The range
that survives verification is **14.84 cm² (upright) to 15.97 cm² (flat)**.

---

## 1. What checks out

| Claim | Verified |
|---|---|
| ADR-006: 2× AVX SCC 3.3F 2.7V in series = 1.65 F @ 5.4 V, mass 3.0 g | **yes** — `docs/adr/006-supercapacitor-power.md:27,44,65` |
| v11 carries two supercap cells | **yes** — `C_CAP1`, `C_CAP2`, 2 THT pads each |
| Two cells do not fit the 34.60 mm height if laid flat | **yes** — that is what forces 37.99 |
| `42.05 × 37.99 = 15.97 cm²` | **yes** — exact |
| Width 42.05 mm = 39.65 envelope + 2 × 1.2 | **yes** — matches my own measurement in PR #589 |
| Widening to 48 mm to put the cells side-by-side gives 16.94 > 15.97 | **yes**, internally consistent |
| 15.97 is 21 % below v1 and 72 % below v11 | **yes** |

So the *method* is sound and the width correction is right. The defect is in the
height premise, not the arithmetic.

## 2. The 0.89 mm self-contradiction

```
stated stack:  1.2 + 21.69 + 1.5 + 10.59 + 1.2 = 36.18 mm
sweep table:   front_h = 35.29 mm   (same case, 2 cells)
difference:    0.89 mm
```

Both appear in the same document. One of them is wrong and the document does not
say which. This is exactly the "contradiction that names no winner" defect class
AGENTS.md calls a defect rather than an ambiguity.

## 3. The supercap orientation question — worth 1.92 cm²

ADR-006 specifies **2 × AVX SCC 3.3F 2.7V**, a radial-leaded cell of roughly
Ø8 × 20 mm. Its board cost depends entirely on how it is mounted:

| Orientation | Footprint per cell | Two cells | Height above board |
|---|---|---|---|
| **Upright** (radial lead, body vertical) | 8 × 8 = 0.64 cm² | **1.28 cm²** | 20 mm |
| **Flat** (axis in-plane) | 8 × 20 = 1.60 cm² | **3.20 cm²** | 8 mm |

**Difference: 1.92 cm² on the board, 2.5×.**

The operative document's 37.99 mm height only arises with **flat** cells — a
20 mm in-plane axis is what pushes the back face past 34.60 mm. It never states
this assumption.

**Measured evidence points the other way.** On v11, `C_CAP1`/`C_CAP2` have pad
spans of **10.81 × 10.55 mm** with two through-hole pads each. That is consistent
with a Ø8 body plus lead lands — an **upright** cell. A flat cell with a 20 mm
axis would show a much longer pad span in one direction.

So the committed board appears to mount them **upright**, which is the *smaller*
option, and the operative outline may be pessimistic rather than optimistic for
once.

**But this is an inference from pad geometry, not a drawing.** Confirm against the
AVX SCC land pattern or the v11 fab drawing before freezing either number.

## 4. The RF keep-out finding, consolidated

This is the question I was originally asked to answer. Recorded here in one place
because it took three documents to get right.

### 4.1 The claim under test

The chip-level floor study named it as "the largest unmodelled risk":

> "On a 41.4 × 34.6 board the F33's keep-out covers most of the opposite face,
> which would invalidate part of the back-side placement."

### 4.2 What is actually in the datasheet: nothing

Verified directly, not by trusting an audit:

```
pdftotext docs/f33-module/LoRa2021F33-2G4-datasheet-v1.1.pdf
  -> 12,115 chars extracted (real text layer, not a raster scan)
  -> keyword scan for keep.?out|clearance|forbid|avoid|must not|do not|antenna
  -> 4 hits, ALL of them pin descriptions:
       "9  ANT     Sub-GHz Antenna Port, External 50Ω Antenna"
       "10 ANT-2G4 2.4 GHz Antenna Port, External 50Ω Antenna"
```

**There is no keep-out, no clearance rule, no "avoid placing" instruction.** The
only antenna guidance is that both ports take an **external 50 Ω antenna**.

### 4.3 Three wrong answers before the right one

Worth recording because each looked correct against its own premise:

| Answer | Status | Why it looked right |
|---|---|---|
| "keep-out covers most of the opposite face" — 8.84 cm², 62 % | **wrong** | treated the module footprint as the keep-out |
| "a 6 mm corridor at one end" — 10–24 % | **wrong as presented** | the depth was my own allowance, not a spec; I published it as a measurement |
| "there is no keep-out at all" | **correct** | confirmed by direct datasheet text scan |

The second one is mine (PR #589) and it is the instructive error: I had just
corrected someone else for inventing a constraint, then invented a number for the
same constraint. **A prudent allowance and a specification are different things and
must be labelled differently.**

### 4.4 What the RF geometry actually says

Measured from the committed files, which is what *does* constrain the layout:

- RF pads **9 (ANT)** and **10 (ANT-2G4)** are **adjacent, 3.93 mm apart**, at
  vendor-frame x = +15.72 / +11.79, both y = +10.50
- on v11: x 45.57 / 41.64, both y 30.65
- both pads have **no net** — the board is unrouted
- the RF energy occupies **~5.9 mm of a 39.6 mm module length**; the other 34 mm
  is digital/power

**Consequence:** the antenna is at one end, so any real constraint is local to that
end facing a board edge — not a blanket over the opposite face. **The back-side
placement is valid.** That conclusion is robust; only its *cost* was ever in doubt.

### 4.5 The separate, real finding: 41.4 mm was too narrow

Independent of the keep-out question:

| Basis | Width |
|---|---|
| body 39.00 + 2 × 1.2 | 41.40 mm → **0.88 mm on the real 39.65 mm envelope** |
| envelope 39.65 + 2 × 1.2 | **42.05 mm** |
| envelope 39.65 + 2 × 1.5 | 42.65 mm |

The original equation measured the **body** and placed by the **envelope**, so its
own 1.2 mm rule was violated by 0.32 mm per side. 42.05 mm is now agreed in both
the operative document and mine.

**Empirical caution:** on v11, U2's tightest pad sits **9.00 mm** from a board
edge. 42.05 mm puts a pad **2.2 mm** from it — a 4× tightening on a 2 W PA at
+33 dBm. Not disqualifying, but untested, and neither an "0 overlaps" gate nor a
DRC with no minimum set can see it.

## 5. What is settled, and what is not

| Question | Answer | Confidence |
|---|---|---|
| Is there an F33 keep-out in the datasheet? | **No** | high — direct text scan |
| Does a keep-out blanket the opposite face? | **No** | high — measured RF pad positions |
| Is the back-side placement valid? | **Yes** | high |
| Is the RF constraint cost zero? | **Effectively, until an antenna strategy is chosen** | medium |
| Is 42.05 mm the right width? | **Yes**, on the 1.2 mm edge rule | high |
| Is 37.99 mm the right height? | **Unresolved** — depends on supercap orientation | **low** |
| Is 15.97 cm² operative? | **Conditional** — 14.84 to 15.97 depending on that | **low** |

## 6. Recommendation

**Do not freeze 15.97 cm².** Two things resolve it, both cheap and neither a
measurement of the board:

1. **Decide the supercap orientation.** Upright (Ø8 disc, 0.64 cm²/cell, 20 mm tall)
   vs flat (8 × 20, 1.60 cm²/cell, 8 mm tall). This is an enclosure-height
   decision, not a PCB one, and it is worth 1.92 cm² of board.
2. **Confirm the AVX SCC land pattern** against `docs/adr/006-supercapacitor-power.md`
   and the v11 fab drawing, to settle whether the committed cells are upright.

Until then the defensible statement is: **~15 cm², ±1 cm², on 42.05 mm width.**

## 7. Reproduction

```
pdftotext docs/f33-module/LoRa2021F33-2G4-datasheet-v1.1.pdf - | \
  grep -iE "keep.?out|clearance|forbid|avoid|must not|do not|antenna"

cd tracker/hardware
/usr/bin/python3 ../../docs/analysis/hub-f33-rf-pads.py       # RF pad geometry
/usr/bin/python3 ../../docs/analysis/hub-f33-edge-precedent.py # edge distances
/usr/bin/python3 ../../docs/analysis/hub-supercap-verify.py    # cap geometry
```

## 8. Correction record

| Claim | Where | Status |
|---|---|---|
| "keep-out covers most of the opposite face" | `hub-chip-level-floor.md` §6 | refuted — footprint ≠ keep-out |
| "6 mm corridor, 10–24 % cost" | my PR #589 | downgraded — allowance, not spec |
| "there is no F33 keep-out" | `hub-rf-keepout-audit.md` | **confirmed** |
| "41.4 mm floor width" | `hub-chip-level-floor.md` | wrong — body vs envelope → 42.05 |
| "37.99 mm height = 15.97 cm²" | `hub-operative-outline.md` | **conditional** — self-contradicts by 0.89 mm and assumes unstated flat supercaps |
| "15.97 cm² operative" | same | **not frozen** — range 14.84–15.97 |
