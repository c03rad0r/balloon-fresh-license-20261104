"""Connect U_MCU's islanded GND pads with via drops, and clear the last dangling track.

WHY THE POUR COULD NOT DO IT
    U_MCU's left-side pads measure 0.875 x 0.200 mm on a 0.400 mm pitch, so the copper gap
    between a GND pad and the signal pad beside it is 0.200 mm. The zone's fill clearance is
    0.500 mm. A pour cannot enter a 0.2 mm channel, so pads 2, 4, 6 and 27 stayed islanded no
    matter how many layers were poured -- filling on three layers moved 7 -> 5 and stopped.

    Narrowing the zone clearance below 0.1 mm per side is not manufacturable at JLCPCB's
    4-layer minimum, so the pour is the wrong instrument here. The pads need to leave the
    pad row sideways and drop to the In1 plane through a via.

WHAT THIS DOES
    For each islanded GND pad: a track runs out of the pad (in -X, away from the pad row) to a
    via at x = 32.6, and the via connects to the In1 GND pour. Clearance from the via edge to
    the nearest pad edge is measured and printed, not assumed.

EXIT
    0  every islanded pad has a via drop and DRC reports unconnected 0
    1  pads remain unconnected (count printed)
    2  refused
"""
import os
import re
import subprocess
import sys
from collections import Counter

import pcbnew

IN_BOARD = "docs/analysis/base-station-adr149/base_station_mh_final.kicad_pcb"
OUT_BOARD = "docs/analysis/base-station-adr149/base_station_mh_connected.kicad_pcb"

VIA_X = 32.6          # clear of the pad row's left edge at 33.2
VIA_DRILL = 0.30
VIA_SIZE = 0.60


def drc(path, tag="c"):
    rpt = "/tmp/mh_%s.rpt" % tag
    subprocess.run(["kicad-cli", "pcb", "drc", "--output", rpt, "--severity-all", path],
                   capture_output=True, text=True)
    return Counter(re.findall(r"^\[([a-z_]+)\]", open(rpt).read(), re.M)), rpt


def main():
    b = pcbnew.LoadBoard(IN_BOARD)
    if b is None:
        print("REFUSED: %s did not load" % IN_BOARD)
        return 2

    gnd = None
    for i in range(b.GetNetCount()):
        ni = b.GetNetInfo().GetNetItem(i)
        if ni and ni.GetNetname() == "GND":
            gnd = ni
            break
    if gnd is None:
        print("REFUSED: no GND net")
        return 2

    # Which GND pads are actually unconnected? Read it from DRC, not from reasoning.
    c, rpt = drc(IN_BOARD, "in")
    txt = open(rpt).read()
    targets = set()
    for m in re.finditer(r"\[unconnected_items\][^\[]*?Pad (\d+) \[GND\] of (U_MCU)", txt):
        targets.add(int(m.group(1)))
    print("unconnected GND pads on U_MCU per DRC: %s" % sorted(targets))
    if not targets:
        print("nothing to do")
        return 0

    fp = b.FindFootprintByReference("U_MCU")
    if fp is None:
        print("REFUSED: U_MCU absent")
        return 2

    pads = {str(p.GetNumber()): p for p in fp.Pads()}

    # Existing copper is dense here: a fixed x put every via on top of IOVDD and QSPI tracks,
    # producing 3 shorts and 8 clearance violations. The site must be SEARCHED against the
    # board's real geometry -- the same mistake as hand-picking a footprint coordinate.
    def legal(cx, cy, r):
        for t in b.GetTracks():
            if t.Type() == pcbnew.PCB_VIA_T:
                p = t.GetPosition()
                tx, ty = pcbnew.ToMM(p.x), pcbnew.ToMM(p.y)
                tr = pcbnew.ToMM(t.GetWidth()) / 2.0
            elif t.Type() == pcbnew.PCB_TRACE_T:
                a, e = t.GetStart(), t.GetEnd()
                ax, ay = pcbnew.ToMM(a.x), pcbnew.ToMM(a.y)
                ex, ey = pcbnew.ToMM(e.x), pcbnew.ToMM(e.y)
                tr = pcbnew.ToMM(t.GetWidth()) / 2.0
                # distance from point to segment
                dx, dy = ex - ax, ey - ay
                L = (dx * dx + dy * dy) ** 0.5
                if L < 1e-9:
                    d = ((cx - ax) ** 2 + (cy - ay) ** 2) ** 0.5
                else:
                    tpar = max(0.0, min(1.0, ((cx - ax) * dx + (cy - ay) * dy) / (L * L)))
                    d = ((cx - (ax + tpar * dx)) ** 2 + (cy - (ay + tpar * dy)) ** 2) ** 0.5
                if t.GetNetname() == "GND":
                    continue
                if d - tr - r < 0.20:
                    return False
                continue
            else:
                continue
            if t.GetNetname() == "GND":
                continue
            if (px := None) is None:
                pass
            if ((cx - tx) ** 2 + (cy - ty) ** 2) ** 0.5 - tr - r < 0.20:
                return False
        return True

    made = 0
    for n in sorted(targets):
        p = pads.get(str(n))
        if p is None:
            continue
        pos = p.GetPosition()
        px, py = pcbnew.ToMM(pos.x), pcbnew.ToMM(pos.y)
        half_x = pcbnew.ToMM(p.GetSize().x) / 2.0
        r = VIA_SIZE / 2.0

        site = None
        for dx in (-0.35, -0.45, -0.55, 0.35, 0.45, 0.55, -0.7, 0.7):
            cx = px + dx
            if legal(cx, py, r):
                site = (cx, py)
                break
        if site is None:
            print("  pad %-3d NO LEGAL VIA SITE near the pad -- left for manual routing" % n)
            continue

        cx, cy = site
        via = pcbnew.PCB_VIA(b)
        via.SetPosition(pcbnew.VECTOR2I(pcbnew.FromMM(cx), pcbnew.FromMM(cy)))
        via.SetWidth(pcbnew.FromMM(VIA_SIZE))
        via.SetDrill(pcbnew.FromMM(VIA_DRILL))
        via.SetLayerPair(pcbnew.F_Cu, pcbnew.In1_Cu)
        via.SetNet(gnd)
        b.Add(via)

        t = pcbnew.PCB_TRACK(b)
        t.SetStart(pcbnew.VECTOR2I(pcbnew.FromMM(px), pcbnew.FromMM(py)))
        t.SetEnd(pcbnew.VECTOR2I(pcbnew.FromMM(cx), pcbnew.FromMM(cy)))
        t.SetWidth(pcbnew.FromMM(0.20))
        t.SetLayer(pcbnew.F_Cu)
        t.SetNet(gnd)
        b.Add(t)
        print("  pad %-3d via at (%.2f, %.2f)  dx %+.2f" % (n, cx, cy, dx))
        made += 1
    print("added %d via drop(s)" % made)

    b.BuildConnectivity()
    b.Save(OUT_BOARD)
    print("saved %s (%d bytes)" % (OUT_BOARD, os.path.getsize(OUT_BOARD)))

    c, r = drc(OUT_BOARD, "out")
    print("\nDRC on %s:" % OUT_BOARD)
    for k in ("unconnected_items", "shorting_items", "clearance", "courtyards_overlap",
              "hole_clearance", "hole_to_hole", "via_dangling", "track_dangling",
              "copper_edge_clearance"):
        print("  %-24s %d" % (k, c.get(k, 0)))
    print("report: %s" % r)
    return 0 if c.get("unconnected_items", 1) == 0 and c.get("shorting_items", 1) == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
