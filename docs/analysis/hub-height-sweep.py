"""Sweep the board height and report when the full functional part set fits.

The 42 x 38 board placed 39 of 49 footprints. Three of the failures (U5, U_C,
U_E28) are ALTERNATIVE radio modules - v11 carries several options and only one is
populated, so their absence is correct, not a defect. The rest are real:

    J_W1..J_W4   wing sockets, edge-launched per ADR-142 (need Edge.Cuts cavities)
    J_PROG       programming header
    J_VCC        VCC select solder jumper
    D_BP4        SS24 bypass diode
    U_CUT1..4    latched cut-down drivers - the balloon-cut function

This grows only the HEIGHT (width is pinned at ~42 mm by the 39.65 mm module plus
edge rule) and reports the smallest height at which every real part is placed.
"""
import pcbnew

V11 = "tracker/hardware/hub_board_v11_stage1.kicad_pcb"
SRC = "docs/analysis/chip-level-42x38-landfix/hub_chip_level_42x38_landfixed.kicad_pcb"

BOARD_W = 42.05
EDGE, GAP, RES = 1.2, 0.25, 0.20

CHIP_LEVEL = {"U2", "U1", "U3", "U4", "U", "C_CAP1", "C_CAP2", "J1", "J2"}
# radio-module ALTERNATIVES: v11 offers these instead of U2, never with it
VARIANTS = {"U5", "U_C", "U_E28"}


def cy_of(fp):
    pos = fp.GetPosition()
    px, py = pcbnew.ToMM(pos.x), pcbnew.ToMM(pos.y)
    layer = pcbnew.B_CrtYd if fp.IsFlipped() else pcbnew.F_CrtYd
    for lay in (layer, pcbnew.F_CrtYd, pcbnew.B_CrtYd):
        try:
            cy = fp.GetCourtyard(lay)
        except Exception:
            continue
        if cy and cy.OutlineCount():
            b = cy.BBox()
            if b.GetWidth() > 0:
                return (pcbnew.ToMM(b.GetLeft()), pcbnew.ToMM(b.GetTop()),
                        pcbnew.ToMM(b.GetWidth()), pcbnew.ToMM(b.GetHeight()))
    b = fp.GetBoundingBox(False, False)
    return (pcbnew.ToMM(b.GetLeft()), pcbnew.ToMM(b.GetTop()),
            pcbnew.ToMM(b.GetWidth()), pcbnew.ToMM(b.GetHeight()))


def hits(a, b, tol=0.01):
    return (a[0] < b[0] + b[2] - tol and b[0] < a[0] + a[2] - tol
            and a[1] < b[1] + b[3] - tol and b[1] < a[1] + a[3] - tol)


def attempt(H):
    board = pcbnew.LoadBoard(SRC)
    bb = board.GetBoardEdgesBoundingBox()
    X0, Y0 = pcbnew.ToMM(bb.GetLeft()), pcbnew.ToMM(bb.GetTop())
    kept = {}
    for fp in board.GetFootprints():
        b = cy_of(fp)
        kept[str(fp.GetReference())] = (b[0] - X0, b[1] - Y0, b[2], b[3])

    nx, ny = int(BOARD_W / RES), int(H / RES)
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
    todo.sort(key=lambda t: (t["kind"] != "free", -cy_of(t["fp"])[2] * cy_of(t["fp"])[3]))

    ok_refs, bad_refs = set(), set()
    for t in todo:
        src = t["fp"]
        ok = False
        front_only = t["tht"] or t["ref"] in {"J_VCC", "D1", "D_BP4"}
        for side in (("front",) if front_only else ("back", "front")):
            if ok:
                break
            for rot in (0, 90):
                if ok:
                    break
                fp = pcbnew.FOOTPRINT(src)
                board.Add(fp)
                fp.SetOrientationDegrees(rot)
                if side == "back":
                    fp.Flip(fp.GetPosition(), False)
                _, _, w, h = cy_of(fp)
                margin = 0.6 if t["kind"] in ("hole", "edge") else EDGE
                y = margin
                while y + h <= H - margin and not ok:
                    x = margin
                    while x + w <= BOARD_W - margin:
                        if free_at(side, x, y, w, h):
                            bx0, by0, _, _ = cy_of(fp)
                            pos = fp.GetPosition()
                            nxp = pcbnew.ToMM(pos.x) + (x - (bx0 - X0))
                            nyp = pcbnew.ToMM(pos.y) + (y - (by0 - Y0))
                            fp.SetPosition(pcbnew.VECTOR2I(int(pcbnew.FromMM(nxp)),
                                                           int(pcbnew.FromMM(nyp))))
                            box = cy_of(fp)
                            loc = (box[0] - X0, box[1] - Y0, box[2], box[3])
                            inside = (loc[0] >= margin - 0.05 and loc[1] >= margin - 0.05
                                      and loc[0] + loc[2] <= BOARD_W - margin + 0.05
                                      and loc[1] + loc[3] <= H - margin + 0.05)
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
                                ok = True
                                break
                        x += 0.5
                    y += 0.5
                if not ok:
                    board.Remove(fp)
        (ok_refs if ok else bad_refs).add(t["ref"])
    return ok_refs, bad_refs


print("height   placed  failed   which failed")
for H in (37.94, 40.0, 42.0, 44.0, 46.0, 48.0):
    ok, bad = attempt(H)
    print("%6.2f   %3d/%d   %-3d    %s"
          % (H, len(ok), len(ok) + len(bad), len(bad),
             ", ".join(sorted(bad)) if bad else "-"))
