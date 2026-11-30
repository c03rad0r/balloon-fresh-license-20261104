"""Add the RFM96W module to the ADR-149 base station and re-measure.

WHAT THIS ANSWERS
    The stripped base station has 26 parts and 0 placement defects, but it cannot receive
    anything: ADR-149 D2 replaced the analogue chain with a purchased module, and that
    module was never placed. So "the board is clean" and "the board works" were different
    claims and only the first was true.

    This adds the module and answers the question that actually matters for ordering:
    does the board still fit in 62 x 28, or does the module force it bigger?

THE MODULE'S COST IS NOT ITS COURTYARD
    29.59 x 25.59 mm = 757 mm2 courtyard, which is larger than several of the surviving
    parts combined. On a 62 x 28 = 1736 mm2 board that is 44% of the total area. So the
    expected outcome is that 62 x 28 fails and a larger outline is needed. Measuring it is
    the point; guessing would have produced another wrong number.
"""
import os
import re
import subprocess
import sys
from collections import Counter

import pcbnew

SRC = "docs/analysis/base-station-adr149/_norfi.kicad_pcb"
FP_DIR = "tracker/hardware/footprints/rfm96w"
OUT_DIR = "docs/analysis/base-station-adr149"
EDGE, GAP, RES = 1.20, 0.30, 0.25


def cy_box(fp):
    pos = fp.GetPosition()
    px, py = pcbnew.ToMM(pos.x), pcbnew.ToMM(pos.y)
    for lay in ((pcbnew.B_CrtYd, pcbnew.F_CrtYd) if fp.IsFlipped()
                else (pcbnew.F_CrtYd, pcbnew.B_CrtYd)):
        try:
            c = fp.GetCourtyard(lay)
        except Exception:
            continue
        if c and c.OutlineCount():
            box = c.BBox()
            if box.GetWidth() > 0:
                return (pcbnew.ToMM(box.GetLeft()) - px, pcbnew.ToMM(box.GetTop()) - py,
                        pcbnew.ToMM(box.GetWidth()), pcbnew.ToMM(box.GetHeight()))
    box = fp.GetBoundingBox(False, False)
    return (pcbnew.ToMM(box.GetLeft()) - px, pcbnew.ToMM(box.GetTop()) - py,
            pcbnew.ToMM(box.GetWidth()), pcbnew.ToMM(box.GetHeight()))


def run(W, H):
    b = pcbnew.LoadBoard(SRC)
    assert b is not None, "stripped board failed to load"

    # --- add the module ---
    if b.FindFootprintByReference("U_RADIO") is None:
        fp = pcbnew.FootprintLoad(FP_DIR, "RFM96W_Breakout_Adafruit")
        assert fp is not None, "footprint failed to load from %s" % FP_DIR
        fp.SetReference("U_RADIO")
        fp.SetPosition(pcbnew.VECTOR2I(int(pcbnew.FromMM(30)), int(pcbnew.FromMM(20))))
        b.Add(fp)
        del fp
        b.BuildConnectivity()

    edge = [x for x in b.GetDrawings() if x.GetLayer() == pcbnew.Edge_Cuts]
    rects = [x for x in edge if x.GetShape() == pcbnew.SHAPE_T_RECT]
    if not rects:
        print("REFUSED: outline is not a single rectangle")
        return 2
    r = rects[0]
    s0 = r.GetStart()
    r.SetEnd(pcbnew.VECTOR2I(int(s0.x + pcbnew.FromMM(W)), int(s0.y + pcbnew.FromMM(H))))
    st, en = r.GetStart(), r.GetEnd()
    X0 = pcbnew.ToMM(min(st.x, en.x)); Y0 = pcbnew.ToMM(min(st.y, en.y))
    W = pcbnew.ToMM(abs(en.x - st.x)); H = pcbnew.ToMM(abs(en.y - st.y))
    del edge, rects

    nx, ny = int(W / RES) + 8, int(H / RES) + 8
    occ = {s: [[False] * nx for _ in range(ny)] for s in ("front", "back")}

    def block(side, box):
        g = occ[side]
        i0 = max(0, int((box[0] - GAP) / RES)); i1 = min(nx, int((box[0] + box[2] + GAP) / RES) + 2)
        j0 = max(0, int((box[1] - GAP) / RES)); j1 = min(ny, int((box[1] + box[3] + GAP) / RES) + 2)
        for j in range(j0, j1):
            row = g[j]
            for i in range(i0, i1):
                row[i] = True

    def free_at(side, x, y, w, h):
        g = occ[side]
        i0 = max(0, int((x - GAP) / RES)); i1 = min(nx, int((x + w + GAP) / RES) + 2)
        j0 = max(0, int((y - GAP) / RES)); j1 = min(ny, int((y + h + GAP) / RES) + 2)
        for j in range(j0, j1):
            row = g[j]
            for i in range(i0, i1):
                if row[i]:
                    return False
        return True

    placed_refs = set()

    def board_overlaps(ref, side):
        """Check ONLY against parts already placed in this pass.

        MEASURED BUG this fixes: the first version compared against every footprint on the
        board, including the 26 that had not been moved yet and were still sitting at their
        coordinates from the old 70 x 50 layout. The largest part was therefore rejected at
        every outline size -- "FAILED U_RADIO" at 62x28 through 62x46 -- because it collided
        with ghosts of the previous layout rather than with anything real. A part that has
        not been placed yet is not an obstacle; it is part of the problem being solved.
        """
        fp = b.FindFootprintByReference(ref)
        if fp is None:
            return ["<not found>"]
        c = cy_box(fp)
        p = fp.GetPosition()
        mine = (pcbnew.ToMM(p.x) + c[0], pcbnew.ToMM(p.y) + c[1], c[2], c[3])
        hits = []
        for o in b.GetFootprints():
            orf = str(o.GetReference())
            if orf == ref or orf not in placed_refs:
                continue
            if ("back" if o.IsFlipped() else "front") != side:
                continue
            oc = cy_box(o)
            op = o.GetPosition()
            t = (pcbnew.ToMM(op.x) + oc[0], pcbnew.ToMM(op.y) + oc[1], oc[2], oc[3])
            if (mine[0] < t[0] + t[2] - 0.01 and t[0] < mine[0] + mine[2] - 0.01
                    and mine[1] < t[1] + t[3] - 0.01 and t[1] < mine[1] + mine[3] - 0.01):
                hits.append(orf)
        return hits

    parts = list(b.GetFootprints())
    parts.sort(key=lambda f: -max(cy_box(f)[2], cy_box(f)[3]))
    fail = []
    used = Counter()
    for fp in parts:
        ref = str(fp.GetReference())
        tht = any(p.GetAttribute() == pcbnew.PAD_ATTRIB_PTH for p in fp.Pads())
        sides = ("front",) if tht else ("front", "back")
        done = False
        for side in sides:
            for rot in (0.0, 90.0, 180.0, 270.0):
                flipped = False
                if side == "back":
                    fp.Flip(fp.GetPosition(), False)
                    flipped = True
                fp.SetOrientationDegrees(rot)
                c = cy_box(fp)
                w, h = c[2], c[3]
                y = EDGE
                while y + h <= H - EDGE and not done:
                    x = EDGE
                    while x + w <= W - EDGE:
                        if free_at(side, x, y, w, h):
                            fp.SetPosition(pcbnew.VECTOR2I(
                                int(pcbnew.FromMM(x + X0 - c[0])),
                                int(pcbnew.FromMM(y + Y0 - c[1]))))
                            if not board_overlaps(ref, side):
                                cc = cy_box(fp)
                                pp = fp.GetPosition()
                                block(side, (pcbnew.ToMM(pp.x) + cc[0],
                                             pcbnew.ToMM(pp.y) + cc[1], cc[2], cc[3]))
                                placed_refs.add(ref)
                                used[side] += 1
                                done = True
                                break
                        x += 0.5
                    y += 0.5
                if done:
                    break
                if flipped:
                    fp.SetOrientationDegrees(0.0)
                    fp.Flip(fp.GetPosition(), False)
        if not done:
            fail.append(ref)

    os.makedirs(OUT_DIR, exist_ok=True)
    OUT = os.path.join(OUT_DIR, "base_station_withradio_%gx%g.kicad_pcb" % (W, H))
    b.BuildConnectivity()
    b.Save(OUT)
    v = pcbnew.LoadBoard(OUT)
    rpt = "/tmp/withradio_%gx%g.rpt" % (W, H)
    subprocess.run(["kicad-cli", "pcb", "drc", "--output", rpt, "--severity-all", OUT],
                   capture_output=True, text=True)
    c = Counter(re.findall(r"^\[([a-z_]+)\]", open(rpt).read(), re.M))
    hard = sum(c.get(k, 0) for k in ("courtyards_overlap", "clearance", "shorting_items"))
    print("  %gx%-5g area %6.2f cm2 | placed %d/%d | court %d clear %d short %d | hard %d"
          % (W, H, W * H / 100, len(parts) - len(fail), len(parts),
             c.get("courtyards_overlap", 0), c.get("clearance", 0),
             c.get("shorting_items", 0), hard)
          + (" | FAILED %s" % ",".join(fail) if fail else ""))
    return 0 if hard == 0 and not fail else 1


if __name__ == "__main__":
    rc = 0
    for W, H in ((62, 28), (62, 34), (62, 40), (62, 46)):
        rc |= run(W, H)
    sys.exit(0 if rc == 0 else 1)
