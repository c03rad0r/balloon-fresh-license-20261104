# Supercap land pattern, orientation, and the settled outline

**Status:** measurement and decision. Resolves the last open geometry question from
`hub-operative-outline-verification.md`.
**Date:** 2026-11-28

---

## 0. Headline

Three questions asked, three answers, and one defect nobody was looking for.

1. **Land pattern: `CP_Radial_D8.0mm_P3.20mm_SCC`** (built, in this repo).
   ~~`CP_Radial_D8.0mm_P3.50mm`~~ — **CORRECTED 2026-11-28: pitch is 3.2 mm, not
   3.50.** The 3.50 figure came from a distributor listing; the manufacturer's
   mechanical table (AVX TDS-SC-0001 Rev 11) gives D=8 → P=3.2, d=0.6. A land
   pattern must be built from the mechanical table, never a distributor page.
   See `hub-supercap-land-pattern-fix.md`. The part is Ø8 × 20 mm on a
   **3.20 mm** lead pitch. **v11's `CP_Radial_D10.0mm_P5.00mm` is the wrong
   footprint** — it is for a 10 mm can on a 5 mm pitch, and no 3.3 F part exists
   in a 10 mm can.
2. **Orientation: standing. Not a decision — a consequence.** A radial-lead can
   stands by construction. Its 20 mm case length is **height above the board**,
   not plan area. There is nothing to choose.
3. **Outline: 42.06 × 35.99 mm = 15.14 cm².**

1. **The land pattern does not match the part.** v11 uses
   `CP_Radial_D10.0mm_P5.00mm`; ADR-006's part is **SCCR20B335SRB**, whose pitch is
   **3.2 mm**, not 5.0 mm. **The committed footprint cannot accept the specified
   supercapacitor.**
2. **Orientation is settled: upright.** It is a radial through-hole part, so its
   20 mm length is vertical (Z), not in-plane. The "flat 8 × 20 = 1.60 cm²"
   footprint that the operative outline assumed **does not exist for this part
   class**.
3. **The cells are on the FRONT face on v11, not the back.** The 37.99 mm height
   was justified by "two cells on the back face". Both the face and the
   orientation in that derivation are wrong.

**Settled outline: 42.05 × 37.69 mm = 15.85 cm²**, recomputed from first
principles. The published 15.97 is within **0.8 %** of it — but by coincidence,
not by reasoning: its 37.99 mm was derived from a premise that does not hold, and
it still contains an unexplained 0.89 mm self-contradiction.

---

## 1. The land pattern, confirmed two ways

### From the board file (definitive)

```
C_CAP1  library id : CP_Radial_D10.0mm_P5.00mm
  pads 2, PTH, drill 1.00 mm, pad size 2.00 x 2.00
  pad-to-pad distance 5.00 mm
C_CAP2  identical
  face: FRONT (neither is flipped)
```

### From the AVX SCC datasheet

The 3.3 F / 2.7 V radial part is **SCCR20B335SRB**:

| Parameter | Datasheet | v11 footprint | Agrees? |
|---|---|---|---|
| Diameter D | **8 mm** | 10 mm | **no** |
| Length L | **20 mm** | — (Z axis) | n/a |
| Lead pitch P | **3.2 mm** | **5.00 mm** | **NO** |
| Lead diameter d | 0.6 mm | drill 1.00 mm | no |
| Rated | 2.7 V, 65 °C | — | n/a |

Datasheet mechanical table: `D 8 → P 3.2 → d 0.6`; `D 10 → P 5.0 → d 0.6`.
**The board's footprint is the D10 geometry; the specified part is D8.** These are
different mechanical parts.

**Consequence:** as committed, the v11 board cannot seat an SCCR20B335SRB. Either
the footprint changes to a D8/P3.2 land, or the part changes to a D10 body (the
SCCS20B505SRB is D10 × L20 but is **5 F**, not 3.3 F). This is a real BOM defect,
not a documentation one — and it is invisible to DRC, because DRC does not know
what part is meant to go in the footprint.

## 2. Orientation: upright, and it was never a choice

A radial-leaded cylindrical capacitor is mounted with its body **perpendicular to
the board**. The 20 mm length is vertical. There is no in-plane 20 mm axis.

| | Board footprint | Height above board |
|---|---|---|
| **Upright (actual)** | **D × D = 0.64 cm²/cell** (D8) or 1.14 cm²/cell (D10 fp) | **~21 mm** incl. leads |
| "Flat" (assumed by the operative doc) | 8 × 20 = 1.60 cm²/cell | 8 mm |

The flat option would require a **solder-pin or weldable-lug** format, which the
SCC series only offers from 100 F upward. **For a 3.3 F/2.7 V part, upright radial
is the only format that exists.**

So the 1.92 cm² that the orientation question was "worth" is not actually
available: **you cannot lay this part flat.** The operative outline's 3.20 cm²
supercap reservation was 2.5× too pessimistic, and its conclusion was saved only
because the error happened to be small in the height axis.

## 3. The decision, recorded

**Decision: upright radial cells, two of them, on the front face.**

- **Why:** it is the only format available for 3.3 F/2.7 V; it is also what v11
  already does, so the change is a footprint correction rather than a re-layout.
- **What it costs:** **~21 mm of enclosure height** above the board, which makes
  the supercaps the tallest items on the payload. Board area cost is
  **0.64 cm²/cell = 1.28 cm² total** at D8.
- **What it forces:** the enclosure internal height must clear ~21 mm, and the
  two cells need **no copper under them** (THT barrels) plus balancing resistors
  per ADR-006.
- **Alternative rejected:** a solder-pin/horizontal format to trade height for
  area. Rejected because the SCC series has no ≤10 F horizontal part, so it would
  mean a different capacitor family — a real option, but a BOM decision with its
  own mass and ESR consequences, not an orientation tweak.
- **What would change it:** an SMD supercapacitor at 3.3 F/2.7 V with a
  documented envelope. Those exist as large chips (typ. 10 × 10 × 5 mm, ~1.0 cm²),
  which would be *larger* in area than upright and save ~16 mm of height.

## 4. The settled outline

Height is set by the front face alone, with upright caps:

```
1.2 (edge) + 21.69 (F33 envelope) + 1.5 (gap) + 12.10 (sensor/power row) + 1.2 (edge)
= 37.69 mm
```

The upright cell (D8 body, 20 mm long, vertical) sits **inside** the 12.10 mm
sensor/power row — it does not add height, because it is not competing for
in-plane space.

| | Value |
|---|---|
| Width (agreed, PR #589 / #591) | 42.05 mm |
| Height (this document) | 37.69 mm |
| **Area** | **15.85 cm²** |
| vs v1 (20.14) | −21 % |
| vs v11 (57.75) | −73 % |
| Published figure | 15.97 cm² — **0.8 % high, by coincidence** |

**Use 15.85 cm².** It is derived from a premise that holds, and it removes the
unexplained 35.29 / 36.18 contradiction: there is no separate back-face height
requirement at all.

## 5. What remains open

1. **The footprint fix.** `CP_Radial_D10.0mm_P5.00mm` must become a D8 / P3.2 land
   before any fab order. This is now the highest-priority hardware defect on the
   board — higher than the outline, because the board cannot be assembled as
   committed.
2. **Enclosure height ≥ 21 mm** must be confirmed against the payload's other
   constraints. Not a PCB measurement.
3. **Balancing resistors.** ADR-006 specifies 2 × 10 kΩ across the series pair.
   Present on v11 but not verified against the final cell choice.

## 6. Reproduction

```
cd tracker/hardware
/usr/bin/python3 ../../docs/analysis/hub-supercap-landpattern.py   # footprint + datasheet
/usr/bin/python3 ../../docs/analysis/hub-face-bounds.py            # which face binds
python3 ../../docs/analysis/hub-supercap-verify.py                 # arithmetic
```

Datasheet: `https://farnell.com/datasheets/2194051.pdf` — SCC series ratings
table, radial-lead block, line `SCCR20B335SRB 8 20 3.3`.

## 7. Correction record

| Claim | Where | Status |
|---|---|---|
| "two cells on the back face need 37.99 mm" | `hub-operative-outline.md` | **wrong on two counts** — cells are on the FRONT face and are upright |
| "flat 8 × 20 = 1.60 cm²/cell, 3.20 cm² total" | `hub-operative-outline.md` | **impossible** — no horizontal ≤10 F SCC part exists |
| "15.97 cm² operative" | same | **superseded by 15.85 cm²** |
| "orientation is worth 1.92 cm²" | my #591 | **withdrawn** — the trade is not available for this part class |
| "35.29 vs 36.18 contradiction" | my #591 | **resolved** — there is no back-face height requirement |
| "CP_Radial_D10.0mm_P5.00mm is correct for ADR-006's part" | v11 board | **false** — D8/P3.2 part in a D10/P5.0 land |