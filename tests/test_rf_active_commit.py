"""Exercise active hook via real commits; stub validator isolates index/wiring contract."""
import os
from pathlib import Path
import shutil
import subprocess
import pytest

# The hook refuses when pcbnew is unavailable (by design -- a gate that cannot run must not
# look green), so these tests can only execute where KiCad's python bindings exist. The
# KiCad-free `test` job skips them; pcb-pipeline runs them. Same split as
# tests/test_rf_handoff_adr156.py and tests/test_rp2040_identity.py.
pytest.importorskip("pcbnew", reason="needs KiCad python bindings; hook refuses without them")

ROOT = Path(__file__).resolve().parents[1]

@pytest.mark.parametrize('staged,working,allowed', [('good','good',True), ('bad','bad',False), ('bad','good',False)])
def test_active_commit_uses_index(tmp_path, staged, working, allowed):
    env = dict(os.environ, SKIP_FAB_GUARD='1', TMPDIR=str(tmp_path))
    for key in ('GIT_INDEX_FILE', 'GIT_DIR', 'GIT_WORK_TREE'):
        env.pop(key, None)
    repo = tmp_path / 'repo'
    repo.mkdir()
    def git(*args):
        return subprocess.run(['git', *args], cwd=repo, env=env, text=True, capture_output=True)
    assert git('init').returncode == 0
    for key,value in [('user.name','Test'),('user.email','test@example.invalid'),('core.hooksPath','.githooks'),('commit.gpgsign','false')]:
        assert git('config',key,value).returncode == 0
    for relative in ('.githooks/pre-commit','scripts/git-hooks/pre-commit-rf.py'):
        dst = repo / relative
        dst.parent.mkdir(parents=True,exist_ok=True)
        shutil.copy2(ROOT / relative,dst)
    gate = repo / 'tracker/hardware/rf_handoff.py'
    gate.parent.mkdir(parents=True)
    gate.write_text('import pathlib,sys\nsys.exit(1 if pathlib.Path(sys.argv[1]).read_text()=="bad" else 0)\n')
    git('add','.')
    assert git('-c','core.hooksPath=/dev/null','commit','-m','test harness').returncode == 0
    board = repo / 'space name.kicad_pcb'
    board.write_text(staged)
    git('add','.')
    board.write_text(working)
    result = git('commit','-m','exercise active RF enforcement')
    assert (result.returncode == 0) == allowed, result.stdout + result.stderr


def _repo(tmp_path):
    env = dict(os.environ, SKIP_FAB_GUARD="1", TMPDIR=str(tmp_path))
    for key in ("GIT_INDEX_FILE", "GIT_DIR", "GIT_WORK_TREE"):
        env.pop(key, None)
    repo = tmp_path / "repo"
    repo.mkdir()
    def git(*args):
        return subprocess.run(["git", *args], cwd=repo, env=env, text=True, capture_output=True)
    assert git("init").returncode == 0
    for k, v in (("user.name", "T"), ("user.email", "t@example.invalid"),
                 ("core.hooksPath", ".githooks"), ("commit.gpgsign", "false")):
        assert git("config", k, v).returncode == 0
    for rel in (".githooks/pre-commit", "scripts/git-hooks/pre-commit-rf.py"):
        dst = repo / rel
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(ROOT / rel, dst)
    return repo, git


def test_allowance_change_revalidates_its_board(tmp_path):
    """An allowance edits the waiver, so it must re-run the validator on its board."""
    repo, git = _repo(tmp_path)
    gate = repo / "tracker/hardware/rf_handoff.py"
    gate.parent.mkdir(parents=True)
    # the stub records that it ran, then passes
    gate.write_text("import pathlib,sys\n"
                    "pathlib.Path('ran.txt').write_text('yes')\nsys.exit(0)\n")
    board = repo / "b.kicad_pcb"
    board.write_text("good")
    git("add", ".")
    assert git("-c", "core.hooksPath=/dev/null", "commit", "-m", "base").returncode == 0
    (repo / "b.adr137-allow").write_text("# waiver edit\nU_X a reason long enough to parse\n")
    git("add", ".")
    r = git("commit", "-m", "allowance only, no board change")
    assert r.returncode == 0, r.stdout + r.stderr
    assert "staged RF handoff" in (r.stdout + r.stderr), r.stdout + r.stderr


def test_missing_staged_validator_refuses(tmp_path):
    """No validator in the index means no verdict: refuse, never pass."""
    repo, git = _repo(tmp_path)
    board = repo / "b.kicad_pcb"
    board.write_text("good")
    git("add", ".")
    r = git("commit", "-m", "board without validator")
    assert r.returncode != 0, r.stdout + r.stderr
    assert "REFUSED" in (r.stdout + r.stderr).upper(), r.stdout + r.stderr
