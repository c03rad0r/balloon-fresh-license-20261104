# Verification of the chip-level placement gate (`e3ab10f5`)

**Status:** independent verification. I did not author this branch.
**Branch:** `origin/chip-level-placement`, head `e3ab10f5`
**Date:** 2026-11-28

---

## 0. Verdict

The gate **produced a real board and its geometry assertions hold.** It is much
stronger than a claim. But it has **two named defects** and should not be treated
as order-ready.

| Check | Result |
|---|---|
| Board file exists, loads | **yes** — 45,438 bytes, SHA256 `93279758…a923` matches its own commit message |
| Footprint count | **9** |
| Overlapping pairs, front face | **0** |
| Overlapping pairs, back face | **0** |
| Outline | **42.15 × 38.09 mm = 16.05 cm²** (edge bbox incl. 0.15 mm stroke → nominal 42.0 × 37.94) |
| Supercap land pattern | **`CP_Radial_D8.0mm_P5.00mm`, pitch 5.00 mm** |
| Supercap on the right face | yes — both on BACK, matching the two-face sweep |

## 1. What it got right

- **A real `.kicad_pcb` was produced**, not a picture. It loads under `pcbnew`
  and its SHA256 matches what the commit claims.
- **Zero footprint-bbox overlaps on either face**, verified independently by
  pairwise test across different references — not by trusting its own assertion
  script.
- **It fixed the diameter but not the pitch**: it moved from
  `CP_Radial_D10.0mm_P5.00mm` to **`CP_Radial_D8.0mm_P5.00mm`**. The Ø8 correction
  is real progress and matches the datasheet's D=8. See defect 1 for what it missed.
- **It put both supercaps on the BACK face**, which is what the two-face sweep in
  `df0c1e57` requires. That is a genuine correction of v11's front-face placement.
- **It documents DRC honestly**: 29 violations reported as "cosmetic/expected"
  (silk over copper, lib_footprint_issues) with 0 unconnected items, rather than
  claiming a clean run.

## 2. Defect 1 — the supercap pitch is still wrong

```
footprint : CP_Radial_D8.0mm_P5.00mm   -> P = 5.00 mm
part      : SCCR20B335SRB              -> P = 3.20 mm  (D8, L20, d0.6)
```

The datasheet mechanical table is explicit: `D 8 → P 3.2 → d 0.6`.
**A Ø8 body with a 5.00 mm pitch does not exist in the SCC series.** This is the
same defect class as `CP_Radial_D10.0mm_P5.00mm`, one size down: the *diameter* was
corrected, the *pitch* was not, and the two are stated together in one table.

Practical consequence: the part still will not seat. Lead diameter is also wrong —
drill is 1.00 mm against a 0.6 mm lead, which is a poor solder joint even if the
pitch were right.

## 3. Defect 2 — it places 9 footprints, not a board

The 9 placed parts are the large ones: F33, MAX-M10S, MS5611, 2× SMA, RP2040-Zero,
ESP32-C3-MINI-1, 2× supercap. The v11 board it replaces carries **49 footprints**.

The ~40 passives (decoupling, balancing resistors per ADR-006, dividers, D1/BAT54,
the LDO TPS7A02, connectors J_PROG/J_HUB_PV/J_VCC/J_W1–W4) are **not placed**.

That means:
- **The "0 overlapping pairs" result is nearly trivial** — 9 parts with generous
  spacing cannot overlap. It says nothing about whether 49 can be packed in 16 cm².
- **The real packing question is unanswered.** 9 large parts is approximately the
  part list that produced 15.14 cm²; adding 40 passives to the same outline is the
  actual test, and it is the test every previous attempt failed.
- The proof document does not state this limitation. Its assertion table reads as
  though placement is complete.

## 4. What this means for status

The gate is **a validated floorplan for the large parts**, not a placement of the
board. That is a real and useful result — it establishes the big parts fit 42.0 ×
37.94 with both caps on the back and zero overlaps. It does not establish that the
board is placeable.

**Do not order from it.** Two reasons, either sufficient:
1. the supercap will not seat (pitch 5.00 vs 3.20)
2. 40 of 49 footprints are absent

## 5. Next actions, in order

1. **Fix the supercap land pattern** to Ø8 / **P3.2** / drill 0.7 mm, or document a
   decision to use a different part. This is a one-line footprint change and the
   highest-value fix on the board.
2. **Add the ~40 passives** to the placement and re-run the gate. Only then does
   "0 overlaps" carry information about whether 16 cm² is achievable.
3. **Re-run DRC** after both, and report the 29 "cosmetic" items individually —
   `lib_footprint_issues` on a hand-made footprint is exactly where a pitch error
   would hide.

## 6. Correction record

| Claim | Status |
|---|---|
| "placement gate at 42.05 × 37.99 mm" | **partly true** — bbox is 42.15 × 38.09 incl. stroke; nominal ~42.0 × 37.94 |
| "9 footprints … assertions all PASS" | **true and verified** — but 9 of 49, so a weak test |
| "supercap: 2× SCC radial 3.3F" | **present, but wrong pitch** (5.00 vs 3.20) |
| "0 overlapping pairs" | **verified independently** — trivial at 9 parts |
| "DRC: 0 hard failures" | consistent with its report; 29 cosmetic items listed |
