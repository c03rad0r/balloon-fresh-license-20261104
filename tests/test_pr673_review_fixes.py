"""Regression tests for the five false-PASS paths found by independent review of PR #673.

Reviewer: deepseek-flash (served), verdict REQUEST_CHANGES at head f84329d2.
Report: ~/reports/reviews/pr673-oneshot.md

Each test below is written to FAIL against the reviewed implementation. They are not
restatements of the finding -- each constructs the exact bypass and asserts the gate refuses it.
"""
import hashlib
import json
import os
import subprocess
import sys

import pytest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "tracker", "hardware"))

try:
    import pcbnew
except Exception:                                                # noqa: BLE001
    pcbnew = None

GATE = os.path.join(os.path.dirname(__file__), "..", "tracker", "hardware", "rf_handoff.py")


def _make_fp(b, lib, item, value, nets=6):
    """Footprint with `nets` distinct REAL nets.

    TRAP (measured 2026-12-02): Pad.SetNetCode() silently does nothing without a NETINFO_ITEM --
    KiCad asserts "m_netinfo" and the code stays -1. The first version of this helper used
    SetNetCode and produced pads with ZERO nets, so two tests passed for the wrong reason. A test
    that passes because the fixture is empty proves nothing.
    """
    fp = pcbnew.FOOTPRINT(b)
    fp.SetFPID(pcbnew.LIB_ID(lib, item))
    fp.SetValue(value)
    for i in range(nets):
        p = pcbnew.PAD(fp)
        p.SetNumber(str(i + 1))
        p.SetShape(pcbnew.PAD_SHAPE_RECT)
        p.SetSize(pcbnew.VECTOR2I(int(pcbnew.FromMM(0.8)), int(pcbnew.FromMM(0.8))))
        p.SetPosition(pcbnew.VECTOR2I(int(pcbnew.FromMM(i * 2)), 0))
        p.SetLayerSet(pcbnew.LSET.AllCuMask())
        fp.Add(p)
        net = pcbnew.NETINFO_ITEM(b, "N_%s_%d" % (item, i))
        b.Add(net)
        p.SetNet(net)
    b.Add(fp)
    return fp


def _gate_mod():
    import importlib.util
    spec = importlib.util.spec_from_file_location("rf_handoff_under_test", GATE)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


# ---------------------------------------------------------------------------------------
# FINDING 1 -- carrier_interface_valid() accepted a passive with the right Value, and any
# connector-library part rather than an interface header.
# ---------------------------------------------------------------------------------------
@pytest.mark.skipif(pcbnew is None, reason="needs pcbnew")
def test_passive_with_radio_like_value_is_not_a_carrier_interface():
    """A resistor whose VALUE says 'F33' is not a radio module. Value text must not qualify."""
    g = _gate_mod()
    b = pcbnew.BOARD()
    fp = _make_fp(b, "Device", "R_0603", "F33")
    assert g.carrier_interface_valid(fp) is False, \
        "a Device:R_0603 with Value 'F33' must not count as a radio carrier interface"


@pytest.mark.skipif(pcbnew is None, reason="needs pcbnew")
def test_non_header_connector_is_not_a_carrier_interface():
    """An audio jack lives in a CONNECTOR library but is not a digital interface header."""
    g = _gate_mod()
    b = pcbnew.BOARD()
    fp = _make_fp(b, "Connector_Audio", "Jack_3.5mm_Audio_Switch", "Audio")
    assert g.carrier_interface_valid(fp) is False, \
        "a Connector_Audio jack must not count as a digital interface header"


@pytest.mark.skipif(pcbnew is None, reason="needs pcbnew")
def test_real_radio_module_still_passes():
    """The control that matters: a genuine radio module footprint must still be accepted."""
    g = _gate_mod()
    b = pcbnew.BOARD()
    fp = _make_fp(b, "rfm96w", "LoRa2021F33_2G4", "LoRa2021F33-2G4")
    assert g.carrier_interface_valid(fp) is True, \
        "a real LoRa2021F33 module footprint must remain a valid carrier interface"


# ---------------------------------------------------------------------------------------
# FINDING 3 -- schema_version: true and 1.0 both compare equal to 1 in Python.
# ---------------------------------------------------------------------------------------
@pytest.mark.parametrize("bad", [True, 1.0, "1", 2, None])
def test_schema_version_requires_exact_int_one(bad, tmp_path):
    g = _gate_mod()
    board = tmp_path / "b.kicad_pcb"
    board.write_bytes(b"x")
    data = {"schema_version": bad}
    out = g.assembly_blockers(data, str(board))
    assert out, "schema_version=%r must be refused, not treated as v1" % (bad,)


# ---------------------------------------------------------------------------------------
# FINDING 2 -- the sx1280 role never pinned an approved model, so any SX1280-labelled part
# with non-empty strings passed, including the ambiguous E28 family the audit flagged.
# ---------------------------------------------------------------------------------------
def _contract(tmp_path, **sx_over):
    board = tmp_path / "board.kicad_pcb"
    board.write_bytes(b"board-bytes")
    ev = {k: {"status": "verified", "manufacturer_url": "https://example.invalid/x",
              "locator": "p1", "reviewer": "r", "value": "v"}
          for k in ("ordering", "bands", "power", "spi", "mounting", "rf_boundary")}
    sx = {"role": "sx1280", "chip": "SX1280", "manufacturer": "EBYTE",
          "model": "E28-2G4M27S", "ordering_code": "E28-2G4M27S",
          "carrier_ref": "U_E28", "assembly_type": "purchased_module",
          "all_rf_on_module": True, "evidence": ev,
          "ports": [{"kind": "2g4", "connector": "U.FL receptacle",
                     "populated": True, "evidence": ev["ordering"]}]}
    sx.update(sx_over)
    f33 = {"role": "f33_lr2021", "chip": "LR2021", "manufacturer": "NiceRF",
           "model": "LoRa2021F33-2G4", "ordering_code": "LoRa2021F33-2G4-433",
           "carrier_ref": "U_F33", "assembly_type": "purchased_module",
           "all_rf_on_module": True, "evidence": ev,
           "ports": [{"kind": "sub_ghz", "connector": "U.FL receptacle",
                      "populated": True, "evidence": ev["ordering"]},
                     {"kind": "2g4", "connector": "U.FL receptacle",
                      "populated": True, "evidence": ev["ordering"]}]}
    data = {"schema_version": 1, "board_sha256": hashlib.sha256(b"board-bytes").hexdigest(),
            "radios": [f33, sx]}
    (tmp_path / "board.assembly.json").write_text(json.dumps(data))
    return str(board)


def test_ambiguous_e28_sx1280_is_blocked(tmp_path):
    """E28 is the family whose manual says SX1280 on the cover and SX1281 in the text."""
    g = _gate_mod()
    board = _contract(tmp_path)
    out = g.assembly_blockers(json.loads((tmp_path / "board.assembly.json").read_text()), board)
    assert any("E28" in x or "approved" in x.lower() for x in out), \
        "an E28-labelled SX1280 must not satisfy the exact-assembly requirement: %r" % (out,)


def test_unknown_sx1280_model_is_blocked(tmp_path):
    g = _gate_mod()
    board = _contract(tmp_path, manufacturer="Acme", model="mystery-radio",
                      ordering_code="SKU-1")
    out = g.assembly_blockers(json.loads((tmp_path / "board.assembly.json").read_text()), board)
    assert out, "an unapproved SX1280 model must not pass readiness"


# ---------------------------------------------------------------------------------------
# FINDING 5 -- a BLOCKED readiness run must not also print a bare 'RESULT: PASS' that a
# grepping consumer can mistake for success.
# ---------------------------------------------------------------------------------------
@pytest.mark.skipif(pcbnew is None, reason="needs pcbnew")
def test_blocked_readiness_does_not_emit_bare_result_pass(tmp_path):
    b = pcbnew.BOARD()
    for x1, y1, x2, y2 in [(0, 0, 30, 0), (30, 0, 30, 20), (30, 20, 0, 20), (0, 20, 0, 0)]:
        s = pcbnew.PCB_SHAPE(b)
        s.SetShape(pcbnew.SHAPE_T_SEGMENT)
        s.SetStart(pcbnew.VECTOR2I(int(pcbnew.FromMM(x1)), int(pcbnew.FromMM(y1))))
        s.SetEnd(pcbnew.VECTOR2I(int(pcbnew.FromMM(x2)), int(pcbnew.FromMM(y2))))
        s.SetLayer(pcbnew.Edge_Cuts)
        b.Add(s)
    p = tmp_path / "clean.kicad_pcb"
    b.Save(str(p))
    r = subprocess.run([sys.executable, GATE, "--readiness", str(p)],
                       capture_output=True, text=True)
    assert r.returncode != 0, "no assembly evidence must fail readiness"
    assert "ASSEMBLY EVIDENCE: BLOCKED" in r.stdout
    assert "RESULT: PASS" not in r.stdout, \
        "a blocked readiness run must not print a bare RESULT: PASS:\n" + r.stdout
