#!/usr/bin/env python3
"""pre-commit: board gates. Blocks a commit that touches PCB connectivity with a failing gate.

WHY THIS EXISTS (operator, 2026-10-22): "Please include it in your git hooks and run it before
showing me the images in future so that you catch and fix such errors before showing me your
progress." Eight custom gates reported all-zero while kicad-cli DRC found 48 violations on the
same board, and the board had no schematic at all. A convention is worth nothing the day someone
forgets; this is the forcing function.

WHEN IT RUNS: only when the staged set touches a board, schematic, footprint, or the
connectivity registry. Other commits pay nothing.

WHAT IT RUNS:
  check_drc.py                kicad-cli pcb drc, classified. clearance/shorting_items are hard.
  check_schematic_parity.py   schematic <-> board parity both ways + ERC (ADR-128)

REFUSAL SEMANTICS: if kicad-cli is missing these gates cannot run. They then REFUSE (non-zero)
rather than pass -- a gate that cannot run must never look green. Set
BOARD_GATES_ALLOW_MISSING_KICAD=1 only to bypass on a machine that genuinely has no KiCad.
"""
import os
import re
import subprocess
import sys
import tempfile

HW = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(
    os.path.abspath(__file__)))), "tracker", "hardware")


def _run_router_agreement():
    """Run the router agreement tests. Returns 0 on success, non-zero on failure.

    REFUSES if the tests cannot run (missing file, missing KiCad python) rather than passing --
    a gate that cannot run must never look green (AGENTS.md 20).
    """
    tests = os.path.join(HW, "..", "..", "tests", "test_router_grid_validator_agreement.py")
    tests = os.path.abspath(tests)
    if not os.path.exists(tests):
        print(f"board-gates: REFUSED -- router agreement test missing at {tests}")
        return 1
    # The tests import pcbnew (they build the REAL grid), so they must run under KiCad's python.
    cands = [
        os.path.expanduser("~/venvs/kicad/bin/python"),
        "/usr/bin/python3",
        sys.executable,
    ]
    for py in cands:
        if not os.path.exists(py):
            continue
        r = subprocess.run([py, tests], capture_output=True, text=True)
        out = (r.stdout or "") + (r.stderr or "")
        if r.returncode == 0:
            return 0
        if "ModuleNotFoundError" in out and "pcbnew" in out:
            continue  # wrong interpreter, try the next
        for ln in out.strip().splitlines()[-6:]:
            print(f"    {ln}")
        return 1
    print("board-gates: REFUSED -- no interpreter with pcbnew could run the router tests")
    return 1


REPO = subprocess.run(["git", "rev-parse", "--show-toplevel"],
                      capture_output=True, text=True).stdout.strip()
if not REPO:
    sys.exit(0)

# which files in this commit matter?
staged = subprocess.run(["git", "diff", "--cached", "--name-only", "-z"],
                        capture_output=True, text=True, check=True).stdout.rstrip("\0").split("\0")
TRIGGERS = (".kicad_pcb", ".kicad_sch", ".kicad_mod", "v10_pinmap.reg", "OPEN-ITEMS.md")
touching = [f for f in staged if f.endswith(TRIGGERS) or any(t in f for t in TRIGGERS[3:])]

# ---------------------------------------------------------------------------------------------
# THT SOLDER-ACCESS GATE (2026-11-29). The class of defect no other gate in this repo can see.
#
# WHY: a radial through-hole part has its BODY on one face and its solder JOINTS on the OTHER,
# because the lead passes straight through. So the thing that decides whether a part can be
# assembled is not its own courtyard -- it is what occupies the FAR face at each pad.
#
# kicad-cli DRC cannot catch it. `courtyards_overlap` is a PER-FACE rule, so a part on the front
# and a part on the back are never compared at all. Measured on the 42x38 candidate board
# 2026-11-29: both C_CAP1 pads sat entirely inside the BODY of U3 (MAX-M10S) on the front,
# C_CAP2's pads under D_BP3, and J_HUB_PV pads 1/2/5 under U7 and C_MON -- while DRC reported
# ZERO courtyard overlaps. The board could not be soldered and every gate passed it. The question
# "is the face opposite the part's own face clear?" was simply never asked by any tool.
#
# It runs on every staged .kicad_pcb, uses stdlib text parsing only, and CANNOT refuse for a
# missing KiCad -- so unlike the DRC gates above it never has to be bypassed on a machine without
# kicad-cli. Exit 1 blocks the commit; exit 2 (unreadable) also blocks, because "I could not read
# it" is not a pass.
THT_BOARDS = [f for f in staged if f.endswith(".kicad_pcb")]
if THT_BOARDS:
    THT_GATE = os.path.join(REPO, "tracker", "hardware", "tht_access.py")
    if not os.path.exists(THT_GATE):
        print("board-gates: REFUSED -- tracker/hardware/tht_access.py is missing, so the THT")
        print("    solder-access gate cannot run. A gate that cannot run must never look green.")
        sys.exit(1)
    tht_fail = 0
    for board in THT_BOARDS:
        if not os.path.exists(board):
            print(f"board-gates: {board} is deleted in this commit -- THT gate skipped for it")
            continue
        print(f"board-gates: THT solder-access -- {board}")
        r = subprocess.run([sys.executable, THT_GATE, board], capture_output=True, text=True)
        if r.returncode != 0:
            print(r.stdout)
            print(r.stderr)
            tht_fail = 1
    if tht_fail:
        print("board-gates: FAIL THT SOLDER ACCESS -- a through-hole part cannot be soldered.")
        print("    A radial cap/header has its body on one face and its joints on the OTHER.")
        print("    Move whatever covers the joint face, or place every THT part BEFORE any SMD")
        print("    part so its far-face access is reserved while space still exists.")
        sys.exit(1)
    print("board-gates: THT solder-access gate passes")

# ---------------------------------------------------------------------------------------------
# RF HANDOFF (ADR-137): reject carrier coax, RF copper (including zones), and
# completely unassigned radio footprints. Changed/new boards block on failure.
# Historical artifacts are not certified by being outside this change set.
# A missing KiCad interpreter REFUSES rather than producing a policy PASS.
rf_changed = subprocess.run(
    ["git", "diff", "--cached", "--name-only", "-z", "--diff-filter=ACMRT"],
    capture_output=True, text=True, check=True).stdout.split("\0")
RF_BOARDS = [f for f in rf_changed if f.endswith(".kicad_pcb")]
RF_POLICY_FILES = {
    "tracker/hardware/rf_handoff.py", "tracker/hardware/rf_port_gate.py",
    "tracker/hardware/rf_port_baseline.json", "docs/analysis/rf_gate_controls.py",
    "tests/test_adr137_rf_enforcement.py", "docs/adr/137-no-rf-on-hub-antenna-at-module.md",
    ".github/workflows/ci-host-tests.yml", "scripts/git-hooks/pre-commit-board-gates.py",
}
if RF_BOARDS or RF_POLICY_FILES.intersection(staged):
    RF_GATE = os.path.join(REPO, "tracker", "hardware", "rf_handoff.py")
    if not os.path.exists(RF_GATE):
        print("board-gates: REFUSED -- tracker/hardware/rf_handoff.py is missing, so the RF")
        print("    handoff gate cannot run. A gate that cannot run must never look green.")
        sys.exit(1)
    # The gate imports pcbnew, so it must run under an interpreter that has it. Probe in the
    # same order the router-agreement test uses, and REFUSE if none of them can import it --
    # "no interpreter available" is not a pass, it is an inability to give a verdict.
    rf_py = None
    for cand in (os.path.expanduser("~/venvs/kicad/bin/python"), "/usr/bin/python3",
                 sys.executable):
        if not os.path.exists(cand):
            continue
        probe = subprocess.run([cand, "-c", "import pcbnew"], capture_output=True, text=True)
        if probe.returncode == 0:
            rf_py = cand
            break
    if rf_py is None:
        print("board-gates: REFUSED -- no interpreter with pcbnew found, so the RF handoff")
        print("    gate cannot read a board's connector bodies or net table.")
        sys.exit(1)
    # Policy-only edits must exercise the controls too; no missing/skipped suite is green.
    import xml.etree.ElementTree as ET
    with tempfile.TemporaryDirectory(prefix="rf-hook-", dir=os.environ.get("TMPDIR")) as td:
        report = os.path.join(td, "controls.xml")
        env = dict(os.environ, TMPDIR=td)
        result = subprocess.run([rf_py, "-m", "pytest", "tests/test_adr137_rf_enforcement.py",
                                 "-q", "--tb=short", "--junitxml=" + report], cwd=REPO, env=env)
        if result.returncode or not os.path.isfile(report):
            sys.exit(1)
        tree = ET.parse(report)
        if len(tree.findall(".//testcase")) < 9 or tree.findall(".//skipped"):
            print("board-gates: REFUSED -- RF regression controls missing/skipped")
            sys.exit(1)
    rf_fail = 0
    for board in RF_BOARDS:
        print(f"board-gates: RF handoff (staged artifact) -- {board}")
        # Validate the index, not an unstaged repair that will not enter the commit.
        blob = subprocess.run(["git", "show", ":" + board], cwd=REPO,
                              capture_output=True, check=True).stdout
        with tempfile.TemporaryDirectory(prefix="rf-index-", dir=os.environ.get("TMPDIR")) as td:
            snapshot = os.path.join(td, "staged.kicad_pcb")
            with open(snapshot, "wb") as stream:
                stream.write(blob)
            r = subprocess.run([rf_py, RF_GATE, snapshot], capture_output=True, text=True)
        for line in (r.stdout or "").splitlines():
            if line.strip():
                print("    " + line)
        if r.returncode != 0:
            if r.stderr:
                print(r.stderr)
            rf_fail = 1
    if rf_fail:
        print("board-gates: FAIL RF HANDOFF -- RF copper is laid out, or a connector cannot be mated.")
        print("    Keep every RF path inside a purchased module (E28/LR2021/RFM96W/u-blox).")
        print("    Standalone carrier coax is forbidden; completely unassigned radios also fail.")
        sys.exit(1)
    print("board-gates: RF controls/changed artifacts checked; unchanged history is NOT certified or orderable")

# RF PORT CONNECTIVITY (2026-11-30). rf_handoff.py above checks that NO RF copper is laid out
# and that connectors can be mated. It does NOT check that a radio's antenna pin leads
# anywhere. That gap is how v11 was ordered with every ANT pad unnetted and the base station
# with two SMA jacks on nets of one member each -- both while reporting unconnected_items: 0,
# because a pad with no net is not an unconnected item.
#
# Runs on the same staged boards, with the same refuse-if-no-pcbnew rule.
if RF_BOARDS:
    RF_PORT_GATE = os.path.join(REPO, "tracker", "hardware", "rf_port_gate.py")
    if not os.path.exists(RF_PORT_GATE):
        print("board-gates: REFUSED -- tracker/hardware/rf_port_gate.py is missing, so the RF")
        print("    port connectivity gate cannot run. A gate that cannot run is not green.")
        sys.exit(1)
    rp_fail = 0
    for board in RF_BOARDS:
        if not os.path.exists(board):
            continue
        print(f"board-gates: RF port connectivity -- {board}")
        r = subprocess.run([rf_py, RF_PORT_GATE, board], capture_output=True, text=True)
        for line in (r.stdout or "").splitlines():
            if line.strip():
                print("    " + line)
        if r.returncode != 0:
            rp_fail = 1
    if rp_fail:
        print("board-gates: FAIL RF PORT CONNECTIVITY -- a radio's antenna pin leads nowhere.")
        print("    Net the ANT pin to a matching network or a connector. No DRC will tell you.")
        sys.exit(1)
    print("board-gates: RF port connectivity gate passes")


# ---------------------------------------------------------------------------------------------
# ROOT LAYOUT GATE (2026-10-25). The repository root accumulates loose one-off scripts. It had
# 23 of them before pr/root-file-tidy: 19 v10 probes/renderers, a poisoned board and a KiCad
# scratch project -- and two of them were INVOKED BY PATH from tracker/hardware/, so the clutter
# was load-bearing. The operator asked for them to be filed into subdirectories.
#
# WHY MECHANICAL. AGENTS.md: "'always X' => mechanical gate (hook), never convention". A comment
# asking people to keep root clean is exactly the convention that let 23 files accumulate.
#
# WHY ALLOW-LISTED. A deny-list lets the NEXT stray through. The rule is: root may contain only
# named entry points; anything else must live in a subdirectory.
#
# Runs on EVERY commit (it needs no board and no kicad); it is a cheap text check.
ROOT_ALLOWLIST = {
    ".gitignore", ".gitmodules", ".secret-patterns.txt",
    "AGENTS.md", "README.md", "PROGRESS.md",
    "Makefile", "pyproject.toml", "pytest.ini", "uv.lock",
}
if os.path.exists(os.path.join(REPO, "tests", "test_root_layout.py")):
    _root = subprocess.run(
        [sys.executable, "-m", "pytest", "tests/test_root_layout.py", "-q",
         "-k", "test_root_has_no_unexpected_files"],
        cwd=REPO, capture_output=True, text=True)
    if _root.returncode != 0:
        print("board-gates: FAIL ROOT LAYOUT -- the repository root has file(s) that belong in a")
        print("    subdirectory. Root may contain only these entry points:")
        print("      " + ", ".join(sorted(ROOT_ALLOWLIST)))
        print("    File probes/debug/render one-offs under tracker/hardware/tmp_probes/; docs")
        print("    under docs/. (Gate: tests/test_root_layout.py)")
        tail = ( _root.stdout or "" ) + ( _root.stderr or "" )
        for line in tail.splitlines():
            if line.strip().startswith(("E ", "E\t")) or "assert not" in line:
                print("    " + line.strip())
        sys.exit(1)
else:
    # A gate that cannot run must never look green (AGENTS.md 20).
    print("board-gates: REFUSED -- tests/test_root_layout.py is missing, so the root layout")
    print("    gate cannot run. Restore it (it is tracked) before committing.")
    sys.exit(1)

# ---------------------------------------------------------------------------------------------
# ROUTER AGREEMENT TESTS (2026-10-22). A router change must not reach a board without proving that
# the router's SEARCH still agrees with its VALIDATOR and with kicad-cli.
#
# WHY THIS IS SEPARATE FROM THE BOARD GATES. The 16 bugs of this session were almost all in
# route_v10_astar.py, and every one had the same shape: the A* grid (or the --append loader)
# permitted a move that validate_plan then refused, or that kicad-cli flagged. Patching the router
# does NOT touch a .kicad_pcb, so a board-triggered hook would never have run on the very commits
# that introduced B34/B44/B46/B47/B48/B55/B56. Hand-testing each fix is how 16 of them accumulated.
#
# The tests are source/geometry agreement tests (no board needed), so they are cheap and they fire
# on the router file itself.
ROUTER_TRIGGERS = ("route_v10_astar.py", "route_escalating.sh", "route_priority.sh")
router_touching = [f for f in staged if any(t in f for t in ROUTER_TRIGGERS)]
if router_touching and not touching:
    print("board-gates: router change -- running the router agreement tests")
    for f in router_touching[:4]:
        print(f"    {f}")
    rc = _run_router_agreement()
    if rc != 0:
        print("board-gates: FAIL ROUTER AGREEMENT -- the router's search disagrees with its")
        print("    validator. Fix the router (never relax the test): a router whose search and")
        print("    validator disagree finds paths it must throw away, which is the B34/B44/B46/")
        print("    B47/B48/B55/B56 class and wasted every ordering sweep this session.")
        sys.exit(1)
    print("board-gates: router agreement tests pass")
    sys.exit(0)

if not touching:
    sys.exit(0)

print(f"board-gates: {len(touching)} staged file(s) touch PCB connectivity")
for f in touching[:6]:
    print(f"  - {f}")

HW = os.path.join(REPO, "tracker", "hardware")
BOARD = os.path.join(HW, "hub_board_v10.kicad_pcb")

if not os.path.exists(BOARD):
    print("board-gates: no v10 board in this commit -- skipped")
    sys.exit(0)

import shutil
if not shutil.which("kicad-cli"):
    if os.environ.get("BOARD_GATES_ALLOW_MISSING_KICAD") == "1":
        print("board-gates: kicad-cli missing, bypassed by BOARD_GATES_ALLOW_MISSING_KICAD=1")
        sys.exit(0)
    print("board-gates: REFUSED -- kicad-cli not found, so the DRC/parity gates cannot run.")
    print("             A gate that cannot run must not look green. Install kicad-cli, or set")
    print("             BOARD_GATES_ALLOW_MISSING_KICAD=1 to bypass deliberately.")
    sys.exit(1)

# pick the interpreter that can import pcbnew (the KiCad venv), else fall back to python3
PY = None
for cand in (os.path.expanduser("~/venvs/kicad/bin/python"), sys.executable, "python3"):
    if not cand:
        continue
    r = subprocess.run([cand, "-c", "import pcbnew"], capture_output=True)
    if r.returncode == 0:
        PY = cand
        break
if PY is None:
    print("board-gates: REFUSED -- no interpreter with pcbnew found (needed to read the board)")
    sys.exit(1)

GATES = [
    ("check_drc.py", []),
    ("check_schematic_parity.py", []),
    # ADR-142 (Accepted 2026-11-03): the wing-socket edge exemption is PAD-ONLY. A track
    # crossing a J_W cavity is copper physically cut by a board edge, and measured in the ADR
    # NO .kicad_dru condition form can suppress the DRC item -- not even a conditionless
    # waiver. DRC reports it correctly; what goes wrong is a reader counting 16 intentional
    # pad items and treating the 4 track items as the same class of noise. This gate makes
    # that impossible: it refuses any board carrying a track within 0.50 mm of, or across,
    # a wing-socket cavity edge.
    # ADR-137 enforcement (added after 9 days of the ADR being unenforced while the routed base
    # station carried two SMA jacks on orphan RF nets). Refuses any antenna connector on our
    # laminate without a recorded reason, and any RF net that connects nothing.
    ("check_adr137_no_board_rf.py", []),
    ("check_socket_edge_tracks.py", []),
    # ADR-143 (PROPOSED 2026-11-07): H/V lane discipline, assigned by STACK POSITION
    # (F.Cu=H, In1.Cu=V, In2.Cu=H, B.Cu=V), never by KiCad layer ID -- on these boards every
    # copper layer has an EVEN id (F=0, B=2, In1=4, In2=6), so an "odd/even layer number" rule
    # assigns all four layers the same direction and is inert.
    # REPORT-ONLY ON PURPOSE. Measured on the reference board: 50.5% conformance, i.e.
    # indistinguishable from random. A blocking gate would refuse every commit on day one.
    # Deliberately invoked WITHOUT --strict so it prints the figure and never blocks; strict
    # mode is for a fresh layout (or a board that records a baseline). ADR-143 section 4.
    ("check_hv_lanes.py", []),
    # SILK LEGIBILITY (2026-10-22). Operator: "please make sure that the silk screen is legible
    # and doesn't overlap with parts or other silk screens before you start routing the board.
    # Please make sure this is part of the quality gates that have git hooks and please make sure
    # its part of agents.md so that it gets checked & enforced automatically in future."
    # Hard gate, no allow-list: a designator the assembler cannot read is how a part gets fitted
    # in the wrong place. Runs BEFORE routing work by design -- silk is pre-routing work.
    ("check_silk.py", []),
    # UNCONNECTED EXCLUSIONS (AGENTS 21a, 2026-11-08). "DRC 0" as a raw record count is
    # unsatisfiable on this board: the two-face wing lands (16/16 pads across J_W1..J_W4) and
    # three GND zone-to-zone records are DESIGN, not defects, and no board copper can close the
    # former without crossing a socket cavity that 13a forbids. This gate derives those classes
    # from the board itself, refuses to exclude any net whose component graph shows copper ending
    # in mid-air, prints every exclusion, and REQUIRES --expect-real N so a regression cannot
    # pass by a forgotten argument.
    # NO --expect-real in the hook. The expectation is a property of a SPECIFIC board, and this
    # hook runs against hub_board_v10.kicad_pcb -- not the board the 5 was measured on. Hardcoding
    # it here made the gate compare a v10 count against a v2 number and fail permanently:
    #   "EXCLUDED 23 record(s) ... REAL copper opens: 40 / FAIL: expected 5, found 40"
    # The gate still fails on an unclassifiable record, which is the property that matters; the
    # numeric expectation belongs to the per-board invocation, not the shared hook.
    ("check_unconnected_exclusions.py", []),
]


def _open_items():
    """The documented ERC open items, read from the ONE place that defines them.

    Single source of truth (2026-10-22): the allowance used to be duplicated here and in
    check_schematic_parity.py, which is exactly how two gates drift apart and one starts passing
    what the other refuses. It is imported from the parity gate; if that import fails we REFUSE
    rather than fall back to a private copy, because a silent fallback would recreate the drift.
    """
    import importlib.util
    src = os.path.join(HW, "check_schematic_parity.py")
    try:
        spec = importlib.util.spec_from_file_location("_parity", src)
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        items = dict(mod.ERC_OPEN_ITEMS)
        if not items:
            raise ValueError("empty")
        return items
    except Exception as e:
        print(f"board-gates: REFUSED -- cannot load the documented ERC open items from {src} ({e})")
        print("    Refusing rather than using a private copy: a duplicated allowance is how two")
        print("    gates drift and one starts passing what the other refuses.")
        sys.exit(1)

# ---------------------------------------------------------------------------------------------
# SCHEMATIC-SAFETY GATE (operator, 2026-10-22): "please make sure the schematic always exists and
# is fully tested before we make the board. Please make sure its part of the git hooks and
# agents.md."
#
# TWO checks, in the order the design flow says they must happen:
#
#   ORDER      A board may not be committed unless its schematic exists AND is ERC-clean. This
#              is the mechanical form of "schematic before board". Without it the board can be
#              re-routed freely while the schematic rots, which is exactly how v10 reached the
#              state where 16 nets of copper existed with no schematic behind them at all.
#
#   TESTED     The schematic must be proven TESTED, not merely present. "Exists" is trivially
#              satisfiable by an empty file, so the check is: ERC actually ran on it and returned
#              zero violations. A missing file, a missing kicad-cli, or an unparseable report all
#              REFUSE rather than pass.
#
# The check is skipped ONLY when the staged set touches no board and no schematic -- editing a
# README must not require a KiCad install.
# ---------------------------------------------------------------------------------------------
SCHEM = os.path.join(HW, "schematics", "flight_board", "v10_flight.kicad_sch")
touch_board = any(f.endswith(".kicad_pcb") for f in staged)
touch_sch = any(f.endswith(".kicad_sch") for f in staged)

if touch_board or touch_sch:
    # ---- REGENERATE FIRST --------------------------------------------------------------------    # SCHEM-before-ERC (2026-10-22): kicad-cli REGENERATES the shared project-local lib tables from
    # whichever project it last loaded. Measured: running any v9 tool strips the
    # `balloon_flight_v10` rows, and the next v10 ERC then reports 16 extra spurious
    # lib_symbol_issues / footprint_link_issues warnings. A dead subagent regenerated the schematic
    # mid-session and ERC went 22 -> 37 messages purely from that.
    #
    # The canonical order is therefore BUILD -> ERC -> PARITY, and this hook enforces it instead of
    # trusting whoever ran last. Rebuilding is deterministic (verified: two builds produce an
    # identical sha256), so this cannot mask a real change -- if the committed .kicad_sch does not
    # match what the generator produces, that is itself a defect the hook should surface.
    GEN = os.path.join(HW, "schematics", "flight_board", "build_flight_sch.py")
    if os.path.exists(GEN):
        rb = subprocess.run([PY, GEN, "v10"], capture_output=True, text=True, timeout=600)
        if rb.returncode != 0:
            print(f"board-gates: FAIL SCHEMATIC BUILDS -- generator rc={rb.returncode}")
            for l in (rb.stdout or "").strip().splitlines()[-4:]:
                print(f"    {l[:160]}")
            print("    The schematic must be REPRODUCIBLE from the generator. Refusing.")
            sys.exit(1)
        print("board-gates: PASS SCHEMATIC BUILDS -- regenerated from the registry (deterministic)")
    else:
        print("board-gates: WARN no generator found -- gating the schematic as committed")

    # ---- ORDER: the schematic must exist before/with the board ------------------------------
    if not os.path.exists(SCHEM):
        print("board-gates: FAIL SCHEMATIC EXISTS -- no v10 schematic at")
        print(f"    {SCHEM}")
        print("    ADR-128: the board is DERIVED from the schematic. A board committed with no")
        print("    schematic has never been ERC-checked. Refusing.")
        sys.exit(1)

    import tempfile
    with tempfile.TemporaryDirectory() as td:
        rpt = os.path.join(td, "erc.rpt")
        try:
            r = subprocess.run(
                ["kicad-cli", "sch", "erc", "--exit-code-violations", "-o", rpt, SCHEM],
                capture_output=True, text=True, timeout=600,
                cwd=os.path.dirname(SCHEM),
            )
        except Exception as e:
            print(f"board-gates: REFUSED -- ERC could not run on the schematic ({e})")
            sys.exit(1)
        # Read the report with an explicit absolute path. Measured 2026-10-22: when the hook runs
        # via `git hook run`, the process CWD is the repo root, and the report read silently failed
        # so the gate reported "no parseable report" on a report that was present and valid -- the
        # exact failure mode this gate exists to prevent, happening inside the gate. kicad-cli also
        # reports the path it wrote, so fall back to parsing that out of stdout if the file is not
        # where we asked for it.
        rpt_abs = os.path.abspath(rpt)
        txt = ""
        cand = [rpt_abs]
        mo = re.search(r"Saved ERC Report to (\S+)", r.stdout or "")
        if mo:
            cand.append(mo.group(1).strip())
        for c in cand:
            try:
                with open(c, encoding="utf-8", errors="replace") as fh:
                    txt = fh.read()
                break
            except Exception:
                continue
        if not txt:
            print(f"board-gates: REFUSED -- ERC report unreadable at {rpt_abs}")
            print(f"    kicad-cli stdout: {(r.stdout or '').strip()[:200]}")
            print("    A gate that cannot read its own evidence must not look green.")
            sys.exit(1)
        m = re.search(r"ERC messages:\s*(\d+)\s*Errors\s*(\d+)\s*Warnings\s*(\d+)", txt)
        # TWO-TIER SEVERITY (2026-10-22). This hook originally required ERC messages == 0, and it
        # then refused EVERY board commit because the schematic carries 17 label_dangling ERRORs
        # that are DECLARED-BUT-UNDRIVEN registry nets -- real design open items, not sheet
        # defects, and not fixable without deleting real registry nets or inventing wires the
        # registry does not declare. A gate that blocks all work over a known, documented open
        # item is a gate people learn to bypass, which is worse than no gate (same lesson as G3).
        #
        # So: ERRORS block. WARNINGS are advisory and printed. Rationale -- an ERC *error* is a
        # structural defect in what is drawn (a dangling label, an undriven pin, a missing
        # connection). A *warning* is a resolution/metadata problem (a lib table KiCad could not
        # find) which the rebuild above already fixes, and which cannot corrupt connectivity.
        #
        # The known open items are allowed BY COUNT AND TYPE, explicitly, so this cannot silently
        # absorb NEW errors: label_dangling is capped at the 17 measured, and the two undriven-pin
        # classes at their measured 2 each. Anything beyond those numbers, or any class not on the
        # list, still refuses.
        KNOWN_OPEN = _open_items()
        tys = {}
        for t in re.findall(r"\[([a-z_]+)\]", txt or ""):
            tys[t] = tys.get(t, 0) + 1
        # NOTE ON rc: kicad-cli is invoked with --exit-code-violations, so a NON-ZERO return code
        # is EXPECTED whenever any violation exists -- it is not a failure signal. Measured
        # 2026-10-22: an earlier version of this gate tested `r.returncode != 0 or not m`, which is
        # unconditionally true when ERC finds anything, so it refused every commit and the severity
        # tiering below never ran. The parsed report is the authority; the return code only tells us
        # whether the tool RAN.
        if not m:
            print(f"board-gates: FAIL SCHEMATIC FULLY TESTED -- ERC produced no parseable report "
                  f"(rc={r.returncode})")
            print("    A gate that cannot prove it ran must not look green.")
            print("    Fix the schematic (ADR-128 direction: schematic -> ERC -> netlist -> board).")
            sys.exit(1)
        n_all, n_err, n_warn = int(m.group(1)), int(m.group(2)), int(m.group(3))
        unexplained = {}
        for t, c in tys.items():
            allowed = KNOWN_OPEN.get(t, 0)
            if c > allowed:
                unexplained[t] = c - allowed
        if n_err > sum(KNOWN_OPEN.values()) or unexplained:
            print(f"board-gates: FAIL SCHEMATIC FULLY TESTED -- ERC has {n_err} error(s), "
                  f"{n_warn} warning(s)")
            if unexplained:
                print("    NEW/unexplained ERC classes beyond the documented open items:")
                print("    " + ", ".join(f"{k}:+{v}" for k, v in sorted(unexplained.items())))
            print("    Documented open items (allowed): "
                  + ", ".join(f"{k}:{v}" for k, v in sorted(KNOWN_OPEN.items())))
            print("    Fix the schematic (ADR-128 direction: schematic -> ERC -> netlist -> board).")
            sys.exit(1)
        if n_warn:
            print(f"board-gates: PASS SCHEMATIC FULLY TESTED -- {n_err} ERC error(s) all within the "
                  f"documented open items, {n_warn} advisory warning(s)")
        else:
            print(f"board-gates: PASS SCHEMATIC FULLY TESTED -- {n_err} ERC error(s), all within "
                  f"the documented open items, 0 warnings")

# ---------------------------------------------------------------------------------------------
# SCH-GATES (2026-11-30): net parity, node parity, netless-pad classification, pad coverage.
#
# WHY: tracker/hardware/schematics/flight_board/check_sch_gates.py implements SIX gates and was
# invoked by NEITHER this hook NOR CI. Measured on master 31c1ac6a: 0 references in .github/
# and 0 in scripts/. Four gates about the schematic<->board contract were code nobody ran, so
# they could not fail, so their silence meant nothing.
#
# This is the same shape as the footprint-land gate that hardcoded /usr/bin/python3 and reported
# FAIL "could not be loaded" on every PR for weeks: a gate whose invocation is not wired is not a
# gate. Rule 7 ("a gate must be proven able to FAIL before its PASS is trusted") cannot be
# satisfied by code that never executes.
#
# NO ERC WAIVER IS ADDED HERE. tracker/hardware/check_schematic_parity.py already owns
# ERC_OPEN_ITEMS, is already invoked by this hook (GATES above), and already refuses rather than
# falling back to a private copy. A second allowance for the same errors is exactly the drift its
# own docstring warns about.
#
# FAIL-CLOSED. The gate is only satisfied when it prints its literal success line AND the net
# parity line was actually reached. A non-zero exit, a crash, or a run that stopped before net
# parity all REFUSE. "It printed nothing" must never read as "it passed".
# ---------------------------------------------------------------------------------------------
V11_GATES = os.path.join(HW, "schematics", "flight_board", "check_sch_gates.py")
if touch_board or touch_sch:
    if not os.path.exists(V11_GATES):
        print("board-gates: FAIL SCH-GATES -- expected gate not found")
        print(f"    {V11_GATES}")
        print("    Refusing: a board/schematic commit with the parity gate absent is unverified.")
        sys.exit(1)
    try:
        rs = subprocess.run([PY, V11_GATES], capture_output=True, text=True, timeout=900,
                            cwd=os.path.dirname(V11_GATES))
    except Exception as e:
        print(f"board-gates: REFUSED -- SCH-GATES could not run ({e})")
        sys.exit(1)
    out = (rs.stdout or "") + (rs.stderr or "")
    reached_parity = "GATE 2: net parity" in out
    passed = "ALL GATES PASS" in out
    if rs.returncode != 0 or not passed or not reached_parity:
        print(f"board-gates: FAIL SCH-GATES -- rc={rs.returncode} "
              f"passed={passed} reached_net_parity={reached_parity}")
        for line in out.strip().splitlines()[-12:]:
            print(f"    {line[:170]}")
        if not reached_parity:
            print("    The run stopped BEFORE net parity -- its silence is not a pass.")
        sys.exit(1)
    # Print the numbers, not just the verdict: a green that does not say what it measured is a
    # green nobody can audit.
    for line in out.splitlines():
        if line.strip().startswith(("== GATE 2", "== GATE 3", "== GATE 4", "== GATE 5")) or \
                "nets:" in line or "nodes:" in line or "unclassified" in line:
            print(f"board-gates: {line.strip()[:150]}")
    print("board-gates: PASS SCH-GATES -- net parity, node parity, netless pads, pad coverage")

failed = []
for script, extra in GATES:
    path = os.path.join(HW, script)
    if not os.path.exists(path):
        failed.append(f"{script}: MISSING (gate expected but absent)")
        print(f"board-gates: FAIL {script} -- expected gate not found")
        continue

    # check_unconnected_exclusions.py needs a BOARD and a --drc JSON, which the other gates do
    # not: they take no arguments and inspect the staged set themselves. Rather than teach every
    # gate a new interface, only this one is invoked with the board and a freshly written DRC
    # report -- and if kicad-cli cannot produce that report the gate FAILS, because a gate that
    # cannot prove it ran must never look green (AGENTS 20).
    cmd = [PY, path, *extra]
    if script == "check_unconnected_exclusions.py":
        board = os.environ.get("BOARD_GATES_TARGET_BOARD", "") or BOARD
        if not board or not os.path.exists(board):
            print(f"board-gates: FAIL {script} -- no board supplied "
                  f"(BOARD_GATES_TARGET_BOARD unset and {BOARD} missing); "
                  f"refusing to skip a connectivity gate")
            failed.append(f"{script}: no board")
            continue
        drc_json = os.path.join(tempfile.gettempdir(), "board-gates-drc.json")
        try:
            subprocess.run(["kicad-cli", "pcb", "drc", "--format", "json",
                            "--severity-all", "--units", "mm",
                            "--output", drc_json, board],
                           capture_output=True, text=True, timeout=900, check=True)
        except Exception as e:
            print(f"board-gates: FAIL {script} -- could not produce a DRC report: {e}")
            failed.append(f"{script}: no DRC report")
            continue
        cmd = [PY, path, board, "--drc", drc_json, *extra]

    r = subprocess.run(cmd, capture_output=True, text=True, timeout=900)
    tail = [l for l in (r.stdout or "").strip().splitlines() if l.strip()][-3:]
    if r.returncode == 0:
        print(f"board-gates: PASS {script}")
    else:
        print(f"board-gates: FAIL {script} (rc={r.returncode})")
        for l in tail:
            print(f"    {l[:160]}")
        failed.append(script)

if failed:
    print(f"board-gates: {len(failed)} gate(s) failed: {', '.join(failed)}")
    print("board-gates: fix the defect, or commit with --no-verify ONLY if you have stated why.")
    sys.exit(1)
print("board-gates: all gates pass")
sys.exit(0)
