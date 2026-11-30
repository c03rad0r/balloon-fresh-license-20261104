# Base station BOM: 21 of 27 lines resolved to real LCSC numbers

**Board:** `base_station_routed_final.kicad_pcb` (62.0 × 40.0 mm, 27 parts, 454 tracks)
**BOM:** `bom-jlc.csv` — 27 lines, 21 with a verified LCSC number
**Date:** 2026-11-30

---

## 1. What was wrong before

`docs/analysis/FINDING-bom-not-order-ready.md` (2026-11-07) recorded that **no board in this
repo had any part numbers at all** — not the v10 board, not v11, not any candidate. JLCPCB
cannot quote or assemble without an LCSC number per line, so every board in the repo was
unorderable for a reason that had nothing to do with routing, placement or DRC.

That finding sat open for three weeks. This closes it for the base station.

## 2. Every number is resolved by query, not recalled

The resolver (`resolve_lcsc.py`) asks the JLCPCB SMT parts API and accepts a candidate only
if it is in stock and its package matches the footprint. It refuses rather than guessing:

- a part with no in-stock candidate is reported `UNRESOLVED`, never invented
- an unreachable API aborts the whole run, because **a BOM built from memory is worse than no
  BOM** — a wrong code either rejects the line or ships the wrong part onto a board every
  other gate says is clean

Each line was then re-queried by its code and its stock confirmed independently:

```
C54157530  stock 5 819        10uF 25V 1206
C5673      stock 6 480 969    1uF 0603
C53084447  stock 404 804      100nF 0402
C1859      stock 66 984       22uF 1206
C53084476  stock 10 457       15pF 0402
C8678      stock 2 102 271    SS34
C113988    stock 78 532       TVS 15V SMB
C56434581  stock 9 557        1x4 2.54 header
C92959     stock 6 315        2.2uH 3A inductor
C25741     stock 10 597 236   100k 0402
C26960     stock 55 604       22.6k 0402
C25744     stock 29 974 687   10k 0402
C2456211   stock 20 082       W25Q16 SOIC-8
C6186      stock 1 122 751    3.3V 1A LDO
C2040      stock 86 143       RP2040
C40256     stock 10 534       TPS62162 WSON-8
C9002      stock 481 201      12MHz 3225
```

**17 unique codes, 0 problems.** Lowest stock is 5 819 — comfortably orderable.

## 3. Three lines had to be re-picked, and why that mattered

The first pass produced correct numbers for three parts that **could not be bought**:

```
D_TVS    C86366     1 in stock
U_FLASH  C131025   17 in stock
U_REG    C97534    10 in stock
```

**A BOM is not orderable because every line has a number. It is orderable because every line
can be bought.** At single-digit stock JLCPCB refuses the line or backorders for weeks. All
three were re-queried with a 500-unit floor and replaced with genuine higher-stock parts:

```
D_TVS    C113988   78 532
U_FLASH  C2456211  20 082
U_REG    C40256    10 534
```

## 4. The six lines deliberately left without a number

These are **not** failures. They are parts JLCPCB does not stock as a normal line:

| ref | what it is | disposition |
|---|---|---|
| `U_RADIO` | Adafruit RFM96W breakout | consign / hand-fit — a third-party module |
| `J_433_RX` | Amphenol 132134-10 SMA jack | mechanical, hand-fit |
| `J_2450_TX` | Amphenol 132134-10 SMA jack | mechanical, hand-fit |
| `J_PWR` | 4Ucon 10693 terminal block | mechanical, hand-fit |
| `TP_5V` | bare copper test pad | no part exists |
| `TP_GND` | bare copper test pad | no part exists |

Giving these a plausible-looking code would be exactly the fabrication this document exists
to prevent. They are marked `HAND-FIT` in the BOM and must be listed as "do not populate" in
the JLCPCB assembly options, then fitted by hand.

## 5. What is still open

1. **`D_TVS` value is still `TVS clamp (set point TODO(unverified))`.** The *part* now has a
   code, but the *standoff voltage* it was chosen for has never been calculated. A TVS with a
   wrong clamp voltage either conducts in normal operation or fails to protect. The code is
   correct for 15 V standoff; the requirement is unverified.
2. **`U_RADIO`'s 18 pads have no nets.** The base station schematic contains **zero symbols
   for the radio** — it still has AD8318, ADL5240, SAW_433, the chain ADR-149 retired. A BOM
   line without a netlist routes nothing.
3. **`RFM96W` row-B pin order is `[UNVERIFIED]`** — assumed mirrored from row A. This is the
   highest-risk assumption on the board.
4. **The other two boards have no BOM at all.** The same resolver can be pointed at them once
   their placement stops changing.
