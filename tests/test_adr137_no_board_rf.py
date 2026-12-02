"""Prove check_adr137_no_board_rf.py can PASS *and* can FAIL, with the allow-path exercised.

AGENTS.md Rule 7: a gate must be proven able to FAIL before its PASS is trusted. Equal and
opposite also holds -- a gate that always fails carries no information. This test is the
three-way control set that makes both failures visible:

  C1  a synthetic board with NO antenna connector and NO RF net   -> must PASS (rc 0)
  C2  a synthetic board carrying an SMA jack on an RF net          -> must FAIL (rc 1)
  C3  the same board, with a RECORDED allow reason                 -> must PASS (rc 0)
  C4  a D_SMA footprint (SMA diode package, not a connector)        -> must PASS (rc 0)
  C5  a missing board file                                         -> must REFUSE (rc 2)

C1 is the control that matters most: it proves the gate is not a "always refuse" stub, which
would look rigorous while carrying no information. C4 is the trap that matters most in practice:
"SMA" is also a diode package name, and a gate that refuses a D_SMA would be switched off by the
first person it annoyed.

C3 is the escape hatch under test: ADR-137 needs a way to say "this connector IS module-native",
and the gate must honour it when the reason is recorded, or operators will simply bypass the gate.

The tests build boards from scratch with pcbnew, so they need no fixtures and no network.
"""
import json
import os
import shutil
import subprocess
import sys
import tempfile

import pytest

GATE = os.path.join("tracker", "hardware", "check_adr137_no_board_rf.py")
PY = sys.executable


def _pcbnew():
    try:
        import pcbnew
        return pcbnew
    except Exception:                                            # noqa: BLE001
        return None


pytestmark = pytest.mark.skipif(_pcbnew() is None,
                                reason="pcbnew unavailable; ADR-137 gate needs KiCad bindings")


def make_board(path, footprints=(), nets_drawn=()):
    """Minimal board: an outline, the requested footprints, and optional pad->net assignment.

    footprints: list of (ref, lib_item_name, [(pad_num, x_mm, y_mm)])
    nets_drawn: list of (pad_ref, pad_num, net_name) -- applied after placement
    """
    pcbnew = _pcbnew()
    b = pcbnew.BOARD()
    # outline 20 x 20 mm so the board is real
    for (x1, y1, x2, y2) in [(0, 0, 20, 0), (20, 0, 20, 20), (20, 20, 0, 20), (0, 20, 0, 0)]:
        s = pcbnew.PCB_SHAPE(b)
        s.SetShape(pcbnew.SHAPE_T_SEGMENT)
        s.SetStart(pcbnew.VECTOR2I(int(pcbnew.FromMM(x1)), int(pcbnew.FromMM(y1))))
        s.SetEnd(pcbnew.VECTOR2I(int(pcbnew.FromMM(x2)), int(pcbnew.FromMM(y2))))
        s.SetLayer(pcbnew.Edge_Cuts)
        b.Add(s)

    made = {}
    for ref, item, pads in footprints:
        fp = pcbnew.FOOTPRINT(b)
        fp.SetReference(ref)
        fp.SetFPID(pcbnew.LIB_ID("TestLib", item))
        fp.SetPosition(pcbnew.VECTOR2I(int(pcbnew.FromMM(10)), int(pcbnew.FromMM(10))))
        for num, x, y in pads:
            p = pcbnew.PAD(fp)
            p.SetNumber(num)
            p.SetShape(pcbnew.PAD_SHAPE_RECT)
            p.SetSize(pcbnew.VECTOR2I(int(pcbnew.FromMM(1.0)), int(pcbnew.FromMM(1.0))))
            p.SetPosition(pcbnew.VECTOR2I(int(pcbnew.FromMM(x)), int(pcbnew.FromMM(y))))
            p.SetLayerSet(pcbnew.LSET.AllCuMask())
            fp.Add(p)
        b.Add(fp)
        made[ref] = fp

    for ref, num, netname in nets_drawn:
        if ref not in made:
            continue
        net = b.FindNet(netname) or pcbnew.NETINFO_ITEM(b, netname)
    b.BuildConnectivity()
    b.Save(path)
    return path


def run_gate(board):
    r = subprocess.run([PY, GATE, board], capture_output=True, text=True, timeout=180)
    return r.returncode, (r.stdout or "") + (r.stderr or "")


def test_c1_clean_board_passes(tmp_path):
    """No connector, no RF net -> PASS. This is the anti-stub control."""
    p = str(tmp_path / "clean.kicad_pcb")
    make_board(p, [("U1", "RP2040-QFN-56", [("1", 0, 0), ("2", 2, 0)])])
    rc, out = run_gate(p)
    assert rc == 0, "C1 must PASS on a board with no antenna connector:\n" + out
    assert "PASS" in out


def test_c2_sma_jack_fails(tmp_path):
    """An SMA jack on our laminate -> FAIL."""
    p = str(tmp_path / "withsma.kicad_pcb")
    make_board(p, [
        ("U1", "RP2040-QFN-56", [("1", 0, 0)]),
        ("J1", "SMA_Amphenol_132134-10_Vertical", [("1", 5, 0)]),
    ])
    rc, out = run_gate(p)
    assert rc == 1, "C2 must FAIL on a board carrying an SMA jack:\n" + out
    assert "J1" in out


def test_c3_recorded_allow_passes(tmp_path):
    """The same connector WITH a recorded reason -> PASS. The escape hatch must work."""
    p = str(tmp_path / "allowed.kicad_pcb")
    make_board(p, [
        ("U1", "RP2040-QFN-56", [("1", 0, 0)]),
        ("J1", "SMA_Amphenol_132134-10_Vertical", [("1", 5, 0)]),
    ])
    allow = os.path.splitext(p)[0] + ".adr137-allow"
    with open(allow, "w") as fh:
        fh.write("J1 module RFM96W carries its own u.FL, this jack is the enclosure feed\n")
    rc, out = run_gate(p)
    assert rc == 0, "C3 must PASS when a >=20-char reason is recorded:\n" + out
    assert "ALLOWED" in out


def test_c4_sma_diode_package_is_not_a_connector(tmp_path):
    """D_SMA is a diode body, not an antenna connector -> PASS."""
    p = str(tmp_path / "diode.kicad_pcb")
    make_board(p, [
        ("U1", "RP2040-QFN-56", [("1", 0, 0)]),
        ("D1", "D_SMA", [("1", 5, 0), ("2", 7, 0)]),
    ])
    rc, out = run_gate(p)
    assert rc == 0, "C4 must PASS: D_SMA is an SMA diode package, not a connector:\n" + out


def test_c5_missing_file_refuses(tmp_path):
    """Fail closed: a board that cannot be read must never pass."""
    rc, out = run_gate(str(tmp_path / "does_not_exist.kicad_pcb"))
    assert rc == 2, "C5 must REFUSE (rc 2) on a missing board:\n" + out


def test_gate_is_wired_into_the_hook_and_ci():
    """A gate that is not wired in enforces nothing -- that is how ADR-137 went 9 days unenforced."""
    hook = open(os.path.join("scripts", "git-hooks", "pre-commit-board-gates.py")).read()
    assert "check_adr137_no_board_rf.py" in hook, \
        "the ADR-137 gate must be listed in the pre-commit board gates"
    ci = open(os.path.join(".github", "workflows", "ci-host-tests.yml")).read()
    assert "check_adr137_no_board_rf.py" in ci, \
        "the ADR-137 gate must run in CI, or a hook bypass hides it"
