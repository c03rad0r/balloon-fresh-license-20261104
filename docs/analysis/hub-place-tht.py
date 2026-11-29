"""Packer with the THT accessibility rule my first version forgot.

THE BUG THIS FIXES
Cross-face overlap is legal for SMD parts and I exploited that freely. But a radial
THT part is different in a way I did not model: its body sits on one face and its
joints MUST be made on the OTHER face, because the lead passes straight through.
Placing cap bodies on the back therefore reserves nothing on the front - and the
front is exactly where U3 (MAX-M10S) sits, over both C_CAP1 pads.

A "0 courtyard overlaps" gate cannot see this. Courtyards are per-face.

THE RULE
For every THT footprint placed with its body on side S:
  * block its courtyard on S   (assembly exclusion, as before)
  * block, on the OPPOSITE side, a keep-out at each pad of radius
        pad_radius + ACCESS_MM
    because a soldering iron and the part body both need that room.

Parts on the far side must now respect it, whatever their type.
"""
import pcbnew

V11 = "tracker/hardware/hub_board_v11_stage1.kicad_pcb"
EDGE, GAP, RES = 1.2, 0.25, 0.20
ACCESS_MM = 1.2          # clear radius around a through-hole joint

BOARD_W = 42.05
VARIANTS = {"U5", "U_C", "U_E28"}
CUTS = {"U_CUT1", "U_CUT2", "U_CUT3", "U_CUT4"}
CHIP_LEVEL = {"U2", "U1", "U3", "U4", "U", "C_CAP1", "C_CAP2", "J1", "J2"}
FRONT_ONLY = {"J_VCC", "D1", "D_BP4"}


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


def tht_access_boxes(fp):
    """Boxes to reserve on the face OPPOSITE the body, one per THT pad."""
    out = []
    for p in fp.Pads():
        if p.GetAttribute() != pcbnew.PAD_ATTRIB_PTH:
            continue
        pos = p.GetPosition()
        sz = p.GetSize()
        r = pcbnew.ToMM(min(sz.x, sz.y)) / 2 + ACCESS_MM
        cx, cy = pcbnew.ToMM(pos.x), pcbnew.ToMM(pos.y)
        out.append((cx - r, cy - r, 2 * r, 2 * r))
    return out


def run(H, verbose=False):
    base = pcbnew.LoadBoard(
        "docs/analysis/chip-level-42x46-landfix/base_42x46.kicad_pcb"
        if H > 40 else
        "docs/analysis/chip-level-42x38-landfix/hub_chip_level_42x38_landfixed.kicad_pcb")

    # trim / grow the outline to the requested height
    bb = base.GetBoardEdgesBoundingBox()
    X0, Y0 = pcbnew.ToMM(bb.GetLeft()), pcbnew.ToMM(bb.GetTop())
    for d in list(base.GetDrawings()):
        if d.GetLayer() == pcbnew.Edge_Cuts:
            base.Remove(d)

    def line(x1, y1, x2, y2):
        s = pcbnew.PCB_SHAPE(base)
        s.SetShape(pcbnew.SHAPE_T_SEGMENT)
        s.SetStart(pcbnew.VECTOR2I(int(pcbnew.FromMM(x1)), int(pcbnew.FromMM(y1))))
        s.SetEnd(pcbnew.VECTOR2I(int(pcbnew.FromMM(x2)), int(pcbnew.FromMM(y2))))
        s.SetLayer(pcbnew.Edge_Cuts)
        s.SetWidth(int(pcbnew.FromMM(0.1)))
        base.Add(s)

    pts = [(X0, Y0), (X0 + BOARD_W, Y0), (X0 + BOARD_W, Y0 + H), (X0, Y0 + H)]
    for i in range(4):
        line(*pts[i], *pts[(i + 1) % 4])

    kept, access = {}, {"front": [], "back": []}
    for fp in base.GetFootprints():
        b = cy_of(fp)
        side = "back" if fp.IsFlipped() else "front"
        kept[str(fp.GetReference())] = (b[0] - X0, b[1] - Y0, b[2], b[3])
        if any(p.GetAttribute() == pcbnew.PAD_ATTRIB_PTH for p in fp.Pads()):
            other = "front" if side == "back" else "back"
            for ab in tht_access_boxes(fp):
                access[other].append((ab[0] - X0, ab[1] - Y0, ab[2], ab[3]))

    nx, ny = int(BOARD_W / RES), int(H / RES)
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
        fp = base.FindFootprintByReference(ref)
        block("back" if fp.IsFlipped() else "front", box)
    for side, boxes in access.items():
        for ab in boxes:
            block(side, ab)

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
    todo.sort(key=lambda t: (t["kind"] != "free", t["ref"] not in CUTS,
                             -cy_of(t["fp"])[2] * cy_of(t["fp"])[3]))

    placed, failed = [], []
    for t in todo:
        src = t["fp"]
        ok = False
        front_only = t["tht"] or t["ref"] in FRONT_ONLY
        for side in (("front",) if front_only else ("back", "front")):
            if ok:
                break
            for rot in (0, 90):
                if ok:
                    break
                fp = pcbnew.FOOTPRINT(src)
                for pad in fp.Pads():
                    pad.SetNetCode(0)
                base.Add(fp)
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
                            nxm = pcbnew.ToMM(pos.x) + (x - (bx0 - X0))
                            nym = pcbnew.ToMM(pos.y) + (y - (by0 - Y0))
                            fp.SetPosition(pcbnew.VECTOR2I(int(pcbnew.FromMM(nxm)),
                                                           int(pcbnew.FromMM(nym))))
                            box = cy_of(fp)
                            loc = (box[0] - X0, box[1] - Y0, box[2], box[3])
                            inside = (loc[0] >= margin - 0.05 and loc[1] >= margin - 0.05
                                      and loc[0] + loc[2] <= BOARD_W - margin + 0.05
                                      and loc[1] + loc[3] <= H - margin + 0.05)
                            clash = None
                            if inside:
                                for oref, obox in kept.items():
                                    ofp = base.FindFootprintByReference(oref)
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
                                # THT: also reserve the far-side solder access
                                if t["tht"]:
                                    other = "front" if side == "back" else "back"
                                    for ab in tht_access_boxes(fp):
                                        ab2 = (ab[0] - X0, ab[1] - Y0, ab[2], ab[3])
                                        block(other, ab2)
                                        access[other].append(ab2)
                                ok = True
                                break
                        x += 0.5
                    y += 0.5
                if not ok:
                    base.Remove(fp)
        (placed if ok else failed).append(t["ref"])

    # audit: THT pads must now be clear on their solder face
    viol = []
    for fp in base.GetFootprints():
        if not any(p.GetAttribute() == pcbnew.PAD_ATTRIB_PTH for p in fp.Pads()):
            continue
        ref = str(fp.GetReference())
        body = "back" if fp.IsFlipped() else "front"
        solder = "front" if body == "back" else "back"
        for p in fp.Pads():
            if p.GetAttribute() != pcbnew.PAD_ATTRIB_PTH:
                continue
            pos = p.GetPosition()
            px, py = pcbnew.ToMM(pos.x) - X0, pcbnew.ToMM(pos.y) - Y0
            sz = p.GetSize()
            pr = pcbnew.ToMM(min(sz.x, sz.y)) / 2
            acc = (px - pr - ACCESS_MM, py - pr - ACCESS_MM,
                   2 * (pr + ACCESS_MM), 2 * (pr + ACCESS_MM))
            for o in base.GetFootprints():
                if str(o.GetReference()) == ref:
                    continue
                if ("back" if o.IsFlipped() else "front") != solder:
                    continue
                ob = cy_of(o)
                obox = (ob[0] - X0, ob[1] - Y0, ob[2], ob[3])
                if hits(acc, obox, 0.0):
                    viol.append((ref, p.GetNumber(), str(o.GetReference())))
    return placed, failed, viol, base, X0, Y0


if __name__ == "__main__":
    for H in (37.94, 46.00):
        placed, failed, viol, board, X0, Y0 = run(H)
        print("height %.2f : placed %d, failed %d, THT-access violations %d"
              % (H, len(placed), len(failed), len(viol)))
        if failed:
            print("   unplaced: %s" % ", ".join(sorted(failed)))
        for v in viol[:8]:
            print("   VIOLATION %s pad %s blocked by %s" % v)
        print()
