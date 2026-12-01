"""Connect U_MCU pad 5 (IOVDD) by routing OUTSIDE the pad column to pad 1 (IOVDD).

THE GEOMETRY THAT MADE THIS HARD (measured 2026-11-30, per-pad bounding boxes):
    U_MCU pads 1..14 form a vertical column at x = 48.428, left edge x = 47.990:
        pad 1  IOVDD      y 8.065..8.465   <- ALREADY CONNECTED
        pad 2  GND        y 8.565..8.765
        pad 3  ADC_AVDD   y 8.965..9.165
        pad 4  GND        y 9.365..9.565
        pad 5  IOVDD      y 9.765..9.965   <- the unconnected pad
        pad 6  GND        y 10.165..10.365
    Pitch 0.400 mm, pad height 0.200 mm, so every inter-pad gap is 0.200 mm exactly. A 0.150 mm
    track needs 0.150 + 2 x 0.200 = 0.550 mm of pitch. It cannot pass between two pads at 0.400 mm
    pitch. That is why FreeRouting left this pad unconnected and why a straight stitch to the
    IOVDD track at (48.428, 8.265) shorted ADC_AVDD instead.

THE SOLUTION
    Go AROUND the column on the west side, where the board is empty:
        pad5 (48.428, 9.865) -> west to x=47.70 -> north to y=8.265 -> east to pad1 (48.428, 8.265)
    The vertical run at x = 47.70 keeps 0.290 mm from the pad edges at 47.990, which satisfies the
    0.200 mm rule with margin. Both endpoints are IOVDD, so the net is closed without a short.
    Every segment is validated against foreign copper on F.Cu with a 0.22 mm keep-out before it is
    written; if any segment fails the script refuses and leaves the pad unconnected (a short is
    worse than an open).
"""
import re
import subprocess
import sys
from collections import Counter

import pcbnew

BOARD = "docs/analysis/base-station-adr149/base_station_routed_holed_62x46.kicad_pcb"
WORK = "docs/analysis/base-station-adr149/_route_work"
LAYER = pcbnew.F_Cu
KEEP_OUT = 0.22       # mm; board rule is 0.20, keep a little margin
STEP = 0.02

b = pcbnew.LoadBoard(BOARD)
mcu = b.FindFootprintByReference("U_MCU")
pads = {str(p.GetNumber()): p for p in mcu.Pads()}
p5, p1 = pads["5"], pads["1"]
if p5.GetNetname() != "IOVDD" or p1.GetNetname() != "IOVDD":
    print("REFUSED: pads 1/5 are not both IOVDD; board changed")
    sys.exit(2)
A = p5.GetPosition()
B = p1.GetPosition()
ax, ay = pcbnew.ToMM(A.x), pcbnew.ToMM(A.y)
bx, by = pcbnew.ToMM(B.x), pcbnew.ToMM(B.y)
print("pad5 (%.3f, %.3f) -> pad1 (%.3f, %.3f), both IOVDD" % (ax, ay, bx, by))

# ---- foreign copper on F.Cu (IOVDD excluded: that is what we are joining) --------------
obs = []
for t in b.GetTracks():
    if isinstance(t, pcbnew.PCB_VIA):
        if t.GetLayer() == LAYER:
            c = t.GetPosition()
            r = t.GetWidth(LAYER) / 2e6 if hasattr(t.GetWidth(), "__call__") else 0.15
            obs.append((pcbnew.ToMM(c.x) - 0.15, pcbnew.ToMM(c.y) - 0.15,
                        pcbnew.ToMM(c.x) + 0.15, pcbnew.ToMM(c.y) + 0.15))
        continue
    if not isinstance(t, pcbnew.PCB_TRACK) or t.GetLayer() != LAYER:
        continue
    if t.GetNetname() == "IOVDD":
        continue
    s, e = t.GetStart(), t.GetEnd()
    w = t.GetWidth() / 2e6
    obs.append((min(pcbnew.ToMM(s.x), pcbnew.ToMM(e.x)) - w,
                min(pcbnew.ToMM(s.y), pcbnew.ToMM(e.y)) - w,
                max(pcbnew.ToMM(s.x), pcbnew.ToMM(e.x)) + w,
                max(pcbnew.ToMM(s.y), pcbnew.ToMM(e.y)) + w))

# foreign pads, but NOT the two pads we are joining and NOT any other IOVDD pad
for f in b.GetFootprints():
    for pd in f.Pads():
        if pd.GetLayer() != LAYER:
            continue
        if pd.GetNetname() == "IOVDD":
            continue
        bb = pd.GetBoundingBox()
        obs.append((pcbnew.ToMM(bb.GetLeft()), pcbnew.ToMM(bb.GetTop()),
                    pcbnew.ToMM(bb.GetRight()), pcbnew.ToMM(bb.GetBottom())))
print("foreign copper rectangles on F.Cu: %d" % len(obs))


def clear(x1, y1, x2, y2, skip_start=False):
    L = max(abs(x2 - x1), abs(y2 - y1))
    n = max(int(L / (STEP / 2)) + 1, 2)
    for i in range(n + 1):
        if skip_start and i == 0:
            continue
        f = i / n
        x, y = x1 + (x2 - x1) * f, y1 + (y2 - y1) * f
        for ox1, oy1, ox2, oy2 in obs:
            if ox1 - KEEP_OUT < x < ox2 + KEEP_OUT and oy1 - KEEP_OUT < y < oy2 + KEEP_OUT:
                return False
    return True


# try channels progressively further west; pad column left edge is 47.990
for ch in (47.70, 47.60, 47.50, 47.40, 47.30, 47.20, 47.00, 46.80):
    path = [(ax, ay), (ch, ay), (ch, by), (bx, by)]
    segs = list(zip(path, path[1:]))
    ok = True
    for i, ((x1, y1), (x2, y2)) in enumerate(segs):
        # skip the first sample of segment 0 and 1 (they sit inside pad 5 / the channel corner)
        if not clear(x1, y1, x2, y2, skip_start=(i == 0)):
            ok = False
            break
    if ok:
        print("channel x=%.3f is clear (%.3f mm from the pad-column edge at 47.990)"
              % (ch, 47.990 - ch))
        chosen = path
        break
else:
    print("REFUSED: no clear west channel found. Leaving pad 5 unconnected is correct.")
    sys.exit(1)

print("path:")
for (x1, y1), (x2, y2) in zip(chosen, chosen[1:]):
    print("  (%.3f, %.3f) -> (%.3f, %.3f)  %.3f mm"
          % (x1, y1, x2, y2, ((x2 - x1) ** 2 + (y2 - y1) ** 2) ** 0.5))

net = p5.GetNet()
for (x1, y1), (x2, y2) in zip(chosen, chosen[1:]):
    sg = pcbnew.PCB_TRACK(b)
    sg.SetStart(pcbnew.VECTOR2I(int(pcbnew.FromMM(x1)), int(pcbnew.FromMM(y1))))
    sg.SetEnd(pcbnew.VECTOR2I(int(pcbnew.FromMM(x2)), int(pcbnew.FromMM(y2))))
    sg.SetWidth(int(pcbnew.FromMM(0.15)))
    sg.SetLayer(LAYER)
    sg.SetNet(net)
    b.Add(sg)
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
