"""Route the 62x46 base station that now carries four mounting holes.

WHY A NEW FILE RATHER THAN AN EDIT OF route.py:
  route.py hardcodes base_station_withradio_62x34.kicad_pcb, and it works in /tmp. /tmp on this
  host is tmpfs (RAM-backed, cleared on reboot, and a 24 h cleanup prunes it) -- three build
  artefacts have already been lost there on this project. This version writes its scratch files
  next to the board instead.

THE BOARD THIS ROUTES (measured 2026-11-30):
  62.15 x 46.15 mm = 28.68 cm2, 31 footprints (27 parts + 4 mounting holes), 0 tracks.
  The four holes are H1..H4 at the corners, 2.50 mm in from each edge, each clearing every part
  by >= 2.50 mm. DRC on the un-routed board: 0 violations, 95 unconnected.

WHAT "DONE" MEANS HERE (D-137 / honest gate evidence):
  DRC is the authority. A run that leaves unconnected_items > 0 is a PARTIAL route and this
  script exits 1 so it cannot be reported as success. Do not read a green track count as success.
"""
import os
import re
import shutil
import subprocess
import sys
from collections import Counter

import pcbnew

HERE = "docs/analysis/base-station-adr149"
IN_BOARD = os.path.join(HERE, "base_station_holed_62x46.kicad_pcb")
ROUTED = os.path.join(HERE, "base_station_routed_holed_62x46.kicad_pcb")
WORK = os.path.join(HERE, "_route_work")
DSN = os.path.join(WORK, "base.dsn")
SES = os.path.join(WORK, "base.ses")

MAX_ROUNDS = 3          # FreeRouting passes at increasing effort; stop as soon as DRC is clean
PASS_TIMEOUT = 1800


def drc_counts(path):
    rpt = os.path.join(WORK, os.path.basename(path) + ".rpt")
    subprocess.run(["kicad-cli", "pcb", "drc", "--output", rpt, "--severity-all", path],
                   capture_output=True, text=True)
    if not os.path.exists(rpt):
        return Counter(), None
    txt = open(rpt).read()
    return Counter(re.findall(r"^\[([a-z_]+)\]", txt, re.M)), rpt


def main():
    os.makedirs(WORK, exist_ok=True)

    b = pcbnew.LoadBoard(IN_BOARD)
    if b is None:
        print("REFUSED: input board failed to load: %s" % IN_BOARD)
        return 2

    box = b.GetBoardEdgesBoundingBox()
    W = box.GetWidth() / 1e6
    H = box.GetHeight() / 1e6
    nfp = len(list(b.GetFootprints()))
    holes = [f for f in b.GetFootprints()
             if "MountingHole" in str(f.GetFPID().GetLibItemName())]
    nets = [b.GetNetInfo().GetNetItem(i).GetNetname() for i in range(b.GetNetCount())]
    named = [n for n in nets if n and n != ""]
    print("input: %.2f x %.2f mm = %.2f cm2, %d footprints (%d mounting holes), %d named nets, %d tracks"
          % (W, H, W * H / 100, nfp, len(holes), len(named), len(b.GetTracks())))

    if len(holes) != 4:
        print("REFUSED: expected the 4 mounting holes on this board; found %d" % len(holes))
        return 2
    if len(named) < 2:
        print("REFUSED: fewer than 2 named nets; nothing to route")
        return 2
    if len(b.GetTracks()) > 0:
        print("REFUSED: board already carries tracks; this script routes an un-routed board")
        return 2

    if os.path.exists(DSN):
        os.remove(DSN)
    ok = pcbnew.ExportSpecctraDSN(b, DSN)
    if not ok or not os.path.exists(DSN) or os.path.getsize(DSN) < 1000:
        print("REFUSED: DSN export produced nothing usable (%r)" % (ok,))
        return 2
    print("dsn: %s (%d bytes)" % (DSN, os.path.getsize(DSN)))

    best = None
    for rnd in range(1, MAX_ROUNDS + 1):
        if os.path.exists(SES):
            os.remove(SES)
        # effort rises each round; -mp is the max-passes knob
        mp = 100 * rnd
        cmd = ["freerouting", "-de", DSN, "-do", SES, "-mp", str(mp)]
        print("\nround %d/%d: %s" % (rnd, MAX_ROUNDS, " ".join(cmd)), flush=True)
        try:
            r = subprocess.run(cmd, capture_output=True, text=True, timeout=PASS_TIMEOUT)
        except subprocess.TimeoutExpired:
            print("  timeout after %d s" % PASS_TIMEOUT)
            continue
        if not os.path.exists(SES) or os.path.getsize(SES) < 500:
            print("  no session file (rc=%d); stderr tail: %s"
                  % (r.returncode, (r.stderr or "")[-400:]))
            continue
        print("  ses: %d bytes" % os.path.getsize(SES))

        shutil.copy(IN_BOARD, ROUTED)
        b2 = pcbnew.LoadBoard(ROUTED)
        if not pcbnew.ImportSpecctraSES(b2, SES):
            print("  REFUSED: SES import failed")
            continue
        b2.BuildConnectivity()
        tr = len(b2.GetTracks())
        print("  tracks after import: %d" % tr)
        if tr == 0:
            print("  REFUSED: import merged no tracks")
            continue
        b2.Save(ROUTED)

        c, rpt = drc_counts(ROUTED)
        unc = c.get("unconnected_items", 0)
        others = int(sum(v for k, v in c.items() if k != "unconnected_items"))
        print("  DRC: unconnected=%d  other violations=%d" % (unc, others))
        if best is None or unc < best[0]:
            best = (unc, others, rnd, tr, dict(c), rpt)
        if unc == 0 and others == 0:
            break

    if best is None:
        print("\nFAILED: no routing round produced a usable session")
        return 1

    unc, others, rnd, tr, counts, rpt = best
    v = pcbnew.LoadBoard(ROUTED)
    vb = v.GetBoardEdgesBoundingBox()
    print("\n=== BEST RESULT (round %d) ===" % rnd)
    print("%.2f x %.2f mm = %.2f cm2, %d footprints, %d tracks, %d vias"
          % (vb.GetWidth() / 1e6, vb.GetHeight() / 1e6,
             (vb.GetWidth() / 1e6) * (vb.GetHeight() / 1e6) / 100.0,
             len(list(v.GetFootprints())), tr,
             sum(1 for t in v.GetTracks() if t.Type() == pcbnew.PCB_VIA_T)))
    for k in ("unconnected_items", "clearance", "shorting_items", "courtyards_overlap",
              "track_dangling", "via_dangling", "solder_mask_bridge"):
        print("  %-22s %d" % (k, counts.get(k, 0)))
    print("report: %s" % rpt)

    if unc > 0 or others > 0:
        print("\nPARTIAL ROUTE -- not a finished board. unconnected=%d other=%d" % (unc, others))
        return 1
    print("\nCOMPLETE: DRC clean, %d tracks, %d vias" % (tr, sum(1 for t in v.GetTracks()
                                                               if t.Type() == pcbnew.PCB_VIA_T)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
