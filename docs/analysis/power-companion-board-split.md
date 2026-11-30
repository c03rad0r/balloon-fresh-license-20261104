# Power companion board: does splitting power management off the hub make routing easier?

> **STATUS: CONSULTANT ANALYSIS — NOT A DECISION RECORD.**
> This is not an ADR. It authorises no board, BOM, schematic or order change. It measures the
> operator's proposal (2026-11-30: *"move the solar panel cutoff, the capacitors and the power
> electronics to a dedicated companion board … maybe interchangeable compact and full-feature
> versions … my hope is that routing becomes easier on the main board"*) and reports what the
> numbers say, including where the proposal's stated motivation does not survive.

**Date:** 2026-11-30 · **Board measured:** `docs/analysis/chip-level-42x46-landfix/hub_chip_level_42x46_full.kicad_pcb`
(42.15 × 46.10 mm = 19.43 cm², 45 footprints) · **Lens:** area, pad count, net crossings, mass.
**Not re-derived here:** RF performance, thermal, ADR-142 wing legality, envelope sizing.

**Read first:** ADR-129 D1–D3 (bypass-diode role, wing string series topology), ADR-006/047
(supercap), ADR-051 §2.7 (hub-side bypass), ADR-142 (wing sockets), ADR-145 (GPIO economy).

---

## 0. Answer first

**The split is worth doing — but not for the reason stated.** Moving power off does **not**
make routing easier; it makes routing *differently hard*. It pays for a different set of
benefits that are worth more:

1. **The main board loses 5.17 cm² of the 23.89 cm² it currently occupies** — 22 % of its
   footprint — across **13 parts and 59 of 274 pads** (22 % of all pads). That is real.
2. **And a correction to my own correction: the wing lands DO cost area, and Felix's instinct
   was right.** `WING-TO-HUB-SOCKET-SPEC.md` describes each interface as *"one 4-pad land set
   (repeated on the top and the bottom face of the hub edge) + one optional milled slot"* —
   lands, not parts. But lands still occupy board area, and measured they are not small:

   | interface | courtyard | pads | faces |
   |---|---|---|---|
   | `J_W1` | **0.67 cm²** | 8 | both (4+4) |
   | `J_W3` | **0.67 cm²** | 8 | both (4+4) |
   | `J_W4` | **0.67 cm²** | 8 | both (4+4) |
   | `J_HUB_PV` | 0.483 cm² | 5 | front |
   | `J_VCC` | 0.114 cm² | 3 | back |

   Four wing interfaces = **2.68 cm²**, plus the two hub-side connectors = **3.27 cm² of the
   5.17 cm² power bucket (63 %)**. **Connectors and lands dominate the power area, exactly as
   Felix suspected.** (`J_W2` is absent from this board — one of the five unplaced parts.)
   The cost is not "no area" but *perimeter*: the lands need a continuous edge run each, which
   is why ADR-142 reports 13.97 mm available against 28.40 mm needed for four.
3. **So the split's area case is real, but its routing case is narrower than hoped.** Moving
   the four land sets off the hub returns **2.68 cm² of edge-proximate area** — the most
   valuable kind, because edge-proximate area is what cannot be packed. But it does **not**
   relieve the escape congestion at the module (ADR-145), which is caused by radio/GPIO
   neighbours that stay. The win is *edge area + wide power nets*, not general congestion.
4. **The interconnect is nearly free of nets, because the wing strings are already in series.**
   Measured: `/W1_SOLAR_N` is shared by `J_W1.4` and `J_W2.1`; `/W2_SOLAR_N` by `J_W2.4` and
   `J_W3.1`; `/W3_SOLAR_N` by `J_W3.4` and `J_W4.1`; `J_W4.4` is GND. The four wing interfaces
   are **one 12-cell series string with taps**, not four independent panels. So the power
   board needs **one** hub-side interface carrying ~7–9 nets, not four panel connectors.
5. **The strong case for the split is versioning, not area.** Felix's "interchangeable compact
   and full-feature power versions" is the winning argument: the power side carries every
   configuration risk (supercap vs no-supercap, 2-cell vs 3-cell, which radios are DNP), and
   versioning the *small* board is cheaper than respinning the *expensive* one — the main board
   carries the S3 module, two radios and the GNSS.
6. **Verdict: worth prototyping as a 2-board set, and the wing lands are the strongest single
   reason to do it.** They are 2.68 cm² of the 5.17 cm² power bucket — 52 % — and they are
   edge-proximate, which is the area that cannot be packed. Moving them returns exactly the
   resource ADR-142 says the hub is short of.

---

## 1. What is actually power, measured

Buckets are by explicit reference list in `split_power_companion.py`, not inferred.

| bucket | parts | courtyard cm² | pads | share of board |
|---|---|---|---|---|
| **POWER** (candidate to move) | 13 | **5.17** | 59 | 27 % of 19.43 cm² |
| RADIO (stays) | 6 | 10.53 | 72 | 54 % |
| OTHER (stays) | 26 | 8.19 | 119 | 42 % |
| total | 45 | **23.89** | 274 | — |

Note the total courtyard (23.89 cm²) **exceeds the board area (19.43 cm²)** — parts on opposite
faces overlap in plan view, which is legitimate and is why the buckets sum past 100 %.
**So the 5.17 cm² is not a plan-area saving on a single face.** The honest per-face split is:

- `D_BP1`–`D_BP4`, `D_HUB2`, `U_CUT1`, `U_CUT3`, `J_VCC` are on the **back**
- `U7`, `D_BP4` are on the **front**
- `J_W1`–`J_W4` are **edge, both faces**

A 5.17 cm² courtyard figure therefore overstates what one face gains; the back gains most of
it. **TODO(unverified): per-face free-area before and after, which requires the routed board.**

## 2. The premise test: does it make routing easier?

**No — it changes what is hard.** Ranked by whether the hub's congestion actually falls:

| congestion source | does the split help? | why |
|---|---|---|
| **Escape geometry at the module** (`/EN`, `/IO0` failed 5×) | **NO** | ADR-145 measured this as a *local* constraint between the module pad field and its neighbours. Those neighbours are radio/GPIO parts, which stay. |
| **Wing socket edge contention** (ADR-142: 13.97 mm legal edge run vs 28.40 mm needed) | **NO** | The sockets must sit on *some* edge. Moving them to the companion moves the problem; it does not remove it. |
| **Power net width and current paths** (VSCAP, +3V3, solar) | **YES, strongly** | These are the wide tracks. `+3V3`, `/VSCAP`, `/HUB_PV_*` and the 4 solar strings all leave the board. That is the real routing win. |
| **Part count on the back face** | **YES** | 8 of the 13 power parts are back-side. That relieves back-face packing directly. |
| **Net count through the connector** | **Slightly** | But adds a connector, its pads, and its own escape geometry. |

**So: the win is real but it is a *power-net* and *back-face* win, not a general congestion
win.** If Felix's goal is "routing becomes easier", the honest statement is *the wide nets
leave, the tight escape does not*.

## 3. The interconnect, measured

Because the wing strings are **already in series** (ADR-129 / ADR-051 §2.7), a companion board
does not need four panel connectors feeding four independent channels. The nets that would
cross a hub↔companion boundary:

| net | role | cross? |
|---|---|---|
| `/W1_SOLAR_P` | stack top, 12 cells | yes — or stay on companion |
| `/W1_SOLAR_N`, `/W2_SOLAR_N`, `/W3_SOLAR_N` | 9/6/3-cell taps | **internal to the companion** if the diodes move |
| `GND` | stack bottom | yes |
| `/VSCAP`, `/SCAP_MID` | storage | **internal to the companion** if caps move |
| `+3V3` | regulated output → hub | yes |
| `/W1_SOLAR_SENSE`, `/W2_SOLAR_SENSE`, `/W3_SOLAR_SENSE` | ADC taps (ADR-148) | yes, 3 nets |
| `/CUT_*` | cutoff drives | **move with the drivers** |
| `/HUB_PV_P`, `/HUB_PV_MID1`, `/HUB_PV_N` | hub solar connector | **internal to the companion** |

**Net count across the boundary: roughly 7–9** (`W1_SOLAR_P`, `GND`, `+3V3`, 3 senses, and the
cut-control lines that remain MCU-driven). That is **one 2.54 mm 2×5 header**, or a 1.27 mm
board-to-board — cheap in pads and completely eliminates 4 edge connectors from the hub.

**This is the finding that makes the proposal better than Felix stated it.** He expected to
trade four bulky panel connectors for a companion board; the measured topology means the four
connectors migrate to a board where they are the *only* thing competing for edge, and the hub
gains its edge back entirely.

## 4. Mass

| item | mass | basis |
|---|---|---|
| hub @ 42×46, 0.6 mm 2-layer | **2.48 g** | COMPUTED, FR4 1.85 g/cm³ × 19.43 cm² × 0.06 cm × 1.15 |
| companion, ~est. 25 × 30 mm @ 0.6 mm | **~0.96 g** | COMPUTED same model, area TODO until outlined |
| second board-to-board connector pair | **~0.5 g** | ESTIMATE — by analogy to the repo's 2.54 mm header masses; **must be weighed** |
| second fab/assembly setup | 0 g | cost, not mass |
| **net mass change** | **+~0.5 g to +1.0 g** | **worse** |

**The split costs mass.** It buys routing relief and versioning at roughly +0.5–1.0 g on a
~42 g payload (1.2–2.4 %). That is not fatal, but it is a **real cost that the "more compact"
framing hides** — two small boards weigh more than one board of the same total area, because
both need margin, edge clearance, mounting, and a connector.

## 5. The versioning argument (the one that actually carries it)

Felix's "interchangeable compact and full-feature power versions" is the strongest reason and
it is independent of area:

- Every **configuration risk** lives on the power side: supercap fitted/DNP (ADR-006/047),
  2-cell vs 3-cell hub string (ADR-129 D3 already keeps a spare pin for 3-cell), which DNP
  radios are fitted (F33/E28/LoRa2021 alternates), cutoff channel count.
- The **main board carries the fixed-cost parts**: S3 module, MAX-M10S, LoRa2021, MS5611, the
  SMA connectors. Respinning *that* is expensive; respinning a 25×30 mm power board is cheap.
- A power respin does not re-qualify the RF layout, the antenna keep-outs, or the wing
  interface — **because those stay on the hub.**

**That is a genuine architectural win and it is not available if both stay on one board.**

## 6. Failure modes introduced by the split

| # | failure mode | severity | likelihood | mitigation |
|---|---|---|---|---|
| 1 | **Connector becomes the single point of failure for all power** | HIGH | MEDIUM | Two redundant contacts per rail, or a soldered board-to-board instead of a mated connector in flight |
| 2 | **Stack height grows** (two boards + connector) | MEDIUM | HIGH | Affects enclosure, which is already being sized on a 52 mm outline; measure before committing |
| 3 | Wing socket edge contention simply moves | MEDIUM | HIGH | Assign the companion's edge for `J_W` *before* routing it |
| 4 | Solar sense taps must cross the boundary — more ADC nets | LOW | HIGH | ADR-148's ADS1115 could move to the companion entirely, making sense local |
| 5 | Extra assembly step / second stencil | LOW | HIGH | Cost only |
| 6 | Mass +0.5–1.0 g | LOW | CERTAIN | Accepted, stated |

## 7. Recommendation, and the condition that flips it

**Recommendation: build the split — but scope it as a *power board*, not a *size reduction*.**

- Move the four `J_W` land sets to the companion; it then owns the wing edge and the hub keeps
  its perimeter for the SMA connectors. **The companion must be designed with a continuous
  edge run for four land sets — 28.40 mm of it — or the split merely relocates ADR-142.**
- Keep `+3V3` regulation and the supercaps on the **companion**, since both are storage/rail
  parts and both are configuration-sensitive.
- Leave the **ADS1115 sense front-end on the hub** only if the companion is far; if the
  companion is stacked directly, move it too and reduce the boundary to a digital bus.
- Interface: **one** 1.27 mm or 2.54 mm board-to-board, 7–9 nets, not a cable.

**It flips to "no" if** the enclosure cannot absorb ~4–6 mm of stack height, or if the
companion cannot be given an edge for the four sockets — in which case the split buys routing
relief on the wide nets but loses the connector win, and the case weakens to "modest".

**Not recommended:** four independent panel connectors feeding four independent channels. That
topology does not exist on this board — the wings are already series-connected, and designing
for a series arrangement as if it were parallel would add parts to solve a problem that is not
there.

## 8. Open items (`TODO(unverified)`)

1. Per-face free area before/after the move — needs the routed board.
2. Companion outline — not drawn; every mass figure for it is area-dependent.
3. Board-to-board connector mass — ESTIMATE, must be weighed.
4. Stack height and enclosure impact — not measured.
5. Whether ADR-142's wing-legality problem is *solved* or *relocated* — depends on the
   companion's edge budget, which is unassigned.
