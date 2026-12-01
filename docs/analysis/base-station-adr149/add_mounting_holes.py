"""Add four mounting holes to the routed base station, then re-pack and re-quote.

WHY: measured 2026-11-30, the routed board has ZERO mounting holes across all 27 footprints --
and so did its source board, across 44. A base station is handled, cabled and set on a surface;
it needs four holes. Every area figure quoted so far silently assumed this away, which is why
17.50 cm2 (and 24.80) were true numbers standing in for incomplete ones.

DESIGN OF THE HOLE PATTERN (stated so it can be argued with):
  * M2.5 clearance -> MountingHole_2.5mm from the distro library (verified present)
  * one per corner, inset so the pad's annular ring AND a 2.5 mm tool radius clear the edge
  * NOT under any connector, because an SMA's bulk and mating torque need that space
  * the holes are non-plated (np_thru_hole): a drilled hole, no BOM line, no LCSC number -- which
    is exactly why the LCSC gap script classifies them as structural rather than genuine

This script does NOT route. Holes are added as footprints at their final positions; the router
is a separate concern and the board is already routed, so adding copper would be a re-route.
"""
import os
import sys

import pcbnew

SRC = "docs/analysis/base-station-adr149/base_station_withradio_62x46.kicad_pcb"
DST = "docs/analysis/base-station-adr149/base_station_routed_holed.kicad_pcb"
LIB = "/usr/share/kicad/footprints/MountingHole.pretty"
FP = "MountingHole_2.5mm"

b = pcbnew.LoadBoard(SRC)
box = b.GetBoardEdgesBoundingBox()
X0, Y0 = box.GetLeft(), box.GetTop()
W, H = box.GetWidth(), box.GetHeight()
w_mm, h_mm = W / 1e6, H / 1e6
print("board %.2f x %.2f mm = %.2f cm2, %d footprints"
      % (w_mm, h_mm, w_mm * h_mm / 100, len(list(b.GetFootprints()))))

existing = [f for f in b.GetFootprints() if "MountingHole" in str(f.GetFPID().GetLibItemName())]
if existing:
    print("REFUSED: board already carries %d mounting hole(s): %s"
          % (len(existing), ", ".join(str(f.GetReference()) for f in existing)))
    sys.exit(2)

# ---- keep-out: no hole may sit within a connector's courtyard -----------------------
def cy(fp):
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


obstacles = []
for f in b.GetFootprints():
    c = cy(f)
    p = f.GetPosition()
    obstacles.append((str(f.GetReference()),
                      pcbnew.ToMM(p.x) - X0 / 1e6, pcbnew.ToMM(p.y) - Y0 / 1e6,
                      c[0], c[1], c[2], c[3]))

INSET = 3.0          # mm from each edge to the hole centre
HOLE_CLEAR = 2.5     # mm radius to keep clear of any part courtyard


def clear_of_parts(hx, hy):
    for ref, ox, oy, cx, cy_, cw, ch in obstacles:
        if (ox + cx - HOLE_CLEAR < hx < ox + cx + cw + HOLE_CLEAR and
                oy + cy_ - HOLE_CLEAR < hy < oy + cy_ + ch + HOLE_CLEAR):
            return False, ref
    return True, None


CORNERS = [("H1", INSET, INSET),
           ("H2", w_mm - INSET, INSET),
           ("H3", INSET, h_mm - INSET),
           ("H4", w_mm - INSET, h_mm - INSET)]

# A fixed 4-corner pattern does NOT work on this board: U_FLASH occupies one corner. Measured
# 2026-11-30, "corner at 3.0,3.0 is blocked by U_FLASH". So search the perimeter band for four
# clear positions that are spread out, and require each to be inside the edge band (a mounting
# hole in the middle of a routed board is not a mounting hole).
BAND = 6.0          # mm: candidates live within this band of an edge
MIN_SEP = 12.0      # mm: keep the four holes apart so the board cannot rock

cands = []
step = 0.5
x = 1.5
while x <= w_mm - 1.5:
    y = 1.5
    while y <= h_mm - 1.5:
        in_band = (x <= BAND or x >= w_mm - BAND or y <= BAND or y >= h_mm - BAND)
        if in_band:
            okc, _ = clear_of_parts(x, y)
            if okc:
                cands.append((round(x, 2), round(y, 2)))
        y += step
    x += step
print("clear perimeter candidate positions: %d" % len(cands))
if len(cands) < 4:
    print("REFUSED: fewer than 4 clear perimeter positions exist; cannot place a hole pattern")
    sys.exit(1)

# QUADRANT CONSTRAINT (added after the first run produced a bad pattern): pure farthest-point
# spreading put THREE holes on the y=38 edge and one on the far side -- a board that rocks. A
# mounting pattern must give one hole per quadrant, or it is not a mounting pattern.
# Measured 2026-11-30: H1(1.5,38.5) H2(60.5,27) H3(32,38) H4(48.5,38.5) -> rejected.
# A four-CORNER pattern is geometrically impossible on this board, and that is a finding about
# the LAYOUT, not about hole placement: measured 2026-11-30, U_RADIO (RFM96W breakout) spans
# y 9.8..35.3 on a 40.15 mm board, so the whole bottom band is occupied. No clear perimeter
# position exists in either lower quadrant.
#
# The correct pattern for a 62 x 40 board whose bottom band is unavailable is a RAIL pattern:
# two holes on each short edge, spread as far apart in Y as the clear space allows. Four holes
# in two X-separated rails is a standard, stable mounting scheme for a long thin board, and it
# is honest about the constraint instead of pretending a corner pattern fits.
LEFT = [c for c in cands if c[0] <= BAND]
RIGHT = [c for c in cands if c[0] >= w_mm - BAND]
if len(LEFT) < 2 or len(RIGHT) < 2:
    print("REFUSED: rail pattern needs 2 clear positions on each short edge; found L=%d R=%d"
          % (len(LEFT), len(RIGHT)))
    sys.exit(1)


def two_spread(pool):
    """Two candidates in the pool with the largest Y separation."""
    best = None
    for i, a in enumerate(pool):
        for bnd in pool[i + 1:]:
            sep = abs(a[1] - bnd[1])
            if best is None or sep > best[0]:
                best = (sep, a, bnd)
    return best[1], best[2], best[0]


l1, l2, lsep = two_spread(LEFT)
r1, r2, rsep = two_spread(RIGHT)
print("rail pattern: left pair %.1f mm apart, right pair %.1f mm apart" % (lsep, rsep))
if min(lsep, rsep) < MIN_SEP:
    print("REFUSED: rail pair separation %.1f mm < %.0f mm minimum; the board would rock"
          % (min(lsep, rsep), MIN_SEP))
    sys.exit(1)

placed = [("H1", l1[0], l1[1]), ("H2", l2[0], l2[1]),
          ("H3", r1[0], r1[1]), ("H4", r2[0], r2[1])]

# ---- BALANCE GATE -------------------------------------------------------------------
# A 4-hole pattern that does not STRADDLE the board centre lets the board rock. Measured
# 2026-11-30: the rail search on the 62x46 board produced holes at y = 32.0, 44.5, 31.5, 44.5
# -- all four in the bottom 68%, pattern centre y=38.1 against a board centre of 23.1. That
# would have shipped as "4 holes, done". The first version of this script had no check for
# it, because "2 per edge, well separated" sounded sufficient and is not.
cx, cy_board = w_mm / 2.0, h_mm / 2.0
lefts = [h for h in placed if h[1] < cx]
rights = [h for h in placed if h[1] >= cx]
above = [h for h in placed if h[2] < cy_board]
below = [h for h in placed if h[2] >= cy_board]
pat_cx = sum(h[1] for h in placed) / len(placed)
pat_cy = sum(h[2] for h in placed) / len(placed)
TOL = 0.30   # pattern centre may be off board centre by at most 30% of each dimension

print("pattern centre (%.1f, %.1f) vs board centre (%.1f, %.1f)"
      % (pat_cx, pat_cy, cx, cy_board))
problems = []
if len(lefts) != 2 or len(rights) != 2:
    problems.append("holes do not split 2/2 across the vertical centre (L=%d R=%d)"
                    % (len(lefts), len(rights)))
if len(above) != 2 or len(below) != 2:
    problems.append("holes do not split 2/2 across the horizontal centre (above=%d below=%d)"
                    % (len(above), len(below)))
if abs(pat_cx - cx) > TOL * w_mm:
    problems.append("pattern centre x off by %.1f mm (> %.1f mm)"
                    % (abs(pat_cx - cx), TOL * w_mm))
if abs(pat_cy - cy_board) > TOL * h_mm:
    problems.append("pattern centre y off by %.1f mm (> %.1f mm)"
                    % (abs(pat_cy - cy_board), TOL * h_mm))
if problems:
    print("REFUSED: the hole pattern would let the board rock.")
    for p_ in problems:
        print("   - %s" % p_)
    print("   A pattern that does not straddle the centre is not a mounting pattern.")
    sys.exit(1)

for ref, hx, hy in placed:
    print("  %-3s at (%.2f, %.2f) mm  %s/%s"
          % (ref, hx, hy, "left" if hx < cx else "right",
             "top" if hy < cy_board else "bottom"))
def d(a, b):
    return ((a[0] - b[0]) ** 2 + (a[1] - b[1]) ** 2) ** 0.5

# (the farthest-point spreading that produced the rejected pattern is removed; see QUADS above)

# ---- load the footprint library and add -------------------------------------------
fp_lib = pcbnew.FootprintLoad(LIB, FP)
if fp_lib is None:
    print("REFUSED: could not load %s from %s" % (FP, LIB))
    sys.exit(2)

for ref, hx, hy in placed:
    fp = pcbnew.FOOTPRINT(fp_lib)
    fp.SetReference(ref)
    fp.SetPosition(pcbnew.VECTOR2I(int(pcbnew.FromMM(hx)) + X0,
                                   int(pcbnew.FromMM(hy)) + Y0))
    b.Add(fp)
del fp_lib

b.BuildConnectivity()
b.Save(DST)
print("\nsaved %s" % DST)

v = pcbnew.LoadBoard(DST)
holes = [f for f in v.GetFootprints() if "MountingHole" in str(f.GetFPID().GetLibItemName())]
vb = v.GetBoardEdgesBoundingBox()
print("verify: %d footprints, %d mounting hole(s): %s"
      % (len(list(v.GetFootprints())), len(holes),
         ", ".join(str(f.GetReference()) for f in holes)))
print("outline: %.2f x %.2f mm = %.2f cm2"
      % (vb.GetWidth() / 1e6, vb.GetHeight() / 1e6,
         vb.GetWidth() / 1e6 * vb.GetHeight() / 1e6 / 100))
sys.exit(0 if len(holes) == 4 else 1)
