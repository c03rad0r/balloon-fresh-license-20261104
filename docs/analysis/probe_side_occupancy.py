"""Per-side courtyard occupancy, clipped to the outline, for the 42x46 board.

Reports: which side is full, and the largest free rectangle per side.
This is the measurement AGENTS.md 1b requires before concluding a part
"does not fit".
"""
import sys
import pcbnew

path = sys.argv[1] if len(sys.argv) > 1 else "/tmp/regen46.kicad_pcb"
b = pcbnew.LoadBoard(path)
mm = pcbnew.ToMM
be = b.GetBoardEdgesBoundingBox()
X0, Y0 = mm(be.GetLeft()), mm(be.GetTop())
W, H = mm(be.GetWidth()), mm(be.GetHeight())
area = W * H
print("%s\nboard %.2f x %.2f = %.1f mm2" % (path, W, H, area))

RES = 0.5
nx, ny = int(W / RES), int(H / RES)

for side in (False, True):
    grid = [[False] * nx for _ in range(ny)]
    n = 0
    for fp in b.GetFootprints():
        if fp.IsFlipped() != side:
            continue
        n += 1
        for lay in ((pcbnew.B_CrtYd if fp.IsFlipped() else pcbnew.F_CrtYd),):
            try:
                cy = fp.GetCourtyard(lay)
                bb = cy.BBox()
            except Exception:
                continue
            x0, y0 = mm(bb.GetLeft()) - X0, mm(bb.GetTop()) - Y0
            x1, y1 = mm(bb.GetRight()) - X0, mm(bb.GetBottom()) - Y0
            for j in range(max(0, int(y0 / RES)), min(ny, int(y1 / RES) + 1)):
                for i in range(max(0, int(x0 / RES)), min(nx, int(x1 / RES) + 1)):
                    grid[j][i] = True
    used = sum(r.count(True) for r in grid)
    # largest free axis-aligned rectangle (histogram sweep)
    best = (0, 0, 0, 0, 0)
    heights = [0] * nx
    for j in range(ny):
        for i in range(nx):
            heights[i] = 0 if grid[j][i] else heights[i] + 1
        stack = []
        for i in range(nx + 1):
            h = heights[i] if i < nx else 0
            start = i
            while stack and stack[-1][1] >= h:
                s, hh = stack.pop()
                w = i - s
                a = w * hh
                if a > best[0]:
                    best = (a, s, j - hh + 1, w, hh)
                start = s
            stack.append((start, h))
    name = "back" if side else "front"
    print("\n%s: %d footprints, courtyard %d/%d cells = %.1f%%"
          % (name, n, used, nx * ny, 100.0 * used / (nx * ny)))
    if best[0]:
        print("   largest free rectangle: %.1f x %.1f mm at (%.1f, %.1f) = %.0f mm2"
              % (best[3] * RES, best[4] * RES, best[1] * RES + X0,
                 best[2] * RES + Y0, best[0] * RES * RES))
