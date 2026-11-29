"""Remove one footprint, then exit. Driven by a shell loop so each pcbnew load
happens in a fresh interpreter - repeated LoadBoard calls in one process return
stale swig proxies.
"""
import sys
import pcbnew

BOARD, VICTIM = sys.argv[1], sys.argv[2]
b = pcbnew.LoadBoard(BOARD)
if b is None:
    sys.exit("could not load %s" % BOARD)
fp = b.FindFootprintByReference(VICTIM)
if fp is None:
    sys.exit("no such footprint: %s" % VICTIM)
b.Remove(fp)
b.Save(BOARD)
c = pcbnew.LoadBoard(BOARD)
print("removed %s; %d footprints remain" % (VICTIM, len(c.GetFootprints())))
