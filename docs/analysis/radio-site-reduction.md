# Radio-site reduction: keep one small LR2021 + the big F33, drop the second LR2021?

> **STATUS: CONSULTANT ANALYSIS — NOT A DECISION RECORD.**
> Authorises no board, BOM, schematic or order change. Measures the operator's proposal
> (2026-11-30: *"reduce it to one small LR2021 board and one large F33 version … only keep the
> essential parts"*) and reports what the numbers say.

**Date:** 2026-11-30 · **Lens:** footprint area, supporting-part exclusivity, net/ERC consequence,
mass. **Not re-derived:** RF link budget, EIRP compliance, redundancy policy as a flight-safety
judgement.
**Read first:** ADR-118 (Site C introduced), ADR-145 (U_C DNP for pin reasons), ADR-108 (F33 pin
plan), ADR-034 (the role↔radio table — the authority for which radio does what), ADR-029 §4 (pin
budget), ADR-089 (MCU).

> **ERRATUM (2026-11-30, same day, before this could mislead anyone).** The first revision of this
> document mislabelled **two** radios: it called `U_LORA1280`/SX1280 "bare 433 MHz" and `U2`/F33
> "2.4 GHz + PA". **Both are wrong.** Per ADR-034 §role table: `U2`/F33 is the **433 MHz 2 W TX**
> port, `U3` is the bare **2.4 GHz RX**, and `U_LORA1280`/SX1280 is **2.4 GHz ranging**. The
> correction changes the recommendation's scope, not its direction: `U_C` is still the only
> removable site. Root cause: I read the designators off a placement file and assigned bands from
> memory instead of opening the ADR that owns the role table.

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
5. **The SX1280 stays.** Operator decision 2026-11-30: *"keep the sx1280 for ranging."* It is the
   board's only RTToF-capable radio (ADR-034 role table: **ranging**, 2.4 GHz). `U_LORA1280` is
   therefore **not** a deletion candidate, and the "essential parts" set is ADR-034's four-role
   table in full. Only `U_C` goes.

**Recommendation: delete the `U_C` site (footprint only) — and nothing else.**
Operator has closed the third-radio question: **"keep the sx1280 for ranging" (2026-11-30)**. So the
retained set is ADR-034's four-role table complete — `U3` 2.4 GHz RX, `U2` 433 MHz TX, `U_LORA1280`
SX1280 ranging, MAX-M10S GNSS — and `U_C` is the **only** removable site. That is a pure win:
3.176 cm², 6 ERC errors, zero parts, zero capability.

---

## 1. The four radio sites, measured

From `docs/analysis/c10-silk-acceptance-20261106/candidate/board.kicad_pcb`, the only tracked
board that carries all four:

| site | part | footprint | courtyard | pads | role (ADR-034 §role table) |
|---|---|---|---|---|---|
| `U3` | `LR2021_BARE` | 21.8 × 15.6 mm | **3.176 cm²** | 18 | bare LoRa2021 — **2.4 GHz RX**, fitted |
| `U_C` | `LR2021_BARE` | 21.8 × 15.6 mm | **3.176 cm²** | 18 | duplicate of `U3` — **DNP (ADR-145)** |
| `U2` | `F33_2G4` | 39.69 × 21.69 mm | **8.547 cm²** | 18 | F33 — **433 MHz TX, 2 W port** |
| `U_LORA1280` | `LoRa1280` (SX1280) | — | **2.719 cm²** | 16 | SX1280 — **2.4 GHz RANGING** |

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

`U_LORA1280` is the **SX1280 ranging** radio on **2.4 GHz**; `U2` (F33) is the **433 MHz 2 W TX**
port; `U3` is the bare **2.4 GHz RX** LoRa2021. They are not three copies of one radio — they are
**three different roles**, and per ADR-034 §role table:

- deleting `U_C` removes a **duplicate** of `U3` (same part, same frequency, same function),
- deleting `U_LORA1280` removes **ranging** — the only RTToF-capable radio on the board,
- deleting `U2` removes the **433 MHz 2 W TX** path.

ADR-034 assigns one radio per role and ADR-035 schedules ranging in dedicated time windows.
**Removing the ranging radio is a distinct decision with its own ADR**, and it is not implied by
"one small LR2021 + one F33".

**OPERATOR DECISION (2026-11-30, verbatim: "keep the sx1280 for ranging"): `U_LORA1280` STAYS.**
The SX1280 is the ranging radio and is not a candidate for deletion. That closes the third-radio
question: the retained set is **`U3` (2.4 GHz RX) + `U2` (433 MHz TX) + `U_LORA1280` (2.4 GHz
ranging)**, plus the MAX-M10S for position/time — i.e. exactly ADR-034's four-radio table.

## 4. Failure modes of the deletion

| # | risk | severity | mitigation |
|---|---|---|---|
| 1 | Losing the second LR2021 removes the **redundant 2.4 GHz RX path**; a single LR2021 failure ends the 2.4 GHz receive link (ranging survives — it is the separate SX1280) | MEDIUM | Accepted if ADR-035's TDM schedule tolerates one RX path; name which role is "must survive" |
| 2 | Schematic/board designator mismatch (`U3`) can make the deletion target ambiguous | **HIGH** | **Fix the designators first.** Deleting "U_C" from a board where `U_C` is absent (42×46) is a no-op; from `v11_flight.kicad_sch` it is the intended site |
| 3 | Re-using the freed 3.176 cm² invites a new part and re-congestion | LOW | Treat it as returned, not as budget |

## 5. Recommendation and the condition that flips it

**Do:** delete the `U_C` footprint from the schematic generator (`build_flight_sch.py`), not the
`.kicad_sch` — the sheet is generated, so a hand-edit is reverted on the next build. Expect
3.176 cm² back and ERC 9 → 3.

**Then re-measure**: the remaining 3 ERC errors are `U2`/`U5` power-pin and `IO0` (OPEN-16),
which are separate items.

**It flips to "keep the site" if** the flight plan needs a second 2.4 GHz RX path for redundancy —
in which case the 3.176 cm² is insurance, not waste, and the ERC errors must be resolved properly
rather than deleted. That is a **flight-safety call, not a layout call**, and it belongs to the
operator. Note that ranging already has its own dedicated radio (SX1280), so `U_C` is a spare
**RX** path only — it does not affect ranging.

## 6. Open items (`TODO(unverified)`)

1. Whether the second LR2021 is required for redundancy — **operator decision**, not measurable.
2. **RESOLVED — the outline does NOT shrink.** Measured on the 42×46 board
   (`hub_chip_level_42x46_full.kicad_pcb`, 42.15 × 46.10 mm): the parts span x −0.63…40.91 and
   y 0.50…45.00, i.e. **margins of L −0.63 / R 1.23 / T 0.50 / B 1.10 mm**. Every extreme is set by
   a part that is **not** `U_C`:

   | extreme | set by |
   |---|---|
   | LEFT | `J_W3` (wing tab, must be on the edge by construction) |
   | RIGHT | `U2` (F33), `J1`/`J2` area |
   | TOP | `U` (C3-MINI), `U1` (RP2040-Zero), `U2` |
   | BOTTOM | `HW1` (mounting hole) |

   `U_C` is in the **interior**. Deleting it returns **free area** — which is valuable, because free
   area is what lets a router work — but it moves **neither dimension**. At 42.15 × 46.10 mm the
   board is already on its critical dimension, and it is `J_W3` and the mounting holes that hold it
   there, not the spare radio.

   **So the honest benefit of deleting `U_C` is routing room and 6 ERC errors, not a smaller board,
   and not the 0.405 g** (mass only falls if the outline falls).
3. **RESOLVED** — `U_LORA1280` role = SX1280 **2.4 GHz ranging** (ADR-034 role table), and the
   operator has decided it stays (2026-11-30). No longer open.
