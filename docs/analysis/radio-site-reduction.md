# Radio-site reduction: keep one small LR2021 + the big F33, drop the second LR2021?

> **STATUS: CONSULTANT ANALYSIS — NOT A DECISION RECORD.**
> Authorises no board, BOM, schematic or order change. Measures the operator's proposal
> (2026-11-30: *"reduce it to one small LR2021 board and one large F33 version … only keep the
> essential parts"*) and reports what the numbers say.

**Date:** 2026-11-30 · **Lens:** footprint area, supporting-part exclusivity, net/ERC consequence,
mass. **Not re-derived:** RF link budget, EIRP compliance, redundancy policy as a flight-safety
judgement.
**Read first:** ADR-118 (Site C introduced), ADR-145 (U_C DNP for pin reasons), ADR-108 (F33 pin
plan), ADR-029 §4 (pin budget), ADR-089 (MCU).

---

## 0. Answer first

**The proposal is already true in hardware, and deleting the footprint clears 6 of the 9 ERC
errors for free.**

1. **`U_C` is already DNP.** ADR-145: *"`U_C` is DNP on v10 as a consequence. `U3` carries the
   LoRa2021 function fully, so what is lost is **redundancy, not capability**."* So the
   functional state Felix is asking for is the current one — what changes is only whether the
   **footprint** is present.
2. **Measured cost of keeping the site: 3.176 cm².** `LR2021_BARE` = `LoRa2021_Castellated`,
   **21.8 × 15.6 mm**, 18 pads. Deleting one site returns 3.176 cm² = **16 % of the 19.43 cm²
   board**.
3. **It costs ZERO supporting parts.** Measured from the pinmap: `U3`, `U_C` and `U_LORA1280`
   each have **0 exclusive supporting parts** — they share the SPI1 bus, GND and +3V3 with each
   other. So deleting a site frees its courtyard and nothing needs to be removed alongside it.
   (By contrast the F33 site owns 4 exclusive parts: `C_BULK`, `C_HF`, `J_VCC`, `R_MON1`.)
4. **It clears 6 of 9 ERC errors.** Measured with `kicad-cli sch erc`: `label_dangling` ×4
   (`U_C_CS_N`, `U_C_BUSY`, `U_C_RESET_N`, `U_C_IRQ`) and `pin_not_driven` ×2 (`U_C` pins 6, 14)
   are all `U_C`. The three that remain are `U2`/`U5` power-pin and `IO0` (OPEN-16).
5. **But "only the essential parts" would also delete the thing that makes the board a mesh
   node.** See §3: `U_LORA1280` is 2.719 cm² and is the 433 MHz path. Deleting it is a different
   and much larger decision than deleting `U_C`.

**Recommendation: delete the `U_C` site (footprint only). Do NOT delete `U_LORA1280` in the same
pass.** The first is a pure win — 3.176 cm², 6 ERC errors, zero parts. The second removes a band.

---

## 1. The four radio sites, measured

From `docs/analysis/c10-silk-acceptance-20261106/candidate/board.kicad_pcb`, the only tracked
board that carries all four:

| site | part | footprint | courtyard | pads | role |
|---|---|---|---|---|---|
| `U3` | `LR2021_BARE` | 21.8 × 15.6 mm | **3.176 cm²** | 18 | small LR2021, **fitted** |
| `U_C` | `LR2021_BARE` | 21.8 × 15.6 mm | **3.176 cm²** | 18 | small LR2021, **DNP (ADR-145)** |
| `U2` | `F33_2G4` | 39.69 × 21.69 mm | **8.547 cm²** | 18 | big F33 + PA |
| `U_LORA1280` | `LoRa1280` | — | **2.719 cm²** | 16 | bare 433 MHz |

**Total radio footprint: 17.62 cm²** — larger than the 19.43 cm² hub that has to hold it, which
is why these are alternates rather than co-fitted parts.

**Reference-designator warning (a repo defect worth naming).** The placement board and the
schematic **disagree**: on `v11_flight.kicad_sch`, `U3` is `LR2021_BARE` and `U5` is
`RF_GPS:MAX-M10S`; on `hub_chip_level_42x46_full.kicad_pcb`, `U3` is `MAX_M10S` and `U_C` is
absent. Same designator, different part. Anyone comparing the two files by reference will draw
a wrong conclusion — this is the repo's "two records, no winner" defect, live.

## 2. What deleting `U_C` buys

| item | measured |
|---|---|
| footprint returned | **3.176 cm²** (16 % of 19.43 cm²) |
| supporting parts removable | **0** (shares SPI1/GND/+3V3) |
| ERC errors cleared | **6 of 9** (`label_dangling` ×4, `pin_not_driven` ×2) |
| capability lost | **none** — ADR-145: *"redundancy, not capability"* |
| mass saved | **0.405 g** laminate (3.176 cm² × 1.85 g/cm³ × 0.6 mm × 1.15) |

**0.405 g is not negligible on a 42 g payload — it is 0.96 %.** Corrected from an earlier "~0.06 g"
in this draft, which was arithmetically wrong by ~7× because the FR4 areal mass was applied at
1/10 the correct thickness factor.

## 3. Why "only essential parts" should not sweep up `U_LORA1280`

`U_LORA1280` is the **433 MHz** path; `U2` (F33) is 2.4 GHz + PA; `U3` is 2.4 GHz bare LR2021. They
are not three copies of one radio — they are **three different bands/roles**:

- deleting `U_C` removes a **duplicate** of `U3` (same part, same band, same function),
- deleting `U_LORA1280` removes a **band**.

ADR-029 §4 and the dual-band architecture depend on 433 + 2.4 GHz coexistence. **That is a
different decision with its own ADR, and it is not implied by "one small LR2021 + one F33".**
The operator's phrasing names exactly two radios; `U_LORA1280` is a third that the phrasing does
not mention, so it should not be deleted by implication.

## 4. Failure modes of the deletion

| # | risk | severity | mitigation |
|---|---|---|---|
| 1 | Losing the second LR2021 removes the **redundant radio path**; a single LR2021 failure ends 2.4 GHz | MEDIUM | Accepted if the flight carries the F33 as the primary 2.4 GHz path; state which band is "must survive" |
| 2 | Schematic/board designator mismatch (`U3`) can make the deletion target ambiguous | **HIGH** | **Fix the designators first.** Deleting "U_C" from a board where `U_C` is absent (42×46) is a no-op; from `v11_flight.kicad_sch` it is the intended site |
| 3 | Re-using the freed 3.176 cm² invites a new part and re-congestion | LOW | Treat it as returned, not as budget |

## 5. Recommendation and the condition that flips it

**Do:** delete the `U_C` footprint from the schematic generator (`build_flight_sch.py`), not the
`.kicad_sch` — the sheet is generated, so a hand-edit is reverted on the next build. Expect
3.176 cm² back and ERC 9 → 3.

**Then re-measure**: the remaining 3 ERC errors are `U2`/`U5` power-pin and `IO0` (OPEN-16),
which are separate items.

**It flips to "keep the site" if** the flight plan needs a second 2.4 GHz path for redundancy —
in which case the 3.176 cm² is insurance, not waste, and the ERC errors must be resolved properly
rather than deleted. That is a **flight-safety call, not a layout call**, and it belongs to the
operator.

## 6. Open items (`TODO(unverified)`)

1. Whether the second LR2021 is required for redundancy — **operator decision**, not measurable.
2. Actual area recovery on the 42×46 outline: 3.176 cm² is the courtyard, but the *outline* only
   shrinks if that area is on the critical dimension. **The board is 42.15 × 46.10 mm; removing
   3.18 cm² may not change either dimension.** Not measured.
3. `U_LORA1280` role confirmation against ADR-029 — not re-derived here.
