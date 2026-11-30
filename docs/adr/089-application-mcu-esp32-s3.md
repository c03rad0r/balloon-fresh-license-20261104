# ADR-089: Application MCU is ESP32-S3-WROOM-1U — S3 supersedes the ADR-026 C3 choice

**Date:** 2026-11-30
**Status:** ACCEPTED
**Decision Maker:** Felix (operator) — "use esp32 s3"
**Supersedes:** ADR-026 (superseded) — the application-MCU half ONLY, which named the stale ESP32-C3
**Related:** ADR-001 (C3 as MCU), ADR-026 (dual-MCU split), ADR-148 (analog sense), ADR-128 (schematic is truth)

## Numbering note

`scripts/adr_next_number.py` reports **089** as free, but `docs/adr/` already contains
`149`–`152`. The registry is out of order, so "next free per the script" is not the highest
number in the directory. This record uses **089** because the repo's own tool says so and a
tool-driven number beats a hand-picked one; the discrepancy is recorded here rather than
silently renumbering anybody else's record.

## Context

ADR-026 (2026-07-29) previously chose **ESP32-C3** as the application MCU and **RP2040** as the radio
processor, on measured SPI throughput (RP2040 1377 kbps vs C3 838 kbps at 2600 kbps FLRC).

Two things happened since:

1. **The radio split removed the C3's reason to be a C3.** The throughput argument in ADR-026
   was an argument about the *radio* path, and it was answered by giving the radio to the
   RP2040 — not by weakening the application MCU. Once the application MCU no longer touches
   the LR2021 SPI bus, the 838-vs-1377 comparison does not constrain it.
2. **The board has carried an ESP32-S3 for some time without a record saying so.** Measured
   2026-11-30 on `tracker/hardware/schematics/flight_board/v11_flight.kicad_sch` and
   `connectivity/v11_pinmap.reg`: the part is **`ESP32-S3-WROOM-1U-N8R8`**. Every ESP32 string
   in that sheet is an S3; there is no C3 anywhere in it.

So the records and the board disagreed, and the board was right. That is the repo's
recurring "two records, no winner" defect: ADR-001 and ADR-026 say C3, the sheet says S3, and
nothing named a winner.

## Decision

**The application MCU is the ESP32-S3-WROOM-1U (N8R8: 8 MB flash, 8 MB PSRAM).**

ADR-026's dual-MCU *split* survives unchanged — RP2040 remains the radio processor and the
SPI-throughput reasoning in ADR-026 is untouched. Only the application-MCU identification
changes, from C3 to S3.

## Consequences

- **ADR-001 ("ESP32-C3 as MCU") is superseded for the flight board.** Its C3 reasoning was
  written before the radio split existed.
- **ADR-026 stands except for the application-MCU line.** Its measured table, its UART-bridge
  architecture, its "two firmware images" consequence and its ADR-020/024/025 links are all
  unaffected.
- **Flash and PSRAM are N8R8**, which is what the board's footprint already encodes. Any
  record asserting 16 MB flash is stale — the known-defect list already flags an
  "ESP32-S3 flash (16 MB vs 8 MB)" contradiction; this record fixes it at **8 MB**.
- **Pin budget changes vs C3 — CORRECTION (2026-11-30, same day as this ADR).** This record
  originally claimed *"an S3 has the pins; the assignment is still owed, but it is no longer
  pin-starved."* **That is false and is corrected here**, because pin count was never the
  binding constraint and saying otherwise misleads the next session. Measured against
  ADR-029 §4 and ADR-145:

  | fact | source | value |
  |---|---|---|
  | module exposes | ADR-029 §4 | IO0–IO21, IO35–IO42, IO45–IO48 (+43/44 as UART0) — **no IO22–IO34 at all** |
  | consumed by octal PSRAM (N8R8) | ADR-029 D1.1, ADR-145 | IO35, IO36, IO37 |
  | reserved USB-Serial-JTAG | ADR-029 §4 | IO19, IO20 |
  | input-only | ADR-145 | pads 16, 26 |
  | **free and usable on v10** | **ADR-145** | **IO3 and IO42 — two pads** |

  `/U_C` needs **four** control lines. Two available, four needed: **`U_C` is DNP on v10 for a
  pin reason, and it remains DNP after this ADR changes the application MCU.** The C3→S3 change
  does not free any pad because the board was already the S3 — the S3 is what the outline was
  measured on. Claiming the S3 "has the pins" confused *the part having GPIOs* with *this module
  exposing them*, and the module's expose list is fixed by Espressif, not by the part's die.

  The remedies are already recorded in **ADR-145** and none of them is a pin assignment:
  shared RESET/BUSY (−2 GPIOs), a 3-to-8 CS decoder (−1 GPIO now, scales to 8 radios), or an
  MCP23017 I2C expander (0 MCU pins). ADR-145 also measures why they are not a v10 retrofit:
  the constraint is **escape geometry**, not pin budget — `U_C`'s four control pads span
  19.81 mm on opposite faces, and every mux/expander placement requires copper through the same
  congested region where routing failed five times on `/EN` and `/IO0`.

  So ADR-119's four dangling `/U_C_*` nets are **correctly dangling**. Assigning them is not a
  pending chore; it is blocked on an ADR-145 measure being adopted at schematic time on v11.
- **The UART bridge to the RP2040 is unchanged** (ADR-026: 2 Mbps UART, `Lr2021Radio`
  abstraction). Nothing about the S3 choice requires the application MCU to be on the radio
  SPI bus.
- **USB:** the S3's native USB-Serial-JTAG is what makes OPEN-16 (`J_PROG` pin 6 / GPIO0)
  non-blocking — flashing works over EN + USB D± without GPIO0. That workaround depends on
  this part, so it is worth stating here.

## What would change this answer

- A measured application-side bottleneck that the S3 cannot meet and the C3 can — none
  exists; the S3 is strictly the larger part.
- A power-consumption budget that the S3's idle/wake figures fail. Not measured in this
  record; if the sleep budget becomes binding, that is a new ADR, not a silent revert.
- Supply unavailability of the -1U variant (external antenna). The U.FL-based hub already
  assumes -1U; a PCB-antenna part would change the RF plan.

## Evidence / reproduce

```
grep -oE 'ESP32-S3[^"]*' tracker/hardware/schematics/flight_board/v11_flight.kicad_sch | sort -u
  ESP32-S3-WROOM-1U
  ESP32-S3-WROOM-1U-N8R8
grep -c 'ESP32-C3' tracker/hardware/schematics/flight_board/v11_flight.kicad_sch   # -> 0 (no stale C3 in the sheet)
grep -n 'U1 ' tracker/hardware/connectivity/v11_pinmap.reg | head -1
  # --- U1  (ESP32-S3-WROOM-1U)
```
