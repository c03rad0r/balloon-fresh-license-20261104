# The base station has no electrical source of truth for what it is

**Measured:** 2026-11-30, `base_station_routed_final.kicad_pcb` vs `gen_base_station_netlist.py`
**Status:** BLOCKING. The board is routed, RF-clean, DRC-clean, and electrically undefined.

---

## 1. The measurement

Two artifacts claim to describe the base station:

```
A. gen_base_station_netlist.py  ->  base_station_v1.net     (53 components, 40 nets)
B. base_station_routed_final.kicad_pcb                      (27 parts, 454 tracks)
```

They disagree in both directions:

```
ONLY IN THE GENERATOR (30)     copper that would exist with no part
    U_DET, U_VGA, FLT_433_A, FLT_433_B, TEE1, TEE2, J_LNA_FEED,
    Q_LNA_SW, R_LNA_ILIM, C_TAP, C_DET1/2, C_VGA1/2, C_LNA1/2,
    FB_DET, FB_VGA, R_PG, C_VREG_OUT, C_FLASH,
    C_MCU_P10, _P22, _P23, _P33, _P42, _P43, _P48, _P49, _P50

ONLY ON THE BOARD (4)          parts with no electrical definition at all
    U_RADIO     <- the radio, 18 pads, 0 nets
    R_EN        <- LDO/REG enable pull-up
    R_FB1       <- feedback divider top
    R_FB2       <- feedback divider bottom

IN BOTH (23)
    C_IN C_LDO1 C_LDO2 C_MCU1 C_MCU2 C_OUT C_X1 C_X2 D_REV D_TVS
    J_2450_TX J_433_RX J_PWR J_SWD L1 R_RUN TP_5V TP_GND
    U_FLASH U_LDO U_MCU U_REG Y1
```

## 2. Why the four board-only parts matter more than the thirty

The 30 generator-only parts are **stale**: ADR-149 retired that analogue chain, and the board
correctly no longer has them. Deleting them from the generator is mechanical and safe.

The 4 board-only parts are the opposite problem. They exist as copper and have **no net
definition anywhere**:

- **`U_RADIO`** — the entire radio. Its 18 header pads carry no net. Nothing connects it to
  the MCU, to power, or to the antenna jacks. This is the reason "RF-clean" and "finished" are
  not the same claim.
- **`R_EN`, `R_FB1`, `R_FB2`** — the regulator's enable pull-up and its feedback divider. These
  are not optional: without the divider, the buck has no setpoint. The board's power tree is
  therefore incomplete in a way DRC cannot see, because a pad with no net is not a violation.

**A pad with no net produces no DRC error.** That is the whole defect class, and it is why the
board can read `unconnected_items: 0` while being unusable.

## 3. The related gate problem, measured

`check_schematic_parity.py` is invoked on every board-touching commit from the hook, with
**no arguments** — so it always grades the pair hardcoded at its line 33–34:

```
BOARD = hub_board_v10.kicad_pcb
SCH   = schematics/flight_board/v10_flight.kicad_sch
```

Measured on master: that pair currently reports **`PARITY: 6 failure(s)`** — six G4 node-parity
failures on `+3V3`, `E28_BUSY`, `E28_CS_N`, `E28_DIO1/2/3`, where the board has `U_E28` pins and
the schematic has `U_LORA1280` pins. The gate is parameterisable (`--board`, `--sch`) but the
hook never uses those flags.

So the repository has a parity gate that: fails on master for one pair, is blind to the base
station entirely, and is invoked identically for every board. It is not currently a gate over
anything that ships.

## 4. What is NOT being done here, and who must decide

Fixing this is not a transcription task. Four of the parts need **electrical decisions that do
not exist in any document**:

1. **`R_FB1` / `R_FB2` values.** The board carries `100k` and `22.6k`. The generator has `R_PG`
   (a 100k pull-up) but no feedback divider at all — the generator instead uses
   `TPS62163DSG`, a *fixed* 5 V part. The board uses `TPS62162`, an *adjustable* part, which
   requires the divider. **These are different regulator architectures**, and one of the two
   artifacts is wrong. Choosing between a fixed-output and an adjustable regulator is a design
   decision, not a fix.
2. **Where the radio's SPI goes.** The RFM96W needs SCK/MISO/MOSI/CS/RST/G0 on RP2040 pins. Those
   pin assignments exist nowhere. Picking them changes the board's netlist and may change the
   layout.
3. **`R_EN`'s role.** Present on the board, absent from the generator. Either the generator
   omits a required pull-up or the board has a component that should not be there.
4. **The `U_DET`/`U_VGA` rails.** `+5V_DET`, `+5V_VGA`, `+5V_LNA_SW` are in the generator and
   gone from the board. Whether the ADR-149 replacement module needs any of those rails is not
   recorded.

**`[UNVERIFIED]` and not fixable by reading the repo.** Each of these needs either the operator
or the freeze document, and the freeze (`docs/BASE-STATION-PCBA-D14-FREEZE.md`) predates
ADR-149.

## 5. The shape of the fix, once the decisions exist

1. Delete the 30 retired components from `gen_base_station_netlist.py`.
2. Resolve the regulator question: fixed `TPS62163` (generator) or adjustable `TPS62162` +
   `R_FB1`/`R_FB2` (board). Pick one, record it in an ADR, make both artifacts match.
3. Add `U_RADIO` to the generator with its pin-to-net map.
4. Regenerate the netlist, then the schematic (`gen_base_station_schematic.py`), then run
   `base_station_parity.py` — which is the gate that would prove A == B.
5. Re-assign nets on the PCB from the regenerated netlist and re-route.
6. Only then is the board electrically a board.

## 6. Honest position

The base station is now:

```
geometry       62.0 x 40.0 mm = 24.80 cm2, 27 parts        solid
routing        454 tracks, 48 vias, 0 unconnected           solid
DRC            0 clearance / shorts / courtyards / holes   solid
RF handoff     0 RF traces, connectors on board            solid, gated
3D models      22 of 23 resolve, 1 recorded gap            solid
BOM            21 of 27 lines with verified LCSC stock      solid
electrical     NO SOURCE OF TRUTH                            blocking
```

Everything that can be measured about the *geometry* has been measured and passes. The
*electrical* definition is missing, and that is not something more DRC passes can find.
