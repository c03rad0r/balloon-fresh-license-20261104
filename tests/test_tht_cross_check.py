#!/usr/bin/python3
"""Cross-check: the stdlib gate and the pcbnew gate must reach the SAME verdicts.

WHY THIS EXISTS
    ``tracker/hardware/tht_access.py`` (stdlib text parsing, no KiCad) and
    ``scripts/tht_solder_access.py`` (pcbnew) are two INDEPENDENT implementations
    of the same question. Either can be wrong in a way its own tests miss - the
    stdlib one already was: it collapsed a round Fab body to the 0.1 mm line
    between a circle's centre and its rim, so a pad buried under a supercap read as
    clear, and a real defect (C_CAP2 pad 2, under D_BP3) went unreported.

    Agreement between two implementations built from different primitives is the
    strongest evidence available here, and a disagreement is a bug in one of them
    with no way to tell which - so it fails the suite rather than being resolved by
    preference.

SKIPPED WITHOUT pcbnew
    Only this cross-check needs KiCad. The stdlib gate never does, so the gate
    itself still runs in CI; the skip here is honest and narrow.
"""
import os
import sys

import pytest

pcbnew = pytest.importorskip("pcbnew", reason="cross-check needs KiCad bindings")

REPO = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
sys.path.insert(0, os.path.join(REPO, "scripts"))
sys.path.insert(0, os.path.join(REPO, "tracker", "hardware"))

import tht_access as stdlib_gate          # noqa: E402
import tht_solder_access as pcbnew_gate   # noqa: E402

BOARDS = [
    "tracker/hardware/hub_board_v11_stage1.kicad_pcb",
    "docs/analysis/chip-level-42x46-landfix/hub_chip_level_42x46_full.kicad_pcb",
    "docs/analysis/chip-level-42x38-landfix/hub_chip_level_42x38_full.kicad_pcb",
    "docs/analysis/chip-level-42x38-landfix/hub_chip_level_42x38_landfixed.kicad_pcb",
]


def stdlib_impossible(path):
    _pads, imp, _tight = stdlib_gate.audit(stdlib_gate.parse_board(path))
    return sorted({(ref, str(num)) for ref, num, _by, _kind in imp})


def pcbnew_impossible(path):
    board = pcbnew.LoadBoard(path)
    found = pcbnew_gate.audit_board(board)
    return sorted({(f["ref"], str(f["pad"]))
                   for f in found if f["verdict"] == "IMPOSSIBLE"})


@pytest.mark.parametrize("rel", BOARDS)
def test_gates_agree_on_impossible_pads(rel):
    path = os.path.join(REPO, rel)
    if not os.path.isfile(path):
        pytest.skip("board not present: %s" % rel)
    a, b = stdlib_impossible(path), pcbnew_impossible(path)
    assert a == b, (
        "the two THT gates disagree on %s\n"
        "  stdlib only : %s\n  pcbnew only : %s\n"
        "Both implement the same rule; a disagreement is a defect in one of them."
        % (rel, sorted(set(a) - set(b)), sorted(set(b) - set(a))))


def test_cross_check_can_disagree():
    """Prove the comparison is not vacuously true.

    Feed the comparison a board set where the two must differ - the stdlib gate on
    a board it reads, versus the pcbnew gate given a board with the covering part
    removed in memory. If this comparison returned "equal" for everything, the
    agreement test above would be worthless.
    """
    path = os.path.join(
        REPO, "docs/analysis/chip-level-42x38-landfix/hub_chip_level_42x38_full.kicad_pcb")
    if not os.path.isfile(path):
        pytest.skip("board not present")

    real = stdlib_impossible(path)
    assert real, "the RED board must report at least one impossible pad"

    board = pcbnew.LoadBoard(path)
    # MOVE the part that covers C_CAP1's pads on the front, do not REMOVE it.
    # Measured: after board.Remove() this build iterates DEAD SWIG proxies
    # ("'SwigPyObject' object has no attribute 'GetReference'"), because the
    # removed C++ object's wrapper outlives it. Moving is non-destructive and
    # keeps the collection valid.
    for fp in board.GetFootprints():
        if str(fp.GetReference()) == "U3":
            fp.SetPosition(pcbnew.VECTOR2I(pcbnew.FromMM(200), pcbnew.FromMM(200)))
    mutated = sorted({(f["ref"], str(f["pad"]))
                      for f in pcbnew_gate.audit_board(board)
                      if f["verdict"] == "IMPOSSIBLE"})
    assert mutated != real, (
        "removing the covering part did not change the verdict - the audit is not "
        "measuring coverage at all")
