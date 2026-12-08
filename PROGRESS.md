# PROGRESS — fab readiness (2026-12-08)

Base: `github/master` @ `1b2c01dc` (2026-12-04). Worktree `~/worktrees/balloon-fab`.

## Measured baseline (kicad-cli 9.0.9, `pcb drc --severity-all`)

| board | file | unconnected | violations |
|---|---|---|---|
| hub v9 | `tracker/hardware/hub_board_v9.kicad_pcb` | **2** | 109 (30 copper_edge, 32 silk_overlap, 26 silk_over_copper, 12 silk_edge, 5 via_dangling, 4 lib_footprint_mismatch) |
| wing v9 | `tracker/hardware/wing_board/wing_board_v9.kicad_pcb` | **0** | 37 (silk/lib/text only) |
| base station (as committed) | `tracker/hardware/base_station/base_station_v1_placed_v2.kicad_pcb` | **63** | 143 (37 clearance, 37 solder_mask_bridge) |
| base station ADR-149 routed | `docs/analysis/base-station-adr149/base_station_routed_final.kicad_pcb` | **0** | 29 (11 copper_edge, 10 silk_overlap, 4 silk_edge, 2 lib_fp, 2 dangling) |

Findings: the gallery's `44` base-station nets are already routed in the ADR-149 board;
the committed board path is stale. Wing's "2/6 nets" from the article does not match
`unconnected=0` on current master — needs reconciliation against the gallery generator.

## Remaining (blocking order)
1. Hub v9: close 2 unconnected items on the board of record.
2. Fab gates: re-run the three gates, record before/after in `docs/fab/GATE-RESULTS.md`.
3. Order BOM: LCSC/MPN column for all lines (`build_jlc_bom.py` / `build_order_bundle.py`).
4. Upload bundle -> JLCONE quote. Quote obtained = orderable.

## Tooling confirmed on this host
- `kicad-cli` 9.0.9; `freerouting` 2.5.0 (Specctra round trip via `pcbnew.ExportSpecctraDSN`).
- `pcbnew` importable under `/usr/bin/python3` (9.0.9), NOT the venv.

## Hub v9 unconnected — diagnosed (not yet fixed)

Both remaining `unconnected_items` are **GND zone-to-zone** links, not track opens:

- `GND_PLANE_F.Cu` <-> `GND_PLANE_In1.Cu` (one item)
- `GND_PLANE_F.Cu` <-> itself (one item: an isolated F.Cu island)

Evidence:
- 3 GND zones (F.Cu, B.Cu, In1.Cu), all net GND, prio 0, clearance 0.2 mm,
  min thickness 0.25 mm, `island_removal_mode=0`, `min_island_area=10`.
- After `ZONE_FILLER.Fill(b.Zones())` + `BuildConnectivity()` the fills exist
  (F.Cu **6** polygons, B.Cu 1, In1 2) and DRC still reports **2** unconnected:
  the plane needs **GND stitching vias** tying F.Cu islands to In1; the fill is
  not the problem.
- Same DRC reports **5 `via_dangling`** on the hub — consistent with stitching
  vias that land on unfilled/isolated copper rather than a missing-route story.

Next concrete step: place GND stitching vias inside the isolated F.Cu island
(and across the F.Cu/In1 boundary away from the C10 window and wing sockets),
refill, re-run DRC, then the three fab gates. Rejected alternative: re-routing
the board wholesale — the opens are plane connectivity, not signal routes, and
three prior wholesale FreeRouting adoptions on this project caused collateral
(see `docs/analysis/FINDING-freerouting-refused-c10.md`).
