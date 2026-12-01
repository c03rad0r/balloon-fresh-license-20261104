"""Option A: move U_RADIO (and clear the left edge), then place four holes, then re-route.

WHY U_RADIO AND NOT SOMETHING SMALLER (measured 2026-11-30 on base_station_withradio_62x46):
    U_RADIO   RFM96W breakout   x 1.3..30.8   y 1.3..26.8    29.5 x 25.5 mm
    That single part owns the whole lower-left quadrant. Measured: 0 clear candidate positions
    exist in that quadrant across a 57 x 41 mm search grid at 1 mm resolution. Two earlier
    hole-placement attempts (corner pattern, rail pattern) were refused for exactly this reason,
    so no hole pattern is possible until this part moves. It is the binding constraint.

THE MOVE
    U_RADIO goes to the right-hand side, in the y band 30..44 that the 62x46 board leaves free
    (measured: only R_EN/R_RUN/C_MCU1/C_X2/C_X1 sit at y=28.3..29.3 out there). Its 29.5 mm width
    does not fit in the 62-30.8=31.3 mm of remaining right-hand space along X, so it is rotated
    90 degrees, which turns 29.5 x 25.5 into 25.5 x 29.5 and fits the 31 mm band.

WHAT THIS INVALIDATES
    Every track touching U_RADIO. This script therefore DELETES the routing and re-routes with
    FreeRouting afterwards. A partial re-route around a moved part would leave copper that looks
    connected and is not.

ORDER OF OPERATIONS (each in its own process is NOT required here -- no Remove() of footprints,
only SetPosition/SetOrientation and a track strip, which does not corrupt the board object)
"""
import sys

import pcbnew

SRC = "docs/analysis/base-station-adr149/base_station_withradio_62x46.kicad_pcb"
DST = "docs/analysis/base-station-adr149/base_station_moved_62x46.kicad_pcb"

b = pcbnew.LoadBoard(SRC)
box = b.GetBoardEdgesBoundingBox()
X0, Y0 = box.GetLeft() / 1e6, box.GetTop() / 1e6
W, H = box.GetWidth() / 1e6, box.GetHeight() / 1e6
print("board %.2f x %.2f mm" % (W, H))

radio = b.FindFootprintByReference("U_RADIO")
if radio is None:
    print("REFUSED: U_RADIO not on this board")
    sys.exit(2)

def bb_of(fp):
    bb = fp.GetBoundingBox(False, False)
    return (pcbnew.ToMM(bb.GetLeft()) - X0, pcbnew.ToMM(bb.GetTop()) - Y0,
            pcbnew.ToMM(bb.GetRight()) - X0, pcbnew.ToMM(bb.GetBottom()) - Y0)

x1, y1, x2, y2 = bb_of(radio)
print("U_RADIO before: x %.1f..%.1f  y %.1f..%.1f  (%.1f x %.1f)"
      % (x1, x2, y1, y2, x2 - x1, y2 - y1))

# ---- target: rotate 90 deg so it fits the free right-hand band, then place it -------------
radio.SetOrientationDegrees(90.0)
rx1, ry1, rx2, ry2 = bb_of(radio)
rw, rh = rx2 - rx1, ry2 - ry1
print("after 90 deg rotation: %.1f x %.1f mm" % (rw, rh))

# free band on the right, below the y=29 small parts and above the bottom edge margin
TARGET_X = W - rw - 3.0      # 3 mm from the right edge
TARGET_Y = H - rh - 3.0      # 3 mm from the bottom edge
if TARGET_X < 32.0:
    print("REFUSED: rotated part would overlap the connector column (x=%.1f)" % TARGET_X)
    sys.exit(1)
print("target position: (%.1f, %.1f)" % (TARGET_X, TARGET_Y))

# TRAP (measured 2026-11-30): SetPosition() moves the footprint ORIGIN, not its bounding-box
# centre. U_RADIO's origin sits at (5.83, 2.56) while its bbox centre is (15.99, 13.99) -- an
# offset of (-10.16, -11.43) mm. Setting the position to a computed bbox centre therefore threw
# the part 10 mm off target and off the board (x up to 70.6 on a 62.15 mm board). Compute the
# origin-to-bbox offset first, then subtract it.
p_now = radio.GetPosition()
ox, oy = pcbnew.ToMM(p_now.x), pcbnew.ToMM(p_now.y)
bcx = ox + (rx1 + rx2) / 2.0 - (rx1 - (ox - X0)) * 0  # bbox centre in absolute mm
bcx = (rx1 + rx2) / 2.0
bcy = (ry1 + ry2) / 2.0
off_x = bcx - ox      # how far the bbox centre is right of the origin
off_y = bcy - oy
print("origin-to-bbox offset after rotation: (%.2f, %.2f) mm" % (off_x, off_y))
want_cx = TARGET_X + rw / 2.0
want_cy = TARGET_Y + rh / 2.0
centre = pcbnew.VECTOR2I(int(pcbnew.FromMM(want_cx - off_x + X0)),
                         int(pcbnew.FromMM(want_cy - off_y + Y0)))
radio.SetPosition(centre)
nx1, ny1, nx2, ny2 = bb_of(radio)
print("U_RADIO after:  x %.1f..%.1f  y %.1f..%.1f" % (nx1, nx2, ny1, ny2))

# ---- check the move against every other part --------------------------------------------
def cy_rel(fp):
    p = fp.GetPosition()
    px, py = pcbnew.ToMM(p.x), pcbnew.ToMM(p.y)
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


mine_c = cy_rel(radio)
mp = radio.GetPosition()
mine = (pcbnew.ToMM(mp.x) + mine_c[0] - X0, pcbnew.ToMM(mp.y) + mine_c[1] - Y0,
        mine_c[2], mine_c[3])
clash = []
for f in b.GetFootprints():
    if f.GetReference() == "U_RADIO":
        continue
    c = cy_rel(f)
    p = f.GetPosition()
    t = (pcbnew.ToMM(p.x) + c[0] - X0, pcbnew.ToMM(p.y) + c[1] - Y0, c[2], c[3])
    if (mine[0] < t[0] + t[2] - 0.01 and t[0] < mine[0] + mine[2] - 0.01
            and mine[1] < t[1] + t[3] - 0.01 and t[1] < mine[1] + mine[3] - 0.01):
        clash.append(str(f.GetReference()))
if clash:
    print("REFUSED: U_RADIO would collide with: %s" % ", ".join(clash))
    sys.exit(1)
print("clearance: no courtyard collision")

# ---- strip the routing: a moved part invalidates every track on it ---------------------
tracks = list(b.GetTracks())
print("stripping %d track object(s): the routing is invalidated by the move" % len(tracks))
for t in tracks:
    b.Remove(t)
del tracks
print("tracks now: %d" % len(b.GetTracks()))

b.BuildConnectivity()
b.Save(DST)
print("\nsaved %s" % DST)

v = pcbnew.LoadBoard(DST)
print("verify: %d footprints, %d tracks, %d nets"
      % (len(list(v.GetFootprints())), len(v.GetTracks()),
         len(v.GetNetInfo().NetsByNetcode()) - 1))
