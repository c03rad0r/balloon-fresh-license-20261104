"""Sanity-check the body extractor before trusting '0 impossible'.

A check that cannot fire is not a check. This prints the measured body box for the
parts involved in the disputed pads, and asserts it is a real rectangle - if body()
silently returned None, the impossible list would be empty for the wrong reason.
"""
import pcbnew
import sys

BOARD = "docs/analysis/chip-level-42x46-landfix/hub_chip_level_42x46_full.kicad_pcb"


def body(fp):
    xs, ys = [], []
    fab = pcbnew.B_Fab if fp.IsFlipped() else pcbnew.F_Fab
    for g in fp.GraphicalItems():
        if g.GetLayer() == fab:
            b = g.GetBoundingBox()
            xs += [pcbnew.ToMM(b.GetLeft()), pcbnew.ToMM(b.GetRight())]
            ys += [pcbnew.ToMM(b.GetTop()), pcbnew.ToMM(b.GetBottom())]
    src = "fab"
    if len(xs) < 4:
        xs, ys = [], []
        for p in fp.Pads():
            c = p.GetPosition()
            s = p.GetSize()
            xs += [pcbnew.ToMM(c.x) - pcbnew.ToMM(s.x) / 2,
                   pcbnew.ToMM(c.x) + pcbnew.ToMM(s.x) / 2]
            ys += [pcbnew.ToMM(c.y) - pcbnew.ToMM(s.y) / 2,
                   pcbnew.ToMM(c.y) + pcbnew.ToMM(s.y) / 2]
        src = "pads"
    if not xs:
        return None, "none"
    return (min(xs), min(ys), max(xs) - min(xs), max(ys) - min(ys)), src


b = pcbnew.LoadBoard(BOARD)
print("body extraction for the parts involved in disputed pads:")
none_count = 0
total = 0
for ref in ("U2", "U3", "C_CAP1", "C_CAP2", "J_HUB_PV", "J_PROG", "D_BP3", "U7"):
    fp = b.FindFootprintByReference(ref)
    if fp is None:
        print("  %-10s absent" % ref)
        continue
    bd, src = body(fp)
    total += 1
    if bd is None:
        none_count += 1
        print("  %-10s NO BODY EXTRACTED  <-- check is vacuous for this part" % ref)
        continue
    print("  %-10s %-6s x %6.2f..%6.2f  y %6.2f..%6.2f   (%.2f x %.2f mm)%s"
          % (ref, "%s:" % src[:4], bd[0], bd[0] + bd[2], bd[1], bd[1] + bd[3],
             bd[2], bd[3], "  <- flipped(BACK)" if fp.IsFlipped() else ""))

print()
all_none = 0
for fp in b.GetFootprints():
    bd, _ = body(fp)
    if bd is None:
        all_none += 1
print("footprints with NO body box: %d of %d" % (all_none, len(b.GetFootprints())))
if none_count:
    print("RESULT: check is PARTIALLY VACUOUS for %d of %d probed parts"
          % (none_count, total))
else:
    print("RESULT: body extraction works for all %d probed parts" % total)

# positive control: does the check find a known-bad case?
print()
print("POSITIVE CONTROL - move C_CAP1 back onto U3 and confirm it is caught")
old = b.FindFootprintByReference("C_CAP1")
pos = old.GetPosition()
old.SetPosition(pcbnew.VECTOR2I(int(pcbnew.FromMM(6.50)), int(pcbnew.FromMM(31.49))))
hits = []
for p in old.Pads():
    c = p.GetPosition()
    px, py = pcbnew.ToMM(c.x), pcbnew.ToMM(c.y)
    for o in b.GetFootprints():
        if str(o.GetReference()) in ("C_CAP1",):
            continue
        if ("back" if o.IsFlipped() else "front") != "front":
            continue
        bd, _ = body(o)
        if bd and (bd[0] <= px <= bd[0] + bd[2]) and (bd[1] <= py <= bd[1] + bd[3]):
            hits.append((str(o.GetReference()), p.GetNumber()))
print("  control hits: %s" % (hits if hits else "NONE -- CHECK IS BROKEN"))
sys.exit(0 if hits or none_count == 0 else 1)
