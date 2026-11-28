# RF keep-outs: the constraint I claimed does not exist — and the one I missed

**Status:** measurement. Two claims from `hub-chip-level-floor.md` and
`hub-50x50-feasibility.md` tested; one refuted, one defect found.
**Date:** 2026-11-28
**Corrects:** §6 "What is NOT established" of `hub-chip-level-floor.md` and §9 of
`hub-50x50-feasibility.md`, both of which named the F33 keep-out as "the largest
unmodelled risk".

---

## 0. Both claims, in one line each

**CLAIM A — "the F33's keep-out covers most of the opposite face; that is the
largest unmodelled risk."**
**REFUTED.** There is no F33 keep-out. Not an unmodelled one — none at all. I
invented the constraint and then reported it as a risk, which is worse than not
mentioning it: it would have suppressed a valid back-side placement for no reason.

**CLAIM B — "the two SMA launches coexist with the module."**
**TRUE as a span, FALSE as a placement.** The packer carried an `edge` flag
meaning "edge-mounted, must touch Edge.Cuts" and **never enforced it**. Both SMAs
sat 3.90 mm from any edge — an edge-mount connector floating in the middle of the
board. A span check cannot see this because it only counts widths in a row.

---

## 1. Why claim A was wrong, and the evidence that was already in the repo

The F33 datasheet (`LoRa2021F33-2G4-datasheet-v1.1.pdf`) contains **no keep-out,
no clearance and no "avoid placing" rule** at all. A text scan for
`keep|clearance|forbid|avoid|do not|must not|recommend|copper|ground|antenna`
returns only pin descriptions and a reflow profile.

More importantly, the repo had **already measured and documented this**, and I did
not read it before writing my own risk statement:

```
tracker/hardware/route_v10_astar.py, lines 56-62 (B17, 2026-10-21)

# B17 (2026-10-21): ONLY the E28 has a datasheet rule against routing beneath the module
# (E28 manual 4.1; ADR-118 line 22). U1/U2/U3/U_C/U5 have NO such rule -- copper under a
# castellated/shielded module is normal practice and KiCad's DRC does not flag it.
# Blocking every footprint's courtyard box blocked the whole board: measured, every F33 net
# failed and U1's start row had 404/722 cells blocked
KEEPOUT_REFS = ("U_E28",)
```

That comment records the measurement that settles it: a previous attempt *did*
treat the F33 courtyard as a keep-out, and it **blocked every F33 net**. The rule
was removed on evidence. `check_copper_under_body.py` carries the same single-entry
list.

**And the chip-level part set does not contain an E28 at all.** The only part in
this project with a datasheet-forbidden zone under it is absent from the layout I
published. So the count of keep-outs to model in this part set is **zero**.

Two lessons, both about my process rather than the board:

1. **A risk I cannot point at a datasheet line for is not a risk, it is a guess.**
   "Unmodelled risk" is a legitimate category; "constraint I asserted without
   checking" is not, and the two read identically in a report.
2. **Grep the repo before declaring something unmodelled.** The answer was in a
   comment written five weeks earlier, with the measurement attached.

---

## 2. Claim B — the defect, and why the assertion did not catch it

The `edge` flag was threaded through the data structure, used to *forbid rotation*,
and then never checked against the outline. Every assertion I wrote was a
**non-collision** assertion (no overlaps, nothing outside the outline). An
edge-mounted part floating 3.9 mm inside the board violates no non-collision
assertion — it is a **positive** constraint ("must touch an edge"), and I had
written none.

Measured, before the fix:

```
SMA-433    nearest edge B at 3.90 mm -> FLOATING
SMA-2G4    nearest edge B at 3.90 mm -> FLOATING
```

The span arithmetic I reported earlier was correct and irrelevant: `3.25 + 3.25 +
gap = 8.00 mm of a 41.4 mm edge` is true of two parts in a row, wherever that row
happens to be. **A measurement that answers the question you asked can still be
silent on the question that decides the layout.**

The fix is a 3.90 mm slide down to the bottom edge, applied to both:

```
SMA-433    y 23.70 -> 27.60  (3.90 mm slide, no size change)
SMA-2G4    y 23.70 -> 27.60  (3.90 mm slide, no size change)
no collision introduced
```

Verified placement, front face:

| part | x | y | w × h | nearest edge |
|---|---|---|---|---|
| LoRa2021F33-2G4 | 1.20 | 1.20 | 39.00 × 21.00 | inset R @ 1.20 |
| MAX-M10S | 1.20 | 23.70 | 10.10 × 9.70 | inset L @ 1.20 |
| power chain | 12.80 | 23.70 | 12.00 × 5.00 | inset B @ 5.90 |
| **SMA-433** | 26.30 | **27.60** | 3.25 × 7.00 | **EDGE B @ 0.00** |
| **SMA-2G4** | 31.05 | **27.60** | 3.25 × 7.00 | **EDGE B @ 0.00** |
| MS5611-01BA03 | 35.80 | 23.70 | 3.00 × 5.00 | inset R @ 2.60 |

**The outline survives: 41.4 × 34.6 mm = 14.32 cm², unchanged.** The correction is
positional, not dimensional. The area and mass conclusions of the floor study
stand; only the SMA positions move.

One consequence to check later, not now: with both SMA bodies on the bottom edge at
y ≥ 27.60, the MS5611 at y 23.70..28.70 now sits beside a connector rather than
against free board edge. That is a thermal-isolation question (U4 needs isolation,
already flagged), not an area question, and it belongs to the layout card.

---

## 3. What this changes in the published documents

| document | statement | disposition |
|---|---|---|
| `hub-chip-level-floor.md` §6 | "RF keep-outs are not modelled … largest unmodelled risk" | **withdrawn.** No keep-out exists in this part set. |
| `hub-50x50-feasibility.md` §9 | "On a 50 x 50 board the F33's keep-out covers most of the opposite face" | **withdrawn** for the same reason. |
| `hub-chip-level-floor.md` §5 dec. 3 | 41.4 mm hard minimum | **unchanged** — the edge fix moves parts along y, not the width |
| `hub-chip-level-floor.md` §4 mass | 2.05 g @ 0.4 mm | **unchanged** — area unchanged |
| `hub-chip-level-floor.png` panels A/B | SMA boxes at y 23.70 | **now stale** — `hub-chip-level-placements-fixed.json` supersedes |

The render is stale as of this document. It is not re-drawn here because the board
file from the layout card (`t_887b843e`) will supersede both, and re-rendering a
concept sketch that a real `.kicad_pcb` is about to replace is wasted work. **The
JSON is the machine-readable truth until then.**

---

## 4. Decisions taken under standing authority

| # | decision | evidence | rejected | what changes it |
|---|---|---|---|---|
| 1 | **No RF keep-out is modelled** in this part set | `KEEPOUT_REFS=('U_E28',)` (B17); F33 datasheet has no rule; no E28 in the set | modelling a guessed F33 keep-out (would block the back side for no reason) | an F33 datasheet revision that adds a rule, or an E28 entering the set |
| 2 | The SMA edge constraint is **enforced and asserted**, positionally | both SMAs were 3.90 mm off-edge; an edge-mount part must straddle Edge.Cuts | leaving it as a declared-but-unchecked flag | — |
| 3 | The **outline does not change** to absorb the fix | slide introduces no collision; area 14.32 cm² unchanged | growing the board to make room | a future part that cannot reach an edge |
| 4 | The concept render is **not re-drawn**; the fixed JSON supersedes it | a real `.kicad_pcb` is in flight on `t_887b843e` | re-rendering a superseded sketch | the layout card failing |

## 5. What is still genuinely not established

- **Copper-under-body is a real gate, but not a keep-out.** `check_copper_under_body.py`
  exists and must run on the routed board. Its rule is one module (E28), which is
  absent here — but the *gate* still applies and must be executed, not assumed
  vacuous.
- **Antenna volumes past the outline** are a separate, real reservation and are
  unaffected by this document: the F33 has antenna ports on pads 9/10 and this part
  set uses two SMA launches, so the coax bodies and bend radius extend past the
  board edge and must be reserved in 3D. That is a volume claim, never a copper
  keep-out (ADR-120 / skill `felix-pico-balloon-conventions`).
- **MS5611 thermal isolation** next to a connector, per §2.
- Nothing here is routed or DRC'd; the layout card owns that.

---

## 6. Reproduce

```
cd <repo>
python3 docs/analysis/hub-rf-keepout-and-edge-audit.py
```

Prints both claim verdicts, the pre-fix edge gaps, the slide, the collision check
and the verified table; writes `docs/analysis/hub-chip-level-placements-fixed.json`.

To re-derive the keep-out rule from source rather than trusting this document:

```
grep -n -A8 'B17 (2026-10-21)' tracker/hardware/route_v10_astar.py
grep -n 'KEEPOUT_REFS' tracker/hardware/check_copper_under_body.py
pdftotext -layout docs/modules/.../LoRa2021F33-2G4-datasheet-v1.1.pdf - | grep -i keep
```
