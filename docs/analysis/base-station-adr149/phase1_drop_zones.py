"""Phase 1: drop zone fills. Own process. See run_phases.py for why."""
import sys

import pcbnew

src, dst = sys.argv[1], sys.argv[2]
b = pcbnew.LoadBoard(src)
n = len(b.Zones())
print("zones before: %d" % n)
if n:
    zones = list(b.Zones())
    for z in zones:
        b.Remove(z)
    del zones
print("zones after removal call: %d" % len(b.Zones()))
b.Save(dst)
print("saved %s" % dst)
