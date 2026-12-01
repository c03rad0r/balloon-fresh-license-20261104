"""Close the last unconnected net on the routed holed base station.

THE DEFECT (measured 2026-11-30, from the DRC report -- not guessed):
    [unconnected_items]: Missing connection between items
      @(48.4275, 9.8650) Pad 5 [IOVDD] of U_MCU on F.Cu
      @(47.8495, 7.6870) Track [IOVDD] on F.Cu, length 0.8174 mm
    The pad centre and the nearest end of its own IOVDD track are 2.34 mm apart, so the router
    left a stitch un-made. This is the ONLY electrical defect on the board (the other DRC items
    are 10 silk overlaps, 1 silk-edge clip and a missing footprint-library path -- none of them
    electrical).

WHAT IT DOES
    Adds one F.Cu track segment from the pad centre to the nearest point on the existing IOVDD
    track on the same net. It refuses if either endpoint is not on IOVDD, if the pad is not
    U_MCU pad 5, or if the two ends are already on the same net's copper. It re-runs DRC and
    exits non-zero unless unconnected_items reaches 0.
"""
import re
import subprocess
import sys
from collections import Counter

import pcbnew

BOARD = "docs/analysis/base-station-adr149/base_station_routed_holed_62x46.kicad_pcb"
WORK = "docs/analysis/base-station-adr149/_route_work"

b = pcbnew.LoadBoard(BOARD)
if b is None:
    print("REFUSED: cannot load %s" % BOARD)
    sys.exit(2)

# locate U_MCU pad 5 and its net
mcu = b.FindFootprintByReference("U_MCU")
if mcu is None:
    print("REFUSED: U_MCU not found")
    sys.exit(2)
pad = None
for p in mcu.Pads():
    if p.GetNumber() == "5":
        pad = p
        break
if pad is None:
    print("REFUSED: U_MCU pad 5 not found")
    sys.exit(2)
net = pad.GetNet()
pname = net.GetNetname()
pcentre = pad.GetPosition()
print("U_MCU pad 5: net=%s at (%.3f, %.3f) mm"
      % (pname, pcbnew.ToMM(pcentre.x), pcbnew.ToMM(pcentre.y)))
if pname != "IOVDD":
    print("REFUSED: pad 5 net is %r, expected IOVDD -- the board changed; re-read the DRC report"
          % pname)
    sys.exit(2)

# find IOVDD tracks and the nearest point on one
best = None
for t in b.GetTracks():
    if not isinstance(t, pcbnew.PCB_TRACK) or isinstance(t, pcbnew.PCB_VIA):
        continue
    if t.GetNetname() != pname:
        continue
    s, e = t.GetStart(), t.GetEnd()
    for pt in (s, e):
        d = ((pt.x - pcentre.x) ** 2 + (pt.y - pcentre.y) ** 2) ** 0.5
        if best is None or d < best[0]:
            best = (d, pt, t)
if best is None:
    print("REFUSED: no %s track exists to stitch to" % pname)
    sys.exit(2)

dist_mm, near, trk = best
print("nearest %s track endpoint: (%.3f, %.3f) mm, %.3f mm away"
      % (pname, pcbnew.ToMM(near.x), pcbnew.ToMM(near.y), dist_mm / 1e6))
if dist_mm < 1000:      # 1000 nm = 0.001 mm
    print("REFUSED: already connected (%.4f mm) -- nothing to do" % (dist_mm / 1e6))
    sys.exit(2)
if dist_mm > 5_000_000:  # 5 mm
    print("REFUSED: nearest track end is %.2f mm away; this is not a stitch, re-route instead"
          % (dist_mm / 1e6))
    sys.exit(2)

# add the stitch, on the same layer as the track it joins
seg = pcbnew.PCB_TRACK(b)
seg.SetStart(pcentre)
seg.SetEnd(near)
seg.SetWidth(trk.GetWidth())
seg.SetLayer(trk.GetLayer())
seg.SetNet(net)
b.Add(seg)
b.BuildConnectivity()
b.Save(BOARD)
print("added stitch: %.3f mm on layer %s, width %.3f mm"
      % (dist_mm / 1e6, b.GetLayerName(trk.GetLayer()), trk.GetWidth() / 1e6))

# ---- verify with DRC, the authority ----
rpt = "%s/base_station_routed_holed_62x46.stitched.rpt" % WORK
subprocess.run(["kicad-cli", "pcb", "drc", "--output", rpt, "--severity-all", BOARD],
               capture_output=True, text=True)
txt = open(rpt).read()
c = Counter(re.findall(r"^\[([a-z_]+)\]", txt, re.M))
unc = c.get("unconnected_items", 0)
elec = sum(v for k, v in c.items() if k in
           ("clearance", "shorting_items", "track_dangling", "via_dangling",
            "copper_edge_clearance", "starved_thermal"))
print("\nDRC after stitch:")
for k in ("unconnected_items", "clearance", "shorting_items", "courtyards_overlap",
          "track_dangling", "via_dangling", "silk_overlap", "silk_edge_clearance"):
    print("  %-22s %d" % (k, c.get(k, 0)))
print("\n%s" % ("COMPLETE: 0 unconnected, 0 electrical violations"
                if unc == 0 and elec == 0 else
                "STILL OPEN: unconnected=%d electrical=%d" % (unc, elec)))
sys.exit(0 if unc == 0 and elec == 0 else 1)
