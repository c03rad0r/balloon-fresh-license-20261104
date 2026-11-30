"""Why is there wasted area? Measure it instead of guessing.

Answers three separate questions the operator asked in one breath:
  1. How much free area is there, and WHERE?
  2. Is it free because of reservations (keep-outs that must stay empty) or because the
     packer quit early?
  3. What outline would actually be needed, given the reservations?

Output is a coarse per-region occupancy map, so the answer is a picture made of numbers.
"""
import sys
from collections import Counter

import pcbnew

src = sys.argv[1]
EDGE = 1.20
CELL = 2.0  # mm per cell in the printed map

b = pcbnew.LoadBoard(src)
box = b.GetBoardEdgesBoundingBox()
W, H = box.GetWidth() / 1e6, box.GetHeight() / 1e6
X0, Y0 = box.GetLeft() / 1e6, box.GetTop() / 1e6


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


parts = []
total_cy = 0.0
for f in b.GetFootprints():
    c = cy(f)
    p = f.GetPosition()
    x = pcbnew.ToMM(p.x) + c[0] - X0
    y = pcbnew.ToMM(p.y) + c[1] - Y0
    parts.append((str(f.GetReference()), x, y, c[2], c[3], f.IsFlipped()))
    total_cy += c[2] * c[3]

ncx, ncy = int(W / CELL) + 1, int(H / CELL) + 1
grid = [[0] * ncx for _ in range(ncy)]
for ref, x, y, w, h, _fl in parts:
    for j in range(ncy):
        cyc = j * CELL
        if cyc + CELL <= y or cyc >= y + h:
            continue
        for i in range(ncx):
            cxc = i * CELL
            if cxc + CELL <= x or cxc >= x + w:
                continue
            grid[j][i] += 1

print("board %.2f x %.2f mm = %.2f cm2, %d parts" % (W, H, W * H / 100, len(parts)))
print("sum of courtyard areas: %.2f cm2  (%.1f%% of board)"
      % (total_cy / 100, 100 * total_cy / (W * H)))
print()
print("occupancy map (each cell %.0f x %.0f mm; digit = how many courtyards touch it)" % (CELL, CELL))
print("    " + "".join(str(i % 10) for i in range(ncx)))
for j in range(ncy):
    row = "".join("." if v == 0 else str(min(v, 9)) for v in grid[j])
    print("%3.0f %s" % (j * CELL, row))
print()

free_cells = sum(1 for j in range(ncy) for i in range(ncx) if grid[j][i] == 0)
total_cells = ncx * ncy
print("empty cells: %d of %d = %.0f%% of the board map area"
      % (free_cells, total_cells, 100 * free_cells / total_cells))

# largest empty rectangle, coarse: biggest run of fully-empty rows x cols
best = (0, 0, 0)
for j0 in range(ncy):
    for j1 in range(j0 + 1, ncy):
        cols = [all(grid[j][i] == 0 for j in range(j0, j1 + 1)) for i in range(ncx)]
        run = 0
        for c in cols:
            run = run + 1 if c else 0
            if run * (j1 - j0 + 1) > best[0]:
                best = (run * (j1 - j0 + 1), run, j1 - j0 + 1)
area = best[0] * CELL * CELL
print("largest empty rectangle: %.1f x %.1f mm = %.2f cm2 (%.1f%% of board)"
      % (best[1] * CELL, best[2] * CELL, area / 100, 100 * area / (W * H)))

print()
print("per-part footprint, sorted by area (the top few set the height):")
for ref, x, y, w, h, fl in sorted(parts, key=lambda t: -t[3] * t[4])[:8]:
    print("  %-10s %5.2f x %5.2f mm  at (%.1f, %.1f)  %s"
          % (ref, w, h, x, y, "BACK" if fl else "front"))
