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
