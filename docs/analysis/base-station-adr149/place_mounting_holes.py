"""Place four mounting holes by SEARCH, not by pattern. Refuses rather than shipping a bad set.

WHY THIS REPLACED THE PATTERN APPROACH (measured 2026-11-30, three failures in one hour):
  1. fixed 4-corner pattern   -> no clear position in either lower quadrant (U_RADIO owns them)
  2. rail pattern (2 per short edge) -> left edge had 0.5 mm of clear run
  3. rail pattern on the 46 mm board -> four holes at y = 31.5..44.5, pattern centre y=38.1
     against a board centre of 23.1. All four in the bottom third. That would ROCK, and the
     first version of this script reported it as success.
Each failure was a pattern that assumed the board looked like the pattern. So: enumerate every
clear position, then choose four that satisfy the mechanical objective, and refuse if none does.

THE OBJECTIVE, in priority order (all must hold or the script exits 1):
  a. every hole clears every part courtyard by HOLE_CLEAR
  b. every hole is inside the board by EDGE_MARGIN (annular ring + tool access)
  c. the pattern straddles both centre lines 2/2, so the board cannot rock
  d. the pattern's centroid is within BAL of the board centroid
  e. maximise the minimum pairwise distance (stability)
"""
import itertools
import sys

import pcbnew

SRC = "docs/analysis/base-station-adr149/base_station_withradio_62x46.kicad_pcb"
DST = "docs/analysis/base-station-adr149/base_station_holed_62x46.kicad_pcb"
LIB = "/usr/share/kicad/footprints/MountingHole.pretty"
FP = "MountingHole_2.5mm"

HOLE_CLEAR = 2.5     # mm from a hole centre to any part courtyard
EDGE_MARGIN = 2.5    # mm from a hole centre to the board edge
GRID = 1.0           # mm search resolution
BAL = 0.30           # centroid may be off board centre by this fraction of each dimension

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


# absolute part boxes in board-local mm
parts = []
for f in b.GetFootprints():
    c = cy_rel(f)
    p = f.GetPosition()
    parts.append((str(f.GetReference()),
                  pcbnew.ToMM(p.x) + c[0] - X0 / 1e6,
                  pcbnew.ToMM(p.y) + c[1] - Y0 / 1e6,
                  c[2], c[3]))


def clear(hx, hy):
    for ref, px, py, pw, ph in parts:
        if (px - HOLE_CLEAR < hx < px + pw + HOLE_CLEAR and
                py - HOLE_CLEAR < hy < py + ph + HOLE_CLEAR):
            return False
    return True


cands = []
x = EDGE_MARGIN
while x <= W - EDGE_MARGIN:
    y = EDGE_MARGIN
    while y <= H - EDGE_MARGIN:
        if clear(x, y):
            cands.append((round(x, 2), round(y, 2)))
        y += GRID
    x += GRID
print("clear candidate positions: %d of a %.0f x %.0f mm grid"
      % (len(cands), (W - 2 * EDGE_MARGIN), (H - 2 * EDGE_MARGIN)))
if len(cands) < 4:
    print("REFUSED: fewer than 4 clear positions exist on this board")
    sys.exit(1)

ccx, ccy = W / 2.0, H / 2.0


def score(quad):
    """Reject non-straddling / off-centre sets; otherwise prefer spread-out ones."""
    lefts = sum(1 for p in quad if p[0] < ccx)
    above = sum(1 for p in quad if p[1] < ccy)
    if lefts != 2 or above != 2:
        return None
    mx = sum(p[0] for p in quad) / 4.0
    my = sum(p[1] for p in quad) / 4.0
    if abs(mx - ccx) > BAL * W or abs(my - ccy) > BAL * H:
        return None
    mind = min(((a[0] - b2[0]) ** 2 + (a[1] - b2[1]) ** 2) ** 0.5
               for a, b2 in itertools.combinations(quad, 2))
    # prefer spread, and prefer holes near the corners (more stable under a screw)
    cornerness = sum(min(p[0], W - p[0]) + min(p[1], H - p[1]) for p in quad)
    return mind * 2.0 - cornerness * 0.15


# search: anchor on the four quadrant pools, take the best-scoring combination
pools = {q: [c for c in cands if
             (c[0] < ccx) == l and (c[1] < ccy) == t]
         for q, (l, t) in {"LL": (True, True), "LR": (False, True),
                           "UL": (True, False), "UR": (False, False)}.items()}
for q, pool in pools.items():
    print("  quadrant %s: %d clear positions" % (q, len(pool)))
    if not pool:
        print("REFUSED: quadrant %s has no clear position; a 4-hole pattern cannot straddle"
              " the centre on this board" % q)
        sys.exit(1)

best = None
# keep the search bounded: the 6 most corner-ward candidates per quadrant
short = {}
for q, pool in pools.items():
    short[q] = sorted(pool, key=lambda c: min(c[0], W - c[0]) + min(c[1], H - c[1]))[:6]

for ll in short["LL"]:
    for lr in short["LR"]:
        for ul in short["UL"]:
            for ur in short["UR"]:
                quad = (ll, lr, ul, ur)
                sc = score(quad)
                if sc is not None and (best is None or sc > best[0]):
                    best = (sc, quad)

if best is None:
    print("REFUSED: no 4-hole set straddles both centre lines within %.0f%% balance"
          % (BAL * 100))
    sys.exit(1)

quad = best[1]
mind = min(((a[0] - b2[0]) ** 2 + (a[1] - b2[1]) ** 2) ** 0.5
           for a, b2 in itertools.combinations(quad, 2))
print("\nchosen pattern (score %.1f, min separation %.1f mm):" % (best[0], mind))
placed = []
for i, p in enumerate(sorted(quad, key=lambda c: (c[1], c[0])), start=1):
    placed.append(("H%d" % i, p[0], p[1]))
    print("  H%d at (%.2f, %.2f)  %s/%s"
          % (i, p[0], p[1], "left" if p[0] < ccx else "right",
             "top" if p[1] < ccy else "bottom"))
mx = sum(p[0] for p in quad) / 4.0
my = sum(p[1] for p in quad) / 4.0
print("  pattern centre (%.1f, %.1f) vs board centre (%.1f, %.1f)"
      % (mx, my, ccx, ccy))

# ---- add the footprints ----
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

v = pcbnew.LoadBoard(DST)
holes = [f for f in v.GetFootprints() if "MountingHole" in str(f.GetFPID().GetLibItemName())]
print("\nsaved %s" % DST)
print("verify: %d footprints, %d holes: %s"
      % (len(list(v.GetFootprints())), len(holes),
         ", ".join(str(f.GetReference()) for f in holes)))
sys.exit(0 if len(holes) == 4 else 1)
