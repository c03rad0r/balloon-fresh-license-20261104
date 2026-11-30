"""Route the ADR-149 base station: DSN out -> FreeRouting -> SES in.

WHY THIS ROUTER AND NOT MY OWN
    Three times today a checker I wrote reported something other than what it claimed:
    courtyard overlaps that were real 19 mm intersections, drill violations that were my
    own config artifact, and a part "failing" at every outline size because it collided with
    ghosts of the previous layout. An A* router I wrote in an afternoon would be the fourth
    instance, and unlike a checker it would leave copper on the board that looks routed.

    FreeRouting 2.5.0 is installed on this host and has been routing boards for years. Use it.

THE INTERFACE
    KiCad 9's CLI has no DSN export. The pcbnew module does: pcbnew.ExportSpecctraDSN(board,
    filename). FreeRouting consumes the .dsn and emits a .ses (Specctra session). Then
    pcbnew.ImportSpecctraSES(board, filename) merges the routing back into the board.

    This is the documented round trip, not a guess. If any step returns falsy the whole
    run refuses rather than continuing with a partially-routed board.

WHAT THIS DOES NOT DO
    It does not assign nets. The board carries 137 netted pads and 95 unconnected items
    reported by DRC. FreeRouting routes what the netlist says, so if the netlist is wrong
    the routing is wrong and will still look complete. The gate on this output is DRC plus
    an explicit unconnected count, never the router's own "routing complete" message.
"""
import os
import re
import shutil
import subprocess
import sys
from collections import Counter

import pcbnew

IN_BOARD = "docs/analysis/base-station-adr149/base_station_withradio_62x34.kicad_pcb"
OUT_DIR = "docs/analysis/base-station-adr149"
WORK = "/tmp/route_base"
DSN = os.path.join(WORK, "base.dsn")
SES = os.path.join(WORK, "base.ses")
ROUTED = os.path.join(OUT_DIR, "base_station_routed_62x34.kicad_pcb")


def drc_counts(path):
    rpt = os.path.join(WORK, os.path.basename(path) + ".rpt")
    subprocess.run(["kicad-cli", "pcb", "drc", "--output", rpt, "--severity-all", path],
                   capture_output=True, text=True)
    txt = open(rpt).read()
    return Counter(re.findall(r"^\[([a-z_]+)\]", txt, re.M)), rpt


def main():
    os.makedirs(WORK, exist_ok=True)
    os.makedirs(OUT_DIR, exist_ok=True)

    b = pcbnew.LoadBoard(IN_BOARD)
    if b is None:
        print("REFUSED: input board failed to load")
        return 2

    nets = [b.GetNetInfo().GetNetItem(i).GetNetname()
            for i in range(b.GetNetCount())]
    named = [n for n in nets if n and n != ""]
    print("nets on board: %d named" % len(named))
    if len(named) < 2:
        print("REFUSED: fewer than 2 named nets; nothing to route")
        return 2

    # --- DSN export ---
    if os.path.exists(DSN):
        os.remove(DSN)
    ok = pcbnew.ExportSpecctraDSN(b, DSN)
    if not ok or not os.path.exists(DSN) or os.path.getsize(DSN) < 1000:
        print("REFUSED: DSN export produced nothing usable (%r)" % (ok,))
        return 2
    print("dsn: %s (%d bytes)" % (DSN, os.path.getsize(DSN)))

    # --- route ---
    cmd = ["freerouting", "-de", DSN, "-do", SES, "-mp", "100"]
    print("running: %s" % " ".join(cmd), flush=True)
    r = subprocess.run(cmd, capture_output=True, text=True, timeout=3000)
    print(r.stdout[-2500:] if r.stdout else "(no stdout)")
    if not os.path.exists(SES) or os.path.getsize(SES) < 500:
        print("REFUSED: FreeRouting produced no session file")
        return 2
    print("ses: %s (%d bytes)" % (SES, os.path.getsize(SES)))

    # --- import back into a COPY, verify, then keep ---
    shutil.copy(IN_BOARD, ROUTED)
    b2 = pcbnew.LoadBoard(ROUTED)
    ok = pcbnew.ImportSpecctraSES(b2, SES)
    if not ok:
        print("REFUSED: SES import failed")
        return 2
    b2.BuildConnectivity()
    tracks = len(b2.GetTracks())
    print("tracks after import: %d" % tracks)
    if tracks == 0:
        print("REFUSED: import merged no tracks")
        return 2
    b2.Save(ROUTED)

    v = pcbnew.LoadBoard(ROUTED)
    print("\nfinal: %d footprints, %d tracks, %d vias, %d zones"
          % (len(v.GetFootprints()), len(v.GetTracks()),
             sum(1 for t in v.GetTracks() if t.Type() == pcbnew.PCB_VIA_T),
             v.GetAreaCount()))

    c, rpt = drc_counts(ROUTED)
    print("\nDRC (the authority):")
    for k in ("unconnected_items", "clearance", "shorting_items", "courtyards_overlap",
              "track_dangling", "via_dangling", "solder_mask_bridge"):
        print("  %-24s %d" % (k, c.get(k, 0)))
    print("\nreport: %s" % rpt)
    return 0


if __name__ == "__main__":
    sys.exit(main())
