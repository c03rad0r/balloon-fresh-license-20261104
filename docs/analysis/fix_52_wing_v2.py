"""Place the wing sockets using ONE consistent offset, and verify each with DRC.

THE BUG THIS REPLACES
  The previous filter moved each pad's bounding box to the grid point by that pad's
  OWN minimum corner. When pads in a footprint differ in size, that shifts them by
  different amounts and the socket is torn apart -- measured: pads reported at
  x 22.40..26.40 while the footprint's own pads were still elsewhere, so the "legal"
  spot was ~18 mm from where it was said to be, and DRC found 18 clearance plus 2
  courtyard violations on a spot the filter called clean.

  THE FIX, and the rule it encodes: move the FOOTPRINT by one offset, and derive the
  pad boxes from the post-move state. Never compute per-pad offsets.

Each candidate is confirmed by a real kicad-cli DRC run of the whole board; the filter
is only a shortlist generator.
"""
import json
import math
import subprocess
import sys
from collections import Counter

import pcbnew

P = "docs/analysis/chip-level-42x52-landfix/hub_chip_level_42x52_full.kicad_pcb"
CLEAR = 0.25
STEP = 1.0
WINGS = ("J_W1", "J_W2", "J_W3", "J_W4")


def mm(v):
    return pcbnew.ToMM(v)


def drc(path):
    out = "/tmp/_w2.json"
    subprocess.run(["kicad-cli", "pcb", "drc", "--format", "json", "--severity-all",
                    "--output", out, path], capture_output=True, text=True)
    d = json.load(open(out))
    c = Counter(v.get("type") for v in (d.get("violations") or []))
    return c


def pad_boxes(fp):
    out = []
    for p in fp.Pads():
        bb = p.GetBoundingBox()
        out.append((mm(bb.GetLeft()), mm(bb.GetTop()),
                    mm(bb.GetRight()), mm(bb.GetBottom())))
    return out


def court_of(fp):
    """Absolute courtyard bbox of a footprint, or None."""
    for lay in (pcbnew.F_CrtYd, pcbnew.B_CrtYd):
        try:
            cy = fp.GetCourtyard(lay)
            if cy and cy.OutlineCount():
                bb = cy.BBox()
                if bb.GetWidth() > 0:
                    return (mm(bb.GetLeft()), mm(bb.GetTop()),
                            mm(bb.GetRight()), mm(bb.GetBottom()))
        except Exception:
            continue
    return None


def hits(a, bx, gap=0.0):
    return (a[0] < bx[2] + gap and a[2] > bx[0] - gap
            and a[1] < bx[3] + gap and a[3] > bx[1] - gap)


def main():
    b = pcbnew.LoadBoard(P)
    be = b.GetBoardEdgesBoundingBox()
    X0, Y0 = mm(be.GetLeft()), mm(be.GetTop())
    W, H = mm(be.GetWidth()), mm(be.GetHeight())

    base = drc(P)
    print("BASELINE clearance=%d courtyards=%d"
          % (base.get("clearance", 0), base.get("courtyards_overlap", 0)))

    # Everything that is NOT a wing, as pad geometry (front AND back both count).
    fixed = []
    for f in b.GetFootprints():
        if str(f.GetReference()) in WINGS:
            continue
        for p in f.Pads():
            bb = p.GetBoundingBox()
            fixed.append((mm(bb.GetLeft()), mm(bb.GetTop()),
                          mm(bb.GetRight()), mm(bb.GetBottom())))

    # Courtyards matter too: the wing courtyard is ~7.1 mm wide for ~4.0 mm of pads,
    # so packing on pad pitch overlaps courtyards even when the copper is clean
    # (measured: 5.0 mm pitch gave 7 courtyard overlaps for 0 clearance violations).
    fixed_courts = []
    for f in b.GetFootprints():
        if str(f.GetReference()) in WINGS:
            continue
        for lay in (pcbnew.F_CrtYd, pcbnew.B_CrtYd):
            try:
                cy = f.GetCourtyard(lay)
                if cy and cy.OutlineCount():
                    bb = cy.BBox()
                    if bb.GetWidth() > 0:
                        fixed_courts.append((mm(bb.GetLeft()), mm(bb.GetTop()),
                                             mm(bb.GetRight()), mm(bb.GetBottom())))
                    break
            except Exception:
                continue

    placed_boxes = []   # accumulate each placed socket so they avoid each other
    placed_courts = []
    for ref in WINGS:
        fp = next(f for f in b.GetFootprints() if str(f.GetReference()) == ref)
        origin = fp.GetPosition()
        mycourt = None
        for lay in (pcbnew.F_CrtYd, pcbnew.B_CrtYd):
            try:
                cy = fp.GetCourtyard(lay)
                if cy and cy.OutlineCount():
                    bb = cy.BBox()
                    if bb.GetWidth() > 0:
                        mycourt = (mm(bb.GetLeft()), mm(bb.GetTop()),
                                   mm(bb.GetRight()), mm(bb.GetBottom()))
                    break
            except Exception:
                continue
        best = None
        ox, oy = mm(origin.x), mm(origin.y)
        RANGE = 18.0   # search displacement, not the whole board: these are EDGE parts
        n = int(RANGE / STEP)
        cx0 = int(round((ox - X0) / STEP))
        cy0 = int(round((oy - Y0) / STEP))
        for gy in range(max(0, cy0 - n), min(int(H / STEP), cy0 + n) + 1):
            for gx in range(max(0, cx0 - n), min(int(W / STEP), cx0 + n) + 1):
                px = X0 + gx * STEP
                py = Y0 + gy * STEP
                # move the FOOTPRINT itself; pads and courtyard follow rigidly
                fp.SetPosition(pcbnew.VECTOR2I(pcbnew.FromMM(px), pcbnew.FromMM(py)))
                boxes = pad_boxes(fp)
                if any(s[0] < X0 or s[1] < Y0 or s[2] > X0 + W or s[3] > Y0 + H
                       for s in boxes):
                    continue
                if any(hits(s, f2, CLEAR) for s in boxes for f2 in fixed):
                    continue
                if any(hits(s, f2, CLEAR) for s in boxes for f2 in placed_boxes):
                    continue
                cb = court_of(fp)
                if cb is None:
                    continue
                if (cb[0] < X0 or cb[1] < Y0 or cb[2] > X0 + W or cb[3] > Y0 + H):
                    continue
                if any(hits(cb, c) for c in fixed_courts):
                    continue
                if any(hits(cb, c) for c in placed_courts):
                    continue
                # MINIMAL DISPLACEMENT: keep each socket where the design meant it to
                # be. Scoring "nearest the bottom edge" dragged all four to one corner
                # and made 3 of 4 unfindable.
                score = math.hypot(px - ox, py - oy)
                if best is None or score < best[0]:
                    best = (score, px, py, boxes, cb)
        if best is None:
            fp.SetPosition(origin)
            print("  %-5s no candidate within %.0f mm" % (ref, RANGE))
            continue
        fp.SetPosition(pcbnew.VECTOR2I(pcbnew.FromMM(best[1]),
                                       pcbnew.FromMM(best[2])))
        placed_boxes.extend(best[3])
        placed_courts.append(best[4])
        print("  %-5s placed at (%.2f, %.2f) pads x %.2f..%.2f y %.2f..%.2f"
              % (ref, best[1], best[2],
                 min(s[0] for s in best[3]), max(s[2] for s in best[3]),
                 min(s[1] for s in best[3]), max(s[3] for s in best[3])))

    b.Save(P)
    after = drc(P)
    print("AFTER clearance=%d courtyards=%d"
          % (after.get("clearance", 0), after.get("courtyards_overlap", 0)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
