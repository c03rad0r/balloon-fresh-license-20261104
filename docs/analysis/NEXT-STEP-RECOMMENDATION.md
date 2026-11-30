# Recommendation: neither of those two. Assign nets first.

**Date:** 2026-11-30
**Question:** clearance/silk review, or settle the v1-vs-52 mm tradeoff?

---

## 0. Recommendation

**Neither one, yet.** The next step is to **assign nets** (schematic → netlist →
board), because both offered options rest on a number that cannot yet be measured:

- The **clearance/silk review** reviews artifacts. The board has **0 pads with a net,
  0 tracks, 0 zones**, so `clearance`, `solder_mask_bridge` and
  `copper_edge_clearance` are not defects — there is no copper for them to be about.
- The **v1-vs-52 mm tradeoff** is not a tradeoff. v1 is a **different board**: 30
  parts vs 50, and it is missing **43** parts the candidate has — every wing socket,
  every cut driver, both supercaps, the GNSS and barometer. Its "9 % smaller" is a
  smaller board with less function, so the comparison decisively favours 52 mm and
  leaves nothing to decide.

Once nets are assigned, the clearance review becomes conclusive **and** the area can
be re-derived from real rules instead of from packing.

---

## 1. The measured basis

### 1a. The board is not a circuit yet

```
42.15 x 52.10 = 21.96 cm2
footprints 50, pads 274, pads WITH a net 0, nets 1
tracks 0, zones 0
```

`kicad-cli pcb drc` on a netless board still emits `clearance` and
`solder_mask_bridge` records because the rules have nothing meaningful to compare.
Earlier this session the same measurement was taken on the 42×46 board and the count
was 73 "hard" items with **every pad at net 0** — i.e. an artifact count. Reviewing
those one by one would spend hours on physics that does not exist yet.

**What IS meaningful on a netless board, and should be reviewed:** `lib_footprint_mismatch`
(9 on the 46 mm board) — that one compares the placed footprint to its library and is
independent of nets. It is where a wrong land would hide.

### 1b. v1 is not a comparable board

```
v1      30 parts  20.14 cm2  0.671 cm2/part
42x52   50 parts  21.96 cm2  0.439 cm2/part
v11     49 parts  57.75 cm2  1.179 cm2/part
```

43 parts on the candidate do not exist on v1: `J_W1..J_W4`, `U_CUT1..U_CUT4`,
`D_BP1..D_BP4`, `D_HUB1/2`, `C_CAP1/2`, `U6`, `U7`, `J_HUB_PV`, `J_PROG`, `J_VCC`,
`U_HUB_CVT`, all eight mounting/tether holes, and the balancing/monitor resistor set.
v1 conversely carries 23 parts the candidate does not (`AE1/2`, `U5`, `C1..C7`,
`TP1..TP6` — an older generation).

So "+9 % area" compares 50 functions against 30. **Per function the candidate is 35 %
denser** (0.439 vs 0.671 cm²/part). The tradeoff as posed does not exist.

### 1c. What the area actually costs

```
v1       50.15 x 40.15 = 20.14 cm2  ->  2.88 g thin rigid FR-4
42x52    42.15 x 52.10 = 21.96 cm2  ->  3.14 g

area delta  +1.82 cm2 (+9.1 %)
mass delta  +0.26 g  = 0.62 % of a 42 g payload
```

**+0.26 g on a 42 g payload is 0.62 %.** For that, the redundant cut path is restored,
the wing interconnect is complete, and both supercaps are present. The enclosure is
12 mm longer, which is the real cost — not mass.

---

## 2. Why nets first, and not "route later"

ADR-128 makes the schematic the source of truth: `schematic → ERC → netlist → board →
DRC`, one way. The repo already has the schematic — and it does not pass:

```
kicad-cli sch erc -> 9 errors
  power_pin_not_driven  x2
  label_dangling        x5
  pin_not_driven        x2
```

Until those are fixed there is no netlist, so:

- clearance DRC cannot be conclusive,
- routing cannot start (ADR-120 R3 requires the placement gate **and** a netlist),
- `check_schematic_parity.py` refutes rather than passes,
- and "is 21.96 cm² enough?" cannot be answered, because the true clearance rules
  (net classes, power widths, differential pairs, RF 50 Ω) only bite once copper exists.

**Nine ERC errors is a small, bounded job** — five dangling labels and four
undriven power pins, all in one file. That is the cheapest thing on the list and it
unlocks every other measurement.

---

## 3. What I would do, in order

1. **Fix the 9 ERC errors in `v11_flight.kicad_sch`.** Bounded, mechanical, no design
   decisions. Gate: `kicad-cli sch erc` reports 0, and `check_schematic_parity.py`
   passes both ways (net parity and node parity per net).
2. **Assign nets to the 42×52 board from that netlist** via `v10_pinmap.reg` /
   `registry.py`, so the board stops being netless. This is where any pin-mapping
   disagreement with the schematic surfaces — cheap to find now, expensive after
   routing.
3. **Then run the clearance/silk review.** It becomes conclusive: the checks now have
   copper to check. Keep the allow-list discipline already in the repo (silk is
   zero-tolerance; `copper_edge_clearance` scoped to `J_W*` **pads only**, never a
   blanket).
4. **Only then** is "does 21.96 cm² survive real rules?" a measurement. Expect it to
   grow: routing needs escape room, and 74 % occupancy on the back with a 170 mm²
   largest free rectangle is tight for an A* router with vias and clearances.

**What I would NOT do:** review the netless clearance artifacts, and would not spend
a decision on v1-vs-52 because the comparison is refuted by the part sets.

---

## 4. The counter-argument, stated fairly

If the objective is **mass**, none of this matters yet: at +0.26 g the board is not the
mass problem (earlier measurement: copper alone is ~2.9 g of a 4.04 g flex board, and
the enclosure and cells dominate). If the objective is a **flight article**, the
sequence above is the critical path. If the objective is **stopping the churn**, note
that 21.96 cm² is the fourth outline in one week — and nets-first is what ends that
churn, because the remaining questions become measurable instead of arguable.

## 5. Reproduce

```
/usr/bin/python3 docs/analysis/probe_is_circuit.py       # net/track/zone preconditions
/usr/bin/python3 docs/analysis/probe_area_cost.py        # area -> grams, % of payload
/usr/bin/python3 docs/analysis/probe_part_set_compare.py # is v1 comparable?
kicad-cli sch erc --severity-all --format json \
  --output /tmp/erc.json tracker/hardware/schematics/flight_board/v11_flight.kicad_sch
```
