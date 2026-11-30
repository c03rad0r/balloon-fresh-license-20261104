"""Decide whether the 52 mm board's DRC copper items can mean anything yet.

A clearance/solder-mask review is only conclusive if the board is a CIRCUIT. This
reports the preconditions, so the review is either scheduled or explicitly deferred
on evidence rather than on opinion.
"""
import sys

import pcbnew

path = sys.argv[1] if len(sys.argv) > 1 else (
    "docs/analysis/chip-level-42x52-landfix/hub_chip_level_42x52_full.kicad_pcb")
b = pcbnew.LoadBoard(path)
mm = pcbnew.ToMM
be = b.GetBoardEdgesBoundingBox()
W, H = mm(be.GetWidth()), mm(be.GetHeight())

fps = list(b.GetFootprints())
pads = [p for f in fps for p in f.Pads()]
net_pads = [p for p in pads if p.GetNetCode() != 0]
tracks = list(b.GetTracks())
zones = b.GetAreaCount()

print(path)
print("board %.2f x %.2f = %.2f cm2" % (W, H, W * H / 100.0))
print("footprints %d, pads %d, pads WITH a net %d, nets %d"
      % (len(fps), len(pads), len(net_pads), b.GetNetCount()))
print("tracks %d, zones %d" % (len(tracks), zones))
print()
if len(net_pads) == 0 and len(tracks) == 0:
    print("VERDICT: placement-only. Clearance, solder_mask_bridge and")
    print("         copper_edge_clearance are NOT defects on this board -- every pad")
    print("         is net 0 and there is no copper. A clearance review now would")
    print("         review artifacts.")
else:
    print("VERDICT: has connectivity -- a clearance review is meaningful")

# what IS meaningful: silk legibility, and per-side occupancy
print()
for side in (False, True):
    n = sum(1 for f in fps if f.IsFlipped() == side)
    print("%-5s %d footprints" % ("back" if side else "front", n))
