# Hub board area: measurement correction and the real placement study

> **STATUS: ANALYSIS, NOT A DECISION RECORD.** No outline is frozen, nothing is
> ordered, no ADR authority is claimed. This document corrects a measurement
> error and records what the real board can and cannot do.
>
> **It supersedes `AREA-MINIMISATION.md` in the operator's report directory**
> (`~/reports/balloon-next-gen/`), which was written against the wrong board.

---

## 0. Headline

**The board this project is actually iterating on is 72.1 × 80.1 mm = 57.75 cm²
with 49 footprints — not the 75.2 × 55.1 mm / 14-footprint board I measured.**

Every area and mass figure in my previous three reports is therefore wrong for
this project, in both directions: the real board is **39 % larger in area** than
I said, and it carries **3.5× the parts**.

The parts sum to **34.97 cm² on a 57.75 cm² outline — 61 % density**, which is
already a well-packed board. My "you are at 36 %, so shrink the area" premise was
an artifact of measuring a 14-part variant.

---

## 1. What went wrong

I measured `tracker/hardware/hub_board_f33.kicad_pcb` because the filename
matched the `LoRa2021F33-2G4` part I had been asked about, and I confirmed its
`LoRa2021F33-2G4` footprint was the largest item on it. That reasoning was
circular: I picked the board by the part name, then treated the part's dominance
on that board as confirmation.

What the repo actually holds, measured natively with `pcbnew.LoadBoard`:

| Board | Outline | Area | Footprints | What it is |
|---|---|---|---|---|
| `hub_board_f33.kicad_pcb` | 75.2 × 55.1 | 41.45 cm² | **14** | V2 F33 2 W PA variant — *not the flight board* |
| `hub_board_v10.kicad_pcb` | 72.1 × 80.1 | 57.75 cm² | **49** | current flight board |
| `hub_board_v11_stage1.kicad_pcb` | 72.1 × 80.1 | 57.75 cm² | **49** | diode-placement stage of v10 |
| `output/v_c3_flight_final.kicad_pcb` | 55.1 × 45.1 | 24.90 cm² | 20 | v9-era small flight board |
| `hub_board_v1_4layer.kicad_pcb` | 50.1 × 40.1 | 20.14 cm² | — | older 4-layer variant |

`docs/analysis/hub-outline-authority.md:110` records `hub_board_f33` as
`gr_rect (0,0)→(75,55)`, i.e. 75 × 55 mm — consistent with my measurement, and
consistent with it being a **different, smaller-purpose board**. The same
document establishes 55 × 45 mm as the v9 flight board. Neither is v10/v11.

`docs/fab/FLIGHT-MASS-SCOPE.md` independently confirms the v11 stage-1 numbers I
now measure: SHA256 `09ae5819…`, 72.1 × 80.1 mm edge box, 49 footprints, 41 front
/ 8 back, U2/U3/U_C with 18 pads each, no `U_LORA1280`. So the real board is
agreed by two independent readings — mine now matches the committed record.

## 2. The real parts census

Sum of footprint bounding boxes = **34.97 cm²** on 57.75 cm² → **61 % density**.

| Ref | Value | W × H (mm) | Area |
|---|---|---|---|
| U2 | (LoRa module) | 39.6 × 22.3 | 8.84 cm² |
| U1 | (ESP32) | 19.6 × 20.2 | 3.95 cm² |
| U_E28 | (E28 module) | 22.1 × 17.2 | 3.82 cm² |
| U_C | — | 21.8 × 15.6 | 3.41 cm² |
| U3 | — | 21.8 × 15.6 | 3.41 cm² |
| U5 | — | 11.8 × 10.7 | 1.27 cm² |
| C_CAP1, C_CAP2 | (supercaps) | 10.8 × 10.6 each | 1.14 cm² each |
| J_W1..J_W4 | WING_SOCKET_4P | 9.7 × 8.2 or 8.2 × 9.7 | 0.79 cm² each |
| J_PROG | — | 3.6 × 16.3 | 0.58 cm² |
| J_HUB_PV | HUB_PV_PANEL_5P | 3.6 × 13.8 | 0.49 cm² |

**Four parts (U2, U1, U_E28, U_C/U3) account for 23.4 cm² — 67 % of the total
part area and 41 % of the whole board.** Any meaningful area reduction must
attack those four, and three of them are modules whose footprints are fixed by
their own packages.

## 3. Why "reduce surface area as much as possible" is a much harder ask here

On the 14-part board I could show a 47 % cut by repacking, because it sat at 36 %
density with obvious slack. **This board is at 61 %.** The realistic ceiling for
mixed rectangular parts with routing channels and antenna keep-outs is ~85 %,
and this BOM includes constraints that push against that:

1. **Wing sockets are edge-launched and cavity-cut** (AGENTS.md `13a`, ADR-142).
   Each `J_W` has a 6.0 × 0.5 mm `Edge.Cuts` cavity and its pads sit on the far
   side. Tracks must never cross the cavity — three net pairs are known to
   require the two-face tab to close (ADR-120 R1). **Socket positions are
   therefore not free variables**, and four of them sit on edges.
2. **Two SMA/RF launches plus an E28 module** bring antenna keep-outs and a
   2.4 GHz feed constraint that the packer cannot model.
3. **Supercaps C_CAP1/C_CAP2 at 1.14 cm² each** have thermal and body-height
   constraints, not just footprint constraints.
4. **The board already has 8 back-side parts** (41 front / 8 back), so the
   "just use both sides" lever is partly spent. AGENTS.md §1b requires measuring
   the two-sided option on **every** board, and it has not been measured here.

## 4. The §1b two-sided measurement (AGENTS.md board-density rule)

Run on the real v11 stage-1 board. Denominators reported as the rule requires.

| Quantity | Measured |
|---|---|
| Board area | **57.75 cm²** (72.1 × 80.1 mm) |
| Top-side part count | **41** |
| Bottom-side part count | **8** |
| Top-side courtyard, clipped | **24.65 cm² (43 % of board)** |
| Bottom-side courtyard, clipped | **12.34 cm² (21 % of board)** |
| Union of both sides | **30.36 cm² (53 % of board)** |
| Largest empty rectangle, union layout | **16.0 × 35.0 mm = 5.60 cm² (10 %)** |

**The second side is already earning its keep: it buys 5.71 cm² of footprint that
would otherwise have to sit on the top side.** That is 9.9 % of the board — just
under the rule's ≥10 % threshold, but the second side is already committed (8
parts are placed), so the question the rule poses ("would a second side buy a
smaller outline?") is effectively answered **yes, by about a tenth of the board**.

So the honest reading: **both sides are in use and the layout is at 53 % union
occupancy with only 5.60 cm² of contiguous free space anywhere.** There is no
large slack to repack into. This is a dense board, not a sparse one.

## 5. What I can honestly say now

- **The "shrink to a 22 cm² board" result from my previous message does not apply
  to this board.** It was computed from a 14-part, 36 %-density variant. Retracted.
- **The mass arithmetic method still holds** (copper + substrate + stiffener
  scaled by area), but the areas it was applied to were wrong.
- **A credible v12 area target needs the real BOM and the real constraint set.**
  At 53 % union occupancy with four fixed-footprint modules, four edge-locked
  wing sockets and only 5.60 cm² of contiguous free area, the winnable range is
  plausibly **10–20 %, not 45 %.** I am not going to quote a number from a packer
  that ignores the socket cavities and RF keep-outs — that is exactly the error I
  just made.

## 6. Proposed next measurement (not yet run)

The honest way to get a real target, in order:

1. **Two-sided option per AGENTS.md §1b** — compute the outline with the 8
   back-side parts redistributed, and report `top N / bottom M`, per-side
   occupancy, and the largest empty rectangle outside declared reservations.
2. **Fix the four wing sockets and the two RF launches as immovable**, then pack
   only the interior. Report the achievable outline that way.
3. **Only then** compute mass, and compare the flex stack-up on the *measured*
   outline rather than an assumed one.
4. **Astra review** of the resulting placement once the lane serves
   `gpt-6-astra` — the current lane returns `kimi-k3.1-pro`, which is not a
   valid spatial verdict per AGENTS.md and must not be cited as one.

## 7. Reproduction

```
cd tracker/hardware
/usr/bin/python3 ~/.hermes/cache/scratch/real_board.py
```

`pcbnew` lives in the distro python (`/usr/bin/python3`, 9.0.9); importing it
under the venv python can segfault the run.

## 8. Correction record

| Claim | Where | Status |
|---|---|---|
| "Board is 75.2 × 55.1 mm, 41.45 cm², 14 parts" | earlier reports | **measured `hub_board_f33`; wrong board for this project** |
| "You are at 36 % density, so shrink the area" | `DESIGN-ANALYSIS.md` | **retracted** — real union occupancy is 53 % |
| "Shrink to v1 geometry (20.14 cm²)" | `DESIGN-ANALYSIS.md` §4.1 | **retracted** — v1 is a 20-part old variant |
| "Board cannot shrink below 41.45 cm²" | `SIZING-CORRECTION.md` | **retracted** — wrong board |
| "47 % reduction to 22.14 cm²" | `AREA-MINIMISATION.md` | **retracted** — 14-part variant, ignores real constraints |
| "Rotate U1 90° frees the layout" | `AREA-MINIMISATION.md` | wrong board; on v11 U1 is 19.6 × 20.2, not 2.7 × 42.6 |
| Mass arithmetic (Cu + substrate + stiffener per cm²) | all | **method holds**, inputs were wrong |
| 61 % density, 34.97 cm² of parts | this document | **measured, agrees with `FLIGHT-MASS-SCOPE.md`** |
