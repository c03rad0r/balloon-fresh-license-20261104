# ADR-152 — Deleting the retired RF chain is a rewiring, not a deletion

**Status:** PROPOSED
**Date:** 2026-11-30
**Depends on:** ADR-149 (rescope, retired the analogue chain), ADR-151 (two LR2021s)
**Blocks:** any netlist regeneration for the base station

---

## Context

`ELECTRICAL-GAP.md` measured the base station as having no electrical source of truth:

```
gen_base_station_netlist.py (53 components)  vs  base_station_routed_final.kicad_pcb (27 parts)
  30 parts in the generator, not on the board
   4 parts on the board, not in the generator:  U_RADIO, R_EN, R_FB1, R_FB2
```

The obvious next step was "delete the 30 retired parts from the generator". **That is not safe,
and this ADR records why.**

## The measurement that stops the naive deletion

The 30 parts are not an isolated subgraph. `U_MCU` — a part that is staying — drives them.

Measured on the routed board (`verify_gpio_math.py`), **7 of U_MCU's 57 netted pads** exist only
to serve the retired chain:

| board pad | signal | consumed by | after retirement |
|---|---|---|---|
| 7 | `DET_VOUT` | `U_DET` (AD8318) | orphaned |
| 18 | `VGA_GAIN0` | `U_VGA` (ADL5240) | orphaned |
| 19 | `VGA_GAIN1` | `U_VGA` | orphaned |
| 20 | `VGA_GAIN2` | `U_VGA` | orphaned |
| 21 | `LNA_EN` | `Q_LNA_SW`, `TEE1` | orphaned |
| 22 | `LNA_FLT` | `R_LNA_ILIM`, `Q_LNA_SW` | orphaned |
| 50 | `REG_PG` | power-good indication for the analogue rail | orphaned |

18 lines in the generator reference the retired rails. Deleting the parts leaves the MCU
asserting seven signals into nothing — the "pad with no net" defect class that
`ELECTRICAL-GAP.md` and the RF port gate were written for, except at schematic level.

### A second divergence found while measuring

**The generator and the board do not agree on RP2040 pad numbering.** The generator assigns
`VGA_GAIN0` to pad **29** and `LNA_EN` to pad **32**; the board carries them on pads **18** and
**21**. The generator's own comment says *"Physical QFN pads from datasheet Figure 3, NOT GPIO
numbers"* — but the routed board was generated from a different mapping.

This is not a cosmetic discrepancy. A netlist whose pin map disagrees with the footprint's pad
numbering produces a board that is electrically wrong in every pin it touches, and no DRC or
parity check compares pad **numbers** against a datasheet — parity only compares the two
artifacts to each other, so if both are consistently wrong it passes.

**It is unresolved which mapping is correct**, and it must be settled against the RP2040
datasheet before any netlist regeneration. See open question 5.

## Decision

### D1 — The seven MCU pads must be assigned, not left dangling

Retiring the chain frees **7 RP2040 pads** (measured: 7, 18, 19, 20, 21, 22, 50), and ADR-151
needs:

```
LR2021 #1 (433 MHz RX)   CS_N BUSY IRQ RESET_N   4 marginal
LR2021 #2 (2450 MHz TX)  CS_N BUSY IRQ RESET_N   4 marginal
SCK / MISO / MOSI        shared with U_FLASH     0 marginal
                                                ----------------
                                                  8 marginal
```

**8 needed against 7 freed — a shortfall of exactly 1 pin.** That is why D1 is a decision with a
number attached rather than a cleanup instruction: retiring the analogue chain does not fully
fund the full-duplex change. The shortfall is covered by sharing the `RESET_N` line between the
two LR2021s (they are independent devices on independent CS lines, so a common reset is
legitimate), which brings the need to 7 and closes it exactly.

### D2 — The freed pads go to the radios

1. pads **18, 19, 20, 21** → `LR_LF_CS_N`, `LR_HF_CS_N`, `LR_LF_BUSY`, `LR_HF_BUSY`
2. pads **22, 7** → `LR_IRQ` (one per module; separate IRQs are preferable to a wired-OR because
   they let firmware distinguish "downlink ready" from "downlink failed")
3. pad **50** → `LR_RESET_N`, shared by both modules

**Not yet decided:** whether both IRQs are really needed or one is polled. That depends on
firmware and does not change the footprint.

### D3 — `+5V_*` rails are deleted with the chain, not retained

`+5V_DET`, `+5V_VGA`, `+5V_LNA_SW` and the ferrite/limiter network around them
(`FB_VGA`, `FB_DET`, `Q_LNA_SW`, `R_LNA_ILIM`, `C_VGA1/2`, `C_DET1/2`, `C_TAP`, `TEE1/2`,
`J_LNA_FEED`) exist only to isolate an analogue receiver that ADR-149 retired. The replacement
LR2021 modules take `+3V3` and do their own RF conditioning internally. **No 5 V rail is
required by any surviving part**, and the buck stays at its single 5 V output feeding the LDO.

### D4 — This does not resolve the regulator question

`ELECTRICAL-GAP.md` §4 records that the board carries `R_FB1`/`R_FB2` (implying an **adjustable**
`TPS62162`) while the generator specifies a **fixed** `TPS62163DSG` with no divider. **That
remains an open design decision for the operator** and is not answered by retiring the RF chain.
The two artifacts still disagree, and both cannot be right.

## Consequences

### Must change
1. Delete 30 components and their nets from `gen_base_station_netlist.py`.
2. Reassign RP2040 pads 29–32, 34, 38 to the LR2021 SPI/control lines per D2.
3. Delete the three 5 V rails and their filters.
4. Add `U_RADIO_LF` and `U_RADIO_HF` (ADR-151).
5. Regenerate netlist → schematic → run `base_station_parity.py` → reassign PCB nets → re-route.

### Unchanged
- Board outline (RF module swap is −0.73 cm², absorbed inside the 62 × 40 mm).
- All existing routing outside the RF block.
- The BOM work already merged, minus the RFM96W line.

## Open questions

1. **The regulator.** Fixed `TPS62163` or adjustable `TPS62162` + divider? Operator decision.
2. **Which two NC pads** take the last two radio signals.
3. **IRQ sharing** vs polling.
4. **Does the ground station need its own SX1280 for ranging?** ADR-151 §"Open questions"
   records that ranging needs a 2.4 GHz radio at both ends and the repo never says whether
   ground ranging exists.
5. **Which RP2040 pad mapping is correct?** The generator and the routed board disagree
   (generator pad 29/32 vs board pad 18/21 for the same signals). This must be settled against
   the RP2040 datasheet — QFN-56 physical pad numbers are not the same as GPIO numbers, and the
   repo contains both conventions with no record of which was verified.
