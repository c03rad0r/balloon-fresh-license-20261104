# PR679 fresh-verification — evidence report and added-code coverage measurement

Date: 2026-12-04. Lane: PR679 bridge-core host consumer (milestone 1, host codec only).
PR: https://github.com/felixfelix-bot/balloon-fresh/pull/679 (head `pr/bridge-host-consumer` @ b8becaf4, state OPEN).
This session: verification recovery ONLY — no rebuild, no test/mock reruns, no code changes, no merge.

## 1. Prior-worker self-report (ATTRIBUTION: PENDING VERIFICATION)

Recorded from the prior worker's self-report for the fresh e2e session
(artifacts/session 20261204_152858_f5c05b). None of §1 was reproduced this
session; all of it remains attribution-pending (see §5).

- Fresh actual bootstrap of the fork checkout at `reference/fips-lr2021/build/fips`
  from pin `8155e5ffd4baada469ada15eeaa0a3d5bac83c6f`, with patch 0002 applied —
  and bootstrap idempotence proven.
- `cargo build --release` (rebuilt from the patched fork): 4m48s.
- Mock e2e `run_mock_e2e.sh`: 20/20 PASS (delivered=20, loss 0.0).
- `cargo test -p fips-lr2021`: 25 unit + 6 adapter tests PASS.
- Full `tests/host` run via `test-host.sh`: PASS (includes C++ `test_bridge_protocol`).
- C++ parity and `check-bridge-core-parity.sh` (vendored == canonical): PASS.
- Whole-crate line coverage 50.07% of 2894 executable lines; `bridge.rs` 54.27%
  lines / 61.54% regions (from `cargo llvm-cov --release`).
- Added-code coverage: not measured (was the open gate).

## 2. Independently verified facts (this session, commands run live)

| fact | evidence |
|---|---|
| PR 679 OPEN, head `pr/bridge-host-consumer` @ b8becaf4 | `gh pr view 679 --repo felixfelix-bot/balloon-fresh` |
| Fresh worktree `~/worktrees/pr679-fresh-e2e` @ b8becaf4 (detached), clean except untracked `cov-target/` | `git log`/`git status` |
| Nested fork checkout (fresh worktree) at pin `8155e5ffd4ba…` exactly, dirty with patch 0002 content (M Cargo.lock, Cargo.toml, crates/fips-lr2021/Cargo.toml, src/bridge.rs; untracked crates/bridge-core/, tests/) — consistent with bootstrapped+patched state | `git -C build/fips rev-parse HEAD; status` |
| Patch 0002 sha256 `fed0ded14477e31efc46569bce5a2ae6ca36ba68c5a14aa18910cc752673d98d` identical in both worktrees; tracked == regenerated (scratch `regen_patch.sha` == `tracked_patch.sha`) | `sha256sum` |
| Patch 0002 = 7 files, +335/−46; runtime scope: `crates/fips-lr2021/src/bridge.rs` (modified), `crates/bridge-core/src/lib.rs` (vendored, new) | `git apply --stat` |
| Prior savepoint doc, bootstrap/parity/gen scripts all tracked on the branch | `ls`/`git ls-files` |

## 3. Added/modified-line coverage measurement (reproducible, committed)

Script: `reference/fips-lr2021/scripts/measure-bridge-coverage.py` (this commit).
Method: export line-level LCOV per coverage-instrumented object from the surviving
`fips.profdata` via rustc-sysroot `llvm-cov export -format=lcov`; merge by summing
hits per (file,line); parse patch 0002 hunk-by-hunk for new-side line numbers of
every `+` line; executable changed line = changed line carrying a DA record.
Scopes: RUNTIME = bridge.rs + vendored bridge-core/src/lib.rs (the gate
denominator); TESTS = bridge_consumer_adapter.rs (reported separately, never in
the gate); manifests (Cargo.lock/Cargo.toml) excluded as non-executable. No
whole-module or whole-crate denominators are used for the gate.

Command (run this session, ~15 s, no builds):

```
python3 reference/fips-lr2021/scripts/measure-bridge-coverage.py \
  --cov-dir ~/worktrees/pr679-fresh-e2e/cov-target/llvm-cov-target \
  --patch   reference/fips-lr2021/fips/patches/0002-bridge-core-consumer.patch
```

Result (verbatim):

```
objects: 7 (all exports ok)
crates/fips-lr2021/src/bridge.rs     changed=30 exec=7  cov=0
crates/bridge-core/src/lib.rs        changed=145 exec=84 cov=0
AGGREGATE (runtime)                  exec=91 cov=0 => 0.00%
tests/bridge_consumer_adapter.rs    changed=139 exec=76 cov=0
HEADLINE (gate >= 80%): 0 / 91 = 0.00% — BELOW 80%
```

Exact numerator/denominator (runtime scope): **0 covered / 91 executable changed
lines** (bridge.rs 7 executable of 30 changed; bridge-core lib.rs 84 executable of
145 added). Uncovered executable changed lines:

- `crates/fips-lr2021/src/bridge.rs`: 70, 96, 97, 98, 99, 100, 103
- `crates/bridge-core/src/lib.rs`: 15–21, 23, 27, 28, 32–44, 54–61, 65–95, 97, 98,
  115–127, 138–144

## 4. Finding: the surviving coverage profile is EMPTY — 0/91 is not a measurement

The 0/91 above is an artifact of a degenerate profile, not real coverage, and must
not be read as "the added code is uncovered". Direct evidence:

- `fips.profdata` is 592 bytes; `llvm-profdata show` reports **Total functions: 0**.
- It was merged from a single profraw `fips-3332367-…_0.profraw` (312 bytes — a
  header with essentially no records), raw-format version 10, which the active
  toolchain's llvm-profdata rejects (expects version 11): the writing binary
  carried no instrumented counters.
- All 7 instrumented objects export LCOV with DA records but **zero nonzero hits
  anywhere** (41,530+ DA records across fips-lr2021, ctl, daemon, bridge-core,
  adapter test) — nothing in the profile ever executed under instrumentation.
- No other profraw/profdata/LCOV survives anywhere in either worktree (searched),
  including the nested `build/fips/target`.

Consequence: the prior worker's reported percentages (§1: crate 50.07%/2894,
bridge.rs 54.27%/61.54%) are **not reproducible from surviving artifacts**. The
profile behind those numbers is gone. Attribution stays pending.

## 5. Gate verdict and blockers (threshold NOT weakened)

- Gate: executable added/modified RUNTIME lines coverage >= 80%.
- Verdict on surviving evidence: **NOT ESTABLISHED — BLOCKED** (empty-profile
  0/91 is not a valid measurement; no real measurement exists).
- Blockers, stated plainly:
  1. Surviving `fips.profdata` has zero function records; single 312-byte profraw
     from a non-instrumented execution; raw-format version mismatch (v10 vs v11)
     with the active toolchain.
  2. The original measurement-run profile data was not preserved; the claimed
     percentages exist only in the prior worker's self-report.
  3. Producing a real number requires a coverage-instrumented rebuild + test
     execution (`cargo llvm-cov --release` end-to-end) — explicitly out of scope
     for this recovery task (no rebuild/rerun authorized; no code changes).
  4. The prior session's transcript artifacts (session 20261204_152858_f5c05b)
     were not locatable from this profile (searched `~/.hermes` sessions and
     session_search: no hits), so the self-report could not be cross-checked.
- What would unblock: one authorized `cargo llvm-cov --release` run on the fresh
  worktree with `CARGO_TARGET_DIR` preserved, then re-run the committed script —
  it needs no changes and prints the gate verdict from the new profdata.

  **UPDATE (same day, quota ALLOW authorized): done — see §7. Real measurement:
  66/91 = 72.53%, gate BELOW 80%.**

## 6. Scope of this report

- §1 is the prior worker's self-report, attribution pending, nothing verified.
- §2–§4 are this session's own measurements from live artifacts.
- The measurement script and this report are the deliverables; no code was
  implemented, no threshold adjusted, no whole-module denominator substituted,
  no merge performed. Vendored bridge-core is INSIDE the gate denominator
  (scope stated in §3); canonical-parity evidence lives separately in
  `scripts/check-bridge-core-parity.sh` and is not part of the coverage number.

## 7. Real coverage measurement (2026-12-04, quota-authorized run — supersedes §4/§5's "not established")

One `cargo llvm-cov --release test` run, executed end-to-end on the SAME nested
source (`8155e5ff` + patch 0002, identity re-verified before and after the run:
`git apply --check -R` OK; sha256 `bridge.rs` b7d735ce…, vendored `lib.rs`
ac8b886a…, adapter `5dcf0c75…`, patch `fed0ded1…` — unchanged).

Toolchain (one coherent set, no external LLVM mixed in):

- rustc/cargo 1.94.1 (rustup `stable`, pinned by nested `rust-toolchain.toml`),
  cargo-llvm-cov 0.9.1
- LLVM tools from the rustc sysroot only:
  `~/.rustup/toolchains/stable-x86_64-unknown-linux-gnu/lib/rustlib/x86_64-unknown-linux-gnu/bin`
  (`llvm-profdata` v11-compatible; no system llvm-* on PATH)
- CC=clang CXX=clang++ for the C++ bridge-protocol TU (unused by these targets)

Exact commands (isolated target dir, does not touch the repo's `target/`):

```
export CARGO_TARGET_DIR=~/worktrees/pr679-fresh-e2e/cov-run2-target
cargo llvm-cov --release test -p fips-lr2021 -p bridge-core --tests
python3 reference/fips-lr2021/scripts/measure-bridge-coverage.py \
  --cov-dir  ~/worktrees/pr679-fresh-e2e/cov-run2-target/llvm-cov-target \
  --patch    reference/fips-lr2021/fips/patches/0002-bridge-core-consumer.patch \
  --out-dir  ~/worktrees/pr679-fresh-e2e/cov-run2-evidence
```

Run health: 25 unit + 6 adapter tests, all pass (console log preserved:
`run2-console.log`). Fresh profile: `fips.profdata` 15928 B, **Total functions:
92**, maximum function count 2064 — a real, v11 profile (run-1 without
`-p bridge-core` produced 22 KB profdata but NO bridge-core object; including
bridge-core guarantees every vendored function is instrumented and prevents
linker-GC shrinking the denominator, so the `-p bridge-core` run is the
authoritative one).

Result (committed calculator, RUNTIME scope — vendored bridge-core included in
the denominator, threshold unchanged at 80%):

```
crates/fips-lr2021/src/bridge.rs   changed=30 exec=7  cov=6  (85.71%)
crates/bridge-core/src/lib.rs      changed=145 exec=84 cov=60 (71.43%)
AGGREGATE (runtime)                exec=91 cov=66 => 72.53%
tests/bridge_consumer_adapter.rs   exec=76 cov=76 => 100.00% (reported separately)
HEADLINE (gate >= 80%): 66 / 91 = 72.53% — BELOW 80%
```

**Numerator/denominator: 66 covered / 91 executable changed runtime lines.**

Uncovered executable changed lines (25 total):

- `crates/fips-lr2021/src/bridge.rs`: **97** (`push` early-return path when
  `bridge_core::BridgeDecoder::push` rejects oversized input)
- `crates/bridge-core/src/lib.rs`: **56, 57** (`BridgeDecoder::push` buffer-full
  reject+clear branch), **87, 88** (CRC mismatch → drain-one-byte resync loop
  body), **115–127** (`CfgPayload::decode` body — never called by any host
  test), **138–144** (`CfgExtPayload::decode` body — never called by any host
  test)

Reproduced from this run (no longer attribution-only): whole-crate TOTAL
50.07%/2894 lines and `bridge.rs` 54.27% lines / 61.54% regions (run-1 numbers,
identical rows); with bridge-core in scope TOTAL 50.94%/3035. The prior
worker's §1 percentages are now REPRODUCED and re-attributed as real, but they
are whole-file/whole-crate numbers — NOT the gate, which fails at 72.53%.

Artifacts (committed under `docs/pr679-coverage-evidence-2026-12-04/`,
sha256 recorded): `fips.profdata`
`24e6df53ec597fabdc4d9f6385c4b2902a3710471b174ca816501e3663797e49`,
`added-coverage.json`
`ff5a7d185a0187ba3a1c70316e0c63897574c3ae4bdb71f37edad4ad00f14534`,
`run2-console.log`
`0442613386e8c522371602f2892362c73be19f74304623114de3d149deb2d494`,
per-object `.lcov` exports (7) — plus the raw profraws and full target dir
kept at `~/worktrees/pr679-fresh-e2e/cov-run2-target/` (not committed; ~GB
scale, reproducible from the commands above).

Gate verdict: **FAIL — 72.53% < 80%** (25 uncovered lines, listed above). No
scope broadening, no new features, no merge; threshold unchanged. Unblocking
paths (out of scope here): host tests for `CfgPayload::decode` /
`CfgExtPayload::decode` (~13 lines), CRC-mismatch resync loop (~2 lines),
`push` buffer-full path (~3 lines).

## Run 3: targeted behavioral tests
Recovered worker artifacts: changed executable runtime lines91/91 (100%), including vendored core84/84 and adapter7/7. This is line coverage, not branch coverage. Evidence in pr679-coverage-evidence-2026-12-04/run3. Runtime sources unchanged; patch changes adapter tests only. Parent independently reran bootstrap fixtures6/6 PASS. Instrumented run attributed to worker; independent review remains required.
