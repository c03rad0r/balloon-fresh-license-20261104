#!/usr/bin/python3
"""Fail-closed RF gate over the staged tree, independent of legacy board gates."""
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import xml.etree.ElementTree as ET

PYTHON = "/usr/bin/python3"
VALIDATOR = "tracker/hardware/rf_handoff.py"
REGRESSION = "tests/test_adr137_rf_enforcement.py"
POLICY = {
    VALIDATOR, REGRESSION, "tracker/hardware/check_adr137_no_board_rf.py",
    "tracker/hardware/rf_port_gate.py", "tracker/hardware/rf_port_baseline.json",
    "tests/test_adr137_no_board_rf.py", "tests/test_rf_port_gate.py",
    "docs/analysis/rf_gate_controls.py",
    "docs/adr/137-no-rf-on-hub-antenna-at-module.md",
    ".github/workflows/ci-host-tests.yml", ".githooks/pre-commit",
    "scripts/git-hooks/pre-commit-rf.py",
    "scripts/git-hooks/pre-commit-board-gates.py",
}


def git_paths(*args):
    return {os.fsdecode(p) for p in subprocess.check_output(
        ["git", *args]).split(b"\0") if p}


def main():
    root = os.fsdecode(subprocess.check_output(
        ["git", "rev-parse", "--show-toplevel"])).rstrip("\n")
    os.chdir(root)
    # Disable rename detection so both old and new allowance paths are considered.
    changed = git_paths("diff", "--cached", "--name-only", "--no-renames", "-z")
    indexed = git_paths("ls-files", "-z")
    boards = {p for p in changed & indexed if p.endswith(".kicad_pcb")}
    for name in changed:
        path = Path(name)
        if path.name == ".adr137-allow":
            boards.update(p for p in indexed if p.endswith(".kicad_pcb")
                          and Path(p).parent == path.parent)
        elif name.endswith(".adr137-allow"):
            board = name[:-len(".adr137-allow")] + ".kicad_pcb"
            if board in indexed:
                boards.add(board)
    policy_changed = bool(changed & POLICY)
    if not boards and not policy_changed:
        return 0
    # TMPDIR is explicit: never silently spill a repository into /tmp.
    tmpdir = os.environ.get("TMPDIR")
    if not tmpdir:
        raise RuntimeError("TMPDIR is required for the staged RF snapshot")
    with tempfile.TemporaryDirectory(prefix="rf-index-", dir=tmpdir) as td:
        snapshot = Path(td) / "tree"
        snapshot.mkdir()
        subprocess.run(["git", "checkout-index", "--all", f"--prefix={snapshot}/"],
                       check=True)
        if not (snapshot / VALIDATOR).is_file():
            raise RuntimeError("staged RF validator missing")
        env = dict(os.environ, TMPDIR=td)
        env.pop("PYTHONPATH", None)
        env.pop("PYTEST_ADDOPTS", None)
        env["PYTEST_DISABLE_PLUGIN_AUTOLOAD"] = "1"
        subprocess.run([PYTHON, "-c", "import pcbnew"], cwd=snapshot, env=env,
                       check=True)
        if policy_changed:
            if not (snapshot / REGRESSION).is_file():
                raise RuntimeError("staged RF regression suite missing")
            report = Path(td) / "controls.xml"
            subprocess.run([PYTHON, "-m", "pytest", REGRESSION, "-q", "--tb=short",
                            "--junitxml=" + str(report)], cwd=snapshot, env=env,
                           check=True)
            tree = ET.parse(report)
            if len(tree.findall(".//testcase")) < 9 or tree.findall(".//skipped"):
                raise RuntimeError("RF regression controls missing or skipped")
        for board in sorted(boards):
            print(f"rf-hook: staged RF handoff -- {board}", flush=True)
            subprocess.run([PYTHON, str(snapshot / VALIDATOR),
                            str(snapshot / board)], cwd=snapshot, env=env, check=True)
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (OSError, RuntimeError, subprocess.SubprocessError, ET.ParseError) as exc:
        print(f"rf-hook: REFUSED -- {exc}", file=sys.stderr)
        sys.exit(1)
