"""Base station, ADR-149: retire the analogue RF chain. Two phases, save/reload between.

WHY TWO PHASES
    Measured the hard way on this project twice now: after b.Remove() the board object's
    drawing list holds stale SWIG proxies, and touching one raises
    "'SwigPyObject' object has no attribute 'x'". The same list is also invalidated by
    removing while iterating it. The reliable pattern is:

        phase 1  load, collect live footprint objects, remove, save, exit
        phase 2  load the saved file fresh, read the outline, re-pack, save

    That is not defensive coding for its own sake -- it is the only order that worked.

WHAT RETIRES (ADR-149 D1-D3)
    The base station becomes a CONTROL BOARD. The 433 MHz front end is a purchased
    SX1276-class SPI module on SMA; no RF copper is laid out. That retires the detector,
    the VGA, both SAW filters, both bias tees, the LNA switch, the coupler tap, the
    masthead coax feed, and the decoupling that only served them.

USAGE
    python3 base_adr149_v2.py phase1          # strip, write placement-only board
    python3 base_adr149_v2.py phase2 62 46    # re-pack into a new outline, DRC
"""
import os
import re
import subprocess
import sys
from collections import Counter

import pcbnew

SRC = "tracker/hardware/base_station/base_station_v1_placed_v2.kicad_pcb"
OUT_DIR = "docs/analysis/base-station-adr149"
STRIPPED = os.path.join(OUT_DIR, "_nozones.kicad_pcb")
STRIPPED2 = os.path.join(OUT_DIR, "_norfi.kicad_pcb")
EDGE, GAP, RES = 1.20, 0.30, 0.25

RETIRE = {
    "U_DET", "C_DET1", "C_DET2", "FB_DET",          # AD8318 log detector + decoupling
    "U_VGA", "C_VGA1", "C_VGA2", "FB_VGA",          # ADL5240 VGA + decoupling
    "FLT_433_A", "FLT_433_B",                        # SAW band-pass filters
    "TEE1", "TEE2", "J_LNA_FEED",                    # bias tees + masthead coax feed
    "Q_LNA_SW", "R_LNA_ILIM", "C_LNA1", "C_LNA2",     # LNA switch, current set, DC inject
    "C_TAP",                                          # directional coupler tap
}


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


def phase0():
    """Drop zone fills. Its own phase on purpose.

    A zone's fill is a STALE POLYGON at the coordinates it was filled at; once footprints
    move it shorts to the pads that arrive underneath. Measured on this board: 77 clearance
    violations, every one pad-vs-F.Cu-GND-plane, all reporting "actual 0.0000 mm".

    TRAP, measured twice: removing footprints AND zones in one session core-dumps, and
    removing zones after an outline SetEnd() also core-dumps. One mutation class per
    process, with a save/reload between, is the only order that survives.
    """
    b = pcbnew.LoadBoard(SRC)
    assert b is not None, "source failed to load"
    nz = b.GetAreaCount()
    zs = list(b.Zones())
    for z in zs:
        b.Remove(z)
    del zs
    b.BuildConnectivity()
    os.makedirs(OUT_DIR, exist_ok=True)
    b.Save(STRIPPED)
    print("phase0: dropped %d zone fills -> %s" % (nz, STRIPPED))
    return 0


def phase1():
    b = pcbnew.LoadBoard(STRIPPED if os.path.exists(STRIPPED) else SRC)
    assert b is not None, "base station board failed to load"
    edge = [x for x in b.GetDrawings() if x.GetLayer() == pcbnew.Edge_Cuts]
    e = edge[0]
    st, en = e.GetStart(), e.GetEnd()
    W0 = pcbnew.ToMM(abs(en.x - st.x)); H0 = pcbnew.ToMM(abs(en.y - st.y))
    print("before: %.2f x %.2f = %.2f cm2, %d footprints"
          % (W0, H0, W0 * H0 / 100, len(b.GetFootprints())))

    present = {str(f.GetReference()) for f in b.GetFootprints()}
    missing = RETIRE - present
    if missing:
        print("REFUSED: retire set names parts not on the board: %s" % ", ".join(sorted(missing)))
        return 2

    ret = 0.0
    for f in b.GetFootprints():
        if str(f.GetReference()) in RETIRE:
            c = cy_box(f)
            ret += c[2] * c[3]
    print("retire set: %d parts, %.1f mm2 courtyard (%.1f%% of board)"
          % (len(RETIRE), ret, 100 * ret / (W0 * H0)))

    # Collect LIVE objects from GetFootprints(), then remove after the iteration ends.
    doomed = [f for f in b.GetFootprints() if str(f.GetReference()) in RETIRE]
    assert len(doomed) == len(RETIRE), "expected %d, found %d" % (len(RETIRE), len(doomed))
    for f in doomed:
        b.Remove(f)
    del doomed, edge

    # TRAP: doing this in phase 2 after the outline SetEnd() core-dumped. Fresh load only.
    nz = b.GetAreaCount()
    if nz:
        zs = list(b.Zones())
        for z in zs:
            b.Remove(z)
        del zs
        print("dropped %d stale zone fills" % nz)
    b.BuildConnectivity()
    assert b.GetAreaCount() == 0, "zone removal did not take effect"
    print("after delete: %d footprints, %d zones" % (len(b.GetFootprints()), b.GetAreaCount()))
    os.makedirs(OUT_DIR, exist_ok=True)
    b.Save(STRIPPED2)
    print("wrote %s" % STRIPPED2)
    return 0


def phase2(W, H):
    b = pcbnew.LoadBoard(STRIPPED2)
    assert b is not None, "stripped board failed to load"
    edge = [x for x in b.GetDrawings() if x.GetLayer() == pcbnew.Edge_Cuts]
    rects = [x for x in edge if x.GetShape() == pcbnew.SHAPE_T_RECT]
    if not rects:
        print("REFUSED: outline is not a single rectangle; refusing to guess")
        return 2
    r = rects[0]
    s0 = r.GetStart()
    r.SetEnd(pcbnew.VECTOR2I(int(s0.x + pcbnew.FromMM(W)), int(s0.y + pcbnew.FromMM(H))))
    st, en = r.GetStart(), r.GetEnd()
    X0 = pcbnew.ToMM(min(st.x, en.x)); Y0 = pcbnew.ToMM(min(st.y, en.y))
    W = pcbnew.ToMM(abs(en.x - st.x)); H = pcbnew.ToMM(abs(en.y - st.y))
    print("outline: %.2f x %.2f = %.2f cm2" % (W, H, W * H / 100))
    assert b.GetAreaCount() == 0, \
        "REFUSED: %d zones survived phase 1; stale fills short to moved pads" % b.GetAreaCount()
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

    def board_overlaps(ref, side):
        """The board is the authority; the occupancy grid is only a hint."""
        fp = b.FindFootprintByReference(ref)
        if fp is None:
            return ["<not found>"]
        c = cy_box(fp)
        p = fp.GetPosition()
        mine = (pcbnew.ToMM(p.x) + c[0], pcbnew.ToMM(p.y) + c[1], c[2], c[3])
        hits = []
        for o in b.GetFootprints():
            orf = str(o.GetReference())
            if orf == ref:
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

    print("placed %d of %d  (front %d / back %d)"
          % (len(parts) - len(fail), len(parts), used["front"], used["back"]))
    if fail:
        print("FAILED: %s" % ", ".join(fail))

    os.makedirs(OUT_DIR, exist_ok=True)
    OUT = os.path.join(OUT_DIR, "base_station_adr149_%gx%g.kicad_pcb" % (W, H))
    b.BuildConnectivity()
    b.Save(OUT)
    v = pcbnew.LoadBoard(OUT)
    rpt = "/tmp/base_adr149_%g.rpt" % W
    subprocess.run(["kicad-cli", "pcb", "drc", "--output", rpt, "--severity-all", OUT],
                   capture_output=True, text=True)
    c = Counter(re.findall(r"^\[([a-z_]+)\]", open(rpt).read(), re.M))
    print("\nsaved %d footprints -> %s" % (len(v.GetFootprints()), OUT))
    print("DRC (the authority):")
    for k in ("courtyards_overlap", "clearance", "shorting_items", "holes_co_located",
              "drill_out_of_range", "unconnected_items"):
        print("  %-24s %d" % (k, c.get(k, 0)))
    hard = sum(c.get(k, 0) for k in ("courtyards_overlap", "clearance", "shorting_items"))
    print("\nhard placement defects: %d" % hard)
    return 0 if hard == 0 else 1


if __name__ == "__main__":
    if len(sys.argv) >= 2 and sys.argv[1] == "phase0":
        sys.exit(phase0())
    if len(sys.argv) >= 2 and sys.argv[1] == "phase1":
        sys.exit(phase1())
    if len(sys.argv) >= 4 and sys.argv[1] == "phase2":
        sys.exit(phase2(float(sys.argv[2]), float(sys.argv[3])))
    print(__doc__)
    sys.exit(64)
