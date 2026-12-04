# bridge-core host consumer — WIP savepoint report (salvage lane)

Date: 2026-12-04. Lane: bridge-core consumer milestone 1 (FIPS host transport consumes
the shared frame codec). Host codec only — no firmware, no CFG_EXT protocol change, no RF.

Status: WORK IN PROGRESS — not done. This is a salvage savepoint: preserve the prior
worker's implementation, prove it still passes its gates, commit it as a draft PR.

## 1. Salvaged state (measured this session, not assumed)

Parent worktree `~/worktrees/bridge-host-consumer`, branch `pr/bridge-host-consumer`,
HEAD df4c05b2f17ebf170aac5fd97e49ccd88f9e4019 (== github/master pin).

Nested FIPS fork checkout `reference/fips-lr2021/build/fips` at pin 8155e5ffd4baada4
(exact: 8155e5ffd4baada469ada15eeaa0a3d5bac83c6f), branch state dirty with the prior
worker's completed-but-unpreserved implementation:

Modified (nested-tracked): Cargo.lock, Cargo.toml (workspace members),
crates/fips-lr2021/Cargo.toml (bridge-core path dep), crates/fips-lr2021/src/bridge.rs
(frame layer rewired to bridge_core; push->bool + next split; >2048 reject;
unknown kinds preserved at wire layer, filtered by BridgeKind::from_u8 above it).

New (were untracked, now intent-to-add): crates/bridge-core/{Cargo.toml,src/lib.rs}
(byte-identical vendored copy of balloon-fresh libraries/bridge-core per parity script)
and crates/fips-lr2021/tests/bridge_consumer_adapter.rs (adapter tests).

Parent untracked: reference/fips-lr2021/scripts/check-bridge-core-parity.sh
(vendored == canonical verifier, pre-existing from prior worker).

Prior worker's recorded state: RED x2 failures, then GREEN 25 unit + 6 adapter tests.
Pre-edit baseline: mock e2e 20/20 delivered, loss 0.0 (~/reports/bridge-consumer-next.md §3).
No post-edit acceptance gates had been run before this session.

## 2. Preservation (the critical savepoint)

The whole nested change set is now carried as a tracked parent artifact:

- `reference/fips-lr2021/fips/patches/0002-bridge-core-consumer.patch` — 482 lines,
  7 files, 335 insertions / 46 deletions, generated from the nested checkout itself
  (git diff after `git add -N`, so new-file CONTENT is included — no lost files).
- Generator kept next to it: `reference/fips-lr2021/scripts/gen-patch0002-from-checkout.sh`.
- Verified: `git apply --check` against a FRESH clone of c03rad0r/fips at pin
  8155e5ffd4baada469ada15eeaa0a3d5bac83c6f => applies cleanly (all 7 files).
- The dirty checkout itself is untouched apart from the nested index (add -N).
- Vendored-vs-canonical equality: `scripts/check-bridge-core-parity.sh` re-run this
  session (result in §3).

## 3. Post-change acceptance gates (this session)

| gate | result |
|---|---|
| cargo build --release -p fips-lr2021 --bins (rebuilt from EDITED fork) | RUN-PENDING |
| run_mock_e2e.sh (must reproduce delivered=20 loss=0.0 + PASS) | RUN-PENDING |
| cargo test -p fips-lr2021 (25 unit + 6 adapter, prior worker's GREEN) | RUN-PENDING |
| tests/host C++ test (test_bridge_protocol.cpp, parent reference tree) | RUN-PENDING |
| check-bridge-core-parity.sh (vendored == canonical) | RUN-PENDING |

## 4. MISSING GATES — why this is NOT done

1. Bootstrap is NOT wired: scripts/bootstrap-fips.sh still only clones+checks out; it
   does not apply patches/0002-bridge-core-consumer.patch. A fresh clone does NOT
   reproduce the integration without manual patch application. The 0002 patch is
   provenance until bootstrap applies it.
2. Bootstrap idempotence on a dirty (already-patched, already-built) tree is unproven.
3. Fresh-clone end-to-end test (bootstrap from scratch -> build -> e2e PASS) not run.
4. Negative control (bootstrap refusing/handling a half-applied patch) not run.
5. Coverage >= 80% on added code not measured.
6. No firmware/CFGEXT work (out of scope by design; unchanged C++ header is still the
   firmware codec — differential-tested only).

## 5. Decision record (standing authority)

- D1: preserve via nested `git diff` + `git add -N` into a tracked parent patch file,
  rather than committing inside the nested fork. Evidence: nested checkout is under
  the parent's `build/` gitignore (line 10) — parent commits cannot see it; the fork
  is a pinned external repo (pin file) and pushing to it is out of scope for a WIP
  savepoint. Rejected: nested commit (invisible to parent PR, risks divergence from
  pin); tarball (untracked, same loss class as before).
- D2: draft PR target = felixfelix-bot/balloon-fresh master, from branch
  pr/bridge-host-consumer. Evidence: upstream repo remote `github`/`origin`; fork
  remote `felixfork` (c03rad0r/balloon-fresh-1). No merge, draft only.
- D3: scope kept host codec only (bridge.rs frame layer + vendored crate); no
  firmware, no CFG_EXT, per lane brief.

## 6. Files (this savepoint)

- reference/fips-lr2021/fips/patches/0002-bridge-core-consumer.patch (NEW, 482 lines)
- reference/fips-lr2021/scripts/gen-patch0002-from-checkout.sh (NEW)
- reference/fips-lr2021/scripts/check-bridge-core-parity.sh (NEW, prior worker's)
- reference/fips-lr2021/docs/BRIDGE-CORE-CONSUMER-2026-12-04.md (this report)
- PROGRESS.md (root, appended entry)

---

## 7. Bootstrap + parity closure (2026-12-04, second session — gate 1 of §4 CLOSED)

Missing-gate 1/2/4 from §4 are now closed. Work done on the same branch/PR (02dac25a +
this commit), TDD-first: tests written and proven RED against the original scripts
(6/6 failed), then scripts fixed, then 6/6 GREEN.

### 7.1 bootstrap-fips.sh — patch now applied on bootstrap (safety contract)

- Fresh clone at pin 8155e5ff now gets patch 0002 applied automatically (T1: vendored
  lib.rs present and byte-identical to canonical after bootstrap).
- Idempotent rerun: reverse-apply detection (`git apply --check --reverse`) proves
  the patch is already present — including the patch-created UNTRACKED files — and
  leaves the tree byte-untouched (T2 + real-tree run: nested `git status` snapshot
  sha equal before/after).
- Wrong pin (unknown commit) → non-zero BEFORE any patch application; tree
  preserved (T3).
- Dirty/conflicting tree (patch inapplicable, not fully applied) → REFUSED, cause
  printed per Rule 32 (tail of `git apply --check` stderr), and NOTHING is reset,
  force-checked-out or cleaned — user edits and untracked files survive byte-exact
  (T4: full mtime/size tree snapshot identical before/after).
- Never calls reset/clean/checkout -f. `FIPS_PIN` env override lets tests point at
  a local bare fixture remote — fully offline, real checkout untouched.

### 7.2 check-bridge-core-parity.sh — two defects fixed

1. Undefined `$root` in the final OK line — script died under `set -u` (unbound
   variable) after doing all the work; the pin in the message is now read from
   `$fipsroot/fips/fips-pin.txt`.
2. Cargo.toml normalization was asymmetric: vendored `[lib]` lines were stripped
   but the canonical `[workspace]` line was not, so the documented transformation
   ([workspace] -> [lib], D1) could never compare equal — parity on Cargo.toml
   was unachievable by construction. Both sides are now normalized: vendored
   strips `[lib]`+keys+blank, canonical strips `[workspace]`+blank; src/lib.rs
   stays cmp -s byte-identical, no exceptions.

### 7.3 gen-patch0002 determinism re-proven

Regenerated from the preserved dirty checkout: sha256 fed0ded14477e31efc46569bce5a2ae6ca36ba68c5a14aa18910cc752673d98d,
482 lines — byte-identical to the committed tracked patch (T: deterministic).

### 7.4 Evidence (commands run this session)

- RED: `git stash` both scripts to HEAD originals -> `pytest tests/test_bootstrap_fips.py`
  -> 6/6 FAILED (fresh-apply absent, idempotence absent, wrong-pin not refused,
  conflicting-tree not preserved, parity dies, drift undetected).
- GREEN: `python3 -m pytest tests/test_bootstrap_fips.py -q` -> 6 passed in 2.73s.
- Real tree: `bash reference/fips-lr2021/scripts/bootstrap-fips.sh` ->
  "patch already applied … tree left untouched", exit 0, nested status snapshot
  equal (095846d514abab2d before/after).
- Real tree: `bash reference/fips-lr2021/scripts/check-bridge-core-parity.sh` ->
  exit 0, "bridge-core parity: OK (vendored == canonical, pin 8155e5ffd4baada469ada15eeaa0a3d5bac83c6f)".
- Regen: `bash reference/fips-lr2021/scripts/gen-patch0002-from-checkout.sh` ->
  482 lines, sha256 == tracked (fed0ded1…), `git diff` on the patch file empty.

### 7.5 Remaining gates (unchanged in substance, renumbered)

1. Fresh-clone e2e beyond the test fixtures: bootstrap -> cargo test -p fips-lr2021
   (25 unit + 6 adapter) + run_mock_e2e.sh on a real fresh clone (milestone: next).
2. Coverage >= 80% on the added code (unmeasured).
3. Cross-family cold review of PR 679 (advisory for this WIP lane; D-128 tiering
   applies at merge time).
4. No firmware/RF/CFGEXT work (out of scope by design; unchanged C++ header remains
   the firmware codec, differential-tested only).
