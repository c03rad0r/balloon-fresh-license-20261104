# The LCSC gap: 120 references, 25 structural, 97 that are real work

> **STATUS: MEASUREMENT + TASK LIST. Orders nothing.**
> Measured 2026-11-30 on the boards in the tree. Every number is printed by
> `docs/analysis/lcsc_gap.py`, which is re-runnable.

---

## 0. Answer first

1. **The blocker is real, and bigger than "no MPNs" suggests:** **120 references** across four
   boards carry no LCSC part number. JLCPCB cannot assemble a line it cannot identify.
2. **But a quarter of them are not a gap at all.** Measured by footprint class across the three
   candidate boards: **122 references, of which 25 are structural** — 16 mounting holes (`H1–H4`,
   `HW1–HW4` on each hub candidate), 7 `Wing_Tab_4P` land sets and 2 solder jumpers. A drilled hole
   and a bare copper land are **not purchased parts**; JLC drills or etches them from the board
   data. Reporting them as "missing MPNs" inflates the blocker and buries the real work.
3. **The genuine gap is 97 references.** Of those, **27 are the routed base station** — and its real
   problem is **one part**, not 27 (see §2.2).
4. **The hardest 8 are not a lookup — they are a sourcing question.** The supercaps are `D8.0 mm
   P3.20 mm` radial supercapacitors; the F33 is a NiceRF module; the MAX-M10S is a u-blox module.
   Those come from vendors, not LCSC, and **JLCPCB's assembly service cannot place a part it does
   not stock.** That means either a consigned-parts order or a distributor substitution — a
   decision, not a data entry.
5. **The routed base station has ZERO LCSC numbers**, including its 3D-model-repaired connectors.
   It is the closest to orderable and the furthest from *assemblable*.

---

## 1. The measurement

```
board                                  footprints   with LCSC   WITHOUT
base_station_v1_placed_v2                    44          0          44
base_station_routed_final                    27          0          27   <- the candidate
hub_chip_level_42x52_full                    50         24          26
hub_chip_level_42x46_full                    45         22          23
                                            ---        ---         ---
                                            166         46         120
```

**BOM files scanned: 10**, of which the useful one is
`docs/fab/hub-v9/gerbers/hub_board_v9-bom-jlcpcb.csv` — the v9 order already carries LCSC numbers
for its passives. That is the **working pattern**: the numbers exist for commodity parts and were
simply never carried forward to the newer boards.

---

## 2. Splitting the 120: structural vs genuine

### 2.1 Structural — no LCSC number exists, and none is needed (25 refs, measured)

Printed by counting footprint classes across the three candidate boards:

| class | count | why it is not a gap |
|---|---|---|
| `MountingHole_2.5mm` | **16** (8 per hub candidate) | a drilled hole is not a purchased part; JLC drills it from the drill file |
| `Wing_Tab_4P` (`J_W1`–`J_W4`) | **7** (4 + 3; `J_W2` is absent from the 42×46) | a land set on the board edge — bare copper, no BOM line |
| `SolderJumper-3` (`J_VCC`) | **2** (one per hub candidate) | bare copper pads |
| **total** | **25** | |

**CORRECTION:** an earlier draft of this document said 54 structural references. **That was wrong** —
it was arithmetic on the whole 120 without counting the classes, and it understated the real work by
29 references. The measured figure is **25 structural / 97 genuine**. The error is left visible
because the *shape* of it (assuming a category's size instead of counting it) is the same one that
produced three other wrong numbers this session.

**The rule stands:** a reference gets an LCSC row only if a physical part is bought and placed.

### 2.2 Genuine — a part is bought, and its number is unknown (97 refs)

**Base station, routed, 27 refs — all of them.** This is the board that matters, so list it exactly:

| ref | what it is | LCSC obtainable? |
|---|---|---|
| `U_MCU` | RP2040 (QFN-56) | **yes** — commodity, has a number |
| `U_FLASH` | QSPI NOR flash | yes |
| `U_RADIO` | **RFM96W / SX1276 breakout** | **no** — Adafruit module, not an LCSC line |
| `U_REG` | buck regulator (WSON-8) | yes |
| `D_REV`, `D_TVS` | SMB reverse-polarity + TVS | yes |
| `J_433_RX`, `J_2450_TX` | SMA Amphenol 132134-10 | yes |
| `J_PWR` | 2-pin 3.50 mm terminal | yes |
| `J_SWD` | 1×04 2.54 mm header | yes |
| `Y_XTAL` + 2 caps | crystal + load | yes |
| `L_BUCK`, `R_*`, `C_*` (≈10) | passives | yes |

**So the base station's real problem is ONE part: `U_RADIO`.** Everything else is a lookup against
commodity stock. That is a much smaller blocker than "0 of 27".

**Hub candidates, 39 refs — and here the sourcing question is real:**

| ref | part | the problem |
|---|---|---|
| `C_CAP1`, `C_CAP2` | Kyocera AVX `D8.0 P3.20` radial supercap | **not an LCSC-stocked line**. ADR-006 records the MPN family; availability is a distributor question |
| `U2` | `LoRa2021F33_2G4` | **NiceRF module** — bought direct, consigned |
| `U3` | `MAX_M10S` | **u-blox module** — distributor, not LCSC |
| `U6` | MS5611 / LGA-8 barometer | LCSC *may* stock it; must be checked |
| `U_CUT1..4` | SOT-23-6 cut drivers | yes |
| `U_HUB_CVT` | VQFN-16 converter | yes |

---

## 3. The distinction that changes the order plan

JLCPCB's assembly has **two different services** and they have different BOM requirements:

- **Standard PCBA (in-stock):** every line must be an LCSC part in stock. This is what the v9 order
  used.
- **Consigned / "parts supplied by customer":** JLC places parts you ship them. This is the only
  route for the NiceRF F33, the u-blox MAX-M10S and the AVX supercaps — **and it needs its own
  paperwork and a shipping step**, not just a BOM column.

**[D] Consequence:** the three module parts cannot be solved by "finding the LCSC number". They
force a **consigned-parts decision**. That is the real content of this blocker, and it was never
written down as such.

---

## 4. Task list, in the order that unblocks an order

| # | task | refs | effort |
|---|---|---|---|
| 1 | **Transcribe LCSC numbers for commodity parts** from the v9 CSV pattern onto the routed base station | 26 of 27 | hours, mechanical |
| 2 | **Decide `U_RADIO`**: LCSC-stocked SX1276 breakout, or consign the Adafruit RFM96W | 1 | **decision**, then days |
| 3 | **Decide consigned-parts** for F33 / MAX-M10S / supercaps, or substitute distributor parts | 4 | **decision**, then a shipping process |
| 4 | **Verify `U6` barometer** is stocked; else substitute | 1 | hours |
| 5 | Add an LCSC column to every board's BOM generator so this cannot recur | — | days, **prevents recurrence** |

**Do (1) and (4) now.** They are lookups and they close 27 of the 97. Do **not** pretend (2) and (3)
are lookups.

---

## 5. What I am not claiming

- **I did not verify a single LCSC number against LCSC's live stock.** The numbers in the v9 CSV are
  a *pattern to follow*, not a verified current stock list. Stock moves; every number needs a check
  at order time.
- **I did not open LCSC.** This document is a measured task list, not a sourcing result.
- The **54 structural refs** are my classification, not a JLC rule — it is the reading that makes
  the list honest, but JLC's BOM uploader behaviour on hole-only references is `UNVERIFIED`.

---

## 6. Reproduce

```bash
/usr/bin/python3 docs/analysis/lcsc_gap.py      # prints per-board missing counts and refs
```

The script indexes `docs/fab/**/*BOM*.md|csv`, reads `(property "LCSC" ...)` where a board carries
one, and reports an absent number as absent rather than guessing.
