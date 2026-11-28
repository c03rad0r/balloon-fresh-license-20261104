# Reconciliation: two corrections landed out of order, and #588 does not apply to the two-sided placement

**Status:** reconciliation of two independently-landed corrections.
**Date:** 2026-11-28
**Commits in question:** `424ca1b1` (mine), `c263545e` / PR #588 (independent), this one.

---

## 0. What happened

Three documents now discuss the same outline and disagree. The history matters
because the *order* is what makes it confusing:

| commit | time | says |
|---|---|---|
| `68e80469` | 22:0x | 50 × 50 feasibility study (PR #587), quotes 14.66 cm² |
| `424ca1b1` | 22:2x | chip-level floor: **14.32 cm²**, 14.66 withdrawn, flex rejected |
| `c263545e` (PR #588) | 22:36 | "14.66 does not close, **17.24** does" |
| `0d7b2978` | 22:5x | RF keep-out refuted, SMAs moved to the edge |

**PR #588 is a correct critique of a number that was already retracted 10 minutes
earlier.** It says "the prior pass quoted Rung 2 at 41.9 × 35.0 = 14.66 cm² and was
about to hand it to a placement gate." By the time it landed, `424ca1b1` had
already withdrawn 14.66, replaced it with 14.32, and rejected the flex
construction outright. Two people corrected the same error in parallel and only
one of them knew the other existed.

That is worth recording as a process defect: **a correction does not check whether
the thing it corrects is still live.** The repo now carries three numbers for one
board and no single sentence saying which is operative.

---

## 1. #588's three objections, tested against the placement that exists

#588 gives three "independent failures, each sufficient alone". Its geometry is
`41.9 × 35.0` (the withdrawn figure) and it assumes the **ESP32-C3-MINI-1 sits in
the front row**, beneath the module.

The placement at `424ca1b1` puts the **C3-MINI on the back**. Tested:

| #588 objection | its assumption | measured on the real placement | verdict |
|---|---|---|---|
| 92 % density required; parts sum 13.51 cm² into 14.66 | all parts on one face | front 10.37 cm² (72 % of 14.32), **back 7.36 cm² (51 %)** | **does not apply** — two-sided, and neither face exceeds 72 % |
| supercap has no room; module takes 21.12 of 35.0, leaving 13.88 that cannot hold 6 × 6 | vertical two-row, one face | supercap 7.00 × 2.00 sits in the back row 2 | **does not apply** — it is on the back, and it is 2.00 mm tall not 6.00 |
| C3-MINI does not fit vertically: 1.2+21.12+1.5+13.20+1.2 = 38.22 > 35.0 | C3-MINI in front row 2 | front row 2 tallest part is **MAX-M10S at 9.70 mm** → 1.2+21.00+1.5+9.70+1.2 = **34.60** | **does not apply** — C3-MINI is on the back |

**All three objections are correct for a one-sided placement and none of them
bind the two-sided one.** #588 reasoned about the board as if the second face did
not exist, which is the same error the original 14.66 estimate made in the
opposite direction.

The check that matters: **17.74 cm² of parts across two faces of 14.32 cm² is
124 % union density** — impossible on one face, trivially possible on two. That is
not a trick, it is what a second side is for. `AGENTS.md` §1b exists precisely to
force this comparison and it is satisfied: two sides buy **29 % smaller** than v1,
well past the ≥10 % threshold.

---

## 2. The one thing #588 gets right and I should adopt

Its **island-margin arithmetic** is a real catch:

> The same pass also stated the F33 island needs "39 × 21 plus ≥ 3 mm margin",
> which is 45.12 mm wide and contradicts the 41.9 mm outline it was quoted with.

My corrected study uses **1.5 mm** margin, not 3 mm — `(39.00 + 2×1.5) ×
(21.00 + 2×1.5) = 42.00 × 24.00`. And 42.00 mm is **wider than my own 41.4 mm
outline**. So the island, as I drew it, hangs 0.6 mm over the board edge on each
side.

**This is a genuine defect in `424ca1b1`**, and it is the same class as the SMA
one: a number computed without checking it against the outline it is placed in.
It does not change the area (14.32 cm² stands, because the *bodies* fit — the
island margin is a construction detail, not a part) but it does mean:

- the stiffener island cannot be inset from the board edge; it must either be
  **clipped to the outline** (island = board width, 41.4 mm) or the outline must
  grow to 42.0 mm (area 14.53 cm², +1.5 %).
- **Recommendation: clip the island to the outline.** A stiffener that runs to the
  board edge is normal for a flex stiffener; it does not need a copper keep-out
  margin. That keeps 14.32 cm² and the 2.05 g mass figure.
- If the fab says a stiffener must be inset ≥ 0.5 mm from the edge, the outline
  becomes **42.0 × 34.6 = 14.53 cm²** and mass 2.08 g. **That contingency must be
  stated, not discovered at the fab.**

Recording this as decision 5 below rather than silently picking a number is the
point.

---

## 3. What is operative, in one table

| parameter | operative value | owned by | superseded |
|---|---|---|---|
| **outline** | **41.4 × 34.6 mm = 14.32 cm²** | `hub-chip-level-floor.md` §2 + this doc | 14.66 (`68e80469`), 17.24 (`c263545e`) |
| island margin | **1.5 mm, clipped to the outline** | this doc §2 | 3 mm (never landed, quoted in the 50×50 doc) |
| island contingency | 42.0 mm wide → 14.53 cm² IF the fab requires ≥0.5 mm inset | this doc §2 | — |
| **construction** | **thin rigid FR-4, 0.4 mm (0.6 mm safe)** | `hub-chip-level-floor.md` §4 | flex (withdrawn by `424ca1b1`) |
| mass | **2.05 g @ 0.4 mm, 2.58 g @ 0.6 mm** | `hub-chip-level-floor.md` §4 | 2.58 g "flex" (`c263545e`), 3.01 g v1 |
| SMA position | **bottom edge, y = 27.60** | `hub-chip-level-placements-fixed.json` | y 23.70 (concept render) |
| RF keep-out | **none in this part set** | `hub-rf-keepout-audit.md` | "largest unmodelled risk" (withdrawn) |

**17.24 is superseded, not wrong** — it is the correct answer to a one-sided
question. It is recorded here so the next session does not resurrect it as the
plan of record.

---

## 4. Decisions taken under standing authority

| # | decision | evidence | rejected | what changes it |
|---|---|---|---|---|
| 1 | **14.32 cm² is operative; 17.24 is superseded** | two-sided placement measured: front 72 %, back 51 % density, zero overlaps both faces | adopting #588's one-sided geometry | a rule forbidding back-side parts at a module site (none exists — see `hub-rf-keepout-audit.md`) |
| 2 | **The stiffener island is clipped to the outline**, not given a free 1.5 mm margin | island at 1.5 mm margin is 42.00 mm > 41.4 mm outline | growing the outline to 42.0 mm for the island | a fab rule requiring ≥0.5 mm stiffener inset → then 42.0 × 34.6 = 14.53 cm² |
| 3 | **#588's density argument does not carry to two faces** and is recorded, not deleted | 17.74 cm² of parts / 14.32 cm² board = 124 % union; AGENTS.md §1b compares faces separately | deleting #588 (it asked a fair question) | — |
| 4 | **Parallel corrections must check liveness before landing** | #588 corrected a number retracted 10 min earlier | — | a merge queue that serialises doc corrections |

## 5. What is still not established

- **0.4 mm 4-layer manufacturability** (unchanged, unverified — 0.6 mm is the
  safe quote).
- **Fab stiffener inset rule** — the 41.4 vs 42.0 mm fork above is unresolved
  until that is checked. This is now the top open question, ahead of anything else.
- **MS5611 thermal isolation** next to the relocated connector.
- Nothing is routed or DRC'd. Card `t_887b843e` owns that, and it must be told
  the island-clipping decision and the 42.0 mm contingency.

---

## 6. Reproduce

```
git log --oneline -4            # the four commits above, in order
python3 docs/analysis/hub-rf-keepout-and-edge-audit.py
python3 - <<'EOF'
import json
d = json.load(open('docs/analysis/hub-chip-level-placements-fixed.json'))
W, H = d["W"], d["H"]
for s in ("front", "back"):
    a = sum(p["w"]*p["h"] for p in d[s]) / 100
    print(s, "%.2f cm2" % a, "%.0f%%" % (100*a/(W*H/100)))
EOF
```
