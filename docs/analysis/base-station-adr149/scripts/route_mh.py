"""Route the mounting-hole board: DSN out -> FreeRouting -> SES in, then DRC.

WHY THIS REUSES THE EXISTING ROUND TRIP
    docs/analysis/base-station-adr149/route.py already drives pcbnew.ExportSpecctraDSN ->
    freerouting -> pcbnew.ImportSpecctraSES and was used to produce the board of record. A
    second router would be a second thing to be wrong. This is the same path with a different
    input file.

THE AUTHORITY IS DRC, NOT THE ROUTER
    FreeRouting prints "routing complete". That message is not a gate. The verdict is
    kicad-cli pcb drc's unconnected_items and shorting_items counts on the saved file, read
    after the import, from disk.
"""
import os
import re
import shutil
import subprocess
import sys
from collections import Counter

import pcbnew

IN_BOARD = "docs/analysis/base-station-adr149/base_station_mh.kicad_pcb"
OUT_BOARD = "docs/analysis/base-station-adr149/base_station_mh_routed.kicad_pcb"
WORK = "/tmp/route_mh"
DSN = os.path.join(WORK, "mh.dsn")
SES = os.path.join(WORK, "mh.ses")


def drc(path):
    rpt = os.path.join(WORK, os.path.basename(path) + ".rpt")
    subprocess.run(["kicad-cli", "pcb", "drc", "--output", rpt, "--severity-all", path],
                   capture_output=True, text=True)
    txt = open(rpt).read()
    return Counter(re.findall(r"^\[([a-z_]+)\]", txt, re.M)), rpt


def main():
    os.makedirs(WORK, exist_ok=True)
    b = pcbnew.LoadBoard(IN_BOARD)
    if b is None:
        print("REFUSED: %s did not load" % IN_BOARD)
        return 2
    print("input: %d footprints, %d tracks" % (len(b.GetFootprints()), len(b.GetTracks())))

    if os.path.exists(DSN):
        os.remove(DSN)
    ok = pcbnew.ExportSpecctraDSN(b, DSN)
    if not ok or not os.path.exists(DSN):
        print("REFUSED: DSN export produced nothing")
        return 2
    print("dsn: %d bytes" % os.path.getsize(DSN))
    del b   # do not hold the board across the router run

    if os.path.exists(SES):
        os.remove(SES)
    r = subprocess.run(["freerouting", "-de", DSN, "-do", SES, "-mp", "200"],
                       capture_output=True, text=True, timeout=3000)
    tail = (r.stdout or "").strip().splitlines()[-6:]
    for line in tail:
        print("  router:", line)
    if not os.path.exists(SES) or os.path.getsize(SES) < 500:
        print("REFUSED: no session file")
        return 2
    print("ses: %d bytes" % os.path.getsize(SES))

    shutil.copy(IN_BOARD, OUT_BOARD)
    b2 = pcbnew.LoadBoard(OUT_BOARD)
    if b2 is None:
        print("REFUSED: copy did not load")
        return 2
    if not pcbnew.ImportSpecctraSES(b2, SES):
        print("REFUSED: SES import failed")
        return 2
    b2.Save(OUT_BOARD)
    n = len(b2.GetTracks())
    print("tracks after import: %d" % n)
    del b2

    c, rpt = drc(OUT_BOARD)
    print("\nDRC on %s:" % OUT_BOARD)
    for k in ("unconnected_items", "shorting_items", "clearance", "courtyards_overlap",
              "hole_clearance", "hole_to_hole", "track_dangling", "via_dangling"):
        print("  %-22s %d" % (k, c.get(k, 0)))
    print("report: %s" % rpt)
    return 0 if c.get("unconnected_items", 1) == 0 and c.get("shorting_items", 1) == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
