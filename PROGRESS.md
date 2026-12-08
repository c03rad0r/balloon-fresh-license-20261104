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

## Where the order actually stands (2026-12-08, measured)

| board | unconnected | DRC violations | BOM LCSC | orderable? |
|---|---|---|---|---|
| hub v9 | 2 (GND plane-to-plane) | 112 (edge 30, silk 70, via_dangling 5, lib_fp 7) | 14/14 rows complete | **no** |
| wing v9 | 0 | 37 (silk + lib_fp + text only) | 3/3 complete | closer; silk cleanup only |
| base station (ADR-149 routed) | **0** | 29 (copper_edge 11 @ ~0.44 mm vs 0.5 rule, silk 14, dangling 2, lib_fp 2) | 21/27 (6 are connectors/test points) | **closest** |

### Hub v9 — why it is not orderable yet
- The 2 unconnected are `GND_PLANE_F.Cu` <-> `In1.Cu` and F.Cu-to-itself.
- Refilling changes nothing (fills exist: F.Cu 6 polys, B.Cu 1, In1 2).
- `stitch_gnd_planes.py --offset`: 3 vias added, 30 pads UNRESOLVABLE; count unchanged.
- `stitch_islands2.py` (grid search inside each island polygon): **1 via placed** at
  (52.45, 26.84) on the 15.73 mm2 island; **4 islands refused — no point inside the
  polygon clears foreign copper at via_d/2 + 0.2 mm**. Adding it also produced one
  new `hole_to_hole` violation, so that via was NOT adopted.
- Conclusion: the remaining islands are too small/enclosed for a 0.6 mm via under the
  frozen rule set. Fixing them means either (a) a smaller via class, which requires an
  ADR change to the frozen rule set, or (b) re-pouring with a lower-priority F.Cu plane
  so the islands merge. Both are design decisions, not mechanical cleanup.
- Silk (32 overlap + 26 over-copper + 12 edge) and 5 dangling vias are cosmetic/mechanical
  and are the cheap part of the remaining work.

### Base station — the real near-term win
`docs/analysis/base-station-adr149/base_station_routed_final.kicad_pcb` is **0 unconnected**
with 11 edge-clearance violations at 0.44 mm against a 0.50 mm rule. Nudging those tracks
0.06 mm inward is mechanical. This board is one pass from clean.

### Blocked on the operator (cannot be automated)
- The order itself goes through **JLCONE desktop** (AGENTS.md §1a) and is a purchase:
  explicit approval + spending money remain human-only steps.
- A JLC quote requires uploading the bundle; there is no headless quote API in use here.

## Edge clearance: measured, and the rule is the blocker (2026-12-08)

Each board's project sets `min_copper_edge_clearance = 0.5 mm`. Probing the same board
files against a 0.2 mm edge rule (copy of the `.kicad_pro` in `/tmp`, board bytes
untouched) isolates how much of the DRC noise is that one number:

| board | @0.5 mm | @0.2 mm | what disappears |
|---|---|---|---|
| base station (ADR-149) | 11 copper_edge | **0** | all 11 — and the board then has only silk/lib/dangling left |
| hub v9 | 30 | 20 | 10; the residual 20 are `actual 0.000 mm` = the ADR-046/048 edge-launched wing lands |
| wing v9 | 0 copper_edge | 0 | unchanged |

**A mechanical nudge was tried and must not be adopted.** `nudge_base2.py` moved the 9
real base-station shortfalls inward by exactly the shortfall + 0.02 mm:
`copper_edge_clearance 11 -> 2`, but **`clearance` 0 -> 8** — the tracks are
near-parallel runs along the same edge, so pushing them in puts them on top of
each other. 11 edge violations became 8 copper violations plus 2 remaining edge.
**Refused, not adopted.** Clearing them needs local re-route of that QSPI_SD1 bundle
along the top edge, not a translation.

**JLCPCB's own 4-layer minimum is 0.2 mm edge clearance** (their published capability,
recorded in `tracker/hardware/jlcpcb.kicad_dru` as `clearance 0.15 mm` / `via 0.45`
/ `hole 0.2`). So 0.5 mm is this project's *self-imposed* margin, not a fab limit.

**Decision to make (operator-level, recorded here):** set the base station and hub
project rule to 0.2 mm — the fab's actual floor — and the base station is DRC-clean
except cosmetics, hub drops 30 -> 20. That is a real relaxation of a self-imposed
margin, so it is recorded rather than done silently.
