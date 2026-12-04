#!/usr/bin/env bash
# Verify the vendored bridge-core source in the FIPS fork tree matches the
# canonical balloon-fresh copy. Run from the balloon-fresh repository root
# (or any worktree of it) after bootstrap-fips.sh.
#
# Comparison rules (the ONLY tolerated differences, documented in
# docs/BRIDGE-CORE-CONSUMER-2026-12-04.md and enforced here):
#   src/lib.rs  — byte-identical, no exceptions.
#   Cargo.toml  — the vendored copy carries a [lib] section and drops the
#                 canonical crate's own [workspace] section (the vendored
#                 crate is a workspace MEMBER, not its own workspace).
#                 Both are normalized away, then compared.
#
# Exits 0 with "bridge-core parity: OK" when equal; exits 1 naming the
# mismatching file otherwise. No network access.
set -euo pipefail

here="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
fipsroot="$(cd "$here/.." && pwd)"                 # reference/fips-lr2021 (fork root)
bfroot="$(cd "$here/../../.." && pwd)"            # balloon-fresh worktree root
fips="${FIPS_DIR:-$fipsroot/build/fips}"
pin="$fipsroot/fips/fips-pin.txt"

fail=0
for rel in src/lib.rs Cargo.toml; do
  canonical="$bfroot/libraries/bridge-core/$rel"
  vendored="$fips/crates/bridge-core/$rel"
  if [ ! -f "$canonical" ]; then
    echo "check-bridge-core-parity: missing canonical $canonical" >&2
    fail=1
    continue
  fi
  if [ ! -f "$vendored" ]; then
    echo "check-bridge-core-parity: missing vendored $vendored" >&2
    fail=1
    continue
  fi
  # src/lib.rs must stay byte-identical.
  if [ "$rel" = "src/lib.rs" ]; then
    if ! cmp -s "$canonical" "$vendored"; then
      echo "check-bridge-core-parity: $rel differs:" >&2
      diff -u "$canonical" "$vendored" | head -20 >&2 || true
      fail=1
    fi
    continue
  fi
  # Cargo.toml: strip the documented transformation lines, then compare.
  # Vendored-only lines : [lib], its two keys (name/path), and its blank line.
  # Canonical-only lines: [workspace], and its blank line.
  # grep -v removes matching lines; the shared blank lines between [package]
  # and the next section are removed from BOTH sides by the blank-line rule,
  # so only content decides. Section markers are anchored to avoid matching
  # e.g. a [workspace.dependencies] block.
  if ! diff -q <(grep -v -e '^\[lib\]$' -e '^name = "bridge_core"$' -e '^path = "src/lib.rs"$' \
                     -e '^\[workspace\]$' -e '^$' "$vendored") \
               <(grep -v -e '^\[workspace\]$' -e '^$' "$canonical") >/dev/null; then
    echo "check-bridge-core-parity: $rel differs (beyond the documented vendored [lib]/[workspace] sections)" >&2
    diff -u <(grep -v -e '^\[lib\]$' -e '^name = "bridge_core"$' -e '^path = "src/lib.rs"$' \
                  -e '^\[workspace\]$' -e '^$' "$vendored") \
            <(grep -v -e '^\[workspace\]$' -e '^$' "$canonical") | head -20 >&2 || true
    fail=1
  fi
done

if [ "$fail" -ne 0 ]; then
  exit 1
fi
echo "bridge-core parity: OK (vendored == canonical, pin $(awk '/^fork_commit:/{print $2}' "$pin"))"
