# HANDOVER — triaging 100 open PRs in `felixfelix-bot/balloon-fresh`

**For:** the next context window responsible for PR triage.
**Date:** 2026-12-04. **Master at handover:** `22d4b349` (A5 FLRC airtime).
**Written because:** the operator asked for a handover that surfaces what each PR
contributes and helps merge the useful progress.

---

## 1. The problem, stated honestly

There are **100 open PRs** against `master`. I verified containment on all of
them: **zero are already merged.** Every one carries between 1 and 110 unmerged
commits.

So this is not a stale-PR pile to sweep. It is ~100 divergent lines of work, all
of which now conflict with `master`, and none of which can be blind-merged.

Two of them have **no branch ref on the remote at all**:
- `trace-650` (PR #195)
- `pr/manual-u1-c10-routing` (PR #468)

Check whether their commits are recoverable before anyone assumes they can be.
Their PR pages carry the diffs even if the refs are gone.

### What I already removed, and why it is safe

I closed **29** PRs (#597–612, #630–636, #659–671) after verifying each was a
**snapshot of a stale fleet worktree**, not a change on top of master:
merge-base `a69212e4` from **2026-05-20**, ~5,080 files, ~3.97M insertions,
including August 2026 regression CSVs. Merging those would have flooded `master`
with historical duplicates. **Branch refs were retained**, so this is reversible.

Do not confuse those with the 100 that remain — the remaining ones are real
incremental work. I corrected an earlier mischaracterisation of mine on exactly
this point.

---

## 2. The dominant trap: enormous diffs hiding small real changes

Four PRs look like the biggest prizes by raw size:

| PR | branch | Δ |
|---|---|---|
| #181 | `feat/lib-lorawan` | +445,478 / -200 |
| #182 | `feat/lib-meshcore` | +446,101 / -205 |
| #183 | `feat/lib-meshtastic` | +446,610 / -205 |
| #184 | `feat/lib-radio-core` | +444,182 / -201 |

**That size is almost entirely noise.** The bulk is 12× `hub_board_v9_*.kicad_pcb`
files at 22k–25k lines each, plus DRC JSON — stale board snapshots carried along
by the branch, not the work.

The actual contribution in each is under `firmware/lib/`:

| PR | `firmware/lib` added | files | protocol module |
|---|---|---|---|
| #184 | 3,250 | 27 | *(none — core only)* |
| #181 | 4,736 | 25 | `lorawan` |
| #182 | 5,100 | 33 | `meshcore` |
| #183 | 5,508 | 39 | `meshtastic` |

Each branch is **the same foundation plus one protocol stack**:
`expframework`, `gpsconfig`, `radio_core`, `resetlog`, `ringstore`, `scheduler`,
`telemetry`, `harness.h`, `Makefile`, `README.md` — then `meshcore` /
`meshtastic` / `lorawan` on top. Several have their own `test_*.cpp`.

**Recommended handling:** do not merge these branches. Extract only
`firmware/lib/**` onto a fresh branch from `master` and drop everything else.
That turns 445k lines into ~5k reviewable ones. Then the three protocol branches
become stackable on the shared core rather than four parallel copies of it.

Use this to see the real content:

```bash
cd ~/worktrees/bridge-a3
git diff --numstat github/master...github/feat/lib-meshcore \
  | grep -v -E 'docs/fab/|tracker/hardware/.*\.kicad_pcb|\.step$|\.gtl$|\.gbl$|\.drl$|\.rpt$' \
  | sort -k1 -rn | head -20
```

---

## 3. What the remaining PRs contribute, grouped

Totals: 100 PRs, 55 created in 2026-11, 45 in 2026-10.

### Radio / RF hardware + libraries — 25 PRs
`lora1280` swap/ripup/footprint series (#363, #364, #387, #411, #415), `e28`/EByte
sourcing and dimension docs (#350–356, #365, #408, #409), antenna pads (#311),
`lr2021` driver manifest (#228), ELRS diff (#192), plus the four library PRs above.
**Most of these are small (+100 to +500 lines) and are docs or footprint changes.**

### PCB layout / routing / fab — ~30 PRs
Base station (#555 "143 → 0 electrical errors", #559 ADR-149 re-scope, #572),
hub routing/placement (#592 chip-level placement gate, #567 three real v10
connectivity defects, #468 U1/C10, #455 experiment), fab package regen (#504
"the package on master was built from a different board"), hub zone islands
(#424, #425), solar routing (#462–466).
**Highest-risk group: `.kicad_pcb` conflicts. Expect to take whole files from
one side rather than merge hunks.**

### ADR / decision records — ~15 PRs
#303, #344–348, #405–406, #459–461, #632, #630. Mostly small (+50 to +200).
**These are usually safe and cheap to land first** — they are decisions, not
hardware state. Note #630 and #632 concern ADR-089 (ESP32-S3 MCU); `master`'s
ADR-089 contains a **later correction** retracting the "S3 has the pins" claim,
so merging the branch version would revert that fix. Read `master`'s copy first.

### Mechanical / flight — ~8 PRs
Wing mass from measured cells (#207), panel masses (#191), wing footprints
(#312), foam wing 3D (#307), pressure rig (#570), envelope gap (#231), altitude
curve (#187), M7 marker tare (#188).

### Documentation — ~12 PRs
vnext minimal docs (#584), board cost scaling (#576), v10 3D renders (#556),
routing runbook (#371), router-09 diagnosis (#360), board status register (#407).

### Tooling / tests / safety — ~10 PRs
Vision-consult helper (#474), keymaterial env/safety tests (#172, #173), flash
queue (#189), human todo (#205).

*(Exact per-PR rows are in `/tmp/triage_groups.md` and
`~/.hermes/profiles/manager/cache/scratch/open_prs.json` on the manager box —
the JSON has every PR's files, additions, deletions and body.)*

---

## 4. Method that will work (and what will not)

**Will not work:** `gh pr merge`. GitHub reports `UNKNOWN`/conflict for all of
these, and a blind merge reverts later corrections. Concretely, `pr/adr089-s3`
asserts "an S3 has the pins" while `master`'s ADR-089 explicitly retracts that
as false.

Also note: **GitHub's mergeability API is stale here.** It returned `UNKNOWN`
and "merge commit cannot be cleanly created" for branches that `git merge-tree`
reported clean locally. Trust local `merge-tree`, not the API.

**Will work, per PR:**

```bash
cd ~/worktrees/bridge-a3 && git fetch -q github
git merge-tree --write-tree github/master github/<branch> | head -1
# 40-hex = clean at tree level (still review the diff); otherwise conflicts
```

Then for each candidate, read the branch's own files against master's copy and
decide per file. Use `git diff github/master:<path> github/<branch>:<path>`,
which is what caught the ADR-089 reversal.

**Rank by value, not size:**
1. ADR / decision records — cheap, low risk, unblocks reasoning.
2. `firmware/lib` extraction from #181–184 — the actual library work.
3. Small docs (+100–500 lines).
4. Board/fab changes — one at a time, whole-file.
5. Anything touching `docs/fab/**` or `.kicad_pcb` — treat as a snapshot, verify
   provenance before landing.

**Ship each as its own focused PR** from current `master`. Do not revive the old
branches. Keep the branch refs for reference.

---

## 5. State of the main goal (context for the next window)

This triage is **not** the whole task. The standing goal is: implement both blogs'
checklists, tested, surfaced in draft PRs, and decide what experiments can settle.

**Merged and green on `master`:**
- #679 bridge-core into FIPS host transport — 20/20 mock e2e, 25+6 tests,
  91/91 changed-line coverage, independently reviewed.
- #680 RNode opcode inventory — merged **after** I caught two real defects in it
  (citations taken from the wrong file copy; a false claim that
  `esp32-bridge/main.cpp` does not exist).
- #681 A3 codec stream semantics — 8 tests, mutation-tested.
- #682 A5 FLRC airtime model — 9 tests; first implementation returned seconds as
  microseconds, 6/9 went RED, real bug caught.
- Consolidation docs #672, #669, #668, #667, #666, #661, #633.

**Still open on the checklist:**
- **A5 is NOT complete.** Its done-when is "calculation and lock tests agree with
  *measured* airtime and reviewed rules". Only the calculation half exists.
  Measurement, ramp-up/PA settling, and per-band regulatory review all need
  hardware.
- **A4** inventory landed as a precursor doc; the PHYPRM `0x26` vs `0x2C`
  conflict and real-device unknown-command behaviour need upstream source or a
  board.
- **Firmware consumer migration** (A2) is blocked on a genuine engineering
  decision: Rust `no_std` + FFI into the ESP32/RP2040 C++ builds, versus keeping
  the C++ header as the firmware codec bound by the differential oracle. No Rust
  toolchain exists in either firmware build today. **This is a decision for the
  operator, not something to guess.**
- Payment checklist (P1–P9) items are commercial decisions plus hardware.

**Do not** claim hardware readiness, legal airtime compliance, or Cashu
settlement anywhere. None of it has been measured or settled.

---

## 6. Housekeeping that will bite you

- `~/bin/gh` forces `HTTPS_PROXY=socks5://127.0.0.1:1080`, an SSH tunnel to
  `192.168.2.1` that is often dead. Use `/usr/bin/gh` with
  `export HTTPS_PROXY= HTTP_PROXY= ALL_PROXY=`, or every GitHub call fails with
  `socks connect ... EOF`.
- `~/repos/balloon-fresh` is a **shared dirty checkout** (328+ modified files).
  Do not edit or reset it. Use `~/worktrees/`.
- Never create worktrees under `/tmp` — it is tmpfs and is wiped.
- The CI `pcb-pipeline` job intermittently fails at "Install KiCad python
  bindings" with an 8-minute timeout. That is infrastructure, not the change.
  Re-run it; check the step name before believing a red.
