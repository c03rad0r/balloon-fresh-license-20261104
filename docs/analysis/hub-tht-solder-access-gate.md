# THT solder access is a gate now

**Status:** merged as infrastructure — script, 9 tests, blocking CI job.
**Date:** 2026-11-29

---

## 0. What broke, in one paragraph

A through-hole footprint has pads on **both** faces, but the part's **body occupies
only one**. A radial supercap mounted on the back is soldered from the **front**. If
another footprint's body sits over those pads on the front, the joint cannot be
reached with an iron. On the 42 × 38 board every pad of both supercaps was buried —
C_CAP1 by U3 (the GNSS module), C_CAP2 by D_BP3 and D_HUB1 — and **every gate in the
repo was green**.

## 1. Why no existing check caught it

`courtyards_overlap` is a **per-face** comparison. The cap's courtyard is on the back,
U3's on the front, so the two are **never compared**. The board reports zero overlaps
while a pad is 100 % hidden. No KiCad rule expresses "is the face opposite this
part's own face clear?", because that question spans two faces of one part.

The defect was found by the operator asking *"can we actually solder these?"* — not
by a check. The gate exists so that question is answered mechanically next time.

## 2. What the gate does

`scripts/tht_solder_access.py` — for every **plated** through-hole pad, derive the
solder face as the opposite of the part's body face, then measure the distance from
the pad edge to every other footprint's body **on that face**.

**Verdicts**

```
OK          opposite face clear                          -> assemble normally
TIGHT       opposite face clear by < threshold            -> iron must work around the body
IMPOSSIBLE  a body covers the opposite face               -> the joint cannot be made
            (only when BOTH faces are covered, the
             finding is reported as both-sides)
```

**Default threshold: 1.0 mm** of clear space from the pad edge. Conservative for a
hand iron, generous for paste reflow. Stated so it can be argued with rather than
hidden in a constant.

**Exit codes:** `0` all accessible · `1` any IMPOSSIBLE (or TIGHT with `--strict`) ·
`2` REFUSED, `pcbnew` unavailable. A check that cannot run is not a pass; this is the
mirror of the repo's rule against vacuous green.

## 3. Three geometry traps, each of which produced a confident wrong verdict

Every one of these was found by a test failing, and every one is now pinned by a
test that fails if the mistake returns.

### 3a. Bounding box is not a circle

Round bodies (cans, electrolytics) are drawn as `fp_circle`. A circle's **bounding
box** is much larger than the circle: a pad near the box corner is well clear of a Ø8
can yet looks covered to a bbox test. This accused a cap of burying two header pads
whose true gaps were **+1.10 mm and +0.10 mm** — a false alarm about a board that was
fine.

Fixed by measuring circles as circles. Non-circular bodies still use their fab-layer
box, which **overstates** a non-rectangular part — so the gate errs toward flagging.
A false alarm is recoverable; a hidden joint is not. Documented, not silently assumed.

### 3b. The body is the largest circle, not the first one

Footprints carry a small pin-1 marker circle (r = 0.30 mm on the supercap). Taking the
first circle used the marker as the body and reported a **−0.75 mm cover** on a pad
that was **+0.10 mm clear**.

### 3c. Coordinate frame differs between loaded and in-memory footprints

The worst one, and it only shows up in synthetic tests:

```
synthetic footprint at (20, 20):  GetCenter() -> (0, 0)        bbox -4.05..4.05
loaded from disk at (14.89,...):  GetCenter() -> (14.895,...)  bbox 10.85..18.95
```

A gate assuming absolute coordinates measured every synthetic body at the **board
origin**, so pads that were buried read as clear. Detected by comparing the shape's
centre against the footprint position and normalising to board coordinates.

Also: radius taken from the bbox is inflated by half the stroke width (a Ø8 body
measures **4.05**, not 4.00). Radius now comes from centre→end, which is exact.

### 3d. NPTH holes are skipped

Nothing is soldered to an NPTH mounting hole, so it cannot be inaccessible. Counting
them produced **10 false positives of 17** in the first audit pass.

## 4. Verified behaviour

```
$ /usr/bin/python3 scripts/tht_solder_access.py <42x38, 39 parts>
  IMPOSSIBLE  J_HUB_PV  pad 1  body front -> solder back   opposite (back) covered by U7
  IMPOSSIBLE  C_CAP1    pad 1  body back  -> solder front   opposite (front) covered by U3
  IMPOSSIBLE  C_CAP1    pad 2  body back  -> solder front   opposite (front) covered by U3
  IMPOSSIBLE  C_CAP2    pad 1  body back  -> solder front   opposite (front) covered by U6
  IMPOSSIBLE  C_CAP2    pad 2  body back  -> solder front   opposite (front) covered by D_BP3,D_HUB1
  9 THT pads checked, 5 IMPOSSIBLE, 1 TIGHT (threshold 1.0 mm)
RESULT: FAIL                                       exit 1

$ /usr/bin/python3 scripts/tht_solder_access.py <42x46, 45 parts>
  15 THT pads checked, 0 IMPOSSIBLE, 3 TIGHT (threshold 1.0 mm)
RESULT: PASS                                       exit 0

$ python3 scripts/tht_solder_access.py <any board>     # no pcbnew on this interpreter
REFUSED: pcbnew is not importable, so no board was measured.
         This is NOT a pass.                        exit 2
```

The three TIGHT findings on the good board are `J_PROG` pad 1 (+0.10 mm) and both
`C_CAP2` pads (+0.80, +0.86). They are **passing, not clean** — the tightest iron
access on the board, and worth a look before first article.

## 4b. Reconciled with the second gate (#618) — they disagreed, now they don't

Two THT gates were merged the same week: this one (#617, pcbnew) and
`tracker/hardware/tht_access.py` (#618, stdlib text parse). They returned
**different defect counts on the same board — 5 vs 4** — which is this repo's
recurring "two records, no winner" defect, this time created by us.

**The cause was a rule difference, not a parser bug.** Measured on `C_CAP2` pad 1
of the 42×38 board:

```
pad centre (20.195, 31.495)   pad radius 0.800
U6 fab outline stroke  x 20.95..21.05  y 29.14..33.49
   -> pad CENTRE is 0.755 mm clear of U6
   -> U6's 0.1 mm outline stroke grazes the pad EDGE by 0.050 mm
```

This gate treated *any* fab-shape overlap as "body covers the pad" and said
IMPOSSIBLE. The other gate requires the pad centre inside a body. **The other gate
was right**: an iron can reach a joint whose edge is grazed by a printed outline.
It also disconfirmed an assertion I had already published — that `C_CAP2` pad 1 was
buried. It was not.

**Shared rule, now in both:**

> IMPOSSIBLE requires the pad **centre** inside a body region, **or** an intrusion
> reaching **half** the pad. Anything less is TIGHT, carrying the measured number.

Pinned by `test_agrees_with_the_text_parse_gate` (both boards, both gates, same
verdict) and `test_graze_by_an_outline_stroke_is_not_impossible`. Measured after
the fix:

```
42x38   gate A exit 1 (4 unreachable)   gate B exit 1 (4 IMPOSSIBLE)   AGREE
42x46   gate A exit 0 (PASS)            gate B exit 0 (PASS)           AGREE
```

Mutation-checked both ways: neutering this gate's `verdict_for()` call makes it
report **PASS on the unbuildable board**, and 3 tests fail — including the
cross-gate agreement test. Restored, 12 pass.

## 5. The 12 tests

Real boards as fixtures, so the assertions are measured reality:

| test | asserts |
|---|---|
| `test_the_board_that_shipped_broken_is_caught` | 42×38 → exactly 5 IMPOSSIBLE incl. all four cap pads |
| `test_the_board_that_fixed_it_passes` | 42×46 → 0 IMPOSSIBLE |
| `test_caps_are_solderable_on_the_good_board` | the operator's actual question: caps body-back, solder-front, not impossible |
| `test_npth_mounting_holes_are_not_counted` | only PTH pads are audited |
| `test_pad_at_circle_bbox_corner_is_not_covered` | trap 3a, paired with its inverse |
| `test_pad_under_the_circle_centre_is_covered` | the same geometry moved inside the can → IMPOSSIBLE |
| `test_body_is_the_largest_circle_not_the_pin1_marker` | trap 3b |
| `test_impossible_requires_both_faces_covered` | one covered face is TIGHT, not IMPOSSIBLE |
| `test_refuses_rather_than_passing_without_pcbnew` | exit 2, not a silent pass |

**Every pass assertion is paired with a failure assertion on nearly identical input**,
so a gate that always returns "OK" cannot pass this file.

## 6. CI wiring — blocking, and fail-closed

`.github/workflows/ci-host-tests.yml`, `pcb-pipeline` job (the one job with KiCad 9
bindings):

```yaml
- name: THT solder-access gate (blocking)
  run: /usr/bin/python3 -m pytest tests/test_tht_solder_access.py -v --tb=short \
         --junitxml="$RUNNER_TEMP/tht-solder-access.xml"

- name: Assert the THT solder-access checks actually ran
  run: /usr/bin/python3 scripts/assert_board_checks_ran.py \
         "$RUNNER_TEMP/tht-solder-access.xml" --require <all 9 case names>
```

**Blocking, not `continue-on-error`.** The pad audit above is non-blocking because the
canonical board carries 8 known errors and a permanently-red gate gets ignored. This
gate passes on both boards that exist today, so there is **no backlog to grandfather**
— and a hidden solder joint is not a cosmetic defect.

**Fail-closed** via the repo's existing `assert_board_checks_ran.py`: a skip, an
absent case, or an early exit shows up as `absent`/`skipped` and the step fails. A
skip is a missing check, not a pass.

Verified both directions: 9/9 required → `exit 0`; one non-existent case required →
`REFUSING: ... A skip is not a pass`, `exit 1`.

`test.yml`'s host job excludes this file by name, the same way it excludes the other
two pcbnew-dependent suites, so it does not silently skip there and vanish.

## 7. What this gate does NOT catch

- **Iron tip diameter.** "Clear of bodies" is necessary, not sufficient. A 1.0 mm gap
  is passable with a fine tip and not with a 2.4 mm chisel. Not modelled.
- **Solder-side height.** A 20 mm standing can next to a module is a mechanical
  clearance question, not a 2D one.
- **Reflow vs hand.** The threshold is one number for both; paste reflow tolerates
  less room than an iron, so 1.0 mm is conservative for reflow and tight for a big tip.
- **Tracks and zones.** None exist on a placement-only board, so nothing is said about
  a track blocking an iron approach.
- **Non-circular bodies are boxed**, which over-reports. A connector whose body is
  L-shaped is treated as its full rectangle.

## 8. Reproduce

```
/usr/bin/python3 scripts/tht_solder_access.py <board.kicad_pcb>          # report
/usr/bin/python3 scripts/tht_solder_access.py <board> --strict           # TIGHT fails too
/usr/bin/python3 -m pytest tests/test_tht_solder_access.py -v           # 9 tests
```

Requires an interpreter with KiCad bindings (`/usr/bin/python3` here, pcbnew 9.x).
