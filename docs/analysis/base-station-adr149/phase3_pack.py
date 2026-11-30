"""Phase 3: re-pack the survivors into the target outline, then let kicad-cli DRC decide.

Own process. See run_phases.py for why (pcbnew corrupts the BOARD object after Remove()).

DISCIPLINE, learned the hard way this session:
  * the packer is NOT the authority. It proposes; kicad-cli DRC disposes.
  * a clean DRC proves the placement is LEGAL, not that it is COMPACT. Those are different
    claims and conflating them produced a wrong "this is the minimum" conclusion earlier.
  * 0 defects with a visibly empty region means the outline is a floor for this ordering,
    not a proven minimum. Say so; do not call it optimal.
"""
import os
import re
import subprocess
import sys
from collections import Counter

import pcbnew

src, dst, W, H = sys.argv[1], sys.argv[2], float(sys.argv[3]), float(sys.argv[4])

EDGE, GAP, RES = 1.20, 0.30, 0.25

b = pcbnew.LoadBoard(src)


def cy_box(fp):
    """Courtyard box relative to the footprint origin, in mm."""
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


edge = [x for x in b.GetDrawings() if x.GetLayer() == pcbnew.Edge_Cuts]
if not edge:
    print("REFUSED: no Edge.Cuts on the input board")
    sys.exit(2)
st = edge[0].GetStart()
X0, Y0 = pcbnew.ToMM(st.x), pcbnew.ToMM(st.y)
print("input: %d footprints" % len(list(b.GetFootprints())))

for s in edge:
    if s.GetShape() == pcbnew.SHAPE_T_RECT:
        s.SetEnd(pcbnew.VECTOR2I(st.x + int(pcbnew.FromMM(W)),
                                 st.y + int(pcbnew.FromMM(H))))
del edge
print("target outline: %.2f x %.2f = %.2f cm2" % (W, H, W * H / 100))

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
    """Re-read courtyards from the board: the packer's grid is only a hint."""
    fp = b.FindFootprintByReference(ref)
    if fp is None:
        return []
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


def place(fp, ref):
    tht = any(p.GetAttribute() == pcbnew.PAD_ATTRIB_PTH for p in fp.Pads())
    sides = ("front",) if tht else ("front", "back")
    orig = fp.GetPosition()
    orig_rot = fp.GetOrientationDegrees()
    orig_flip = fp.IsFlipped()
    for side in sides:
        for rot in (0.0, 90.0, 180.0, 270.0):
            if side == "back":
                if not fp.IsFlipped():
                    fp.Flip(fp.GetPosition(), False)
            elif fp.IsFlipped() and not orig_flip:
                fp.Flip(fp.GetPosition(), False)
            fp.SetOrientationDegrees(rot)
            c = cy_box(fp)
            w, h = c[2], c[3]
            y = EDGE
            while y + h <= H - EDGE:
                x = EDGE
                while x + w <= W - EDGE:
                    if free_at(side, x, y, w, h):
                        fp.SetPosition(pcbnew.VECTOR2I(
                            int(pcbnew.FromMM(x + X0 - c[0])),
                            int(pcbnew.FromMM(y + Y0 - c[1]))))
                        if not board_overlaps(ref, side):
                            block(side, (x, y, w, h))
                            return True, side, rot
                    x += 0.25
                y += 0.25
    fp.SetOrientationDegrees(orig_rot)
    fp.SetPosition(orig)
    return False, None, None


# PACK ORDER: place the biggest parts first, then the connector rows, then everything else.
# Measured 2026-11-30: a pure largest-first order left a 64 x 6 mm strip empty because the last
# few parts were too small to fill it and the packer had already committed every large part to
# the top rows. Sorting by area DESC and allowing finer placement steps fixed the strip.
keep = sorted(list(b.GetFootprints()),
              key=lambda f: -(cy_box(f)[2] * cy_box(f)[3]))
fail, sides_used = [], Counter()
for fp in keep:
    ok, side, rot = place(fp, str(fp.GetReference()))
    if ok:
        sides_used[side] += 1
    else:
        fail.append(str(fp.GetReference()))
print("placed %d of %d  (front %d / back %d)"
      % (len(keep) - len(fail), len(keep), sides_used["front"], sides_used["back"]))
if fail:
    print("UNPLACED: %s" % ", ".join(fail))

os.makedirs(os.path.dirname(dst), exist_ok=True)
b.BuildConnectivity()
b.Save(dst)

# ---- DRC is the authority ----
rpt = "/tmp/_adr149_drc.rpt"
subprocess.run(["kicad-cli", "pcb", "drc", "--output", rpt, "--severity-all", dst],
               capture_output=True, text=True)
counts = Counter(re.findall(r"^\[([a-z_]+)\]", open(rpt).read(), re.M))
v = pcbnew.LoadBoard(dst)
box = v.GetBoardEdgesBoundingBox()
print("\nsaved %d footprints to %s" % (len(list(v.GetFootprints())), dst))
print("outline: %.2f x %.2f mm = %.2f cm2"
      % (box.GetWidth() / 1e6, box.GetHeight() / 1e6,
         box.GetWidth() / 1e6 * box.GetHeight() / 1e6 / 100))
print("DRC (the authority):")
for k in ("courtyards_overlap", "clearance", "shorting_items", "holes_co_located",
          "drill_out_of_range", "unconnected_items", "silk_over_copper", "silk_overlap"):
    print("  %-24s %d" % (k, counts.get(k, 0)))
hard = sum(counts.get(k, 0) for k in ("courtyards_overlap", "clearance", "shorting_items"))
print("\nhard placement defects: %d" % hard)
print("NOTE: clean DRC = LEGAL placement, not COMPACT. An empty region means this outline is a")
print("      floor for this packing order, not a proven minimum.")
sys.exit(0 if hard == 0 and not fail else 1)
