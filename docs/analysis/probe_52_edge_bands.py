"""Is there 4 x 7.1 mm of clear edge band anywhere on the 52 mm board?

A wing socket's courtyard is ~7.1 x 9.7 mm. Four sockets need ~29 mm of edge. This
reports, for each of the four edges, the largest run of clear width at that edge.
"""
import pcbnew

P = "/tmp/board52_orig.kicad_pcb"
b = pcbnew.LoadBoard(P)
mm = pcbnew.ToMM
be = b.GetBoardEdgesBoundingBox()
X0, Y0 = mm(be.GetLeft()), mm(be.GetTop())
W, H = mm(be.GetWidth()), mm(be.GetHeight())
WING = ("J_W1", "J_W2", "J_W3", "J_W4")

courts = []
for f in b.GetFootprints():
    ref = str(f.GetReference())
    if ref in WING:
        continue
    for lay in (pcbnew.F_CrtYd, pcbnew.B_CrtYd):
        try:
            cy = f.GetCourtyard(lay)
            if cy and cy.OutlineCount():
                bb = cy.BBox()
                if bb.GetWidth() > 0:
                    courts.append((mm(bb.GetLeft()), mm(bb.GetTop()),
                                   mm(bb.GetRight()), mm(bb.GetBottom()), ref))
                break
        except Exception:
            continue

print("board %.2f x %.2f, %d non-wing courtyards" % (W, H, len(courts)))

SOCKET_W, SOCKET_H = 7.10, 9.70
BAND = 10.0     # depth from the edge a socket occupies

for name, test in (
    ("bottom", lambda c: c[3] > Y0 + H - BAND),
    ("top",    lambda c: c[1] < Y0 + BAND),
    ("left",   lambda c: c[0] < X0 + BAND),
    ("right",  lambda c: c[2] > X0 + W - BAND),
):
    intruders = sorted((c[0], c[2], c[4]) for c in courts if test(c))
    if name in ("bottom", "top"):
        span, along0 = W, X0
    else:
        span, along0 = H, Y0
    # merge occupied intervals and find the largest gap
    gaps, cur = [], along0
    for a, bx, ref in intruders:
        if a > cur:
            gaps.append((cur, a, a - cur))
        cur = max(cur, bx)
    if cur < along0 + span:
        gaps.append((cur, along0 + span, along0 + span - cur))
    gaps.sort(key=lambda g: -g[2])
    need = 4 * (SOCKET_W if name in ("bottom", "top") else SOCKET_H)
    print("\n%s edge: %d intruders, %d gaps" % (name, len(intruders), len(gaps)))
    for g in gaps[:3]:
        print("    free run %.2f..%.2f = %.2f mm" % (g[0], g[1], g[2]))
    biggest = gaps[0][2] if gaps else 0.0
    print("    largest %.2f mm  vs %.2f mm needed for FOUR sockets -> %s"
          % (biggest, need, "fits" if biggest >= need else "DOES NOT FIT"))
    print("    sockets that fit in the largest run: %d" % int(biggest // (SOCKET_W if name in ("bottom", "top") else SOCKET_H)))
