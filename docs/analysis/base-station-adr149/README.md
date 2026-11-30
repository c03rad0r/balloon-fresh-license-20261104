# Base station, ADR-149 applied: retired RF chain removed, radio added, board routed

**Board of record:** `base_station_routed_62x34.kicad_pcb`
**Status:** ROUTED, not orderable. 8 unconnected nets and 13 copper-to-edge violations remain.
**Date:** 2026-11-30

---

## 1. What this does

ADR-149 (accepted by the operator 2026-11-11) turned the base station from an RF instrument
into a **control board**:

> **D2** — The 433 MHz receive front end is a purchased SPI module. An SX1276-class 433 MHz
> breakout (Adafruit RFM96W or equivalent) delivers packets **plus RSSI plus SNR**, connected
> by SPI. This replaces the entire analogue chain.

The board on disk still carried the whole analogue chain **and** had no radio. So the board
was simultaneously behind a decision the operator had already made and missing the part that
decision put in its place. This work closes both gaps.

## 2. Measured progression

| stage | outline | area | parts | DRC placement defects |
|---|---|---|---|---|
| original | 70.0 × 50.0 | 35.00 cm² | 44 | 5 courtyard overlaps (unmeasured baseline) |
| ADR-149 stripped | 62.0 × 28.0 | 17.36 cm² | 26 | 0 |
| **+ RFM96W radio** | **62.0 × 34.0** | **21.08 cm²** | **27** | **0** |

The retired chain occupied **277 mm² of courtyard = 7.9% of the board**, but removing it let
the outline halve, because the RF chain was forcing a 50 mm height for SMA and bias-tee
spacing that nothing else needed.

The radio module costs **+3.72 cm²**, which is 44% of the 17.36 cm² board — it is the single
largest consumer of area and the reason 62 × 28 could not hold.

## 3. Routing

FreeRouting 2.5.0 via the Specctra round trip:

```
pcbnew.ExportSpecctraDSN(board, "base.dsn")
freerouting -de base.dsn -do base.ses
pcbnew.ImportSpecctraSES(board, "base.ses")
```

| result | value |
|---|---|
| unrouted connections before | 103 |
| unrouted connections after | **8** |
| routing time | 124 s |
| tracks | 427 (F.Cu 114, B.Cu 137, In1 79, In2 51) |
| vias | 46 |
| clearance violations | 0 |
| shorting items | 0 |
| courtyard overlaps | 0 |

**Why FreeRouting and not a router written here.** Three times on this project a checker
written in-session reported something other than what it claimed: courtyard overlaps that
were real 19 mm intersections, drill violations that were a self-inflicted config artifact,
and a part "failing" at every outline size because it collided with ghosts of the previous
layout. A router written the same way would have been the fourth instance — and unlike a
checker it would leave copper that *looks* routed.

## 4. What still blocks a JLCPCB order

```
unconnected_items        8     <- the hard blocker
copper_edge_clearance   13     <- JLC will flag these
via_dangling             2
silk_overlap            10     <- cosmetic
silk_edge_clearance      3     <- cosmetic
lib_footprint_issues     1
```

The 8 unrouted are concentrated at the RP2040 fanout: `+3V3_MCU`, `IOVDD`, `GND`,
`QSPI_SD0`, `QSPI_SD1`, `SWCLK`, `XIN`. FreeRouting reports them and then **skips its
optimization stage**, which "only runs on completely routed boards" — so these are where the
router gave up, not where the design fails.

`copper_edge_clearance: 13` is the router running copper to the outline. It needs a routing
keepout inset and a re-run, not a design change.

## 5. Electrical state and the THT gate

```
through-hole pads        33
impossible / tight       0 / 0   (threshold 1.0 mm)
stdlib gate              PASS
pcbnew cross-check       PASS
```

Both independent implementations agree. The radio's 18 header pads are THT with the module
body above the board, so their joints are on the bottom — exactly the cross-face condition
the gate was built to check.

## 6. Stackup — inherited, and questioned

```
board thickness   0.60 mm
copper layers     4
```

This was **inherited from the original base station design, not chosen here**, and it was
misreported earlier in the session as 2-layer. 0.60 mm 4-layer is a valid JLCPCB option.

`[OPEN]` 0.60 mm is thin for bench equipment with SMA connectors that get torqued. Either
a reason to keep it, or change to 1.0–1.6 mm before ordering. This is a decision, not a
measurement, and it is not settled.

## 7. Footprint assumptions that must be verified before ordering

The RFM96W footprint did not exist in the repo and had to be built:

- Body **29 × 25 mm**, two rows of 9 × 2.54 mm THT header, row span 22.86 mm, drill 1.0 mm.
  Body dimensions from Adafruit's product page.
- Pin order row A `VIN GND EN SCK MISO MOSI CS RST G0` — from Adafruit's pinout page.
- **`[UNVERIFIED]` Row B order is assumed to be the reverse of row A.** Adafruit's page
  documents pin *functions* but not their physical order along the second row. A reversed
  SPI row will not work. **Check against a physical module or Adafruit's EagleCAD files
  before ordering.** This is the single highest-risk assumption in this document.

## 8. Reproduction

```
python3 strip_rfi.py phase0            # drop stale zone fills
python3 strip_rfi.py phase1            # retire the 18 ADR-149 parts
python3 make_rfm96w.py                 # write the module footprint
python3 place_with_radio.py            # place 27 parts, verify against the board
python3 route.py                       # DSN -> FreeRouting -> SES -> DRC
```

Three-phase separation is deliberate: removing footprints and zones in one session
core-dumps, and so does removing zones after an outline `SetEnd()`. One mutation class per
process, save/reload between.
