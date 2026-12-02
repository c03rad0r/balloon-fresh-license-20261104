"""Real-board regression controls for ADR-137's carrier-policy gate.

Synthetic digital net assignments below are deliberately arbitrary: a PASS is
carrier-policy-only, NOT functional module/pinout/routing or readiness evidence.
The KiCad-free CI job skips these; pcb-pipeline provides pcbnew.
"""
import os
from pathlib import Path
import subprocess
import sys
import tempfile

import pytest

pcbnew = pytest.importorskip("pcbnew")

REPO = Path(__file__).resolve().parents[1]
GATE = REPO / "tracker/hardware/rf_handoff.py"
# DEFECT SOURCE: a board that still CARRIES the defect. PR #657 rewrote
# base_station_routed_final.kicad_pcb to remove both SMA jacks, so it can no longer
# exercise the "boarded coax" or "restore one jack" controls -- the fixture would fail
# on a missing jack, not on a verdict. base_station_withradio_62x46 is the same design
# generation with the jacks and the 0/18-netted RFM96W intact, so it still proves the
# gate can fail. Historical artifacts are not repaired by this branch (ADR-137 §7.3).
BASE = REPO / "docs/analysis/base-station-adr149/base_station_withradio_62x46.kicad_pcb"
CONTROLS = REPO / "docs/analysis/rf_gate_controls.py"


@pytest.fixture
def boards():
    # Explicit TMPDIR keeps concurrent runs isolated and avoids shared /tmp names.
    with tempfile.TemporaryDirectory(prefix="rf-gate-", dir=os.environ["TMPDIR"]) as path:
        yield Path(path)


def run_gate(*boards):
    env = os.environ.copy()
    env.pop("RF_GATE_CONTROL", None)  # Test real mutations, not the pretend-failure switch.
    r = subprocess.run([sys.executable, str(GATE), *map(str, boards)],
                       capture_output=True, text=True, env=env)
    return r.returncode, r.stdout + r.stderr


def build(action, source, output):
    r = subprocess.run([sys.executable, str(CONTROLS), action, str(source), str(output)],
                       capture_output=True, text=True, cwd=REPO)
    assert r.returncode == 0, r.stdout + r.stderr
    assert output.is_file()
    return output


@pytest.fixture
def no_jacks(boards):
    if not BASE.is_file():
        pytest.skip("board of record absent")
    return build("strip", BASE, boards / "no-jacks.kicad_pcb")


@pytest.fixture
def carrier_policy_only(no_jacks, boards):
    return build("wire", no_jacks, boards / "synthetic-carrier-policy-only.kicad_pcb")


@pytest.mark.skipif(not BASE.is_file(), reason="board of record absent")
def test_defective_board_fails():
    rc, out = run_gate(BASE)
    assert rc == 1, out
    assert "FAIL BOARDED COAX" in out, out
    assert "FAIL RADIO UNWIRED" in out, out


def test_synthetic_carrier_policy_only_passes(carrier_policy_only):
    rc, out = run_gate(carrier_policy_only)
    assert rc == 0, out
    assert "boarded coax connectors: 0" in out, out
    assert "RESULT: PASS" in out, out


def test_unwired_radio_fails_even_with_no_jacks(no_jacks):
    rc, out = run_gate(no_jacks)
    assert rc == 1, out
    assert "FAIL RADIO UNWIRED" in out, out
    assert "FAIL BOARDED COAX" not in out, out


def test_rf_copper_zone_fails(carrier_policy_only, boards):
    board = build("zone", carrier_policy_only, boards / "rf-zone.kicad_pcb")
    loaded = pcbnew.LoadBoard(str(board))
    zones = [z for z in loaded.Zones() if z.GetNetname() == "RF_CONTROL_ZONE"]
    assert len(zones) == 1
    assert zones[0].IsOnCopperLayer()
    assert zones[0].Outline().FullPointCount() == 4
    rc, out = run_gate(board)
    assert rc == 1, out
    assert "FAIL RF COPPER: net RF_CONTROL_ZONE" in out, out
    assert "FAIL RADIO UNWIRED" not in out, out
    assert "FAIL BOARDED COAX" not in out, out


def test_sma_diode_is_not_coax(carrier_policy_only, boards):
    board = build("diode", carrier_policy_only, boards / "sma-diode.kicad_pcb")
    loaded = pcbnew.LoadBoard(str(board))
    diode = loaded.FindFootprintByReference("D_CONTROL")
    assert str(diode.GetFPID().GetLibNickname()) == "Diode_SMD"
    assert str(diode.GetFPID().GetLibItemName()) == "D_SMA"
    assert len(list(diode.Pads())) == 2
    rc, out = run_gate(board)
    assert rc == 0, out
    assert "FAIL BOARDED COAX" not in out, out
    assert "boarded coax connectors: 0" in out, out


def test_restored_coax_fails_alone(carrier_policy_only, boards):
    board = build("jack", carrier_policy_only, boards / "one-jack.kicad_pcb")
    rc, out = run_gate(board)
    assert rc == 1, out
    assert "FAIL BOARDED COAX: J_433_RX" in out, out
    assert "boarded coax connectors: 1" in out, out
    assert "FAIL RADIO UNWIRED" not in out, out
    assert "FAIL RF COPPER" not in out, out


@pytest.mark.parametrize("failed_first", [True, False])
def test_multi_board_verdicts_are_independent(carrier_policy_only, no_jacks, failed_first):
    ordered = [no_jacks, carrier_policy_only] if failed_first else [carrier_policy_only, no_jacks]
    rc, out = run_gate(*ordered)
    assert rc == 1, out
    sections = out.split("RF handoff audit: ")[1:]
    assert len(sections) == 2, out
    for path, section in zip(ordered, sections):
        assert section.startswith(str(path) + "\n"), out
        verdict = "FAIL" if path == no_jacks else "PASS"
        assert f"RESULT: {verdict}" in section, out
        assert section.count("RESULT:") == 1, out


def test_readiness_blocks_clean_carrier_without_evidence(carrier_policy_only):
    rc, out = run_gate("--readiness", carrier_policy_only)
    assert rc == 1, out
    # CORRECTED 2026-12-02 (independent review of PR #673, finding 5): a blocked readiness run
    # used to print a bare "RESULT: PASS" for the carrier verdict, so a consumer grepping that
    # token false-passed readiness. The carrier verdict is now labelled CARRIER POLICY, which
    # deliberately does not contain the bare token.
    assert "RESULT: PASS" not in out, out
    assert "CARRIER POLICY: PASS" in out, out
    assert "ASSEMBLY EVIDENCE: BLOCKED" in out


def test_readiness_refuses_empty_carrier(carrier_policy_only, boards):
    board = pcbnew.LoadBoard(str(carrier_policy_only))
    for footprint in list(board.GetFootprints()):
        board.Remove(footprint)
    path = boards / "empty.kicad_pcb"
    pcbnew.SaveBoard(str(path), board)
    rc, out = run_gate("--readiness", path)
    assert rc == 1, out
    assert "radio modules found: 0" in out
    assert "ASSEMBLY EVIDENCE: BLOCKED" in out


def test_gate_refuses_a_missing_board(boards):
    missing = boards / "missing.kicad_pcb"
    assert not missing.exists()
    rc, out = run_gate(missing)
    assert rc == 2, out
    assert "REFUSED" in out, out
    assert "RESULT: PASS" not in out, out
