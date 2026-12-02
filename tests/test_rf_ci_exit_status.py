"""Execute real CI shell bodies with controlled checker exit codes."""
from pathlib import Path
import subprocess
import pytest
import yaml

ROOT = Path(__file__).resolve().parents[1]
WORKFLOW = ROOT / '.github/workflows/ci-host-tests.yml'

@pytest.mark.parametrize('first,second', [(0, 0), (1, 0), (0, 1), (2, 0)])
@pytest.mark.parametrize('name,commands', [
    ('RF port connectivity gate (blocking)', (
        '/usr/bin/python3 tracker/hardware/rf_port_gate.py "$board"',
        '/usr/bin/python3 tracker/hardware/check_adr137_no_board_rf.py "$board"')),
    ('RF port gate controls (proves PASS, FAIL and REFUSE all work)', (
        '/usr/bin/python3 tests/test_rf_port_gate.py',
        '/usr/bin/python3 -m pytest tests/test_adr137_no_board_rf.py -q')),
])
def test_each_checker_failure_blocks(tmp_path, name, commands, first, second):
    workflow = yaml.safe_load(WORKFLOW.read_text())
    bodies = [step['run'] for job in workflow['jobs'].values()
              for step in job.get('steps', []) if step.get('name') == name]
    assert len(bodies) == 1
    body = bodies[0]
    for command, code in zip(commands, (first, second)):
        assert body.count(command) == 1
        body = body.replace(command, f'(exit {code})')
    for relative in ('docs/analysis/base-station-adr149/base_station_routed_final.kicad_pcb',
                     'tracker/hardware/hub_board_v11_stage1.kicad_pcb'):
        path = tmp_path / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.touch()
    result = subprocess.run(['bash', '-e', '-o', 'pipefail', '-c', body],
                            cwd=tmp_path, text=True, capture_output=True)
    assert (result.returncode == 0) == (first == second == 0), result.stdout + result.stderr
