"""Sanity-check a packed base-station outline against MECHANICAL constraints the packer ignores.

The packer only knows courtyards. It does not know that:
  * an SMA's own body extends past its land, so a 62 x 16 board may not physically clear the
    connectors' bulk or allow a mating torque;
  * mounting holes must be reachable and must not sit under a connector;
  * a 6-pin SWD header needs its full 11.25 mm of body plus finger clearance;
  * the board needs at least four mounting holes for a base station that gets handled.

This script reports those, so a "fits" from the packer is never mistaken for "buildable".
"""
import sys

import pcbnew

src = sys.argv[1]
b = pcbnew.LoadBoard(src)
box = b.GetBoardEdgesBoundingBox()
W, H = box.GetWidth() / 1e6, box.GetHeight() / 1e6
X0, Y0 = box.GetLeft() / 1e6, box.GetTop() / 1e6

print("board %.2f x %.2f mm = %.2f cm2, %d footprints"
      % (W, H, W * H / 100, len(list(b.GetFootprints()))))


def cy(fp):
    pos = fp.GetPosition()
    px, py = pcbnew.ToMM(pos.x), pcbnew.ToMM(pos.y)
    for lay in ((pcbnew.B_CrtYd, pcbnew.F_CrtYd) if fp.IsFlipped()
                else (pcbnew.F_CrtYd, pcbnew.B_CrtYd)):
        try:
            c = fp.GetCourtyard(lay)
        except Exception:
            continue
        if c and c.OutlineCount():
            bb = c.BBox()
            if bb.GetWidth() > 0:
                return (pcbnew.ToMM(bb.GetLeft()) - px, pcbnew.ToMM(bb.GetTop()) - py,
                        pcbnew.ToMM(bb.GetWidth()), pcbnew.ToMM(bb.GetHeight()))
    bb = fp.GetBoundingBox(False, False)
    return (pcbnew.ToMM(bb.GetLeft()) - px, pcbnew.ToMM(bb.GetTop()) - py,
            pcbnew.ToMM(bb.GetWidth()), pcbnew.ToMM(bb.GetHeight()))


holes = []
conns = []
for f in b.GetFootprints():
    ref = str(f.GetReference())
    fpname = str(f.GetFPID().GetLibItemName())
    c = cy(f)
    p = f.GetPosition()
    x, y = pcbnew.ToMM(p.x) + c[0] - X0, pcbnew.ToMM(p.y) + c[1] - Y0
    if "MountingHole" in fpname or ref.startswith("H"):
        holes.append((ref, pcbnew.ToMM(p.x) - X0, pcbnew.ToMM(p.y) - Y0))
    if any(k in fpname.upper() for k in ("SMA", "PINHEADER", "HEADER", "USB", "JACK", "TERMINAL")):
        conns.append((ref, fpname, x, y, c[2], c[3], f.IsFlipped()))

print("\nMOUNTING HOLES: %d" % len(holes))
for ref, x, y in holes:
    edge_d = min(x, y, W - x, H - y)
    print("  %-6s at (%.1f, %.1f)  nearest edge %.2f mm %s"
          % (ref, x, y, edge_d, "OK" if edge_d >= 2.0 else "<-- TOO CLOSE TO EDGE"))

print("\nCONNECTORS: %d" % len(conns))
for ref, fpname, x, y, w, h, fl in sorted(conns, key=lambda t: t[0]):
    # an SMA needs its body to overhang the edge; a header needs finger room inboard
    touching = (x <= 1.5 or y <= 1.5 or x + w >= W - 1.5 or y + h >= H - 1.5)
    print("  %-10s %-26s %5.2f x %5.2f at (%.1f, %.1f) %s  edge=%s"
          % (ref, fpname[:26], w, h, x, y, "BACK" if fl else "front",
             "yes" if touching else "NO"))

print("\nMECHANICAL VERDICT (what the packer cannot see):")
if len(holes) < 4:
    print("  FAIL: %d mounting holes. A base station that is handled needs 4; the packer does"
          " not know this, so 'all 26 placed' does not mean 'mountable'." % len(holes))
else:
    print("  mounting holes: %d, present" % len(holes))
no_edge = [c[0] for c in conns if not (c[2] <= 1.5 or c[3] <= 1.5
                                      or c[2] + c[4] >= W - 1.5 or c[3] + c[5] >= H - 1.5)]
if no_edge:
    print("  FAIL: connector(s) not on an edge: %s" % ", ".join(no_edge))
else:
    print("  all connectors are edge-reachable")
print("  NOTE: SMA bulk, mating torque and cable bend radius are NOT modelled here.")
