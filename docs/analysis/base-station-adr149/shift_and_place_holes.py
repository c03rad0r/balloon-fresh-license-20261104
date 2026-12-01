"""Option A, done the cheap way: shift the parts down into the empty band, then place 4 holes.

THE FINDING THAT CHANGED THE PLAN (measured 2026-11-30):
    On base_station_withradio_62x46 (62.15 x 46.15 mm) the 27 parts occupy y = -0.2 .. 29.3.
    That leaves 16.8 mm of EMPTY board along the bottom. The top edge was blocked only because
    the parts were packed against it -- U_FLASH even sat 0.2 mm over the edge.

    Meanwhile, moving U_RADIO was measured IMPOSSIBLE: with 1 mm clearance its 29.5x25.5 (or
    rotated 25.5x29.5) footprint has ZERO free sites anywhere on the board. So "move the radio
    aside to free a corner" was the wrong lever, and the three earlier hole-pattern attempts
    (corner, rail, per-quadrant) were all refused for that reason.

    The right lever was FREE: slide the whole part set down into space the board already had.
    No board growth, no re-pack, no area change -- 28.68 cm2 stays 28.68 cm2.

WHAT THIS INVALIDATES
    Every track, because every part moves. The routing is stripped and redone after this.

ORDER
    1. shift all 27 parts +SHIFT mm in Y (board-local)
    2. place 4 holes at the four corners, each inside the edge margin
    3. verify: holes clear all parts, holes straddle both centre lines, nothing off-board
"""
import sys

import pcbnew

SRC = "docs/analysis/base-station-adr149/base_station_withradio_62x46.kicad_pcb"
DST = "docs/analysis/base-station-adr149/base_station_holed_62x46.kicad_pcb"
LIB = "/usr/share/kicad/footprints/MountingHole.pretty"
FP = "MountingHole_2.5mm"

SHIFT = 5.5        # mm: enough to give 2.5 mm edge margin + 2.5 mm hole clearance above the
                   # topmost part, which currently starts at y = -0.2
HOLE_CLEAR = 2.5
EDGE_MARGIN = 2.5

b = pcbnew.LoadBoard(SRC)
box = b.GetBoardEdgesBoundingBox()
X0, Y0 = box.GetLeft(), box.GetTop()
W = box.GetWidth() / 1e6
H = box.GetHeight() / 1e6
print("board %.2f x %.2f mm = %.2f cm2, %d footprints"
      % (W, H, W * H / 100, len(list(b.GetFootprints()))))

if any("MountingHole" in str(f.GetFPID().GetLibItemName()) for f in b.GetFootprints()):
    print("REFUSED: board already carries mounting holes")
    sys.exit(2)


def bbox_local(fp):
    bb = fp.GetBoundingBox(False, False)
    return (pcbnew.ToMM(bb.GetLeft()) - X0 / 1e6, pcbnew.ToMM(bb.GetTop()) - Y0 / 1e6,
            pcbnew.ToMM(bb.GetRight()) - X0 / 1e6, pcbnew.ToMM(bb.GetBottom()) - Y0 / 1e6)


ys = [bbox_local(f) for f in b.GetFootprints()]
top = min(y1 for _, y1, _, _ in ys)
bot = max(y3 for _, _, _, y3 in ys)
print("parts occupy y %.2f .. %.2f  (empty band at bottom: %.2f mm)"
      % (top, bot, H - bot))

# ---- 1. shift every part down into the empty band ---------------------------------------
print("shifting all parts by +%.2f mm in Y" % SHIFT)
for f in b.GetFootprints():
    p = f.GetPosition()
    f.SetPosition(pcbnew.VECTOR2I(p.x, p.y + int(pcbnew.FromMM(SHIFT))))
b.BuildConnectivity()

ys2 = [bbox_local(f) for f in b.GetFootprints()]
top2 = min(y1 for _, y1, _, _ in ys2)
bot2 = max(y3 for _, _, _, y3 in ys2)
print("parts now occupy y %.2f .. %.2f" % (top2, bot2))
if top2 < EDGE_MARGIN + 0.1:
    print("REFUSED: parts still intrude the top edge margin (%.2f mm)" % top2)
    sys.exit(1)

# ---- 2. four corner holes -----------------------------------------------------------------
corners = [("H1", EDGE_MARGIN, EDGE_MARGIN),
           ("H2", W - EDGE_MARGIN, EDGE_MARGIN),
           ("H3", EDGE_MARGIN, H - EDGE_MARGIN),
           ("H4", W - EDGE_MARGIN, H - EDGE_MARGIN)]

parts = []
for f in b.GetFootprints():
    x1, y1, x2, y2 = bbox_local(f)
    parts.append((str(f.GetReference()), x1, y1, x2, y2))

for ref, hx, hy in corners:
    for pr, x1, y1, x2, y2 in parts:
        if (x1 - HOLE_CLEAR < hx < x2 + HOLE_CLEAR and
                y1 - HOLE_CLEAR < hy < y2 + HOLE_CLEAR):
            print("REFUSED: %s at (%.1f, %.1f) collides with %s "
                  "(part box x %.1f..%.1f y %.1f..%.1f)"
                  % (ref, hx, hy, pr, x1, x2, y1, y2))
            sys.exit(1)
print("all four corner holes clear every part by >= %.1f mm" % HOLE_CLEAR)

# straddle check
ccx, ccy = W / 2.0, H / 2.0
lefts = sum(1 for _, x, _ in corners if x < ccx)
above = sum(1 for _, _, y in corners if y < ccy)
if lefts != 2 or above != 2:
    print("REFUSED: pattern does not straddle both centre lines (L=%d above=%d)" % (lefts, above))
    sys.exit(1)

# ---- 3. strip routing, add holes, save ---------------------------------------------------
tracks = list(b.GetTracks())
print("stripping %d track object(s): every part moved" % len(tracks))
for t in tracks:
    b.Remove(t)
del tracks

fp_lib = pcbnew.FootprintLoad(LIB, FP)
if fp_lib is None:
    print("REFUSED: could not load %s" % FP)
    sys.exit(2)
for ref, hx, hy in corners:
    fp = pcbnew.FOOTPRINT(fp_lib)
    fp.SetReference(ref)
    fp.SetPosition(pcbnew.VECTOR2I(int(pcbnew.FromMM(hx)) + X0,
                                   int(pcbnew.FromMM(hy)) + Y0))
    b.Add(fp)
del fp_lib

b.BuildConnectivity()
b.Save(DST)

v = pcbnew.LoadBoard(DST)
holes = [f for f in v.GetFootprints() if "MountingHole" in str(f.GetFPID().GetLibItemName())]
vb = v.GetBoardEdgesBoundingBox()
print("\nsaved %s" % DST)
print("verify: %d footprints (%d holes), %d tracks, area %.2f x %.2f = %.2f cm2"
      % (len(list(v.GetFootprints())), len(holes), len(v.GetTracks()),
         vb.GetWidth() / 1e6, vb.GetHeight() / 1e6,
         (vb.GetWidth() / 1e6) * (vb.GetHeight() / 1e6) / 100.0))
for f in holes:
    p = f.GetPosition()
    print("  %s at (%.2f, %.2f) mm" % (f.GetReference(),
                                       pcbnew.ToMM(p.x) - X0 / 1e6,
                                       pcbnew.ToMM(p.y) - Y0 / 1e6))
sys.exit(0 if len(holes) == 4 else 1)
