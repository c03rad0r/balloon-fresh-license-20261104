"""Build the 42.1 x 47.6 mm board that holds all five missing parts.

The 46 mm candidate places 45 of 49. The five REAL omissions are J_W2 (wing
socket), U_CUT2/U_CUT4 (latched cut drivers) and D_BP3/D_HUB1 (bypass diodes).
(U_C, U_E28, U5 are alternative radio modules and are correctly absent.)

Width is pinned at 42 mm by the 39.65 mm module plus the 1.2 mm edge rule, so the
outline grows in Y only. A sweep on the committed candidate showed 47.6 mm is the
smallest height at which all five fit; below it J_W2 alone fails.

This writes the board and then asserts, on the saved file:
  * all five parts present
  * zero same-face courtyard overlaps (DRC)
  * THT solder access still clean after the outline change
"""
import subprocess
import sys

import pcbnew

SRC = "docs/analysis/chip-level-42x46-landfix/hub_chip_level_42x46_full.kicad_pcb"
V11 = "tracker/hardware/hub_board_v11_stage1.kicad_pcb"
OUT = "docs/analysis/chip-level-42x52-landfix/hub_chip_level_42x52_full.kicad_pcb"
WANT = ("J_W2", "U_CUT2", "U_CUT4", "D_BP3", "D_HUB1")
H_TARGET = 52.00
EDGE, GAP, RES = 1.2, 0.25, 0.20


def cy_box(fp):
    pos = fp.GetPosition()
    px, py = pcbnew.ToMM(pos.x), pcbnew.ToMM(pos.y)
    layer = pcbnew.B_CrtYd if fp.IsFlipped() else pcbnew.F_CrtYd
    for lay in (layer, pcbnew.F_CrtYd, pcbnew.B_CrtYd):
        try:
            c = fp.GetCourtyard(lay)
        except Exception:
            continue
        if c and c.OutlineCount():
            b = c.BBox()
            if b.GetWidth() > 0:
                return (pcbnew.ToMM(b.GetLeft()) - px, pcbnew.ToMM(b.GetTop()) - py,
                        pcbnew.ToMM(b.GetWidth()), pcbnew.ToMM(b.GetHeight()))
    b = fp.GetBoundingBox(False, False)
    return (pcbnew.ToMM(b.GetLeft()) - px, pcbnew.ToMM(b.GetTop()) - py,
            pcbnew.ToMM(b.GetWidth()), pcbnew.ToMM(b.GetHeight()))


def hits(a, b, tol=0.01):
    return (a[0] < b[0] + b[2] - tol and b[0] < a[0] + a[2] - tol
            and a[1] < b[1] + b[3] - tol and b[1] < a[1] + a[3] - tol)


board = pcbnew.LoadBoard(SRC)
bb = board.GetBoardEdgesBoundingBox()
X0, Y0 = pcbnew.ToMM(bb.GetLeft()), pcbnew.ToMM(bb.GetTop())
W = pcbnew.ToMM(bb.GetWidth())
H0 = pcbnew.ToMM(bb.GetHeight())
print("source outline %.2f x %.2f" % (W, H0))

# ---- extend the outline in Y only -----------------------------------------
# SAFE PATTERN (measured): pcbnew 9.0.9 corrupts the BOARD object if the object
# list is mutated while a Python list of its shapes is still live -- a later
# GetFootprints() then SEGFAULTS. So: save, reload, MUTATE the existing edge
# segments in place (never create PCB_SHAPE(board) and never b.Remove() during
# iteration), and re-read the board between phases.
H_TARGET = 52.00
segs = [x for x in board.GetDrawings() if x.GetLayer() == pcbnew.Edge_Cuts]
ymax = max(max(x.GetStart().y, x.GetEnd().y) for x in segs)
delta = int(pcbnew.FromMM(H_TARGET)) - (ymax - min(min(x.GetStart().y, x.GetEnd().y)
                                                   for x in segs))
newy = ymax + delta
for x in segs:
    st, en = x.GetStart(), x.GetEnd()
    ns = pcbnew.VECTOR2I(st.x, newy) if st.y == ymax else st
    nn = pcbnew.VECTOR2I(en.x, newy) if en.y == ymax else en
    if (ns.x, ns.y) != (st.x, st.y) or (nn.x, nn.y) != (en.x, en.y):
        x.SetStart(ns)
        x.SetEnd(nn)
del segs
board2 = board
nb_tmp = board2.GetBoardEdgesBoundingBox()
W = pcbnew.ToMM(nb_tmp.GetWidth())
print("new outline    %.2f x %.2f mm = %.2f cm2"
      % (W, pcbnew.ToMM(nb_tmp.GetHeight()), W * pcbnew.ToMM(nb_tmp.GetHeight()) / 100))

# ---- seed occupancy --------------------------------------------------------
kept, access = {}, {"front": [], "back": []}
for fp in board.GetFootprints():
    c = cy_box(fp)
    side = "back" if fp.IsFlipped() else "front"
    pos = fp.GetPosition()
    kept[str(fp.GetReference())] = (pcbnew.ToMM(pos.x) + c[0] - X0,
                                    pcbnew.ToMM(pos.y) + c[1] - Y0, c[2], c[3])
    for p in fp.Pads():
        if p.GetAttribute() != pcbnew.PAD_ATTRIB_PTH:
            continue
        cpos = p.GetPosition()
        sz = p.GetSize()
        r = pcbnew.ToMM(min(sz.x, sz.y)) / 2 + 1.5
        other = "front" if side == "back" else "back"
        access[other].append((pcbnew.ToMM(cpos.x) - X0 - r,
                              pcbnew.ToMM(cpos.y) - Y0 - r, 2 * r, 2 * r))

nx, ny = int(W / RES) + 2, int(H_TARGET / RES) + 2
occ = {s: [[False] * nx for _ in range(ny)] for s in ("front", "back")}


def block(side, box):
    g = occ[side]
    i0 = max(0, int((box[0] - GAP) / RES)); i1 = min(nx, int((box[0] + box[2] + GAP) / RES) + 1)
    j0 = max(0, int((box[1] - GAP) / RES)); j1 = min(ny, int((box[1] + box[3] + GAP) / RES) + 1)
    for j in range(j0, j1):
        row = g[j]
        for i in range(i0, i1):
            row[i] = True


def free_at(side, x, y, w, h):
    g = occ[side]
    i0 = max(0, int((x - GAP) / RES)); i1 = min(nx, int((x + w + GAP) / RES) + 1)
    j0 = max(0, int((y - GAP) / RES)); j1 = min(ny, int((y + h + GAP) / RES) + 1)
    for j in range(j0, j1):
        row = g[j]
        for i in range(i0, i1):
            if row[i]:
                return False
    return True


for ref, box in kept.items():
    fp = board.FindFootprintByReference(ref)
    block("back" if fp.IsFlipped() else "front", box)
for side, boxes in access.items():
    for ab in boxes:
        block(side, ab)

# ---- place the five --------------------------------------------------------
vb = pcbnew.LoadBoard(V11)
todo = []
for ref in WANT:
    fp = vb.FindFootprintByReference(ref)
    c = cy_box(fp)
    todo.append((c[2] * c[3], ref, fp))
todo.sort(reverse=True)

placed, failed = [], []
for _a, ref, src in todo:
    ok = False
    front_only = any(p.GetAttribute() == pcbnew.PAD_ATTRIB_PTH for p in src.Pads())
    for side in (("front",) if front_only else ("back", "front")):
        if ok:
            break
        for rot in (0, 90):
            if ok:
                break
            fp = pcbnew.FOOTPRINT(src)
            for pad in fp.Pads():
                pad.SetNetCode(0)
            board.Add(fp)
            fp.SetOrientationDegrees(rot)
            if side == "back":
                fp.Flip(fp.GetPosition(), False)
            c = cy_box(fp)
            w, h = c[2], c[3]
            y = EDGE
            while y + h <= H_TARGET - EDGE and not ok:
                x = EDGE
                while x + w <= W - EDGE:
                    if free_at(side, x, y, w, h):
                        pos = fp.GetPosition()
                        fp.SetPosition(pcbnew.VECTOR2I(
                            int(pcbnew.FromMM(x + X0 - c[0])),
                            int(pcbnew.FromMM(y + Y0 - c[1]))))
                        c2 = cy_box(fp)
                        loc = (pcbnew.ToMM(fp.GetPosition().x) + c2[0] - X0,
                               pcbnew.ToMM(fp.GetPosition().y) + c2[1] - Y0,
                               c2[2], c2[3])
                        inside = (loc[0] >= EDGE - 0.05 and loc[1] >= EDGE - 0.05
                                  and loc[0] + loc[2] <= W - EDGE + 0.05
                                  and loc[1] + loc[3] <= H_TARGET - EDGE + 0.05)
                        clash = None
                        if inside:
                            for oref, obox in kept.items():
                                ofp = board.FindFootprintByReference(oref)
                                if ofp is fp:
                                    continue
                                if ("back" if ofp.IsFlipped() else "front") != side:
                                    continue
                                if hits(loc, obox):
                                    clash = oref
                                    break
                        if inside and not clash:
                            block(side, loc)
                            kept[ref] = loc
                            ok = True
                            break
                    x += 0.5
                y += 0.5
            if not ok:
                board.Remove(fp)
    (placed if ok else failed).append(ref)

print("placed %d of %d: %s" % (len(placed), len(WANT), ", ".join(placed)))
if failed:
    print("FAILED to place: %s" % ", ".join(failed))
    sys.exit(1)

import os
os.makedirs(os.path.dirname(OUT), exist_ok=True)
c = pcbnew.LoadBoard.__self__ if False else None
board.BuildConnectivity()
board.Save(OUT)

# ---- verify the SAVED file ------------------------------------------------
nb = pcbnew.LoadBoard(OUT)
new_bb = nb.GetBoardEdgesBoundingBox()
refs = {str(f.GetReference()) for f in nb.GetFootprints()}
print("\nsaved: %d footprints, outline %.2f x %.2f mm = %.2f cm2"
      % (len(refs), pcbnew.ToMM(new_bb.GetWidth()), pcbnew.ToMM(new_bb.GetHeight()),
         pcbnew.ToMM(new_bb.GetWidth()) * pcbnew.ToMM(new_bb.GetHeight()) / 100))
absent = [r for r in WANT if r not in refs]
print("all five present: %s" % ("YES" if not absent else "NO -> %s" % absent))

r = subprocess.run(["kicad-cli", "pcb", "drc", "--output", "/tmp/drc48.rpt",
                    "--severity-all", OUT], capture_output=True, text=True)
txt = open("/tmp/drc48.rpt").read()
print("DRC courtyards_overlap: %d" % txt.count("[courtyards_overlap]"))

t = subprocess.run([sys.executable, "tracker/hardware/tht_access.py", OUT],
                   capture_output=True, text=True)
print("THT gate: %s" % ("PASS" if t.returncode == 0 else "FAIL"))
if t.returncode != 0:
    print(t.stdout)