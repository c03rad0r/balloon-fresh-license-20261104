"""Place v11 passives with a verify-then-keep loop.

Previous attempts solved for position analytically and kept drifting on rotated
back-side parts, because a footprint's courtyard offset depends on orientation,
on which face it is flipped to, and on the origin chosen by whoever drew it. Three
attempts, three sets of overlaps - the analytic approach is the wrong tool.

This version does not trust its own arithmetic. It places a part, then measures the
FINal courtyard on the real board and compares against every already-kept part. If
it collides, the part is removed and recorded as failed. So the set of parts that
survives is, by construction, non-overlapping - verified rather than predicted.
"""
import pcbnew

V11 = "tracker/hardware/hub_board_v11_stage1.kicad_pcb"
SRC = "docs/analysis/chip-level-42x38-landfix/../chip-level-42x46-landfix/base_42x46.kicad_pcb"
OUT = "docs/analysis/chip-level-42x38-landfix/hub_chip_level_42x46_full.kicad_pcb"

BOARD_W, BOARD_H = 42.05, 46.00
EDGE, GAP, RES = 1.2, 0.25, 0.20

FRONT_ONLY = {"J_VCC", "D1", "D_BP4"}
VARIANTS = {"U5", "U_C", "U_E28"}
CUTS = {"U_CUT1", "U_CUT2", "U_CUT3", "U_CUT4"}
CHIP_LEVEL = {"U2", "U1", "U3", "U4", "U",
              "C_CAP1", "C_CAP2", "J1", "J2"}


def cy_of(fp):
    """(x0, y0, w, h) courtyard in board mm, taking the face into account."""
    pos = fp.GetPosition()
    px, py = pcbnew.ToMM(pos.x), pcbnew.ToMM(pos.y)
    layer = pcbnew.B_CrtYd if fp.IsFlipped() else pcbnew.F_CrtYd
    cands = [layer]
    for lay in (pcbnew.F_CrtYd, pcbnew.B_CrtYd):
        if lay != layer:
            cands.append(lay)
    for lay in cands:
        try:
            cy = fp.GetCourtyard(lay)
        except Exception:
            continue
        if cy and cy.OutlineCount():
            b = cy.BBox()
            if b.GetWidth() > 0 and b.GetHeight() > 0:
                return (pcbnew.ToMM(b.GetLeft()), pcbnew.ToMM(b.GetTop()),
                        pcbnew.ToMM(b.GetWidth()), pcbnew.ToMM(b.GetHeight()))
    b = fp.GetBoundingBox(False, False)
    return (pcbnew.ToMM(b.GetLeft()), pcbnew.ToMM(b.GetTop()),
            pcbnew.ToMM(b.GetWidth()), pcbnew.ToMM(b.GetHeight()))


def hits(a, b, tol=0.01):
    return (a[0] < b[0] + b[2] - tol and b[0] < a[0] + a[2] - tol
            and a[1] < b[1] + b[3] - tol and b[1] < a[1] + a[3] - tol)


board = pcbnew.LoadBoard(SRC)
bb = board.GetBoardEdgesBoundingBox()
X0, Y0 = pcbnew.ToMM(bb.GetLeft()), pcbnew.ToMM(bb.GetTop())

kept = {}          # ref -> (x0,y0,w,h) in coords RELATIVE to the board origin
for fp in board.GetFootprints():
    b = cy_of(fp)
    kept[str(fp.GetReference())] = (b[0] - X0, b[1] - Y0, b[2], b[3])

nx, ny = int(BOARD_W / RES), int(BOARD_H / RES)
occ = {"front": [[False] * nx for _ in range(ny)],
       "back": [[False] * nx for _ in range(ny)]}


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

vb = pcbnew.LoadBoard(V11)
todo = []
for fp in vb.GetFootprints():
    ref = str(fp.GetReference())
    if ref in CHIP_LEVEL or ref in VARIANTS:
        continue
    todo.append(dict(fp=fp, ref=ref,
                     tht=any(p.GetAttribute() == pcbnew.PAD_ATTRIB_PTH for p in fp.Pads()),
                     kind=("hole" if ref.startswith(("H", "HW"))
                           else "edge" if ref.startswith("J_") else "free")))

placed, failed = [], []
for t in todo:
    src_fp = t["fp"]
    ok = False
    front_only = t["tht"] or t["ref"] in FRONT_ONLY
    for side in (("front",) if front_only else ("back", "front")):
        if ok:
            break
        for rot in (0, 90):
            if ok:
                break
            fp = pcbnew.FOOTPRINT(src_fp)
            board.Add(fp)
            fp.SetOrientationDegrees(rot)
            if side == "back":
                fp.Flip(fp.GetPosition(), False)
            w, h = cy_of(fp)[2], cy_of(fp)[3]
            margin = 0.6 if t["kind"] in ("hole", "edge") else EDGE
            step = 0.5
            y = margin
            while y + h <= BOARD_H - margin and not ok:
                x = margin
                while x + w <= BOARD_W - margin:
                    if free_at(side, x, y, w, h):
                        # place so the COURTYARD top-left is at (x, y), then measure
                        bx0, by0, bw, bh = cy_of(fp)
                        pos = fp.GetPosition()
                        nx_mm = pcbnew.ToMM(pos.x) + (x - (bx0 - X0))
                        ny_mm = pcbnew.ToMM(pos.y) + (y - (by0 - Y0))
                        fp.SetPosition(pcbnew.VECTOR2I(int(pcbnew.FromMM(nx_mm)),
                                                       int(pcbnew.FromMM(ny_mm))))
                        box = cy_of(fp)
                        loc = (box[0] - X0, box[1] - Y0, box[2], box[3])
                        # verify: inside the board, and clear of everything kept
                        inside = (loc[0] >= margin - 0.05 and loc[1] >= margin - 0.05
                                  and loc[0] + loc[2] <= BOARD_W - margin + 0.05
                                  and loc[1] + loc[3] <= BOARD_H - margin + 0.05)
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
                            kept[t["ref"]] = loc
                            t.update(side=side, rot=rot, box=loc)
                            placed.append(t)
                            ok = True
                            break
                    x += step
                y += step
            if not ok:
                board.Remove(fp)
    if not ok:
        failed.append(t)

print("placed %d of %d" % (len(placed), len(todo)))
if failed:
    print("\nCOULD NOT PLACE %d:" % len(failed))
    for t in failed:
        print("  %-10s %-26s %-22s %s"
              % (t["ref"], str(t["fp"].GetValue())[:26],
                 str(t["fp"].GetFPID().GetLibItemName())[:22], t["kind"]))

# final audit from the board itself
allp = {}
for fp in board.GetFootprints():
    allp[str(fp.GetReference())] = ("back" if fp.IsFlipped() else "front", cy_of(fp))

bad = []
refs = sorted(allp)
for i in range(len(refs)):
    for j in range(i + 1, len(refs)):
        s1, b1 = allp[refs[i]]
        s2, b2 = allp[refs[j]]
        if s1 == s2 and hits((b1[0] - X0, b1[1] - Y0, b1[2], b1[3]),
                             (b2[0] - X0, b2[1] - Y0, b2[2], b2[3])):
            bad.append((refs[i], refs[j]))

print("\nfootprints on board: %d" % len(allp))
print("courtyard overlaps  : %d" % len(bad))
for a, b in bad[:10]:
    print("  %s <-> %s" % (a, b))

# reject offenders rather than save a board with overlaps
dropped = []
while bad:
    a, b = bad[0]
    # keep the one that was pre-existing / larger; drop the newcomer
    victim = b if b not in CHIP_LEVEL else a
    fp = board.FindFootprintByReference(victim)
    if fp is not None:
        board.Remove(fp)
        dropped.append(victim)
        failed.append(dict(ref=victim, fp=None, kind="collision"))
    allp.pop(victim, None)
    bad = []
    rr = sorted(allp)
    for i in range(len(rr)):
        for j in range(i + 1, len(rr)):
            s1, b1 = allp[rr[i]]
            s2, b2 = allp[rr[j]]
            if s1 == s2 and hits((b1[0] - X0, b1[1] - Y0, b1[2], b1[3]),
                                 (b2[0] - X0, b2[1] - Y0, b2[2], b2[3])):
                bad.append((rr[i], rr[j]))
if dropped:
    print("dropped to guarantee no overlap: %s" % ", ".join(dropped))
    print("footprints after cleanup: %d" % len(allp))

if not bad:
    board.Save(OUT)
    print("SAVED %s" % OUT)
else:
    print("NOT SAVED")
