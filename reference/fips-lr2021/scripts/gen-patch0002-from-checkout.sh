#!/usr/bin/env bash
# Generate reference/fips-lr2021/fips/patches/0002-bridge-core-consumer.patch from the
# SALVAGED nested FIPS fork checkout at build/fips (pinned 8155e5ff).
#
# The fork checkout lives under the parent's 'build/' gitignore, so its edits are
# invisible to normal parent git status. We therefore generate the patch from the
# nested repo itself, where the exact nested state (modified tracked + previously
# untracked new files) is staged via 'git add -N' so new-file CONTENT is included.
# The patch is written to the PARENT tree, checked for sanity, and nothing about
# the dirty fork checkout is modified except the (gitignored) nested index state.
set -euo pipefail

root="$(cd "$(dirname "${BASH_SOURCE[0]}")/../../.." && pwd)"
fips="$root/reference/fips-lr2021/build/fips"
patch_out="$root/reference/fips-lr2021/fips/patches/0002-bridge-core-consumer.patch"

[ -d "$fips/.git" ] || { echo "gen-patch0002: missing fork checkout $fips" >&2; exit 1; }
cd "$fips"

# Ensure new files are content-included (idempotent; intent-to-add only touches index).
git add -N crates/bridge-core/Cargo.toml \
          crates/bridge-core/src/lib.rs \
          crates/fips-lr2021/tests/bridge_consumer_adapter.rs 2>/dev/null || git add -N .

# Commit nothing; just diff. Binary-safe, no prefix mangling, stable ordering.
git -c core.abbrev=12 diff --binary --no-color --no-ext-diff --full-index --src-prefix=a/ --dst-prefix=b/ \
  -- Cargo.lock Cargo.toml \
  crates/bridge-core/Cargo.toml crates/bridge-core/src/lib.rs \
  crates/fips-lr2021/Cargo.toml crates/fips-lr2021/src/bridge.rs \
  crates/fips-lr2021/tests/bridge_consumer_adapter.rs \
  > "$patch_out"

[ -s "$patch_out" ] || { echo "gen-patch0002: generated empty patch" >&2; exit 1; }

# Sanity: the patch must create the two new bridge-core files and the adapter test.
grep -q '^diff --git a/crates/bridge-core/src/lib.rs' "$patch_out" \
  || { echo "gen-patch0002: patch lacks bridge-core/src/lib.rs" >&2; exit 1; }
grep -q '^diff --git a/crates/fips-lr2021/tests/bridge_consumer_adapter.rs' "$patch_out" \
  || { echo "gen-pstat0002: patch lacks adapter test" >&2; exit 1; }

echo "gen-patch0002: wrote $patch_out ($(wc -l < "$patch_out") lines)"
