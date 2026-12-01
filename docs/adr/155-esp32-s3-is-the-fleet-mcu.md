# ADR-155: The ESP32-S3 is the fleet MCU; the RP2040 is retired

**Status:** accepted
**Date:** 2026-12-01
**Supersedes:** the MCU choice in ADR-149 §D1 and ADR-150; amends the pin budget in ADR-154
**Operator instruction:** *"We want to use esp32-s3 not rp2040"*

---

## The decision

One MCU across the fleet: **ESP32-S3-WROOM-1U**. The RP2040 is retired from new designs.

This is not a preference. It is the only MCU choice that makes the fleet buildable from one
pin table, one firmware tree and one assembly recipe, and it is what the operator specified.

## What is on the bench today

```
flight hub v11   U1     ESP32-S3-WROOM-1U   62 pads    already correct
base station     U_MCU  RP2040-QFN-56       70 pads    must change
```

v11 was audited against the ESP32-S3 module's own pad functions (`audit_esp32.py`, 2026-12-01):

```
ground pads (1, 40, 41)   GND     ok
power pad   (2)           +3V3    ok
EN pad      (3)           /EN     ok, not hard-tied to a rail
RESULT: PASS
```

So v11 already complies. **Only the base station violates this decision.**

## Why the base station cannot simply keep the RP2040

Four reasons, in order of how much work they cause:

1. **No wireless.** The RP2040 has no radio. The base station currently reaches its host over
   USB; ADR-149's data path assumes a USB link to a separate computer. An ESP32-S3 gives Wi-Fi
   and BLE on-die, which is what a base station that "collects weather data of a quality that
   can be sold" actually needs: it must upload without a tethered PC. This is the substantive
   engineering reason, not a consistency argument.
2. **Pin budget.** ADR-154 calculated that retiring the RF chain frees **7** of the RP2040's
   netted pads while full duplex needs **8**, leaving a shortfall of exactly 1, closed by an
   awkward `RESET_N` share between the two LR2021s. The ESP32-S3 module exposes far more usable
   GPIO, so **the shortfall disappears and the sharing hack is not needed**.
3. **One firmware tree.** Two MCU families means two SDKs, two toolchains, two pin maps and two
   sets of drivers for the same radios, flash and sensors.
4. **One assembly recipe.** Two QFN/module footprints means two stencils, two reflow profiles and
   two sets of rework skills.

## What this invalidates

- **The base-station netlist generator** (`gen_base_station_netlist.py`, 53 components) — every
  net assignment that names an RP2040 pad number.
- **The RP2040 pad gate's base-station target.** `tracker/hardware/rp2040_pad_gate.py` remains
  correct and stays, but it no longer has a base-station board to grade. It should be pointed at
  no board until an ESP32-S3 equivalent exists.
- **The base-station routing, entirely.** The MCU footprint changes from QFN-56 (7 × 7 mm) to a
  module (18 × 25.5 mm nominal), so the placement and every track touching it change.
- **ADR-154's pin arithmetic.** Its 7/8 count is superseded; keep the document for the reasoning
  about *why* deleting the RF chain is a rewiring, not for the numbers.

## What this does not invalidate

- The **RF handoff** (no RF copper, connectors to dedicated modules) — unchanged.
- The **RF port gate** — unchanged, and it would have caught the antenna pads on the next board
  either way.
- **ADR-153's two LR2021s** — the ESP32-S3 drives the same SPI buses; the full-duplex requirement
  and the radio count are untouched.
- The **BOM work** — 21 of 27 lines are passives, connectors and power. Only the MCU line changes.

## The consequence for the current board files

`base_station_mh_routed.kicad_pcb` (4 mounting holes, 7 unconnected GND) and its successors are
**superseded before they were finished**. Continuing to close its last GND pads would be work on
a board that cannot be ordered, because the MCU on it is the wrong one.

The mounting-hole work is **not** wasted: four corner holes, 3.5 mm inset, 6 mm courtyard,
clearing every body was measured and cost a radio-footprint swap that cut `U_RADIO` from
29.55 × 25.55 mm to 18.55 × 16.57 mm. That geometry carries over to the new board.

## Open decision this does not settle

The regulator: fixed `TPS62163` (netlist generator) vs adjustable `TPS62162` + feedback divider
(the routed board carries `R_FB1`/`R_FB2`). Neither artifact is derivable from the other and the
choice changes the BOM and the netlist. **Still requires the operator.**

## Order of work after this ADR

1. Regulator decision (operator).
2. Rewrite the base-station netlist generator against the ESP32-S3 module pin table.
3. Place the new board: ESP32-S3 module, two LR2021s (ADR-153), SX1280 for ranging, four corner
   holes at the measured geometry.
4. Route; gate on `unconnected 0`, `shorts 0`, holes clear, RF ports netted.
5. Retire `rp2040_pad_gate.py` from the base-station CI target; keep it for any RP2040 board that
   still exists.
