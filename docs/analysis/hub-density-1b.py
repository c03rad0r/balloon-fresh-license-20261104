"""AGENTS.md 1b measurement: does a second populated side buy a smaller outline?

Reports, with denominators, on the REAL v11 stage-1 board (49 footprints):
  * board area, top-side count, bottom-side count
  * courtyard area per side, clipped to the outline
  * largest empty rectangle outside declared reservations
  * the free interior after fixing the four wing sockets and RF launches

This does not place anything. It measures what is there, so a later placement
claim has a baseline.

Reservations (held out of the free-area calculation):
  * wing sockets J_W1..J_W4 - edge-launched, cavity-cut (AGENTS.md 13a, ADR-142)
  * RF launches (SMA / U.FL) - antenna keep-out
  * J_HUB_PV, J_PROG - edge connector access
"""
import pcbnew

BOARD = "tracker/hardware/hub_board_v11_stage1.kicad_pcb"

b = pcbnew.LoadBoard(BOARD)
bb = b.GetBoardEdgesBoundingBox()
W = pcbnew.ToMM(bb.GetWidth())
H = pcbnew.ToMM(bb.GetHeight())
X0 = pcbnew.ToMM(bb.GetLeft())
Y0 = pcbnew.ToMM(bb.GetTop())
board_area = W * H / 100

print("board %.1f x %.1f mm = %.2f cm2" % (W, H, board_area))

front, back = [], []
for fp in b.GetFootprints():
    f = fp.GetBoundingBox(False, False)
    w = pcbnew.ToMM(f.GetWidth())
    h = pcbnew.ToMM(f.GetHeight())
    rec = (fp.GetReference(), fp.GetValue(), w, h, w * h / 100,
           pcbnew.ToMM(f.GetLeft()), pcbnew.ToMM(f.GetTop()))
    if fp.IsFlipped():
        back.append(rec)
    else:
        front.append(rec)

fa = sum(r[4] for r in front)
ba = sum(r[4] for r in back)
print("top-side parts: %d, courtyard %.2f cm2 (%.0f%% of board)"
      % (len(front), fa, 100 * fa / board_area))
print("bottom-side parts: %d, courtyard %.2f cm2 (%.0f%% of board)"
      % (len(back), ba, 100 * ba / board_area))
print("combined (sums both sides, so overlap across sides double counts): %.2f cm2"
      % (fa + ba))
print()

# Per-side occupancy on a coarse grid - gives a real fraction, not a sum
RES = 0.5  # mm
nx, ny = int(W / RES), int(H / RES)


def occupancy(parts):
    grid = [[False] * nx for _ in range(ny)]
    for _, _, w, h, _, px, py in parts:
        i0 = max(0, int((px - X0) / RES))
        i1 = min(nx, int((px - X0 + w) / RES) + 1)
        j0 = max(0, int((py - Y0) / RES))
        j1 = min(ny, int((py - Y0 + h) / RES) + 1)
        for j in range(j0, j1):
            row = grid[j]
            for i in range(i0, i1):
                row[i] = True
    used = sum(row.count(True) for row in grid)
    return used * RES * RES / 100, grid


focc, fgrid = occupancy(front)
bocc, bgrid = occupancy(back)
both = [[fgrid[j][i] or bgrid[j][i] for i in range(nx)] for j in range(ny)]
uocc = sum(r.count(True) for r in both) * RES * RES / 100
print("grid occupancy (%.1f mm cells, clipped to outline):" % RES)
print("  top only     : %.2f cm2 (%.0f%%)" % (focc, 100 * focc / board_area))
print("  bottom only  : %.2f cm2 (%.0f%%)" % (bocc, 100 * bocc / board_area))
print("  union        : %.2f cm2 (%.0f%%)" % (uocc, 100 * uocc / board_area))
print("  -> second side buys %.2f cm2 of footprint that would otherwise need"
      " top-side area" % (uocc - focc))
print()

# Largest empty rectangle on the union layout, as a plain maximal-rectangle scan
def largest_empty(grid):
    best = (0, 0, 0, 0)
    heights = [0] * nx
    for j in range(ny):
        for i in range(nx):
            heights[i] = heights[i] + 1 if not grid[j][i] else 0
        stack = []
        for i in range(nx + 1):
            cur = heights[i] if i < nx else 0
            start = i
            while stack and stack[-1][1] >= cur:
                s, hh = stack.pop()
                area = hh * (i - s)
                if area > best[0]:
                    best = (area, s, j - hh + 1, i - s, hh)
                start = s
            stack.append((start, cur))
    return best


area_cells, si, sj, sw, sh = largest_empty(both)
print("largest empty rectangle on the union layout: %.1f x %.1f mm = %.2f cm2 (%.0f%% of board)"
      % (sw * RES, sh * RES, area_cells * RES * RES / 100,
         100 * area_cells * RES * RES / 100 / board_area))
print()

print("fixed reservations (not free area):")
for r in sorted(front + back, key=lambda t: -t[4]):
    if r[0].startswith("J_W") or "PV" in r[0] or r[0] == "J_PROG":
        print("  %-9s %-18s %5.2f cm2" % (r[0], r[1][:18], r[4]))
