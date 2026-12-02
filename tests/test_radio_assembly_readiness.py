"""Synthetic contracts exercise validation, never certify real vendor assemblies."""
import copy
import hashlib
import importlib.util
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location('rf_handoff', ROOT / 'tracker/hardware/rf_handoff.py')
gate = importlib.util.module_from_spec(spec)
spec.loader.exec_module(gate)


@pytest.fixture
def contract(tmp_path):
    board = tmp_path / 'carrier.kicad_pcb'
    board.write_text('synthetic board bytes')
    evidence = {'status': 'verified', 'manufacturer_url': 'https://vendor.example/manual',
                'locator': 'page 3, ordering table', 'reviewer': 'test-only',
                'value': 'synthetic exact-variant evidence'}
    radios = []
    for role, chip, model in [('f33_lr2021', 'LR2021', 'LoRa2021F33-2G4'),
                              ('sx1280', 'SX1280', 'test-SX1280-approved')]:
        radio = {'role': role, 'chip': chip, 'model': model, 'ordering_code': model + '-test',
                 'manufacturer': 'NiceRF' if role == 'f33_lr2021' else 'test',
                 'carrier_ref': 'J_' + role, 'assembly_type': 'purchased_module',
                 'all_rf_on_module': True,
                 'evidence': {key: copy.deepcopy(evidence) for key in
                              ('ordering', 'bands', 'power', 'spi', 'mounting', 'rf_boundary')},
                 'ports': []}
        for name in (['sub_ghz', '2g4'] if role == 'f33_lr2021' else ['2g4']):
            radio['ports'].append({'name': name, 'connector': 'SMA female standard',
                                   'populated': True, 'impedance_ohm': 50,
                                   'evidence': copy.deepcopy(evidence),
                                   'cable': {'ordering_code': 'test-cable', 'impedance_ohm': 50,
                                             'module_end': 'SMA male standard',
                                             'antenna_end': 'SMA male standard',
                                             'antenna_port': 'SMA female standard',
                                             'mating_verified': copy.deepcopy(evidence)}})
        radios.append(radio)
    return board, {'schema_version': 1, 'board_sha256': hashlib.sha256(board.read_bytes()).hexdigest(),
                   'radios': radios}


def test_interface_rejects_passive_and_ground_only():
    class ID:
        def GetLibNickname(self): return 'Resistor_SMD'
        def GetLibItemName(self): return 'R_0603'
    class Pad:
        def GetNetCode(self): return 1
    class Footprint:
        def GetFPID(self): return ID()
        def GetValue(self): return '10k'
        def Pads(self): return [Pad()] * 10
    assert not gate.carrier_interface_valid(Footprint())
    assert not gate.carrier_interface_valid(None)
    # A connector LIBRARY nickname is no longer enough: the ITEM name must look like a header.
    # CORRECTED 2026-12-02 (independent review of PR #673, finding 1): this case used to assert
    # True for a footprint whose item name was still 'R_0603' merely because its library was
    # 'Connector_...' -- which is the bypass the review found.
    ID.GetLibNickname = lambda self: 'Connector_PinHeader_2.54mm'
    assert not gate.carrier_interface_valid(Footprint())  # item name R_0603 is still not a header
    ID.GetLibItemName = lambda self: 'PinHeader_1x06_P2.54mm_Vertical'
    assert not gate.carrier_interface_valid(Footprint())  # six pads on one net is not SPI
    class DistinctPad:
        def __init__(self, number): self.number = number
        def GetNetCode(self): return self.number
    Footprint.Pads = lambda self: [DistinctPad(n) for n in range(1, 7)]
    assert gate.carrier_interface_valid(Footprint())


def test_positive_synthetic_contract(contract, monkeypatch):
    """The ACCEPT path must be provable, but no real SX1280 assembly has been verified yet.

    CORRECTED 2026-12-02 (independent review of PR #673, finding 2): the production
    SX1280_APPROVED list is empty on purpose, so this positive control injects an approved token
    via monkeypatch. That proves the accept branch EXISTS and works, without asserting that a real
    part passed -- which would be the false readiness claim the review was about.
    """
    board, data = contract
    monkeypatch.setattr(gate, "SX1280_APPROVED", ("TEST-SX1280-APPROVED",))
    assert gate.assembly_blockers(data, board) == []


def test_unapproved_sx1280_blocks_by_default(contract):
    """With the real (empty) approved list, the same contract must BLOCK. This is the default."""
    board, data = contract
    out = gate.assembly_blockers(data, board)
    assert out, "an unapproved SX1280 must not pass with the production approved list"
    assert any("approved" in x for x in out), out


@pytest.mark.parametrize('bad', [None, [], {}, {'schema_version': 1, 'radios': []}])
def test_absent_or_malformed_contract_blocks(contract, bad):
    assert gate.assembly_blockers(bad, contract[0])


@pytest.mark.parametrize('field', ['ordering', 'bands', 'power', 'spi', 'mounting', 'rf_boundary'])
def test_each_unverified_evidence_blocks(contract, field):
    board, data = contract
    data['radios'][0]['evidence'][field]['status'] = 'unknown'
    assert gate.assembly_blockers(data, board)


@pytest.mark.parametrize('mutation', ['no_radios', 'missing_sx', 'wrong_chip', 'wrong_f33', 'no_order_code',
                                     'bare_chip', 'rf_carrier', 'no_ports', 'antenna_pad',
                                     'unpopulated', 'no_cable', 'wrong_impedance', 'unverified_mating',
                                     'stale_board', 'duplicate_role', 'prose_waiver', 'missing_ref'])
def test_readiness_failure_controls(contract, mutation):
    board, data = contract
    r = data['radios'][0]
    p = r['ports'][0]
    if mutation == 'no_radios': data['radios'] = []
    elif mutation == 'missing_sx': data['radios'].pop()
    elif mutation == 'wrong_chip': data['radios'][1]['chip'] = 'SX1281'
    elif mutation == 'wrong_f33': r['model'] = 'LoRa2021'
    elif mutation == 'no_order_code': r['ordering_code'] = ''
    elif mutation == 'bare_chip': r['assembly_type'] = 'bare_chip'
    elif mutation == 'rf_carrier': r['all_rf_on_module'] = False
    elif mutation == 'no_ports': r['ports'] = []
    elif mutation == 'antenna_pad': p['connector'] = 'ANT pad'
    elif mutation == 'unpopulated': p['populated'] = False
    elif mutation == 'no_cable': p.pop('cable')
    elif mutation == 'wrong_impedance': p['cable']['impedance_ohm'] = 75
    elif mutation == 'unverified_mating': p['cable']['mating_verified']['status'] = 'unknown'
    elif mutation == 'stale_board': board.write_text('changed')
    elif mutation == 'duplicate_role': data['radios'].append(copy.deepcopy(r))
    elif mutation == 'prose_waiver': r['evidence']['ordering'] = 'waived ' * 100
    elif mutation == 'missing_ref': r['carrier_ref'] = ''
    assert gate.assembly_blockers(data, board), mutation
