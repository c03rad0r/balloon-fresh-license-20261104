"""Close the IOVDD stitch on U_MCU by exiting SIDEWAYS from pad 5, around pad 3.

THE GEOMETRY, measured (2026-11-30) -- this is why a straight or vertical stitch cannot work:
    U_MCU pad 5  [IOVDD]     (48.428, 9.865)   <- the unconnected pad
    U_MCU pad 3  [ADC_AVDD]  (48.428, 9.065)   <- directly BELOW pad 5, 0.80 mm away
    IOVDD track end          (48.428, 8.265) via segment (47.849,7.687)->(48.428,8.265)
    So the target lies along the line through pad 3. Any stitch going straight down crosses
    ADC_AVDD and shorts it (DRC confirmed: "shorting two nets (ADC_AVDD and IOVDD)").
    The QFN's right-hand pad row and the 0.5 mm pitch mean the escape must leave pad 5 to the
    RIGHT (off the package), then come back down to the IOVDD track's left end at x=47.849.

THE PATH
    pad5 (48.428, 9.865) -> east to clear the package edge -> south past pad 3's row ->
    west to the IOVDD segment start (47.849, 7.687)

Every candidate is validated against foreign copper on F.Cu with a 0.25 mm keep-out before it is
written. If none is clear the script refuses and leaves the board unconnected -- a short is worse.
"""
import re
import subprocess
import sys
from collections import Counter

import pcbnew

BOARD = "docs/analysis/base-station-adr149/base_station_routed_holed_62x46.kicad_pcb"
WORK = "docs/analysis/base-station-adr149/_route_work"
LAYER = pcbnew.F_Cu
CLEAR_MM = 0.25
GRID_MM = 0.04

b = pcbnew.LoadBoard(BOARD)
mcu = b.FindFootprintByReference("U_MCU")
pad5 = next(p for p in mcu.Pads() if p.GetNumber() == "5")
assert pad5.GetNetname() == "IOVDD"
p5 = pad5.GetPosition()
px, px_y = pcbnew.ToMM(p5.x), pcbnew.ToMM(p5.y)

# ---- obstacle set: FOREIGN copper on F.Cu -----------------------------------------------
obstacles = []
for t in b.GetTracks():
    if isinstance(t, pcbnew.PCB_VIA):
        if t.GetLayer() == LAYER:
            c = t.GetPosition()
            r = t.GetWidth() / 2e6
            obstacles.append((pcbnew.ToMM(c.x) - r, pcbnew.ToMM(c.y) - r,
                              pcbnew.ToMM(c.x) + r, pcbnew.ToMM(c.y) + r))
        continue
    if not isinstance(t, pcbnew.PCB_TRACK) or t.GetLayer() != LAYER:
        continue
    if t.GetNetname() == "IOVDD":
        continue
    s, e = t.GetStart(), t.GetEnd()
    w = t.GetWidth() / 2e6
    obstacles.append((min(pcbnew.ToMM(s.x), pcbnew.ToMM(e.x)) - w,
                      min(pcbnew.ToMM(s.y), pcbnew.ToMM(e.y)) - w,
                      max(pcbnew.ToMM(s.x), pcbnew.ToMM(e.x)) + w,
                      max(pcbnew.ToMM(s.y), pcbnew.ToMM(e.y)) + w))
# foreign pads. The SOURCE and TARGET pads are excluded by net name; a foreign pad under the
# keep-out is a genuine blocker.
for f in b.GetFootprints():
    ref = str(f.GetReference())
    for pd in f.Pads():
        if pd.GetLayer() != LAYER:
            continue
        if pd.GetNetname() == "IOVDD":
            continue
        bb = pd.GetBoundingBox()
        obstacles.append((pcbnew.ToMM(bb.GetLeft()), pcbnew.ToMM(bb.GetTop()),
                          pcbnew.ToMM(bb.GetRight()), pcbnew.ToMM(bb.GetBottom())))
print("foreign copper obstacles on F.Cu: %d" % len(obstacles))

# ---- target: the IOVDD segment's far end, NOT anything at pad 5 ------------------------
target = None
for t in b.GetTracks():
    if isinstance(t, pcbnew.PCB_VIA):
        continue
    if not isinstance(t, pcbnew.PCB_TRACK) or t.GetLayer() != LAYER:
        continue
    if t.GetNetname() != "IOVDD":
        continue
    for pt in (t.GetStart(), t.GetEnd()):
        d = ((pt.x - p5.x) ** 2 + (pt.y - p5.y) ** 2) ** 0.5
        if d > 20000:       # ignore anything essentially at pad 5
            if target is None or d < target[0]:
                target = (d, pt)
if target is None:
    print("REFUSED: no IOVDD track to stitch to")
    sys.exit(2)
_, tgt = target
tx, ty = pcbnew.ToMM(tgt.x), pcbnew.ToMM(tgt.y)
print("pad 5 (%.3f, %.3f) -> IOVDD target (%.3f, %.3f), %.3f mm"
      % (px, px_y, tx, ty, target[0] / 1e6))


def seg_clear(x1, y1, x2, y2, skip_first=False):
    L = max(abs(x2 - x1), abs(y2 - y1))
    n = max(int(L / (GRID_MM / 2)) + 1, 2)
    for i in range(n + 1):
        if skip_first and i == 0:
            continue
        f = i / n
        x = x1 + (x2 - x1) * f
        y = y1 + (y2 - y1) * f
        for ox1, oy1, ox2, oy2 in obstacles:
            if ox1 - CLEAR_MM < x < ox2 + CLEAR_MM and oy1 - CLEAR_MM < y < oy2 + CLEAR_MM:
                return False
    return True


# ESCAPE DIRECTION, measured: U_MCU spans x 47.8..56.1, and pad 5 sits at x=48.428, i.e. on
# the package's LEFT edge. So the escape must go WEST, off the package, then south past pad 3's
# row, then back east to the target. (An earlier version escaped EAST, assuming pad 5 was on the
# right edge; every one of its 42 candidates failed for that reason.)
package_left = min(pcbnew.ToMM(pd.GetPosition().x) for pd in mcu.Pads())
print("U_MCU pad-row left edge: x=%.3f; target x=%.3f, source x=%.3f"
      % (package_left, tx, px))
cands = []
for ex in (package_left - 0.9, package_left - 0.6, package_left - 0.4,
           package_left - 0.25, tx - 0.6, tx - 0.4):
    for ey in (px_y, px_y + 0.5, px_y - 0.5):
        cands.append([(px, px_y), (ex, ey), (ex, ty), (tx, ty)])
        cands.append([(px, px_y), (ex, px_y), (ex, ty - 0.5), (tx, ty - 0.5), (tx, ty)])

chosen = None
for path in cands:
    ok = True
    for i, ((ax, ay), (bx, by)) in enumerate(zip(path, path[1:])):
        # the very first vertex is the pad centre itself; skip the obstacle test on it
        if not seg_clear(ax, ay, bx, by, skip_first=(i == 0)):
            ok = False
            break
    if ok:
        chosen = path
        break

if chosen is None:
    print("REFUSED: no clear escape path found (%d candidates tried)." % len(cands))
    print("         Leaving pad 5 unconnected is correct; shorting ADC_AVDD is not.")
    sys.exit(1)

print("clear path, %d segment(s):" % (len(chosen) - 1))
for (ax, ay), (bx, by) in zip(chosen, chosen[1:]):
    print("  (%.3f, %.3f) -> (%.3f, %.3f)  %.3f mm"
          % (ax, ay, bx, by, ((bx - ax) ** 2 + (by - ay) ** 2) ** 0.5))

net = pad5.GetNet()
for (ax, ay), (bx, by) in zip(chosen, chosen[1:]):
    if abs(ax - bx) < 1e-9 and abs(ay - by) < 1e-9:
        continue
    seg = pcbnew.PCB_TRACK(b)
    seg.SetStart(pcbnew.VECTOR2I(int(pcbnew.FromMM(ax)), int(pcbnew.FromMM(ay))))
    seg.SetEnd(pcbnew.VECTOR2I(int(pcbnew.FromMM(bx)), int(pcbnew.FromMM(by))))
    seg.SetWidth(int(pcbnew.FromMM(0.15)))
    seg.SetLayer(LAYER)
    seg.SetNet(net)
    b.Add(seg)
b.BuildConnectivity()
b.Save(BOARD)

rpt = "%s/final.rpt" % WORK
subprocess.run(["kicad-cli", "pcb", "drc", "--output", rpt, "--severity-all", BOARD],
               capture_output=True, text=True)
c = Counter(re.findall(r"^\[([a-z_]+)\]", open(rpt).read(), re.M))
unc = c.get("unconnected_items", 0)
elec = sum(v for k, v in c.items() if k in
           ("clearance", "shorting_items", "track_dangling", "via_dangling",
            "copper_edge_clearance", "starved_thermal"))
print("\nDRC:")
for k in ("unconnected_items", "clearance", "shorting_items", "courtyards_overlap",
          "track_dangling", "via_dangling", "silk_overlap", "silk_edge_clearance"):
    print("  %-22s %d" % (k, c.get(k, 0)))
print("\n%s" % ("COMPLETE: 0 unconnected, 0 electrical"
                if unc == 0 and elec == 0 else
                "STILL OPEN: unconnected=%d electrical=%d" % (unc, elec)))
sys.exit(0 if unc == 0 and elec == 0 else 1)
