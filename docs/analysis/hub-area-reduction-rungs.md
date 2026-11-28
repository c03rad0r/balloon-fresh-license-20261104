# Area reduction: the Rung ladder, corrected

> **STATUS: ANALYSIS, NOT A DECISION RECORD.** No outline frozen, nothing ordered.
> Supersedes the Rung figures in the previous pass, which had a **mm²/cm² unit
> bug** and used **guessed outlines** for the figure panels.

---

## 0. Headline

**Rung 2 as quoted (41.9 × 35.0 = 14.66 cm²) does not close.** It fails on three
independent counts, each sufficient on its own:

1. **92 % required part density.** Parts sum 13.51 cm² into 14.66 cm². Mixed
   rectangular parts with 1.5 mm routing gaps do not reach 92 %; ~68 % is the
   best measured on a free outline, ~75 % is aggressive.
2. **The supercap has no room** — and the real supercap is far bigger than assumed (§4b).
3. **The C3-MINI does not fit vertically.** My first pass said the second row is
   13.88 mm; that was the clearance to the opposite board edge, not a legal part
   height. Inside the edge margins the row is **11.48 mm**, or **9.98 mm** after a
   1.5 mm gap. The rotated C3-MINI is 13.20 mm tall, so **even the C3 alone does
   not fit beneath the module.**

**My own first correction (45.12 × 38.22 = 17.24 cm²) was also too optimistic.**
Consultant review (`kimi-k3.1-pro`, served — see §8) showed the framing error: I
divided parts by the **full outline**, but the edge margins must come *out* of the
outline first. Against the real usable interior the parts **exceed it outright**:

```
interior = (41.9 − 2×1.2) × (35.0 − 2×1.2) = 39.50 × 32.60 mm = 12.877 cm²
parts                                      = 13.5055 cm²
                                           = 104.9 %
```

**The parts are 0.63 cm² larger than the entire usable interior, before a single
gap, via, keep-out or escape route.** That is not a tight packing problem — it is
impossible under any single-sided rectangle model.

**Carry-forward envelope: 45.0 × 40.0 mm = 18.00 cm².**

> **SUPERSEDED 2026-11-28.** This document reasons one-sided (it divides the full
> part set by one usable interior). A two-sided placement at the same width needs
> **41.4 × 37.99 = 15.73 cm²** with the real two-cell supercap bank — smaller than
> either 17.24 or 18.00. See `hub-findings-supercap-correction.md`. The
> consultant's supercap warning in this document was **correct and I had it
> wrong**; its 104.9 % interior argument does not apply to two faces. Reasoning:

- aggregate part occupancy **75.0 %** — inside the credible ceiling the consultant
  gives (75–80 %), not the impossible 92 %
- lateral envelope-to-edge **2.94 mm** on the 39.12 mm module envelope
- the F33 + gap + rotated C3-MINI vertical stack is **38.22 mm**, rounded to 40 mm
  leaves ~1.78 mm for support geometry, fanout and placement adjustment

Still a real result: **18.00 cm² is 69 % below the current 57.75 cm²** and 11 %
below v1's 20.14. But it is not 14.66, and 14.66 was the number the decision would
have been made on.

## 1. How 45.0 × 40.0 is derived

**Width.** The F33 mechanical drawing (NiceRF V1.3) gives a **39.00 ±0.5 ×
21.00 ±0.5 mm** body with 18 pins, and states **no universal carrier margin**.
Two different margins apply to two different things:

| Requirement | Derived width | Mechanism |
|---|---|---|
| Flex conductor-to-edge, 1.5 mm from outermost pad | 39.12 + 3.0 = **42.12 mm** | coverlay bonding, profiling/registration tolerance |
| Stiffener 2.0 mm beyond the outer pad field | 39.12 + 4.0 = **43.12 mm** | support the whole solder-joint field; avoid a stiffness step beside the joints |
| Chosen envelope | **45.0 mm** | 2.94 mm envelope-to-edge; 0.94 mm stiffener-edge to board-edge |

The "3 mm island margin" quoted in the previous pass is **not vendor-mandated** —
pad count does not determine stiffener margin. 2.0 mm beyond the outermost pad is
the defensible preliminary figure; 3.0 mm is conservative but arbitrary.

**Height.**

```
1.2 + 21.12 + 1.5 + 13.20 + 1.2 = 38.22 mm
```

rounded to **40.0 mm**, leaving ~1.78 mm for support geometry and fanout.

**Why not 38.22 exactly:** the consultant's point is that a floorplanning budget
should not be the arithmetic minimum. 45.0 × 38.22 = 17.20 cm² would be 78.5 %
occupancy, above the 75–80 % ceiling at the top end and with no allowance for the
antenna keep-out. 45.0 × 40.0 = 18.00 cm² sits at 75.0 %.

## 2. The corrected ladder

| Rung | Outline | Area | vs current | Closes? |
|---|---|---|---|---|
| current v11 | 72.1 × 80.1 | 57.75 cm² | — | as built |
| v1 as built | 50.15 × 40.15 | 20.14 cm² | −65 % | as built, one face |
| **Rung 2 as quoted** | 41.9 × 35.0 | 14.66 cm² | −75 % | **NO — 3 failures** |
| Rung 2, my first correction | 45.12 × 38.22 | 17.24 cm² | −70 % | yes, but 78.5 % occupancy — too tight |
| **Rung 2, carry-forward** | **45.0 × 40.0** | **18.00 cm²** | **−69 %** | **yes**, at 75.0 % occupancy |

Rung 1 (two-sided, dev boards kept) bought almost nothing — 19.86 cm² against
v1's 20.14 — because the dev-board sockets are the height constraint. Rung 3
(drop the RP2040) buys **no area at all**: width stays pinned at the module and
height stays at two rows. **RP2040 is not the area problem**, which matches the
earlier finding.

## 3. Mass

Polyimide 0.2 mm 4-layer at 0.0975 g/cm² bare, stiffener 0.4 mm FR-4 + adhesive
at 0.079 g/cm². Recompute with the corrected areas:

| Outline | Bare polyimide | Stiffener (~35 % of area) | Total |
|---|---|---|---|
| v1 20.14 cm² | 1.96 g | 1.05 g | 3.01 g |
| Rung 2 at 17.24 cm² | 1.68 g | 0.90 g | 2.58 g |
| **Rung 2 carry-forward 18.00 cm²** | 1.76 g | 0.94 g | **2.70 g** |

Against **19.6 g** for 1.6 mm FR-4 at 57.75 cm². The mass win is real and large,
and it is mostly the substrate.

**Stiffener at chip level:** the F33 island is 8.26 cm² and is **70 % of every
stiffener budget** at chip level. Total rigid area lands ~11.9 cm², versus 13.3
on v1 — so moving to chip-level parts *shrinks* the stiffener, which is what makes
Rung 2 better on mass than Rung 1 despite both being two-sided.

## 4. What must not shrink

- **F33 rigid island**: 39.12 × 21.12 mm plus margin. Unavoidable, and it sets
  the width.
- **Antenna volumes past the outline** — both RF launches.
- **Through-hole keep-outs** — flex bend zones.

Those three, not layout cleverness, set the floor. Which is why Rung 3's
RP2040 removal changes nothing.

## 4b. The supercap placeholder invalidates any final number

The consultant flagged this and it is the most consequential finding of the
review: **"1 F / 5.5 V SMD supercap at ~6 × 6 mm" is not a real part.**

| Real 1 F / 5.5 V part | Envelope | Area | Mass | ESR |
|---|---|---|---|---|
| CAP-XX DMF4B5R5G105M3DTA0 | 30 × 14 × 3.7 mm | **4.20 cm²** | 1.3 g | 40 mΩ typ |
| KEMET FC0H105ZFTBR44-SS | Ø21 × 10.5 mm | **4.41 cm²** | 6.7 g | 7 Ω max |

The assumed footprint was 0.36 cm². **The real parts are 11.7× and 12.2× larger.**

Consequence: **there is no honest final area number for the literal BOM as
written.** 18.00 cm² is conditional on the placeholder rectangles. If a real
supercap of ~4.2 cm² has to sit on the front side, that is +3.84 cm² of part area
and the envelope grows to roughly 22 cm².

Two ways out, both real decisions:
1. **Mount the supercap off-board / on a daughter.** Legitimate for pulse support
   *if* VCC/GND are short, wide and low-inductance, the interconnect R and L are
   in the droop analysis, ESR is verified at temperature, and the part is
   strain-relieved. For a ~1 A radio the loop impedance is what matters, so thin
   or long wiring defeats the purpose. Off-board also keeps the capacitor's mass.
2. **Pick the MPN and accept the area.** 4.2 cm² is the honest figure for 1 F.

**Select the actual MPN before any area number is used in a fab decision.**

## 5. The decision this forces

Rung 2 requires **giving up three sockets**, and that is a fab/assembly change,
not a layout change:

| Change | From | To |
|---|---|---|
| Barometer | GY-63 breakout 18 × 14 | bare MS5611-01BA03 5 × 3 |
| GNSS | breakout 19 × 13 | bare MAX-M10S 9.7 × 10.1 |
| MCU | ESP32-C3 dev board + 2×8 socket 22.5 × 18 | C3-MINI-1 module 13.2 × 16.6 |
| Supercap | THT 1F 5.5V | SMD |

Bare QFN barometer and a module antenna are real assembly complexity. **That is
the actual decision, and it is not mine to make** — but the area case is now
correctly stated: 17.24 cm², not 14.66.

## 6. Figure

`~/reports/balloon-next-gen/rung2_corrected.png` — three panels:

- **A** v1 as built, measured from `hub_board_v1_4layer.kicad_pcb`
- **B** Rung 2 as quoted, with the overflowing parts drawn to scale in red
- **C** Rung 2 corrected at 45.12 × 38.22, everything inside, TPS7A02 grey/back

The earlier figure's panels B–E were drawn at **guessed** outlines (46 × 36,
42 × 34) and their mass labels followed those guesses. This replaces it.


## 8. Consultant provenance

Review run: `hermes --profile worker-reviewer-kimi`, **served `kimi-k3.1-pro`**.
Raw session: `~/reports/balloon-next-gen/consultant-rung2-raw.log`.

Per AGENTS.md, a consultant from the same family as the author is not a review,
and the **served** model id must be recorded — an alias is not a model. This was
`kimi-k3.1-pro`, not Astra (`gpt-6-astra`), so it is **engineering arithmetic
review, not a spatial verdict**. It must not be cited as a `visual_review`
approval on this board.

What it corrected that I had wrong:

1. **Framing** — parts must be divided by the *usable interior*, not the full
   outline. 104.9 %, not 92 %.
2. **Row height** — 11.48 mm inside the margins (9.98 with a gap), not 13.88 mm.
   So the C3-MINI fails on height, not just the supercap.
3. **The "3 mm island margin" is not vendor-mandated.** NiceRF V1.3 states no
   carrier margin. The defensible figure is 2.0 mm beyond the outermost pad.
4. **Flex clearances are three separate quantities**, not one: conductor-to-edge
   (1.5 mm from outer pad, per Vern Solberg flex DFM), stiffener overhang (2.0 mm
   beyond the pad field), and stiffener-to-bend separation (bend must not start at
   the stiffener edge; R ≥ 12× finished thickness for 3+ layer static). Adhesive
   squeeze-out needs allowance or it reaches solderable surfaces.
   A hatched plane is **not** a valid reference for a 50 Ω line — the RF reference
   strip must be locally solid and continuous. That requirement does not justify a
   blanket island around the digital module.
5. **The supercap placeholder does not exist** (§4b). This is the finding that
   makes any final area number conditional.
6. **The C3-MINI-1 PCB antenna** must overhang the carrier or receive Espressif's
   specified clearance. It cannot be packed as an ordinary rectangle.

Sources it cited: NiceRF F33 V1.3 mechanical drawing; Vern Solberg flex DFM
(conductor-to-edge); Sierra Circuits flex/stiffener guidance (0.76 mm stiffener-
coverlay overlap); Epec bend-radius guidance; CAP-XX and KEMET 1 F/5.5 V datasheets.

## 7. Correction record

| Claim | Status |
|---|---|
| "Rung 2 = 41.9 × 35.0 = 14.66 cm²" | **does not close** — 92 % density, supercap, C3 height |
| "3 mm island margin" + "41.9 mm outline" | **mutually exclusive** — margin needs 45.12 |
| "Rung 2 honouring margin = 45.12 × 35.52 = 16.03" | **wrong** — omitted edge margin and row gap |
| "Rung 2 corrected = 45.12 × 38.22 = 17.24 cm²" | **too optimistic** — 78.5 % occupancy, no antenna allowance; carry-forward is 45.0 × 40.0 = 18.00 |
| "second row is 13.88 mm" | **wrong** — that is clearance to the opposite edge; inside edge margins it is 11.48 mm, 9.98 with a gap |
| "1 F / 5.5 V supercap is ~6 × 6 mm" | **false** — real parts are 4.20–4.41 cm², 11.7–12.2× larger |
| "Rung 1 = 19.86 cm², barely a win" | **holds**, verified |
| "Rung 3 = no area gain, RP2040 not the problem" | **holds**, verified |
| "F33 island is 70 % of stiffener budget" | **holds** — 8.26 of ~11.9 cm² |
| v1 = 50.15 × 40.15, 20.14 cm², one face, 30 parts, body sum 9.05 cm² (45 %) | **holds**, measured |
| Mass numbers with mm²/cm² unit bug | **replaced** by §3 |
