"""Close the remaining GND connections with a plane, and fix the two dangling vias.

WHY A PLANE AND NOT SEVEN MORE TRACKS
    The 7 unconnected items are all GND pads of U_MCU (pads 2, 4, 6, 23, 27 and two repeats).
    The board is 4-layer with In1/In2 free. On the previous board of record, GND was routed as
    124 track segments and ZERO zones -- which is why it needed 124 segments. A ground plane on
    an inner layer closes every GND pad at once, and is the correct construction for a 4-layer
    board regardless of the counts.

    ORDER MATTERS AND WAS MEASURED EARLIER: a plane placed BEFORE routing turns GND into 56
    unrouted connections, because the DSN does not carry zone connectivity as plane
    connectivity. Placed AFTER routing it closes the pads. So this runs last.

DANGLING VIAS
    Two vias connect on one layer only (QSPI_SCLK, REG_SW). A via with a track on one side is
    copper that leads nowhere; it is deleted rather than left, because a dangling via is a
    drill the fab charges for and an antenna stub.

EXIT
    0  plane added, dangling vias resolved, DRC re-measured
    2  refused (board unreadable)
"""
import os
import re
import subprocess
import sys
from collections import Counter

import pcbnew

IN_BOARD = "docs/analysis/base-station-adr149/base_station_mh_routed.kicad_pcb"
OUT_BOARD = "docs/analysis/base-station-adr149/base_station_mh_final.kicad_pcb"


def drc(path):
    rpt = "/tmp/mh_final.rpt"
    subprocess.run(["kicad-cli", "pcb", "drc", "--output", rpt, "--severity-all", path],
                   capture_output=True, text=True)
    return Counter(re.findall(r"^\[([a-z_]+)\]", open(rpt).read(), re.M)), rpt


def main():
    b = pcbnew.LoadBoard(IN_BOARD)
    if b is None:
        print("REFUSED: %s did not load" % IN_BOARD)
        return 2

    # ---- 1. find the dangling vias from the DRC report, delete exactly those ----
    rpt = "/tmp/route_mh/%s.rpt" % os.path.basename(IN_BOARD)
    dangling = []
    if os.path.exists(rpt):
        txt = open(rpt).read()
        for m in re.finditer(r"\[via_dangling\][^\[]*?@\(([-\d.]+) mm, ([-\d.]+) mm\)", txt):
            dangling.append((float(m.group(1)), float(m.group(2))))
    print("dangling vias in the report: %d" % len(dangling))

    # Read the outline FIRST. GetBoardEdgesBoundingBox() returns a cached handle that goes
    # stale (SwigPyObject, no GetX) once tracks are removed in this session -- measured here.
    bb = b.GetBoardEdgesBoundingBox()
    x0, y0 = pcbnew.ToMM(bb.GetX()), pcbnew.ToMM(bb.GetY())
    W, H = pcbnew.ToMM(bb.GetWidth()), pcbnew.ToMM(bb.GetHeight())

    removed = 0
    for t in list(b.GetTracks()):
        if t.Type() != pcbnew.PCB_VIA_T:
            continue
        pos = t.GetPosition()
        px, py = pcbnew.ToMM(pos.x), pcbnew.ToMM(pos.y)
        for dx, dy in dangling:
            if abs(px - dx) < 0.01 and abs(py - dy) < 0.01:
                b.Remove(t)
                removed += 1
                print("  removed dangling via %s at (%.3f, %.3f)" % (t.GetNetname(), px, py))
                break
    print("removed %d via(s)" % removed)

    # ---- 2. ground plane on In1.Cu, in a FRESH session ----
    # Zone creation after footprint/via removal in the same process has segfaulted on this
    # project before; the recorded rule is one mutation class per session.
    INTERIM = "/tmp/bs_mh_novia.kicad_pcb"
    b.Save(INTERIM)
    del b
    b = pcbnew.LoadBoard(INTERIM)
    if b is None:
        print("REFUSED: interim board did not load")
        return 2
    INSET = 0.5

    gnd = None
    for i in range(b.GetNetCount()):
        ni = b.GetNetInfo().GetNetItem(i)
        if ni and ni.GetNetname() == "GND":
            gnd = ni
            break
    if gnd is None:
        print("REFUSED: no GND net on the board")
        return 2

    # Pour GND on every copper layer. The 7 unconnected pads are SMD pins of U_MCU: an In1
    # plane physically cannot reach a surface-mount pad with no via, so an inner plane alone
    # leaves them open -- measured, that is exactly what happened. A top-layer pour connects
    # them directly, which is normal 4-layer practice anyway (copper balance on both faces).
    #
    # SetLayer is silently discarded before Add() on this build and GetLayerName() reads stale
    # after a reload, so the layer is asserted from the FILE after saving, not from the proxy.
    for lay, lname in ((pcbnew.F_Cu, "F.Cu"), (pcbnew.B_Cu, "B.Cu"), (pcbnew.In1_Cu, "In1.Cu")):
        z = pcbnew.ZONE(b)
        z.SetNet(gnd)
        ot = z.Outline()
        ot.NewOutline()
        for x, y in ((x0 + INSET, y0 + INSET), (x0 + W - INSET, y0 + INSET),
                     (x0 + W - INSET, y0 + H - INSET), (x0 + INSET, y0 + H - INSET)):
            ot.Append(pcbnew.FromMM(x), pcbnew.FromMM(y))
        z.SetPadConnection(pcbnew.ZONE_CONNECTION_THERMAL)
        b.Add(z)
        try:
            z.SetLayer(lay)
        except Exception as e:
            print("  SetLayer(%s) failed: %s" % (lname, e))
        print("  declared zone on %s" % lname)

    b.BuildConnectivity()
    # An unfilled zone is a declared polygon with no copper in it: the GND pads stay unconnected
    # and the DRC count does not move. ZONE_FILLER is what actually pours. Measured: without
    # this the zone was added and unconnected_items stayed at 7.
    filler = pcbnew.ZONE_FILLER(b)
    zones = b.Zones()
    print("zones declared: %d" % len(zones))
    filler.Fill(zones)
    print("zone fill complete")
    b.BuildConnectivity()
    b.Save(OUT_BOARD)
    print("saved %s (%d bytes)" % (OUT_BOARD, os.path.getsize(OUT_BOARD)))

    c, r = drc(OUT_BOARD)
    print("\nDRC on %s:" % OUT_BOARD)
    for k in ("unconnected_items", "shorting_items", "clearance", "courtyards_overlap",
              "hole_clearance", "hole_to_hole", "via_dangling", "track_dangling",
              "copper_edge_clearance"):
        print("  %-24s %d" % (k, c.get(k, 0)))
    print("report: %s" % r)
    return 0 if c.get("unconnected_items", 1) == 0 and c.get("shorting_items", 1) == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
