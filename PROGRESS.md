RFA-1c detour automation: default-ON + --no-detour escape hatch

finding: boards still run pre-fix fw 5fa7912; no write path to MCU
status: runner patch + 5 regression tests (21/21 green)
files: firmware/e80-stm32-bench/tools/rfa1b_pram_matrix.py, test_rfa1b_pram_matrix.py

bridge-core host consumer: WIP savepoint (salvage lane, 2026-12-04)

finding: prior worker's nested fork edits (4 modified + 3 untracked incl vendored crates/bridge-core and adapter test) were invisible to parent git under the build/ gitignore; 40 calls spent with nothing tracked
status: WIP — 0002-bridge-core-consumer.patch generated from nested checkout (7 files, +335/-46), applies clean to fresh clone @ pin 8155e5ff; e2e + unit + C++ host gates re-run this session; bootstrap NOT wired, fresh-clone repro still open; report: reference/fips-lr2021/docs/BRIDGE-CORE-CONSUMER-2026-12-04.md
files: reference/fips-lr2021/fips/patches/0002-bridge-core-consumer.patch, reference/fips-lr2021/scripts/{gen-patch0002-from-checkout.sh,check-bridge-core-parity.sh}, reference/fips-lr2021/docs/BRIDGE-CORE-CONSUMER-2026-12-04.md

bridge-core host consumer: bootstrap wired + parity fixed (2026-12-04, session 2)

finding: bootstrap-fips.sh never applied patch 0002 (clone+checkout only); check-bridge-core-parity.sh died on undefined $root (set -u) and its Cargo.toml normalization stripped vendored [lib] but not canonical [workspace] — parity unachievable by construction
status: CLOSED gates 1/2/4 of prior report §4 — bootstrap now applies patch on fresh clone, is idempotent via reverse-apply detection (sees untracked patch-created files, never resets/cleans), refuses wrong pin before apply, preserves dirty conflicting trees byte-exact with cause printed; parity fixed and passing on the real tree; gen-patch0002 regen == tracked (sha256 fed0ded1…, deterministic)
tests: tests/test_bootstrap_fips.py NEW — 6 tests, TDD RED proven against original scripts (6/6 fail) then GREEN 6/6 in 2.73s; real-tree bootstrap idempotence + parity verified live
files: reference/fips-lr2021/scripts/{bootstrap-fips.sh,check-bridge-core-parity.sh} (modified), tests/test_bootstrap_fips.py (NEW), docs/BRIDGE-CORE-CONSUMER-2026-12-04.md §7, PROGRESS.md
remaining: fresh-clone mock e2e + coverage 80% (next milestone), cross-family review at merge time; report: reference/fips-lr2021/docs/BRIDGE-CORE-CONSUMER-2026-12-04.md
