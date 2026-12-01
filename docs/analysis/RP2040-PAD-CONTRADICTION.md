# RP2040 board pin-map audit — corrected scope

## Retraction

The previous version applied an RP2040 pin table to v11 U1, whose footprint is
**ESP32-S3-WROOM-1U**. All RP2040-derived v11 supply/TESTEN findings are withdrawn.
They do not justify scrapping or reworking v11. This correction does not certify
v11's other circuitry or identify which fabrication package was actually ordered.

## Base station remains held

`docs/analysis/base-station-adr149/base_station_routed_final.kicad_pcb` has
`U_MCU` identified as `RP2040-QFN-56`. Its recorded nets on physical pads
23, 42, 43, 44, 45, 48 and 49 are GND; the RP2040 pin table assigns supply
functions to those pads. These assignments require correction and independent
verification before power-on. The earlier categorical claim that energising it
**destroys** the MCU was not experimentally established and is withdrawn.

The earlier claim that this board boots normally using GPIO-driven SPI was also
unsupported. Physical pad 10 is IOVDD, not GPIO; dedicated flash pins are 51–56.
Standard RP2040 ROM flash boot is not redirected to arbitrary GPIO simply by
naming nets QSPI. USB/SWD RAM loading is a different mechanism, not proof this
board boots its fitted flash. No boot test was performed.

## Gate limitations and regression

The gate now refuses unsupported footprint identities before interpreting pads.
The real v11 fixture must return exit 2, name ESP32-S3-WROOM-1U, and emit neither
RP2040 pad findings nor a baselined verdict. This regression failed before the
identity guard (exit 0 with false findings) and passes after it.

Reproduce from repository root with KiCad Python:

```
/usr/bin/python3 -m pytest tests/test_rp2040_identity.py tests/test_rp2040_pad_gate.py -q
```

A small passing fixture does not establish complete checker correctness. The
existing relaxed QSPI rule, incomplete dedicated-pin validation and name-based
rail classification still need review. The base-station baseline is historical
failure tracking, not a shipment gate. No board copper changed in this repair.

The corrected generator/pin-map evidence is in
`docs/analysis/base-station-bringup/rp2040-pinmap.md`. Before routing a replacement,
require exact generator/schematic/PCB parity and manufacturer pin verification.
