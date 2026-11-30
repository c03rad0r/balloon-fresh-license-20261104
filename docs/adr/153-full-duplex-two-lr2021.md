# ADR-153 — Full duplex needs TWO LR2021s, and it retires the SX1276

**Status:** PROPOSED
**Date:** 2026-11-30
**Supersedes:** ADR-149 D2 (the "SX1276-class 433 MHz module"), in part
**Related:** ADR-034 (band split), ADR-071 (full-duplex gateway), ADR-118 §3 (SX1280 ranging)

---

## Context

The operator's requirement: **"We need full duplex LR2021 and SX1280."**

That sentence cannot be implemented literally, and the reason is in the datasheet, not in
opinion:

> "The **LR2021 is a half-duplex** radio frequency (RF) transceiver" — *LR2021/LR2022/LR2012
> Datasheet Rev 2.2*, §1.1
>
> "The SX1280/81 transceivers provides ultra-long range communication in the **2.4 GHz band**"
> — *Semtech LoRa product overview*, SX1280 2400 MHz, +12.5 dBm, -132 dBm

And the SX1276, which this ADR retires:

> "SX1276 — **137–1020 MHz** Long Range Low Power Transceiver" — *Semtech product page*

So the three sourced facts are:

| part | duplex | bands | note |
|---|---|---|---|
| LR2021 | **half** | 150–960 MHz (RFI_LF/RFO_LF) + 1.5–2.5 GHz (RFI_HF/RFO_HF) | one radio at a time |
| SX1280 | **half** | 2400 MHz only | the ranging part |
| SX1276 | half | 137–1020 MHz | **fully inside the LR2021's LF band** |

**One LR2021 cannot be full duplex.** Full duplex through a balloon therefore requires two
independent LR2021 transceivers, each held in its own direction, plus the SX1280 if ranging
continues. That is the architecture; there is no firmware trick around it.

## Decision

### D1 — Two LR2021s per duplex node, one per direction

Per ADR-071, the ground side receives on **433 MHz** and transmits on **2450 MHz** — bands
5.65× apart, duplexed by band separation, no circulator. Each LR2021 drives exactly one
direction, using one of its two RF ports:

```
ground station
  LR2021 #1  RFI_LF  ->  433 MHz SMA   (receive from balloon)      always listening
  LR2021 #2  RFO_HF  ->  2450 MHz SMA  (transmit to balloon)       always able to talk
```

This satisfies ADR-071 D2 (half-duplex T/R switch rejected) with two parts that each stay in
one direction permanently. The flight hub mirrors it for simultaneous up/down relay.

### D2 — The SX1276 module is removed, and this is a saving, not a cost

ADR-149 D2 required "an SX1276-class 433 MHz breakout (Adafruit RFM96W or equivalent)" to give
the base station a 433 MHz receiver. That requirement was written before the full-duplex
constraint was known. It is now redundant:

1. **The LR2021 already covers 137–1020 MHz.** Its LF port does 433 MHz natively, at +22 dBm
   and -148 dBm-class sensitivity. A second chip for the same band adds a part, a bus and a
   failure mode to do a job an LR2021 in the design already does.
2. **Full duplex requires a 2.45 GHz transmitter anyway**, which the SX1276 cannot provide at
   any price — it stops at 1020 MHz.
3. **It is not smaller.** Measured footprint extents:

```
  SX1276 RFM96W module              7.55 cm2
  2x LR2021 cast module             6.82 cm2   (2 x 3.41)
  ------------------------------------------------
  replacing SX1276 with 2x LR2021  -0.73 cm2, and full duplex as a side effect
```

So the board gets *smaller* and gains a capability. This is the rare change that costs nothing
against the operator's standing priority ("reduce the surface area as much as possible").

### D3 — The SX1280 stays, as `U_E28` on the flight board

The operator said "keep the sx1280 for ranging" and that holds: ADR-118 §3 has `U_E28` as an
`E28-2G4M27SX`. It is an independent 2.4 GHz half-duplex radio whose purpose is time-of-flight
ranging, not duplex. It does not participate in the duplex pair and is not a substitute for
either LR2021.

### D4 — All three radios remain module-level handoffs

Per the standing constraint ("all RF work handed off to dedicated hardware like NiceRF"), every
one of these is a purchased module with a 50 Ω port. **No RF trace is laid out on any board; no
impedance-controlled routing is required.** The two LR2021 ports terminate at SMA jacks on the
board edge, per `tracker/hardware/rf_handoff.py`.

**But "handoff" is not "done", and the measurement below is why this ADR exists.**

## Measured consequences

`radio_area2.py`, footprint extents from pcbnew:

| module | extent mm | pads | area cm² |
|---|---|---|---|
| LR2021 Cast (small) | 21.81 × 15.63 | 18 | 3.41 |
| LR2021 F33 (+PA) | 39.65 × 22.30 | 18 | 8.84 |
| SX1280 E28 (+PA) | 17.25 × 22.15 | 16 | 3.82 |
| SX1276 RFM96W | 29.55 × 25.55 | 18 | 7.55 |

Radio copper by architecture:

```
A. 2x LR2021 cast + SX1280 E28          10.64 cm2    <- base station, full duplex
B. 2x LR2021 F33  + SX1280 E28          21.50 cm2    <- flight hub, 33 dBm
C. 2x LR2021 cast + SX1280 + SX1276     18.19 cm2    <- rejected: SX1276 redundant
v11 today: F33 + 2x LR2021 cast + E28   19.48 cm2    (5 radio parts)
```

## What this exposes: no radio on any board has an antenna connected

This is the measurement that changes what "the RF is handed off" means in practice.

### The base station

Two antenna jacks, **neither connected to anything**:

```
J_433_RX   pad 1  net RF_433_ANT     other members: NONE     tracks: 0
J_2450_TX  pad 1  net RF_2450_TX     other members: NONE     tracks: 0
```

Each RF net has exactly one member — the jack pad itself. `U_RADIO` (the RFM96W) has 18 pads and
**0 netted**. The station cannot receive on 433 MHz and cannot transmit on 2.45 GHz. It is a
gateway with two antennas and no radio behind either.

### The flight hub — the board that was already ordered

`hub_board_v11_stage1.kicad_pcb` carries three LR2021-class modules plus `U_E28`. ADR-034
records which pads are the antenna ports:

> "(pin 9 `ANT` sub-GHz, pin 10 `ANT-2G4`)" — ADR-034, and "pin 9 `ANT`, the 2 W port"

Measured, pad by pad:

| part | ANT pad (sub-GHz) | ANT-2G4 pad | state |
|---|---|---|---|
| `U2` LoRa2021F33_2G4 | pad 9 — **NO NET** | pad 10 — **NO NET** | both RF ports floating |
| `U_C` LoRa2021_Castellated | pad 9 — **NO NET** | pad 10 — **NO NET** | both RF ports floating |
| `U3` LoRa2021_Castellated | pad 9 — **NO NET** | pad 10 — **NO NET** | both RF ports floating |
| `U_E28` E28-2G4M27SX | n/a (2.4 GHz only) | pin number **not recorded in this repo** | RF port floating |

The `U_E28` row is deliberately incomplete: ADR-118 records it as 16 pads with two extra
control pins (`RX_EN`, `TX_EN`) but never records which pad is RF. That is a documentation gap
to close from the module datasheet, not something to infer from layout position.

And the net-level check:

```
=== any RF net reaching more than one pad (i.e. actually wired) ===
  NONE. No RF net on v11 joins two or more pads.
```

**So on v11 — the board that has been ordered — every radio's antenna pin is unconnected.** The
SPI buses are wired (`/SPI1_*` 22–25 tracks, `/SPI2_*` 8–15 tracks), the control lines are wired,
and the RF ports are not. A radio with its ANT pin floating transmits into nothing and receives
nothing; it cannot be fixed in firmware or by a matching network added later without reworking
the board.

This is the same defect class as the base station, found independently: **a pad with no net
raises no DRC error**, so every gate on this project reports clean while the RF is absent.

### What this means for the full-duplex change

The change is cheaper than it looks, because the RF section has to be built for the first time
either way. Swapping one module for two while that section is being netted costs nothing extra
in rework; doing it after is a re-spin.

## Consequences

### Must change
1. `gen_base_station_netlist.py`: delete the 30 ADR-149-retired components; replace `U_RADIO`
   (RFM96W) with `U_RADIO_LF` and `U_RADIO_HF` (two LR2021 casts); net both to the MCU SPI bus
   and to their respective jacks.
2. Floorplan: RF block grows from one module to two, but net area still falls 0.73 cm².
3. Both antenna jacks must move onto the modules' ports — today they are on dead nets.
4. The flight hub (`hub_board_v11_stage1.kicad_pcb`) already carries `U2` (F33), `U_C` and `U3`
   (LR2021 cast) and `U_E28`. Two of those already supply the duplex pair; the third is spare
   and should be reviewed, not assumed necessary.

### Must NOT change
- No RF copper is routed. Handoff stands.
- SX1280 ranging is untouched.
- The 3D-model and BOM work already completed is unaffected except that the RFM96W line leaves
  the BOM.

## Open questions this ADR does not answer

1. **Ranging on the ground station.** SX1280 ranging needs a 2.4 GHz radio at both ends. If the
   balloon carries `U_E28`, does the ground station also need one, or is ranging a
   balloon-to-balloon function? Not recorded anywhere.
2. **Which LR2021 variant.** The cast module (3.41 cm², no PA) and the F33 (8.84 cm², +33 dBm)
   differ by 5.4 cm² each. The ground RX side needs no PA; the ground TX side may, against the
   2.4 GHz ISM EIRP ceiling ADR-071 already flags as a defect with no winner named.
3. **SPI bus loading.** Two LR2021s plus flash on one RP2040 bus — whether a second SPI
   peripheral or a CS-only split is used is a firmware decision that constrains the netlist.
