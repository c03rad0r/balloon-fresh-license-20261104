#!/usr/bin/python3
"""Gate: a through-hole part must be solderable on the face its joints are on.

A radial through-hole part has the body on one face and its solder joints on the
OTHER, so what decides buildability is not the part's own courtyard but what
occupies the far face at each pad. No KiCad rule expresses that, and
courtyards_overlap cannot: it is per-face, so a front part and a back part are
never compared.

Measured on this project 2026-11-29: on the 42x38 candidate board both C_CAP1
pads sat entirely inside the body of U3 (MAX-M10S) on the front, and C_CAP2's pads
under D_BP3 -- while DRC reported zero courtyard overlaps. The board was
unbuildable and every gate passed it.

Both directions are asserted, because a gate that cannot fail is not a gate:
  RED   the 42x38 candidate board  -> must report IMPOSSIBLE and exit 1
  GREEN the 42x46 board            -> must report no IMPOSSIBLE and exit 0

The gate itself has no pcbnew dependency (it parses S-expression text), so it
cannot be skipped for a missing binding. Where pcbnew IS available, one test
cross-checks that the text parse reproduces KiCad's own pad coordinates - a
hand-written parser that disagrees with KiCad is worse than useless.
"""
import os
import subprocess
import sys

REPO = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
assert os.path.isdir(os.path.join(REPO, "tracker", "hardware")), \
    "REPO anchored wrong: %s has no tracker/hardware" % REPO

GATE = os.path.join(REPO, "tracker", "hardware", "tht_access.py")
assert os.path.isfile(GATE), "gate missing: %s" % GATE

RED_BOARD = os.path.join(REPO, "docs", "analysis", "chip-level-42x38-landfix",
                         "hub_chip_level_42x38_full.kicad_pcb")
GREEN_BOARD = os.path.join(REPO, "docs", "analysis", "chip-level-42x46-landfix",
                           "hub_chip_level_42x46_full.kicad_pcb")


def run(board):
    r = subprocess.run([sys.executable, GATE, board],
                       capture_output=True, text=True)
    return r.returncode, r.stdout + r.stderr


def test_gate_file_exists():
    assert os.path.isfile(GATE)
    assert os.path.isfile(RED_BOARD), "the RED control board is missing"
    assert os.path.isfile(GREEN_BOARD), "the GREEN control board is missing"


def test_red_control_reports_impossible():
    """The known-defective board must be caught. This is the whole point."""
    rc, out = run(RED_BOARD)
    assert rc == 1, "expected exit 1 (fail) on the 42x38 board, got %d\n%s" % (rc, out)
    assert "IMPOSSIBLE" in out, "did not report IMPOSSIBLE:\n%s" % out
    assert "RESULT: FAIL" in out, "did not report FAIL:\n%s" % out
    # the exact defect that motivated the gate
    assert "C_CAP1" in out and "U3" in out, \
        "the C_CAP1/U3 defect specifically must be reported:\n%s" % out


def test_green_control_passes():
    """The fixed board must pass, or the gate is useless in the other direction."""
    rc, out = run(GREEN_BOARD)
    assert rc == 0, "expected exit 0 on the 42x46 board, got %d\n%s" % (rc, out)
    assert "RESULT: PASS" in out, "did not report PASS:\n%s" % out
    assert "IMPOSSIBLE" not in out, "false positive on a clean board:\n%s" % out


def test_mounting_holes_are_not_counted():
    """np_thru_hole pads are drilled, not soldered; they must not be audited.

    Counting them produced false IMPOSSIBLE verdicts against U2 and J1 for the
    string/tether holes. Noise in a gate teaches people to ignore the gate.
    """
    rc, out = run(GREEN_BOARD)
    for hole_ref in ("H1", "H2", "H3", "H4", "HW1", "HW2", "HW3", "HW4"):
        line = [ln for ln in out.splitlines() if hole_ref in ln and "IMPOSSIBLE" in ln]
        assert not line, "mounting hole counted as a solder joint:\n%s" % out


def test_refuses_on_unparseable_input():
    """'I could not read it' must be REFUSED (2), never a pass and never a FAIL."""
    r = subprocess.run([sys.executable, GATE, __file__], capture_output=True, text=True)
    assert r.returncode == 2, "expected exit 2 (refused), got %d" % r.returncode
    assert "REFUSED" in (r.stdout + r.stderr)


def test_text_parse_matches_kicad():
    """Where pcbnew exists, the stdlib parse must reproduce KiCad's pad positions.

    Skipped ONLY when pcbnew is genuinely absent. The skip is safe because the
    gate itself does not need pcbnew - so the gate still runs in CI; it is only
    this cross-check that cannot.
    """
    try:
        import pcbnew
    except ImportError:
        import pytest
        pytest.skip("pcbnew absent: cross-check only (the gate itself does not need it)")

    sys.path.insert(0, os.path.join(REPO, "tracker", "hardware"))
    import tht_access as G

    for board in (GREEN_BOARD, RED_BOARD):
        b = pcbnew.LoadBoard(board)
        mine = {fp.ref: fp for fp in G.parse_board(board)}
        assert set(mine) == {str(f.GetReference()) for f in b.GetFootprints()}, \
            "footprint sets differ on %s" % os.path.basename(board)

        for fp in b.GetFootprints():
            ref = str(fp.GetReference())
            kicad = sorted(
                (round(pcbnew.ToMM(p.GetPosition().x), 2),
                 round(pcbnew.ToMM(p.GetPosition().y), 2))
                for p in fp.Pads())
            gate = sorted((round(x, 2), round(y, 2))
                          for x, y in (mine[ref].to_abs(p[2], p[3])
                                       for p in mine[ref].pads))
            # 0.02 mm tolerance: KiCad stores integer nanometres, the file stores
            # tenth-microns, so a value at x.xx5 can round either way.
            assert len(kicad) == len(gate), "%s pad count: %d vs %d" % (
                ref, len(kicad), len(gate))
            for (kx, ky), (gx, gy) in zip(kicad, gate):
                assert abs(kx - gx) <= 0.02 and abs(ky - gy) <= 0.02, \
                    "%s pad mismatch: kicad (%.3f,%.3f) gate (%.3f,%.3f)" % (
                        ref, kx, ky, gx, gy)
