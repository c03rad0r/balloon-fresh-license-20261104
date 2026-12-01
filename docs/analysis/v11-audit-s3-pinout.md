# v11 audit against the real ESP32-S3 pinout — and what replacing the RP2040 actually costs

> **STATUS: AUDIT + MEASUREMENT.** No board changed. Answers one question: rework v11, or write it off?
>
> Supersedes nothing. Corrects an earlier invalid audit.

## 1. The earlier finding that had to be withdrawn

A previous audit applied an **RP2040 pin table** to v11's `U1`, which is an **ESP32-S3-WROOM-1U**.
Every supply-pin conclusion from it was meaningless. It was already in a merged document. This
audit redoes the work against the actual part.

## 2. The authoritative pin source

Not a datasheet table transcribed by hand — the **KiCad official footprint**, which is what the
board actually references:

```
/usr/share/kicad/footprints/RF_Module.pretty/ESP32-S3-WROOM-1U.kicad_mod
53 pad entries = pads 1..41 + 12 thermal-pad instances
```

`U1` on v11 has **62 pad objects**, which is the footprint's pads fanned into instances; the
distinct pad numbers are 1..41 plus the exposed pad.

## 3. v11's S3 pin assignment — measured, and it is CORRECT

```
pad  1  GND          pad 13  F33_BUSY      pad 25  U3_RESET_N    pad 37  GNSS_RX
pad  2  +3V3         pad 14  USB_DN        pad 26  (none)        pad 38  I2C_SCL
pad  3  /EN          pad 15  USB_DP        pad 27  (none)        pad 39  I2C_SDA
pad  4  SPI2_SCK     pad 16  (none)       pad 28  (none)        pad 40  GND
pad  5  SPI2_MOSI    pad 17  F33_IRQ       pad 29  (none)        pad 41  GND
pad  6  SPI2_MISO    pad 18  F33_RESET_N   pad 30  (none)        EP      GND
pad  7  F33_CS_N     pad 19  U3_IRQ        pad 31  E28_BUSY
pad  8  SPI1_MOSI    pad 20  U3_CS_N       pad 32  E28_RESET_N
pad  9  SPI1_MISO    pad 21  F33_VSENSE    pad 33  E28_DIO1
pad 10  E28_CS_N     pad 22  SPI1_SCK      pad 34  E28_DIO3
pad 11  E28_DIO2     pad 23  GNSS_PPS      pad 35  (none)
pad 12  F33_BUSY     pad 24  U3_BUSY       pad 36  GNSS_TX
```

Three checks, all against the real part:

| check | result |
|---|---|
| pad 2 is the 3V3 supply | **correct** — v11 nets pad 2 `+3V3` |
| GND on pads 1, 40, 41 and the exposed pad | **correct** — all four netted `GND` |
| no signal on IO22–IO34 (consumed by octal PSRAM) | **correct** — pads 26–30 and 35 are empty |

**So the specific claim I made before — that v11 mis-assigns its supply pins — is false.** The
S3 side of v11 is sound.

## 4. But the board is not

DRC on `hub_board_v11_stage1.kicad_pcb`, measured:

```
outline            72.10 x 80.10 mm = 57.75 cm2
footprints         49
tracks             782
nets               53
violations         69
unconnected        81

  copper_edge_clearance   18
  silk_overlap            15
  lib_footprint_mismatch  11
  silk_over_copper        10
  lib_footprint_issues     8
  courtyards_overlap       5
  silk_edge_clearance      1
  track_dangling           1
```

**81 unconnected items and 18 copper-edge violations.** v11 is a routed board that does not
finish routing and has copper running off its own edge. It is 57.75 cm² against 19.43 cm² for the
46 mm candidate — **3.0× the area**.

## 5. The RP2040 is NOT on v11 — and that changes the question

Measured across every board in the tree:

```
hub_board_v11_stage1       57.75 cm2   U1 = ESP32-S3-WROOM-1U        (no RP2040)
hub_board_v10              57.75 cm2   U1 = ESP32-S3-WROOM-1U        (no RP2040)
hub_board_v1_4layer (ordered) 20.14 cm2  U = ESP32-C3_Mini_V1_Header
chip-level 42x46           19.43 cm2   U = C3_MINI_1, U1 = RP2040_Zero
chip-level 42x52           21.96 cm2   U = C3_MINI_1, U1 = RP2040_Zero
```

So "we want ESP32-S3, not RP2040" points at the **compact candidates**, which carry both.

## 6. What replacing the RP2040 with the S3 actually costs — and saves

`RP2040_Zero` is not a bare chip. It is a **dev-board footprint, 24.60 × 19.68 mm = 4.84 cm²**.

```
                         area        change
42x46 board            19.43 cm2
  - RP2040_Zero        -4.84 cm2     remove the dev board footprint
  - C3_MINI_1          -2.36 cm2     remove, it is replaced
  + S3-WROOM-1U        +4.59 cm2     one MCU, 18.0 x 25.5
                    =============
                       16.82 cm2     -13.4% vs 19.43

42x52 board            21.96 cm2  ->  19.35 cm2  (-11.9%)
```

**Mass at 0.60 mm, 2-layer:** 16.82 cm² → **2.15 g**, against 2.48 g for the current 46 mm
candidate. That is **−0.33 g** and **one fewer MCU, one fewer crystal, one fewer USB port, half
the decoupling**.

## 7. The pin cost that the area saving hides — this is the part that decides it

The swap is not free. `RP2040_Zero` currently owns the radio SPI buses. A single S3 must take
them over, and **ADR-145 measured that v11's GPIO assignment leaves only `IO3` (pad 15) and
`IO42` (pad 35) free** — two pins.

```
S3 pads already committed on v11        34 signal pads
free on v11                             2  (IO3, IO42)
U_C additionally needs                  4
```

**That is a v11 GPIO-assignment defect, not an S3 silicon limit.** A from-scratch S3 design has
far more usable IO; what it does not have is IO22–IO34 (PSRAM) and the flash pins. The 42 mm
candidates have no GPIO assignment written at all — they are placement-only — so a correct
single-MCU map is a design task, not a rework.

## 8. Verdict

**Write off v11. Do not rework it.**

Not because of the S3 — v11's S3 pin map is correct. Because:

1. **57.75 cm² vs 16.82 cm²** for the single-S3 compact design. Reworking v11 means carrying 3.0×
   the board area onto a 42 g payload.
2. **81 unconnected + 18 copper-edge violations** — it would need a full re-route anyway, so the
   routing work in it has no salvage value.
3. **The RP2040 is not on it.** The part the operator wants removed is already absent from v11; it
   only exists on the compact candidates. Reworking v11 does not remove an RP2040.
4. **Its GPIO assignment is the pin-starved one.** ADR-145's two-free-pins problem is a v11
   artefact; starting from the compact placement avoids inheriting it.

**Rework the 42×46 candidate instead:** delete `RP2040_Zero` and `C3_MINI_1`, place one
`ESP32-S3-WROOM-1U`, assign GPIO from scratch.

## 9. What this does not settle

- **A single-S3 GPIO map has not been designed.** That is the next real task, and it is a design
  decision, not a measurement. It must cover both radio buses, USB, GNSS, I2C, and the `U_C`
  redundancy if it is kept.
- **The dual-MCU split in ADR-026 stands unless superseded.** ADR-089 supersedes only its
  application-MCU half. Moving to one MCU is a further ADR.
- **The regulator question is still open** — fixed `TPS62163` (what the generator emits) or
  adjustable `TPS62162` + feedback divider (what the board carries). Everything downstream waits.

## 10. Reproduce

```
/usr/bin/python3 - <<'EOF'
import pcbnew
b = pcbnew.LoadBoard("tracker/hardware/hub_board_v11_stage1.kicad_pcb")
u1 = b.FindFootprintByReference("U1")
seen = {}
for p in u1.Pads():
    seen.setdefault(str(p.GetNumber()), p.GetNetname() or "-")
print(seen)
EOF

kicad-cli pcb drc --severity-all --format json -o /tmp/v11.json \
  tracker/hardware/hub_board_v11_stage1.kicad_pcb
```
