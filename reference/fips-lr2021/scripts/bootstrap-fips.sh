#!/usr/bin/env bash
# Bootstrap the pinned FIPS fork checkout: clone, check out the pinned
# commit, and apply the tracked integration patch (0002-bridge-core-consumer)
# unless it is already applied.
#
# Safety contract (tests/test_bootstrap_fips.py enforces this):
#   - never resets, force-checks-out, or cleans the destination tree;
#   - "already applied" is detected by reverse-apply check (which sees
#     working-tree files, including the patch-created UNTRACKED files);
#   - a tree that neither takes the patch nor already carries it (conflicting
#     local edits, wrong pin) is REFUSED with the git apply cause printed,
#     and every file in it is left exactly as it was.
#
# Environment overrides (used by the test suite, no network needed):
#   FIPS_DIR  checkout location (default: <reference>/build/fips)
#   FIPS_PIN  pin file          (default: <reference>/fips/fips-pin.txt)
set -euo pipefail

here="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
root="$(cd "$here/.." && pwd)"
pin="${FIPS_PIN:-$root/fips/fips-pin.txt}"
dest="${FIPS_DIR:-$root/build/fips}"
patch="$root/fips/patches/0002-bridge-core-consumer.patch"

fork="$(awk '/^fork:/{print $2}' "$pin")"
commit="$(awk '/^fork_commit:/{print $2}' "$pin")"
branch="$(awk '/^branch:/{print $2}' "$pin")"

if [ -z "${fork:-}" ] || [ -z "${commit:-}" ]; then
  echo "bootstrap-fips: cannot read fork/commit from $pin" >&2
  exit 1
fi

mkdir -p "$(dirname "$dest")"
if [ ! -d "$dest/.git" ]; then
  git clone "$fork" "$dest"
fi

cd "$dest"
# Best-effort refresh: offline hosts keep working from local refs; the
# exact-pin checkout below is what guarantees the content, not the fetch.
git fetch origin "$branch" --tags \
  || echo "bootstrap-fips: fetch of $branch failed (offline?); using local refs" >&2
# Never forced: if local edits block the move, git itself refuses and the
# tree is preserved — which is exactly the contract above.
git checkout "$commit"

if [ ! -f "$patch" ]; then
  echo "bootstrap-fips: missing integration patch $patch" >&2
  exit 1
fi

if git apply --check --reverse "$patch" 2>/dev/null; then
  echo "bootstrap-fips: patch already applied (reverse-apply check passed,"
  echo "  including the patch-created untracked files); tree left untouched"
  echo "FIPS_DIR=$dest"
  echo "fork=$fork branch=$branch commit=$commit"
  exit 0
fi

if git apply --check "$patch" 2>/dev/null; then
  git apply "$patch"
  echo "bootstrap-fips: applied $(basename "$patch")"
else
  echo "bootstrap-fips: REFUSING to apply $(basename "$patch") to $dest" >&2
  echo "  HEAD is $(git rev-parse HEAD) (pin expects $commit);" >&2
  echo "  the tree neither takes the patch (forward check failed) nor already" >&2
  echo "  carries it (reverse check failed): conflicting local edit or wrong" >&2
  echo "  pin. NOTHING was reset, force-checked-out or cleaned. Cause:" >&2
  git apply --check "$patch" >&2 || true
  exit 1
fi

echo "FIPS_DIR=$dest"
echo "fork=$fork branch=$branch commit=$commit"
