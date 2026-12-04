#!/usr/bin/env python3
"""Tests for reference/fips-lr2021/scripts/bootstrap-fips.sh and
scripts/check-bridge-core-parity.sh.

Enforced behaviour (task brief, 2026-12-04):

  bootstrap-fips.sh
    T1  fresh pinned checkout: clones from a LOCAL fixture remote, checks out
        the pinned commit, and APPLIES patch 0002 (vendored files exist
        afterwards, lib.rs byte-identical to canonical).
    T2  rerun idempotence: on an already-patched tree, bootstrap exits 0,
        reports "already applied", and CHANGES NOTHING (full mtime/size
        snapshot before/after must be equal, including untracked files).
    T3  wrong-pin refusal: a pin naming an unknown commit makes bootstrap
        exit non-zero BEFORE any patch is applied; the tree is preserved.
    T4  dirty conflicting tree preservation: a tree with a conflicting local
        edit (patch inapplicable) + an untracked user file is REFUSED
        (non-zero, cause printed) and NOTHING is reset/cleaned/overwritten —
        byte-identical snapshot before/after.
    T5  already-applied detection must see the patch-created UNTRACKED files
        (covered behaviourally by T2; asserted structurally after T1).

  check-bridge-core-parity.sh
    T6  parity against a bootstrap-produced patched checkout passes,
        covering the Cargo.toml [workspace]->[lib] normalization.
    T7  parity catches vendored lib.rs drift (must fail; byte-identity of
        lib.rs is non-negotiable — only the manifest transformation is allowed).

Fixtures live under pytest tmp_path (TMPDIR => Hermes scratch on this host,
never system /tmp). The fork "remote" is a local bare repo copied from the
existing pinned checkout's .git — fully offline, real checkout never touched.
"""

import os
import shutil
import subprocess
from pathlib import Path

import pytest

BF_ROOT = Path(__file__).resolve().parents[1]          # balloon-fresh worktree root
REF = BF_ROOT / "reference" / "fips-lr2021"
SCRIPTS = REF / "scripts"
PATCH = REF / "fips" / "patches" / "0002-bridge-core-consumer.patch"
SKIP_MESSAGE = "bootstrap fixtures need the fips fork checkout at reference/fips-lr2021/build/fips"


def _run(cmd, **kw):
    """Run a command; return CompletedProcess (never raises)."""
    return subprocess.run(cmd, capture_output=True, text=True, **kw)


def _nested_git_status(fips_dir: Path) -> str:
    # -uall: list untracked FILES, not collapsed directories
    r = _run(["git", "-C", str(fips_dir), "status", "--porcelain", "-uall"])
    if r.returncode != 0:
        return f"GIT-ERROR: {r.stderr}"
    return r.stdout


def _tree_snapshot(fips_dir: Path) -> dict:
    """mtime+size of every worktree file (excluding .git) — change detector."""
    snap = {}
    for path in sorted(fips_dir.rglob("*")):
        rel = str(path.relative_to(fips_dir))
        if rel == ".git" or rel.startswith(".git/"):
            continue
        if path.is_symlink():
            snap[rel] = ("symlink", os.readlink(path))
        elif path.is_file():
            st = path.stat()
            snap[rel] = (st.st_mtime_ns, st.st_size)
        else:
            snap[rel] = ("dir",)
    return snap


def _make_remote_and_pin(tmp_path: Path, pin_commit: "str | None" = None):
    """Build a local bare 'fork remote' from the existing pinned checkout's
    .git (full object copy — carries the pin commit and all refs), plus a
    pin file pointing at it. The real checkout is read-only here.
    Returns (bare_path, pin_file_path)."""
    src = REF / "build" / "fips"
    if not (src / ".git").is_dir():
        pytest.skip(SKIP_MESSAGE)
    if pin_commit is None:
        pin_commit = _run(["git", "-C", str(src), "rev-parse", "HEAD"]).stdout.strip()
    assert len(pin_commit) == 40, f"bad pin commit from fixture source: {pin_commit!r}"

    bare = tmp_path / "fips-bare.git"
    shutil.copytree(src / ".git", bare)
    _run(["git", "--git-dir", str(bare), "config", "core.bare", "true"])
    _run(["git", "--git-dir", str(bare), "branch", "-f", "balloon-lr2021", pin_commit])
    _run(["git", "--git-dir", str(bare), "symbolic-ref", "HEAD", "refs/heads/balloon-lr2021"])
    _run(["git", "--git-dir", str(bare), "remote", "remove", "origin"])  # never talk to GitHub

    pin_file = tmp_path / "fips-pin.txt"
    pin_file.write_text(
        f"fork:          {bare}\n"
        "branch:        balloon-lr2021\n"
        "upstream_base: 2ba790b2213386a7e6110d77ef5f6a10f8f564f6\n"
        f"fork_commit:   {pin_commit}\n"
        "event_tag:     not moved; current work remains on balloon-lr2021\n"
        "last_sync:     2026-11-10T16:31:46Z\n"
        "sync_script:   scripts/sync-fips-fork.sh\n"
    )
    return bare, pin_file


def _bootstrap_env(pin_file: Path, fips_dir: Path) -> dict:
    env = dict(os.environ)
    env.update({
        "FIPS_DIR": str(fips_dir),
        "FIPS_PIN": str(pin_file),
        "GIT_CONFIG_GLOBAL": "/dev/null",
        "GIT_CONFIG_SYSTEM": "/dev/null",
    })
    return env


# ---------------------------------------------------------------- bootstrap

def test_t1_fresh_checkout_applies_patch(tmp_path):
    bare, pin_file = _make_remote_and_pin(tmp_path)
    fips_dir = tmp_path / "fips"

    r = _run(["bash", str(SCRIPTS / "bootstrap-fips.sh")], env=_bootstrap_env(pin_file, fips_dir))

    assert r.returncode == 0, f"bootstrap failed:\n{r.stdout}\n{r.stderr}"
    assert "applied 0002-bridge-core-consumer.patch" in r.stdout, r.stdout
    vendored = fips_dir / "crates" / "bridge-core" / "src" / "lib.rs"
    assert vendored.is_file(), "vendored lib.rs missing after bootstrap"
    # vendored lib.rs must be byte-identical to the canonical balloon-fresh copy
    canonical = (BF_ROOT / "libraries" / "bridge-core" / "src" / "lib.rs").read_bytes()
    assert vendored.read_bytes() == canonical
    # adapter test file created by the patch
    assert (fips_dir / "crates" / "fips-lr2021" / "tests" / "bridge_consumer_adapter.rs").is_file()
    # HEAD is the pin
    head = _run(["git", "-C", str(fips_dir), "rev-parse", "HEAD"]).stdout.strip()
    assert head == pin_file.read_text().split("fork_commit:")[1].split()[0]
    # T5 (structural): the patch-created files are untracked-but-present —
    # reverse-apply detection must nevertheless see them (T2 proves it does).
    assert "crates/bridge-core/src/lib.rs" in _nested_git_status(fips_dir)


def test_t2_rerun_idempotent_no_touch(tmp_path):
    bare, pin_file = _make_remote_and_pin(tmp_path)
    fips_dir = tmp_path / "fips"

    r1 = _run(["bash", str(SCRIPTS / "bootstrap-fips.sh")], env=_bootstrap_env(pin_file, fips_dir))
    assert r1.returncode == 0, f"{r1.stdout}\n{r1.stderr}"
    snap_before = _tree_snapshot(fips_dir)

    r2 = _run(["bash", str(SCRIPTS / "bootstrap-fips.sh")], env=_bootstrap_env(pin_file, fips_dir))
    assert r2.returncode == 0, f"{r2.stdout}\n{r2.stderr}"
    assert "already applied" in r2.stdout, r2.stdout
    assert "applied 0002" not in r2.stdout, r2.stdout
    assert _tree_snapshot(fips_dir) == snap_before, "bootstrap rerun modified the patched tree"


def test_t3_wrong_pin_refused_before_apply(tmp_path):
    bare, pin_file = _make_remote_and_pin(tmp_path)
    fips_dir = tmp_path / "fips"

    r1 = _run(["bash", str(SCRIPTS / "bootstrap-fips.sh")], env=_bootstrap_env(pin_file, fips_dir))
    assert r1.returncode == 0, f"{r1.stdout}\n{r1.stderr}"
    # back to clean-at-pin
    _run(["git", "-C", str(fips_dir), "apply", "-R", str(PATCH)])
    status_clean = _nested_git_status(fips_dir)
    assert "bridge" not in status_clean, f"reverse-apply left residue:\n{status_clean}"

    bad_pin = tmp_path / "bad-pin.txt"
    good = pin_file.read_text().split("fork_commit:")[1].split()[0]
    bad_pin.write_text(pin_file.read_text().replace(good, "0" * 40))

    r2 = _run(["bash", str(SCRIPTS / "bootstrap-fips.sh")], env=_bootstrap_env(bad_pin, fips_dir))
    assert r2.returncode != 0, f"bootstrap accepted an unknown commit:\n{r2.stdout}"
    assert _nested_git_status(fips_dir) == status_clean, "tree changed on wrong-pin refusal"
    assert not (fips_dir / "crates" / "bridge-core").exists(), "patch applied despite wrong pin"


def test_t4_conflicting_tree_preserved_not_wiped(tmp_path):
    bare, pin_file = _make_remote_and_pin(tmp_path)
    fips_dir = tmp_path / "fips"

    r1 = _run(["bash", str(SCRIPTS / "bootstrap-fips.sh")], env=_bootstrap_env(pin_file, fips_dir))
    assert r1.returncode == 0, f"{r1.stdout}\n{r1.stderr}"
    _run(["git", "-C", str(fips_dir), "apply", "-R", str(PATCH)])  # back to pin
    # conflicting local edit on a line the patch also touches
    root_cargo = fips_dir / "Cargo.toml"
    original = root_cargo.read_text()
    marker = 'members = [".", "core", "crates/fips-lr2021"]'
    assert marker in original, "fixture: patch context line moved — update test"
    root_cargo.write_text(original.replace(marker, marker[:-1] + ', "CONFLICT"]'))
    user_file = fips_dir / "USER_NOTES.txt"
    user_file.write_text("user data that must never be wiped\n")
    snap_before = _tree_snapshot(fips_dir)

    r2 = _run(["bash", str(SCRIPTS / "bootstrap-fips.sh")], env=_bootstrap_env(pin_file, fips_dir))
    assert r2.returncode != 0, f"bootstrap proceeded on a conflicting tree:\n{r2.stdout}\n{r2.stderr}"
    assert "REFUSING" in r2.stderr, r2.stderr
    # user edits and untracked file survive byte-exact; nothing reset/cleaned
    assert user_file.read_text() == "user data that must never be wiped\n"
    assert "CONFLICT" in root_cargo.read_text(), "user's conflicting edit was overwritten"
    assert _tree_snapshot(fips_dir) == snap_before, \
        "bootstrap touched the conflicting tree (reset/clean/forced checkout must never run)"


# ---------------------------------------------------------------- parity

def _parity_env(fips_dir: Path) -> dict:
    env = dict(os.environ)
    env["FIPS_DIR"] = str(fips_dir)
    return env


def test_t6_parity_passes_on_patched_tree(tmp_path):
    bare, pin_file = _make_remote_and_pin(tmp_path)
    fips_dir = tmp_path / "fips"
    r = _run(["bash", str(SCRIPTS / "bootstrap-fips.sh")], env=_bootstrap_env(pin_file, fips_dir))
    assert r.returncode == 0, f"{r.stdout}\n{r.stderr}"

    r = _run(["bash", str(SCRIPTS / "check-bridge-core-parity.sh")], env=_parity_env(fips_dir))
    assert r.returncode == 0, f"parity failed on a bootstrap-produced tree:\n{r.stdout}\n{r.stderr}"
    assert "bridge-core parity: OK" in r.stdout, r.stdout


def test_t7_parity_catches_vendored_librs_drift(tmp_path):
    bare, pin_file = _make_remote_and_pin(tmp_path)
    fips_dir = tmp_path / "fips"
    r = _run(["bash", str(SCRIPTS / "bootstrap-fips.sh")], env=_bootstrap_env(pin_file, fips_dir))
    assert r.returncode == 0, f"{r.stdout}\n{r.stderr}"

    vendored = fips_dir / "crates" / "bridge-core" / "src" / "lib.rs"
    vendored.write_text(vendored.read_text() + "\n// DRIFT\n")

    r = _run(["bash", str(SCRIPTS / "check-bridge-core-parity.sh")], env=_parity_env(fips_dir))
    assert r.returncode != 0, "parity passed despite vendored lib.rs drift"
    assert "src/lib.rs" in (r.stdout + r.stderr), r.stdout + r.stderr
