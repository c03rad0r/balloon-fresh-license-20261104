# v11: rework, not write-off — and the RP2040 case against it was false

**Measured:** 2026-12-01
**Board:** `tracker/hardware/hub_board_v11_stage1.kicad_pcb`
**MCU:** `U1` = **ESP32-S3-WROOM-1U**, 62 pads (confirmed from the footprint, not from a document)

---

## 1. The premise is withdrawn

On 2026-11-30 this project's RP2040 gate was pointed at v11's `U1` and reported five defects,
including `IOVDD` (pad 1) tied to ground. `U1` is an **ESP32-S3-WROOM-1U**. The gate applied an
RP2040 QFN-56 pin table to a different chip, so those findings described the gate, not the board.

Corrected in PR #654 (`1dd37e4d`): the gate now refuses any footprint that is not an RP2040.

**Every RP2040-derived v11 finding is withdrawn.** No conclusion in this document rests on them.

## 2. What the ESP32-S3 actually measures

`audit_esp32.py`, against the module's own pad functions:

```
ground pads   (1, 40, 41)   GND       ok
power pad     (2)           +3V3      ok
EN pad        (3)           /EN       ok, not hard-tied to a rail
netted        33 of 41 numbered pads
```

**RESULT: PASS.** Power, ground and enable are correct. The strapping pins are not tied to a
rail, so the module is not forced into download mode at every reset.

So the question "should v11 be scrapped" no longer has a pin-mapping reason behind it.

## 3. What is genuinely still wrong with v11

Native DRC on the board as it stands:

```
unconnected_items      81
copper_edge_clearance  18
lib_footprint_mismatch 11
courtyards_overlap      5
lib_footprint_issues    8
track_dangling          1
silk_overlap           15
```

The 81 unconnected are concentrated and diagnosable, not diffuse:

```
6x +3V3 of U6          6x +3V3 of U5          3x VSCAP of U7
3x F33_VCC of C_BULK
4x W3_SOLAR_N of J_W3  4x W2_SOLAR_N of J_W2  3x W1_SOLAR_N of J_W1 ...
```

Those are the solar-string returns and the bulk decoupling on the radio rails — copper that was
never finished. **This is a routing backlog, not a design defect.** It is the same class of work
already done on the base station (103 → 0 unconnected in one FreeRouting pass plus a 1.5 mm nudge).

## 4. The RF problem is real, separate, and already quantified

From PR #651, measured directly rather than inferred:

```
U2   LoRa2021F33_2G4       pad 9 NO NET   pad 10 NO NET
U_C  LoRa2021_Castellated  pad 9 NO NET   pad 10 NO NET
U3   LoRa2021_Castellated  pad 9 NO NET   pad 10 NO NET
any RF net joining two or more pads: NONE
```

ADR-034 names pads 9 and 10 as the antenna ports. Every radio's antenna pin floats. That is a
**six-pad hand-wire bodge on a fabricated board, or a re-spin** — and it is the one finding that
does argue against reworking this particular board.

## 5. Verdict: rework the routing, re-spin the RF

Two different questions were being answered as one.

**Rework (cheap, bounded):** finish the 81 unconnected nets. This is a router run plus geometry
nudges, exactly what closed the base station. Nothing in the design is wrong; the copper is
unfinished. Doing this also clears most of the 18 edge violations, since those tracks will be
re-laid.

**Re-spin (unavoidable, if the radio must work):** connect the six antenna pads. On a castellated
module the pad is on the module, not on the board, so a wire can be soldered from the module's own
pad to a matching network — that is a bench bodge on a delivered board, acceptable for a
one-off test article and not for a product.

**So:** v11 is worth reworking **if** you want a test article to validate the firmware, power and
solar paths. It is not worth reworking **as a radio**. The radio needs the antenna pads netted at
layout time, which the next revision does anyway.

## 6. What this changes about "use ESP32-S3, not RP2040"

The operator's instruction is `ESP32-S3, not RP2040`. That is now a **requirement on the base
station too**, and the base station does not meet it:

```
base station U_MCU   RP2040-QFN-56   70 pads
v11        U1        ESP32-S3-WROOM-1U  62 pads
```

The base station was built on an RP2040 because ADR-149/150 specified one. If the fleet standard
is ESP32-S3, the base station's MCU changes, and with it:

- the pin table (RP2040 QFN-56 → ESP32-S3 module, 62 pads)
- the netlist generator, schematic and every net assignment
- the free-pad arithmetic in ADR-154 (**7 freed pads, 8 needed** — the ESP32-S3 has far more GPIO,
  which removes the shortfall)
- the routing, entirely

**This is the largest single item on the programme and it is not yet recorded as a decision.**
It should be an ADR before any netlist work begins, because it supersedes the pin planning in
ADR-154 and the MCU choice in ADR-149/150.

## 7. Order of work

1. **ADR: ESP32-S3 as the fleet MCU** — supersedes the RP2040 in ADR-149/150, rewrites ADR-154's
   pin budget (the 1-pin shortfall disappears).
2. Regulator decision (blocked on the operator: fixed `TPS62163` vs adjustable `TPS62162`).
3. Regenerate the base-station netlist on the ESP32-S3 pin table.
4. Net the antenna ports at layout time (ADR-153's two LR2021s).
5. Route; gate on `unconnected 0`, `shorts 0`, four corner holes clear.
6. v11: finish its 81 nets only if a test article is wanted.
