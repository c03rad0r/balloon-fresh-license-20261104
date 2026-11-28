# Findings: the supercap was the wrong part class, and it moves the answer

**Status:** correction. Supersedes the area and mass figures in
`hub-chip-level-floor.md` and the carry-forward in `hub-area-reduction-rungs.md`.
**Date:** 2026-11-28

---

## 0. The headline

**My chip-level part set used a supercap that does not exist in this design.**
I assumed a 7.00 × 2.00 mm surface-mount cell (0.14 cm²). The real part is an
**AVX/KYOCERA SCC radial-lead cylindrical cell — Ø8 mm body, 20 mm case length,
standing** — whose plan area on this board is **10.59 × 10.59 mm = 1.12 cm²**.

**Understated by 1.46 cm² per cell** — a factor of 8 on the plan area, and it is
the second-largest part on the back face.

And it is not one cell. Two records agree on a two-cell series string:

```
ADR-006:  [2x AVX SCC 3.3F 2.7V in Serie] = 1.65 F @ 5.4 V
          + 2x 10kOhm Balancing-Widerstaende
          Gewicht: 2x 1.5g = 3.0g
ADR-047:  C_CAP1 ── SCAP_MID ── C_CAP2   (2 × 3.3 F 2.7 V in series = 1.65 F @ 5.4 V)
          §3.2 records a doubled 4-cell bank as a separate option
```

The v11 board carries both (`C_CAP1`, `C_CAP2`), each on
`CP_Radial_D10.0mm_P5.00mm`.

---

## 1. Corrected areas

One supercap, at the real plan area:

| width | front_h | back_h | area |
|---|---|---|---|
| **41.4** | 34.60 | 32.49 | **14.32 cm²** |
| 44.0 | 34.60 | 32.49 | 15.22 cm² |
| 48.0 | 34.60 | 31.40 | 16.61 cm² |

**One cell: 41.4 × 34.6 = 14.32 cm² still closes.** My published number survives
— by luck, not by care: the wrong part happened to fit in the same back row the
right part fits in, at this width.

Two cells, per ADR-006:

| width | front_h | back_h | area |
|---|---|---|---|
| 41.4 | 34.60 | **37.99** | **15.73 cm²** |
| 48.0 | 34.60 | 32.49 | 16.61 cm² |
| 50.0 | 34.60 | 32.49 | 17.30 cm² |

**Two cells: the 41.4 mm outline does NOT close** — the back face needs 37.99 mm
against 34.60 available. The minimum that fits two cells is
**41.4 × 37.99 = 15.73 cm²**, or 48 × 34.6 = 16.61 cm² if a squarer board is
preferred.

**Operative figure: 15.73 cm²** — because ADR-006 is ACCEPTED and specifies two
cells. It is 22 % below v1 (20.14) and 73 % below v11 (57.75). Not 14.32.

---

## 2. Why the error happened

The part flowed through three documents without anyone — me included — writing
down which supercap. It appeared as `3.3F SCC` in a name column, and I sized a
"3.3F SCC" by guessing at a chip-style package instead of opening the datasheet.

What would have caught it:

- **Every part in a placement set needs a named, datasheet-backed part number.**
  "3.3F SCC" is a value, not a part. `SCCR20B335SRB` is a part.
- **Cross-check against the board that exists.** v11 already has the footprint
  (`CP_Radial_D10.0mm_P5.00mm`, measured courtyard 10.59 × 10.59). I measured
  that footprint earlier in the same session and then used 7 × 2 for the
  replacement set.
- The ADRs already said "2×" and "3.0 g". Two cells at 1.5 g is 3.0 g of
  supercap alone — which cannot be hidden inside a 2.05 g total board mass
  figure. **The mass number was checking itself and I did not look.**

That last one is the generalisable lesson: if a component's quoted mass exceeds
the total budget it sits in, one of the two numbers is wrong. Here the total was
wrong by construction.

---

## 3. Corrected mass

The mass model excludes components — it is bare board plus stiffener. That was
correct for the question "what does the substrate cost", but the supercap at
**3.0 g** is larger than the entire bare-board figure (2.05 g at 0.4 mm), so any
total quoted from this model is misleading without the caveat. Stated now:

| board | bare board | + 2× supercap (ADR-006) | note |
|---|---|---|---|
| v1 as built 20.14 cm² | 3.59 g @ 0.6 mm | **6.59 g** | plus all other parts |
| chip-level 15.73 cm² | 2.25 g @ 0.4 mm | **5.25 g** | plus all other parts |
| chip-level 15.73 cm² | 2.77 g @ 0.6 mm | **5.77 g** | plus all other parts |

**The supercap is 57 % of the flight board's non-substrate-reducible mass at this
size.** Area reduction has hit the point where the cell bank, not the outline,
dominates. That is the real finding here and it reframes the whole exercise:
shrinking 20.14 → 15.73 cm² saves 1.34 g of laminate and changes nothing about
the 3.0 g bank.

---

## 4. What this does to the earlier conclusions

| claim | status |
|---|---|
| 14.32 cm² closes | **only with one cell**; ADR-006 says two → **15.73 cm²** |
| flex rejected (islands 87 % of board) | **unchanged** — the island argument never depended on the supercap, and the F33 + RP2040 islands still exceed the board |
| thin rigid FR-4 recommended | **unchanged**, and strengthened: at this size the substrate is a minor term |
| F33 is 78 % of one edge | **unchanged** |
| 41.4 mm hard minimum width | **unchanged** |
| #588's 17.24 / rungs' 18.00 | both remain superseded; 15.73 is smaller than either because both were one-sided |

Note the ordering: **15.73 < 17.24 < 18.00.** Two independent one-sided analyses
converged on *larger* numbers than the two-sided one, while I was *understating*
a part by 1.46 cm². Both errors pointed in the same direction and the truth sits
between them. That is a coincidence, not a validation — but it is why "the
numbers roughly agree" is not evidence.

---

## 5. Decisions taken under standing authority

| # | decision | evidence | rejected | what changes it |
|---|---|---|---|---|
| 1 | **Two supercap cells, per ADR-006** | ADR-006 ACCEPTED (2× SCC 3.3 F series = 1.65 F @ 5.4 V); ADR-047 §3.1 repeats it; v11 carries C_CAP1 + C_CAP2 | one cell (would be 14.32 cm²) | an ADR superseding the bank, or a single-part replacement |
| 2 | **Supercap = SCCR20B335SRB class**, not a chip cell | AVX SCC datasheet: 3.3 F / 2.7 V = SCCR20B335SRB, Ø8 × 20 mm radial; v11 footprint CP_Radial_D10.0mm_P5.00 | 7×2 mm SMD cell (invented) | a named alternative part that is actually purchased |
| 3 | **Operative outline 41.4 × 37.99 = 15.73 cm²** | two-cell back face needs 37.99 mm; 41.4 mm front is unchanged | 14.32 (one cell), 17.24 / 18.00 (one-sided) | a smaller cell, or moving one cell to the front face |
| 4 | **The 20 mm case height is an enclosure constraint**, not an area one | radial-lead part stands 20 mm above the board | treating it as a plan-area item | a laying-down variant, which the datasheet does not offer for this case |
| 5 | **Any total mass must carry the component caveat** | 2× supercap = 3.0 g > entire bare-board figure | quoting bare-board as "board mass" | — |

## 6. What is still not established

- **0.4 mm 4-layer manufacturability** — unchanged, still unverified.
- **Fab stiffener inset rule** — still decides 41.4 vs 42.0 mm width.
- **The doubled 4-cell bank** (ADR-047 §3.2) would need 4 × 1.12 cm² and does not
  fit this outline at all. If the energy budget moves that way, this board is void.
- **20 mm standing height** interacts with the F33 (which is ~3 mm tall) and the
  SMA bodies; no enclosure volume has been checked.
- Nothing routed, nothing DRC'd. Card `t_887b843e` owns that and now needs the
  corrected part set — **it must not place a 7 × 2 mm supercap.**

## 7. Reproduce

```
# the part
grep -n 'SCCR20B335SRB' /tmp/avx-scc.txt        # AVX SCC datasheet row
grep -n 'CP_Radial_D10' tracker/hardware/hub_board_v11_stage1.kicad_pcb

# the bank
grep -n '2x AVX SCC' docs/adr/006-supercapacitor-power.md
grep -n 'C_CAP1 ── SCAP_MID' docs/adr/047-v9-power-provisioning.md

# the areas
python3 docs/analysis/hub-supercap-correction.py
```
