"""Wrong-family regression using the actual ESP32-S3 board, not a mock."""
from pathlib import Path
import subprocess
import sys
import pytest

ROOT = Path(__file__).resolve().parents[1]

def test_esp32_is_refused_before_rp2040_pin_checks():
    pytest.importorskip('pcbnew')
    result = subprocess.run([sys.executable, str(ROOT / 'tracker/hardware/rp2040_pad_gate.py'),
        str(ROOT / 'tracker/hardware/hub_board_v11_stage1.kicad_pcb'), 'U1'],
        capture_output=True, text=True, cwd=ROOT)
    assert result.returncode == 2, result.stdout
    assert 'ESP32-S3-WROOM-1U' in result.stdout
    assert 'REFUSED' in result.stdout
    assert 'FAIL pad' not in result.stdout
    assert 'BASELINED' not in result.stdout
