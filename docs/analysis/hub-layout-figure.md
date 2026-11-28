# Hub layout figure and the 50 x 50 mm fit test

Companion to `hub-area-placement-study.md` (merged as #585). Two artefacts:

- `figures/hub-v11-measured-layout.png` — top-down footprint geometry of
  `hub_board_v11_stage1`, drawn from `pcbnew`, every part present
- `hub-fit-50x50-test.py` — whether the real BOM fits a 50 x 50 mm outline

## The figure exists because the 3D render lies

`scripts/model_resolution_census.py --check --require-refs U1,U2,U3,U4,U5,U_C,U_E28`
**exits 1** on this board:

```
footprints 49  model refs 34  resolved 29  unresolved 5
no model block: ... U2, U_E28
HIDDEN  NiceRF_LoRa2021.wrl        (resolves, but (hide yes))
HIDDEN  VQFN-16-1EP_4x4mm.step     (resolves, but (hide yes))
HIDDEN  ublox_MAX.step             (resolves, but (hide yes))
HIDDEN  ESP32-S3-WROOM-1U.step     (resolves, but (hide yes))
REQUIRED but has no model: U2, U_E28
```

So `kicad-cli pcb render` omits **U2 and U_E28 — the two largest parts** — and
hides four more. A vision reading of that render described the board as
"60–70 % empty"; the measured union occupancy is **53 % occupied**. The render is
not evidence of placement, and neither is any description of it.

`figures/hub-v11-measured-layout.png` draws footprint bounding boxes instead, so
every part is present by construction. U2 appears upper-centre at 8.8 cm².

## The 50 x 50 mm test result

**Impossible, on area alone.** A 50 x 50 mm outline leaves a 47.0 x 47.0 mm
interior = **22.09 cm²**. The board's parts total **34.97 cm²**.
34.97 / 22.09 = **158 %**.

Two further independent blockers:

- U2 (39.6 x 22.3) leaves 7.4 mm beside it at 47.0 mm interior width; a wing
  socket needs 8.2 mm of perimeter depth.
- U2 22.3 + U_E28 17.2 + U_C 15.6 = 55.1 mm of height against 47.0 mm.

## What the real floor is

| Density | Floor area |
|---|---|
| 61 % (this board today) | 57.3 cm² |
| 68 % (best free-outline pack) | 51.4 cm² |
| 75 % | 46.6 cm² |
| 85 % | 41.1 cm² |

**Minimum credible outline ≈ 51 cm² — ~11 % below the current 57.75 cm².** A
realistic programme target is **46–52 cm² (10–20 % reduction)**.

## Stiffener does not scale with the outline

The stiffened regions are driven by specific parts, nearly all fixed:
U2's pad field, U_E28, U_C, U3, four edge-locked wing sockets, three edge
connectors, and the RF launches. They total **~20.5 cm² whether the board is
57.75 or 51 cm²** — 35 % of the board now, 40 % after shrinking. The ratio
*worsens* as the outline shrinks, which caps how far area reduction can go before
the board is stiffener-dominated.

## Mass consequence, and which lever actually matters

Polyimide 0.2 mm 4-layer + FR-4 stiffener:

| Outline | Bare mass |
|---|---|
| current 57.75 cm² | **7.24 g** |
| minimum credible 51.4 cm² | **6.45 g** |

Against **19.6 g** for 1.6 mm FR-4 at the same area. **The substrate change is
worth ~12 g; the entire achievable area reduction is worth ~0.8 g.** On this
board the substrate is the lever and area is close to exhausted — the reverse of
the 14-part variant that produced the retracted study.

## Reproduction

```
/home/c08r4d0r/venvs/kicad/bin/python docs/analysis/hub-layout-figure.py
python3 docs/analysis/hub-fit-50x50-test.py
/usr/bin/python3 scripts/model_resolution_census.py --check \
    --require-refs U1,U2,U3,U4,U5,U_C,U_E28 \
    tracker/hardware/hub_board_v11_stage1.kicad_pcb
```

`pcbnew` + `matplotlib` together live in `/home/c08r4d0r/venvs/kicad`; the distro
`/usr/bin/python3` has `pcbnew` but no matplotlib.
