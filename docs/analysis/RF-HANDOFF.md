# RF is handed off, not routed: where each radio's RF actually lives

**Status:** constraint adopted 2026-11-30. Measurements below are from the boards as they
stand on disk.
**Constraint (operator, verbatim):** *"lets avoid routing any RF lanes. Lets make sure that
all the RF work is handed off to dedicated hardware like that of niceRF"*

---

## 1. What the constraint means, and what it does not

An RF lane is copper that carries a signal above roughly 100 MHz, or that has to hold a
controlled impedance: antenna feeds, matching networks, filter interconnects, PA/LNA output
traces. The constraint says **none of that is laid out on our boards.** The radio is a
purchased module with its matching network inside it, and the connection to an antenna is a
coaxial connector, not a trace.

This does not mean "no radios". It means **no RF design.** The NiceRF modules already embody
it: the E28-2G4M27SX is a complete board with matching network, and ADR-118 §3 records that
choice explicitly — *"the whole E28 board with the matching network included so that we don't
need to design that ourselves."* The constraint the operator has now stated is the
generalisation of a decision that was already made for one part.

## 2. Measured state, per board

```
base station   RF-named nets 2  (RF_2450_TX, RF_433_ANT)   segments on them: 0
flight hub v11 RF-named nets 0                             segments on them: 0
power/compact  RF-named nets 0                             segments on them: 0
```

**No board carries a single RF trace.** The constraint is satisfied today.

But there is a second question that the first does not answer, and it is the uncomfortable
one:

```
base station   U_RADIO (RFM96W)   18 pads,  0 netted   <- the radio is not connected to anything
```

The base station is RF-clean because it is **electrically incomplete**, not because the
handoff was done properly. The 18 header pads of the RFM96W have no nets at all: no SPI, no
power, no ground. The board routes 454 tracks and connects the RP2040 to its flash, crystal,
regulator and the SWD header, and connects nothing to the radio.

That is the honest reading: *"no RF lanes routed"* is true, and *"the radio works"* is not
established. The remaining work is not RF work — it is ordinary digital wiring, SPI and
power, which is exactly what the constraint intends.

## 3. What the handoff requires, and where each part of it lives

| function | who does it | on our board |
|---|---|---|
| 433 MHz receive/demodulate | purchased SX1276 module (RFM96W) | SPI + 3V3 + GND only |
| 433 MHz PA / antenna | module's own matching network, SMA out | SMA connector, no trace |
| 2.4 GHz ranging | E28-2G4M27SX (whole module, ADR-118 §3) | SPI/power only |
| 2.4 GHz data | LR2021 modules (U2/U3) | SPI/power only |
| GNSS | u-blox MAX module | UART/power only; antenna on the module |
| antenna connection | coaxial connector, bulkhead | nothing to lay out |

So the PCB's RF content is reduced to **connector placement**. That is why the edge rule in
`packer_v3.py` matters and why it was the defect that had to be fixed: with no RF traces, the
only RF-relevant geometry is whether the connector body sits on the board and reaches its
edge.

## 4. Consequences that are now design rules

1. **No impedance-controlled traces anywhere.** `[MEASURED]` No net on any board requires a
   50 Ω stackup. The 4-layer 0.60 mm stackup therefore does **not** need to be re-costed for
   RF — which removes one of the three open blockers on the base station.
2. **Connector mechanical access becomes the RF constraint.** An SMA whose body hangs off the
   board is the RF failure mode now, not a bad trace. That is what was wrong before this
   change: both jacks hung 2.9 mm off the outline because the packer anchored the origin to
   the edge instead of the body.
3. **Antenna keepout is a module datasheet question, not a layout question.** If a module has
   an on-board PCB antenna (the ESP32-S3-WROOM-1-N8R8 variant chosen for the pre-stretch rig),
   then the keepout is real copper-free area and *must* be respected. If the module uses an
   external connector, there is no keepout. These must be checked per chosen variant rather
   than assumed board-wide.
4. **`[OPEN]` The RFM96W's antenna connection.** The Adafruit breakout has a u.FL or SMA
   pigtail depending on variant; the board provides `J_433_RX` as its own SMA. Whether the
   module's own antenna connector is used, or the module is wired to `J_433_RX`, is a
   mechanical decision that has not been taken. If the latter, that *is* a short RF run and
   would violate the constraint — in which case the correct answer is to use the module's own
   connector and delete `J_433_RX`.

## 5. The gate this should become

Following the pattern that has worked on this repo (`tht_access.py`, `check_sch_gates.py`),
the constraint should be enforced by something other than good intentions:

```
rf_handoff.py
  for every net whose name matches RF/ANT/433/2450/2G4/uFL:
      assert segment count == 0            -> FAIL if any trace exists
  for every connector on an RF net:
      assert body fully on board           -> FAIL if any overhang
      assert body within 2 mm of an edge   -> FAIL if buried
  report every radio module's pad count and netted count, so an unconnected radio
  is visible rather than silent
```

The last assertion is the one that would have caught today's real defect, and it is also the
one that reports "18 pads, 0 netted" honestly instead of letting a routed board look finished.
