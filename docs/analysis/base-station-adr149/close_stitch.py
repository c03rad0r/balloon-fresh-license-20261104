"""Close the IOVDD stitch on U_MCU with an OBSTACLE-AWARE path, not a straight line.

WHY THE STRAIGHT STITCH FAILED (measured 2026-11-30, DRC report, not reasoned):
    U_MCU pad 5  [IOVDD]     (48.4275, 9.8650)
    U_MCU pad 3  [ADC_AVDD]  (48.4275, 9.0650)   <- sits exactly between pad 5 and the track
    IOVDD track end          (48.4275, 8.2650)
    A straight 1.600 mm stitch from pad 5 to the track ran through pad 3 and SHORTED ADC_AVDD to
    IOVDD. DRC reported: "Items shorting two nets (nets ADC_AVDD and IOVDD)". A straight line
    between two points on the SAME net is not automatically a valid route when a different net
    lies in between.

WHAT THIS DOES
    Runs in two modes, chosen by argv[1]:
      revert  -- remove any IOVDD segment that starts at pad 5 and put the board back
      close   -- search a multi-segment path that keeps CLEAR_MM away from all foreign copper
                 on F.Cu; refuse if none exists. A short is worse than an unconnected pad.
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
GRID_MM = 0.05

mode = sys.argv[1] if len(sys.argv) > 1 else "close"

b = pcbnew.LoadBoard(BOARD)
if b is None:
    print("REFUSED: cannot load %s" % BOARD)
    sys.exit(2)

mcu = b.FindFootprintByReference("U_MCU")
if mcu is None:
    print("REFUSED: U_MCU not found")
    sys.exit(2)
pad5 = None
for p in mcu.Pads():
    if p.GetNumber() == "5":
        pad5 = p
        break
if pad5 is None or pad5.GetNetname() != "IOVDD":
    print("REFUSED: U_MCU pad 5 is not IOVDD; board changed")
    sys.exit(2)
p5 = pad5.GetPosition()

# ---- revert any stitch this script added: an IOVDD segment starting at pad 5 -----------
reverted = 0
for t in list(b.GetTracks()):
    if isinstance(t, pcbnew.PCB_VIA):
        continue
    if not isinstance(t, pcbnew.PCB_TRACK):
        continue
    if t.GetNetname() != "IOVDD":
        continue
    s, e = t.GetStart(), t.GetEnd()
    for a, bnd in ((s, e), (e, s)):
        if abs(a.x - p5.x) < 2000 and abs(a.y - p5.y) < 2000:
            # the far end must be an IOVDD track join, not a pad: pad5 is the only pad at p5
            far_on_pad = False
            for f in b.GetFootprints():
                for pd in f.Pads():
                    c = pd.GetPosition()
                    if abs(c.x - bnd.x) < 2000 and abs(c.y - bnd.y) < 2000:
                        far_on_pad = True
                        break
                if far_on_pad:
                    break
            if not far_on_pad:
                b.Remove(t)
                reverted += 1
                break
print("reverted %d stitch segment(s)" % reverted)
b.BuildConnectivity()

if mode == "revert":
    b.Save(BOARD)
    print("saved clean board")
    sys.exit(0)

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
for f in b.GetFootprints():
    for pd in f.Pads():
        if pd.GetLayer() == LAYER and pd.GetNetname() != "IOVDD":
            bb = pd.GetBoundingBox()
            obstacles.append((pcbnew.ToMM(bb.GetLeft()), pcbnew.ToMM(bb.GetTop()),
                              pcbnew.ToMM(bb.GetRight()), pcbnew.ToMM(bb.GetBottom())))
print("foreign copper obstacles on F.Cu: %d" % len(obstacles))

# ---- nearest IOVDD track end on F.Cu ----------------------------------------------------
target, bestd = None, None
for t in b.GetTracks():
    if isinstance(t, pcbnew.PCB_VIA):
        continue
    if not isinstance(t, pcbnew.PCB_TRACK) or t.GetLayer() != LAYER:
        continue
    if t.GetNetname() != "IOVDD":
        continue
    for pt in (t.GetStart(), t.GetEnd()):
        d = ((pt.x - p5.x) ** 2 + (pt.y - p5.y) ** 2) ** 0.5
        if bestd is None or d < bestd:
            bestd, target = d, pt
if target is None:
    print("REFUSED: no IOVDD track on F.Cu to stitch to")
    sys.exit(2)
px, py = pcbnew.ToMM(p5.x), pcbnew.ToMM(p5.y)
tx, ty = pcbnew.ToMM(target.x), pcbnew.ToMM(target.y)
print("pad 5 (%.3f, %.3f) -> IOVDD track end (%.3f, %.3f), %.3f mm"
      % (px, py, tx, ty, bestd / 1e6))


def seg_clear(x1, y1, x2, y2):
    L = max(abs(x2 - x1), abs(y2 - y1))
    n = max(int(L / (GRID_MM / 2)) + 1, 2)
    for i in range(n + 1):
        f = i / n
        x = x1 + (x2 - x1) * f
        y = y1 + (y2 - y1) * f
        for ox1, oy1, ox2, oy2 in obstacles:
            if ox1 - CLEAR_MM < x < ox2 + CLEAR_MM and oy1 - CLEAR_MM < y < oy2 + CLEAR_MM:
                return False
    return True


cands = [[(px, py), (tx, ty)]]
for off in (0.4, 0.6, 0.8, 1.0, 1.3, 1.6, 2.0, 2.4, 2.8, 3.2, 3.6, 4.0):
    for sx in (1, -1):
        vx = px + sx * off
        cands.append([(px, py), (vx, py), (vx, ty), (tx, ty)])
        cands.append([(px, py), (vx, py), (vx, ty), (px, ty), (tx, ty)])
    for sy in (1, -1):
        vy = py + sy * off
        cands.append([(px, py), (px, vy), (tx, vy), (tx, ty)])

chosen = None
for path in cands:
    if all(seg_clear(ax, ay, bx, by) for (ax, ay), (bx, by) in zip(path, path[1:])):
        chosen = path
        break

if chosen is None:
    print("REFUSED: no clear path found in %d candidates." % len(cands))
    print("         Leaving the pad unconnected is the correct outcome; a short is not.")
    b.Save(BOARD)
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
