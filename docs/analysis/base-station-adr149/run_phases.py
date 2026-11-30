"""Phase driver: run each mutation in its OWN PROCESS, because pcbnew corrupts the board.

MEASURED 2026-11-30. Every in-process workaround failed:
    b.Remove(fp)  then  b.GetDrawings()   -> TypeError: 'SwigPyObject' object is not iterable
    b.Remove(fp); del b; b = LoadBoard()  -> AttributeError: 'SwigPyObject' object has no attribute 'Zones'
`del b` does not destroy the C++ BOARD; the Python name goes, the object leaks (pcbnew prints
"memory leak of type 'FOOTPRINT *'" on every removal). So the ONLY reliable structure is one
mutation class per OS process, with a save at the end of each and a fresh LoadBoard at the
start of the next.

    phase1_drop_zones.py   zones must go first: a stale GND fill keeps its old coordinates and
                           shorts to every pad that moves under it (ADR-120 R3)
    phase2_retire_rf.py    the 18 parts ADR-149 D2/D3 retired
    phase3_pack.py         re-pack 26 survivors into the target outline, then DRC

Usage:  python3 run_phases.py [W] [H]
"""
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = "tracker/hardware/base_station/base_station_v1_placed_v2.kicad_pcb"
W = sys.argv[1] if len(sys.argv) > 1 else "62"
H = sys.argv[2] if len(sys.argv) > 2 else "28"

OUT_DIR = os.path.join(HERE, "out")
os.makedirs(OUT_DIR, exist_ok=True)

p1 = os.path.join(OUT_DIR, "p1_nozones.kicad_pcb")
p2 = os.path.join(OUT_DIR, "p2_retired.kicad_pcb")
p3 = os.path.join(OUT_DIR, "base_station_adr149_%sx%s.kicad_pcb" % (W, H))

steps = [
    ("phase 1/3  drop zone fills", [sys.executable, os.path.join(HERE, "phase1_drop_zones.py"), SRC, p1]),
    ("phase 2/3  retire the ADR-149 RF chain", [sys.executable, os.path.join(HERE, "phase2_retire_rf.py"), p1, p2]),
    ("phase 3/3  re-pack + DRC", [sys.executable, os.path.join(HERE, "phase3_pack.py"), p2, p3, W, H]),
]

for label, cmd in steps:
    print("\n=== %s ===" % label, flush=True)
    r = subprocess.run(cmd, capture_output=True, text=True)
    tail = [ln for ln in (r.stdout or "").splitlines()
            if "memory leak" not in ln and "duplicate image handler" not in ln]
    for ln in tail[-14:]:
        print("   " + ln, flush=True)
    if r.returncode != 0:
        print("   PHASE FAILED rc=%d" % r.returncode, flush=True)
        errs = [ln for ln in (r.stderr or "").splitlines() if "memory leak" not in ln]
        for ln in errs[-12:]:
            print("   stderr: " + ln, flush=True)
        sys.exit(1)

print("\nOK -> %s" % p3)
