"""Map the 42x52 board's clearance defects: which pads collide, and how much edge room exists.

Prints, per conflicting pair, the pad centres and the overlap depth, plus each wing
socket's position relative to the board edge it should be launching from.
"""
import pcbnew

P = "docs/analysis/chip-level-42x52-landfix/hub_chip_level_42x52_full.kicad_pcb"
b = pcbnew.LoadBoard(P)
mm = pcbnew.ToMM
be = b.GetBoardEdgesBoundingBox()
X0, Y0 = mm(be.GetLeft()), mm(be.GetTop())
W, H = mm(be.GetWidth()), mm(be.GetHeight())
print("board %.2f x %.2f  origin (%.2f, %.2f)" % (W, H, X0, Y0))

refs = {str(f.GetReference()): f for f in b.GetFootprints()}

print("\n=== wing sockets: where are they, and which edge is nearest? ===")
for r in ("J_W1", "J_W2", "J_W3", "J_W4"):
    f = refs.get(r)
    if f is None:
        print("  %-6s ABSENT" % r)
        continue
    pos = f.GetPosition()
    px, py = mm(pos.x), mm(pos.y)
    pads = list(f.Pads())
    xs = [mm(p.GetPosition().x) for p in pads]
    ys = [mm(p.GetPosition().y) for p in pads]
    print("  %-6s origin (%6.2f,%6.2f)  pads x %6.2f..%6.2f  y %6.2f..%6.2f  side=%s"
          % (r, px, py, min(xs), max(xs), min(ys), max(ys),
             "BACK" if f.IsFlipped() else "front"))
    d = {"left": min(xs) - X0, "right": (X0 + W) - max(xs),
         "top": min(ys) - Y0, "bottom": (Y0 + H) - max(ys)}
    nearest = min(d, key=d.get)
    print("         edge gaps: L %.2f R %.2f T %.2f B %.2f  -> nearest %s (%.2f mm)"
          % (d["left"], d["right"], d["top"], d["bottom"], nearest, d[nearest]))

print("\n=== the colliding partners ===")
for r in ("U3", "U2", "J2"):
    f = refs.get(r)
    if f is None:
        continue
    pos = f.GetPosition()
    xs = [mm(p.GetPosition().x) for p in f.Pads()]
    ys = [mm(p.GetPosition().y) for p in f.Pads()]
    print("  %-4s '%s' at (%6.2f,%6.2f)  pads x %6.2f..%6.2f  y %6.2f..%6.2f  %s"
          % (r, str(f.GetValue())[:14], mm(pos.x), mm(pos.y),
             min(xs), max(xs), min(ys), max(ys),
             "BACK" if f.IsFlipped() else "front"))
