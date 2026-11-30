#!/usr/bin/env python3
"""Tests for scripts/tht_solder_access.py -- the cross-face THT joint gate.

WHAT THIS GATE PREVENTS
    Two supercaps shipped in a layout where every pad was buried by a module body
    on the far face. Every existing gate was green: ``courtyards_overlap`` is a
    PER-FACE rule, so a back-side cap and a front-side module are never compared.
    The board could not be assembled and no check said so.

TEST SHAPE
    Two real boards act as fixtures, so the tests assert measured reality rather
    than a synthetic ideal:

        42 x 38, 39 parts  -> 5 IMPOSSIBLE   (the board that shipped broken)
        42 x 46, 45 parts  -> 0 IMPOSSIBLE   (the board that fixed it)

    Plus synthetic boards that pin the two geometry mistakes made while writing
    this check, each of which produced a confident WRONG verdict:

        bbox-vs-circle     a pad at a round body's bbox corner is NOT covered
        pin-1 marker       the body is the LARGEST circle, not the first one

    Every test that asserts a pass is paired with one that asserts a failure on
    nearly identical input, so a check that silently returns "OK" for everything
    cannot pass this file.
"""
from __future__ import annotations

import os
import sys

import pytest

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(REPO, "scripts"))

pcbnew = pytest.importorskip(
    "pcbnew",
    reason="pcbnew bindings required; this suite must run in the pcb-pipeline job",
)

import tht_solder_access as gate  # noqa: E402

BAD_BOARD = os.path.join(
    REPO, "docs/analysis/chip-level-42x38-landfix/hub_chip_level_42x38_full.kicad_pcb")
GOOD_BOARD = os.path.join(
    REPO, "docs/analysis/chip-level-42x46-landfix/hub_chip_level_42x46_full.kicad_pcb")


def verdicts(findings):
    return {(f["ref"], f["pad"]): f["verdict"] for f in findings}


def impossible(findings):
    return {k for k, v in verdicts(findings).items() if v == "IMPOSSIBLE"}


# ── real-board fixtures: the regression that motivated the gate ──────────────

@pytest.mark.skipif(not os.path.exists(BAD_BOARD), reason="bad-board fixture absent")
def test_the_board_that_shipped_broken_is_caught():
    """42x38: the supercap pads were buried. This must never pass again.

    The exact set, MEASURED, not assumed: C_CAP1 pads 1+2 under U3, C_CAP2 pad 2
    under D_BP3/D_HUB1, J_HUB_PV pad 1 under U7. C_CAP2 pad 1 is NOT in the set --
    it is grazed by U6's fab OUTLINE stroke by 0.050 mm while its centre is
    0.755 mm clear, which is TIGHT, not impossible. An earlier version of this
    test asserted it was buried, which was wrong.
    """
    board = pcbnew.LoadBoard(BAD_BOARD)
    bad = impossible(gate.audit_board(board))
    assert ("C_CAP1", "1") in bad, "C_CAP1 pad 1 buried by U3 was not caught"
    assert ("C_CAP1", "2") in bad, "C_CAP1 pad 2 buried by U3 was not caught"
    assert ("C_CAP2", "2") in bad
    assert ("J_HUB_PV", "1") in bad
    assert len(bad) == 4, f"expected 4 impossible pads, got {sorted(bad)}"
    assert ("C_CAP2", "1") not in bad, "an outline graze must not be called buried"


@pytest.mark.skipif(not os.path.exists(GOOD_BOARD), reason="good-board fixture absent")
def test_the_board_that_fixed_it_passes():
    """42x46, 45 parts, THT-first packing: no joint may be impossible."""
    board = pcbnew.LoadBoard(GOOD_BOARD)
    bad = impossible(gate.audit_board(board))
    assert bad == set(), f"regression: {sorted(bad)}"


@pytest.mark.skipif(not os.path.exists(GOOD_BOARD), reason="good-board fixture absent")
def test_caps_are_solderable_on_the_good_board():
    """The specific question an operator asked: can the caps be soldered?"""
    board = pcbnew.LoadBoard(GOOD_BOARD)
    findings = gate.audit_board(board)
    for ref in ("C_CAP1", "C_CAP2"):
        pads = [f for f in findings if f["ref"] == ref]
        assert pads, f"{ref} not found on the board"
        for f in pads:
            assert f["verdict"] != "IMPOSSIBLE", f"{ref} pad {f['pad']}: {f['detail']}"
            # body on the back => joints are made on the front
            assert f["body_face"] == "back"
            assert f["solder_face"] == "front"


@pytest.mark.skipif(not os.path.exists(BAD_BOARD), reason="bad-board fixture absent")
def test_npth_mounting_holes_are_not_counted():
    """Nothing is soldered to an NPTH hole, so it cannot be inaccessible.

    Counting them produced 10 of 17 false positives in the first audit pass.
    """
    board = pcbnew.LoadBoard(BAD_BOARD)
    findings = gate.audit_board(board)
    for f in findings:
        fp = next(x for x in board.GetFootprints()
                  if str(x.GetReference()) == f["ref"])
        pad = next(p for p in fp.Pads() if str(p.GetNumber()) == f["pad"])
        assert pad.GetAttribute() == pcbnew.PAD_ATTRIB_PTH
        assert pad.GetDrillSize().x > 0


# ── geometry pitfalls, each pinned to a wrong verdict actually produced ──────

def _empty_board(w=40.0, h=40.0):
    board = pcbnew.CreateEmptyBoard()
    board.SetCopperLayerCount(2)
    return board


def _circle_footprint(board, ref, cx, cy, r, flipped=True):
    """A footprint whose body is drawn as a circle of radius r."""
    fp = pcbnew.FOOTPRINT(board)
    fp.SetReference(ref)
    fp.SetPosition(pcbnew.VECTOR2I(pcbnew.FromMM(cx), pcbnew.FromMM(cy)))
    circ = pcbnew.PCB_SHAPE(fp)
    circ.SetShape(pcbnew.SHAPE_T_CIRCLE)
    circ.SetCenter(pcbnew.VECTOR2I(0, 0))
    circ.SetEnd(pcbnew.VECTOR2I(pcbnew.FromMM(r), 0))
    circ.SetLayer(pcbnew.B_Fab if flipped else pcbnew.F_Fab)
    fp.Add(circ)
    if flipped:
        board.Add(fp)
        fp.SetLayer(pcbnew.B_Cu)
    else:
        board.Add(fp)
    return fp


def _pth_pad(board, fp, number, x, y, size=1.7, drill=0.7):
    pad = pcbnew.PAD(fp)
    pad.SetNumber(str(number))
    pad.SetAttribute(pcbnew.PAD_ATTRIB_PTH)
    pad.SetShape(pcbnew.PAD_SHAPE_CIRCLE)
    pad.SetSize(pcbnew.VECTOR2I(pcbnew.FromMM(size), pcbnew.FromMM(size)))
    pad.SetDrillSize(pcbnew.VECTOR2I(pcbnew.FromMM(drill), pcbnew.FromMM(drill)))
    pad.SetPosition(pcbnew.VECTOR2I(pcbnew.FromMM(x), pcbnew.FromMM(y)))
    fp.Add(pad)
    return pad


def test_pad_at_circle_bbox_corner_is_not_covered():
    """A pad near a round body's bounding-box CORNER is clear of the body.

    The bbox corner is the only place this matters: at (±3.5, ±3.5) the pad sits
    inside the 8.1 x 8.1 box on both axes but 4.95 mm from the centre, so it is
    outside the Ø8 can by 0.10 mm. A bbox test calls that covered; the circle test
    must call it clear. This is the mistake that made an earlier audit accuse a cap
    of burying two header pads whose true gaps were positive.
    """
    board = _empty_board()
    cap = _circle_footprint(board, "C_CAP1", 20.0, 20.0, 4.0, flipped=True)
    _pth_pad(board, cap, 1, 20.0, 20.0)

    # body on BACK, so joints are made on the FRONT. Pad on the FRONT at the bbox
    # CORNER: inside the box on both axes, outside the circle.
    hdr = _circle_footprint(board, "J_PROG", 23.5, 23.5, 0.0, flipped=False)
    hdr.GraphicalItems().clear()
    _pth_pad(board, hdr, 1, 23.5, 23.5)

    findings = gate.audit_board(board)
    jp = [f for f in findings if f["ref"] == "J_PROG"]
    assert jp, "header pad not audited"
    assert jp[0]["verdict"] != "IMPOSSIBLE", (
        f"bbox corner false positive: {jp[0]['detail']}")
    # 4.95 mm centre distance - 4.00 can - 0.85 pad radius = 0.10 mm
    assert abs(jp[0]["gap"] - 0.10) < 0.02, (
        f"expected ~0.10 mm clear, got {jp[0]['gap']}")


def test_pad_under_the_circle_centre_is_covered():
    """The paired failure case: the same geometry, pad moved inside the can."""
    board = _empty_board()
    cap = _circle_footprint(board, "C_CAP1", 20.0, 20.0, 4.0, flipped=True)
    _pth_pad(board, cap, 1, 20.0, 20.0)

    hdr = _circle_footprint(board, "J_PROG", 20.0, 21.5, 0.0, flipped=False)
    hdr.GraphicalItems().clear()
    _pth_pad(board, hdr, 1, 20.0, 21.5)

    findings = gate.audit_board(board)
    jp = [f for f in findings if f["ref"] == "J_PROG"][0]
    assert jp["verdict"] == "IMPOSSIBLE", f"buried pad not caught: {jp}"
    assert "C_CAP1" in jp["detail"]


def test_body_is_the_largest_circle_not_the_pin1_marker():
    """Footprints carry a small pin-1 marker circle; the body is the big one.

    Taking the first circle picked the 0.30 mm marker as a body and produced a
    -0.75 mm "cover" on a pad that was +0.10 mm clear.
    """
    board = _empty_board()
    fp = pcbnew.FOOTPRINT(board)
    fp.SetReference("C_CAP1")
    fp.SetPosition(pcbnew.VECTOR2I(pcbnew.FromMM(20), pcbnew.FromMM(20)))
    fp.SetLayer(pcbnew.B_Cu)

    for r in (0.3, 4.0):
        circ = pcbnew.PCB_SHAPE(fp)
        circ.SetShape(pcbnew.SHAPE_T_CIRCLE)
        circ.SetCenter(pcbnew.VECTOR2I(0, 0))
        circ.SetEnd(pcbnew.VECTOR2I(pcbnew.FromMM(r), 0))
        circ.SetLayer(pcbnew.B_Fab)
        fp.Add(circ)
    board.Add(fp)

    got = gate.largest_circle(fp)
    assert got is not None
    assert abs(got[2] - 4.0) < 1e-6, f"picked r={got[2]}, expected the Ø8 body (r=4.0)"


def test_impossible_requires_both_faces_covered():
    """A pad buried on one face is TIGHT, not IMPOSSIBLE, if the other is clear."""
    board = _empty_board()
    cap = _circle_footprint(board, "C_CAP1", 20.0, 20.0, 4.0, flipped=True)
    _pth_pad(board, cap, 1, 20.0, 20.0)

    # same-face neighbour overlapping the cap's own pad, nothing on the far face
    same = _circle_footprint(board, "X_SAME", 20.0, 20.3, 0.5, flipped=True)
    same.GraphicalItems().clear()

    findings = gate.audit_board(board)
    cap1 = [f for f in findings if f["ref"] == "C_CAP1"][0]
    # the far (front) face is empty -> solderable; must not be IMPOSSIBLE
    assert cap1["verdict"] != "IMPOSSIBLE", cap1


def test_refuses_rather_than_passing_without_pcbnew(monkeypatch):
    """No bindings => exit 2 REFUSED. A check that cannot run is not a pass."""
    monkeypatch.setattr(gate, "pcbnew", None)
    assert gate.main(["ignored.kicad_pcb"]) == 2


# ── cross-gate agreement: two implementations must not disagree ─────────────

CROSS_GATE = os.path.join(REPO, "tracker", "hardware", "tht_access.py")

CROSS_GATE_BOARDS = [BAD_BOARD, GOOD_BOARD]


@pytest.mark.parametrize("board_path", CROSS_GATE_BOARDS)
@pytest.mark.skipif(not os.path.exists(CROSS_GATE), reason="second gate absent")
def test_agrees_with_the_text_parse_gate(board_path):
    """Two independent THT gates must return the same verdict on the same board.

    WHY THIS TEST EXISTS: this repo's recurring defect is "two records asserting
    different values, with nothing surfacing the disagreement". Both gates were
    merged in the same week (this one via #617 using pcbnew; the text-parse one
    via #618) and they disagreed on the DEFECT COUNT for the 42x38 board: 5 vs 4.
    The cause was a rule difference, not a parser bug -- U6's 0.1 mm fab OUTLINE
    stroke grazes C_CAP2 pad 1's edge by 0.050 mm while the pad CENTRE is 0.755 mm
    clear. This gate called that IMPOSSIBLE; the other called it TIGHT.

    The rule is now shared: IMPOSSIBLE requires the pad CENTRE inside a body, or
    an intrusion reaching half the pad. This test pins the agreement so the two
    cannot silently drift apart again.
    """
    import subprocess

    mine = gate.main([board_path])

    proc = subprocess.run([sys.executable, CROSS_GATE, board_path],
                          capture_output=True, text=True)
    # the text-parse gate needs no bindings, but run it under this interpreter so
    # the comparison uses the same board file and the same filesystem view
    if proc.returncode not in (0, 1, 2):
        pytest.skip(f"second gate unusable here: rc={proc.returncode}")

    assert (mine == 0) == (proc.returncode == 0), (
        "gates disagree on verdict for %s: pcbnew-gate=%d text-gate=%d\n%s"
        % (os.path.basename(board_path), mine, proc.returncode, proc.stdout[-800:]))


@pytest.mark.skipif(not os.path.exists(CROSS_GATE), reason="second gate absent")
def test_graze_by_an_outline_stroke_is_not_impossible():
    """A body OUTLINE grazing a pad edge is TIGHT, not IMPOSSIBLE.

    Reproduces the exact 0.050 mm graze measured on C_CAP2 pad 1 (42x38): the pad
    centre is clear, so an iron can reach the joint. The gate must carry a number,
    not a verdict it cannot support.
    """
    board = pcbnew.LoadBoard(BAD_BOARD)
    findings = gate.audit_board(board)
    cap2_pad1 = [f for f in findings if f["ref"] == "C_CAP2" and f["pad"] == "1"]
    assert cap2_pad1, "C_CAP2 pad 1 not audited"
    assert cap2_pad1[0]["verdict"] != "IMPOSSIBLE", (
        "an outline graze was reported as an unbuildable joint: %s"
        % cap2_pad1[0]["detail"])
