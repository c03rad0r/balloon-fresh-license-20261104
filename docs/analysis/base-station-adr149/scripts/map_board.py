"""Print a coarse occupancy map of the whole board so placement is decided from data.

WHY
    Two sweeps in a row returned "no site" for a part that visibly has room, because each search
    was scoped to a band I picked by hand. A map of what is actually occupied removes the
    guessing: the free cells are where a part can go, and the map is printed rather than assumed.
"""
import pcbnew

b = pcbnew.LoadBoard("docs/analysis/base-station-adr149/base_station_routed_final.kicad_pcb")
bb = b.GetBoardEdgesBoundingBox()
x0, y0 = pcbnew.ToMM(bb.GetX()), pcbnew.ToMM(bb.GetY())
W, H = pcbnew.ToMM(bb.GetWidth()), pcbnew.ToMM(bb.GetHeight())


def rect(f):
    r = f.GetBoundingBox(False, False)
    return (pcbnew.ToMM(r.GetX()), pcbnew.ToMM(r.GetY()),
            pcbnew.ToMM(r.GetX() + r.GetWidth()), pcbnew.ToMM(r.GetY() + r.GetHeight()))


boxes = [(str(f.GetReference()), rect(f)) for f in b.GetFootprints()]

STEP = 1.5
cols = int(W / STEP) + 1
rows = int(H / STEP) + 1
print("board %.1f x %.1f mm   cell = %.1f mm   'X'=occupied+1mm  '.'=free" % (W, H, STEP))
header = "".join(str(int((x0 + i * STEP)) % 10) for i in range(cols))
print("      " + header)
for j in range(rows):
    y = y0 + j * STEP
    line = []
    for i in range(cols):
        x = x0 + i * STEP
        occ = False
        for ref, (a, b2, c, d) in boxes:
            if a - 1.0 <= x <= c + 1.0 and b2 - 1.0 <= y <= d + 1.0:
                occ = True
                break
        line.append("X" if occ else ".")
    print("%5.1f %s" % (y, "".join(line)))

print("\nlargest free rectangles (scan for runs of '.' at each row, then stack):")
free_rows = []
for j in range(rows):
    y = y0 + j * STEP
    run, start = 0, None
    runs = []
    for i in range(cols):
        x = x0 + i * STEP
        occ = any(a - 1.0 <= x <= c + 1.0 and b2 - 1.0 <= y <= d + 1.0
                  for _, (a, b2, c, d) in boxes)
        if occ:
            if start is not None:
                runs.append((start, x - STEP))
                start = None
        else:
            if start is None:
                start = x
    if start is not None:
        runs.append((start, x0 + (cols - 1) * STEP))
    free_rows.append(runs)
seen = set()
for j, runs in enumerate(free_rows):
    for a, c in runs:
        w = c - a
        if w >= 8.0:
            key = (round(a), round(c))
            if key not in seen:
                seen.add(key)
                print("  y=%5.1f  x %.1f..%.1f  width %.1f" % (y0 + j * STEP, a, c, w))
