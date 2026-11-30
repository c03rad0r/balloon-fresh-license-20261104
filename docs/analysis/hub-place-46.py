"""Build the 46 mm board: every real part, THT access honoured from the start.

WHY THIS ORDERING
The 42x38 board failed J_HUB_PV because free SMD parts (U7, C_MON, U6,
U_HUB_CVT) were packed first and landed on the back where the header's through-hole
joints must be made. Reserving a THT part's far-face access only helps if the
reservation happens BEFORE space is handed out.

So the order is: every through-hole part first (they reserve the opposite face),
then SMD parts into what is left, then mechanical holes.

Starting point is the 46 mm outline with the supercaps already relocated clear -
that fix is on master and must not be undone here.
"""
import sys

import pcbnew

# The input MUST be tracked. It previously lived at /tmp/caps46.kicad_pcb, which is
# tmpfs: after a reboot the generator could not be re-run at all, and the committed
# board was being treated as reproducible output of a script with no input.
BASE = "docs/analysis/chip-level-42x46-landfix/caps_relocated_demo.kicad_pcb"
V11 = "tracker/hardware/hub_board_v11_stage1.kicad_pcb"
# Default to a scratch path so a run never clobbers the committed board; pass a
# destination explicitly when the output is meant to be kept.
OUT = sys.argv[1] if len(sys.argv) > 1 else "/tmp/regen46.kicad_pcb"

ACCESS, GAP, RES = 1.5, 0.25, 0.20

VARIANTS = {"U5", "U_C", "U_E28"}
CHIP_LEVEL = {"U2", "U1", "U3", "U4", "U", "C_CAP1", "C_CAP2", "J1", "J2"}
FRONT_ONLY = {"J_VCC", "D1", "D_BP4"}


def cy_of(fp):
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


def access_boxes(fp):
    out = []
    pos = fp.GetPosition()
    px, py = pcbnew.ToMM(pos.x), pcbnew.ToMM(pos.y)
    for p in fp.Pads():
        if p.GetAttribute() != pcbnew.PAD_ATTRIB_PTH:
            continue
        c = p.GetPosition()
        sz = p.GetSize()
        r = pcbnew.ToMM(min(sz.x, sz.y)) / 2 + ACCESS
        cx, cy = pcbnew.ToMM(c.x), pcbnew.ToMM(c.y)
        out.append((cx - r, cy - r, 2 * r, 2 * r))
    return out


board = pcbnew.LoadBoard(BASE)
bb = board.GetBoardEdgesBoundingBox()
X0, Y0 = pcbnew.ToMM(bb.GetLeft()), pcbnew.ToMM(bb.GetTop())
W, H = pcbnew.ToMM(bb.GetWidth()), pcbnew.ToMM(bb.GetHeight())
print("outline %.2f x %.2f mm, %d footprints" % (W, H, len(board.GetFootprints())))

kept = {}
access = {"front": [], "back": []}
for fp in board.GetFootprints():
    c = cy_of(fp)
    side = "back" if fp.IsFlipped() else "front"
    kept[str(fp.GetReference())] = (pcbnew.ToMM(fp.GetPosition().x) + c[0] - X0,
                                    pcbnew.ToMM(fp.GetPosition().y) + c[1] - Y0,
                                    c[2], c[3])
    if any(p.GetAttribute() == pcbnew.PAD_ATTRIB_PTH for p in fp.Pads()):
        other = "front" if side == "back" else "back"
        for ab in access_boxes(fp):
            access[other].append((ab[0] - X0, ab[1] - Y0, ab[2], ab[3]))
print("seeded %d kept, %d/%d access zones"
      % (len(kept), len(access["front"]), len(access["back"])))

nx, ny = int(W / RES) + 2, int(H / RES) + 2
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

vb = pcbnew.LoadBoard(V11)
todo = []
for fp in vb.GetFootprints():
    ref = str(fp.GetReference())
    if ref in CHIP_LEVEL or ref in VARIANTS:
        continue
    is_tht = any(p.GetAttribute() == pcbnew.PAD_ATTRIB_PTH for p in fp.Pads())
    kind = ("hole" if ref.startswith(("H", "HW"))
            else "tht" if is_tht
            else "edge" if ref.startswith("J_") else "free")
    c = cy_of(fp)
    todo.append(dict(fp=fp, ref=ref, tht=is_tht, kind=kind, a=c[2] * c[3]))

# THT FIRST: their far-face reservation must precede space allocation
rank = {"tht": 0, "edge": 1, "free": 2, "hole": 3}
todo.sort(key=lambda t: (rank[t["kind"]], -t["a"]))
print("to place: %d (%d THT first)" % (len(todo), sum(1 for t in todo if t["tht"])))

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
            board.Add(fp)
            fp.SetOrientationDegrees(rot)
            if side == "back":
                fp.Flip(fp.GetPosition(), False)
            c = cy_of(fp)
            w, h = c[2], c[3]
            margin = 0.6 if t["kind"] in ("hole", "edge", "tht") else 1.2
            y = margin
            while y + h <= H - margin and not ok:
                x = margin
                while x + w <= W - margin:
                    if free_at(side, x, y, w, h):
                        # cy_of returns OFFSETS from the footprint origin, so
                        # absolute courtyard left = pos + dx; solve for pos directly.
                        dx, dy, _, _ = cy_of(fp)
                        nxm = x + X0 - dx
                        nym = y + Y0 - dy
                        fp.SetPosition(pcbnew.VECTOR2I(int(pcbnew.FromMM(nxm)),
                                                       int(pcbnew.FromMM(nym))))
                        c2 = cy_of(fp)
                        loc = (pcbnew.ToMM(fp.GetPosition().x) + c2[0] - X0,
                               pcbnew.ToMM(fp.GetPosition().y) + c2[1] - Y0,
                               c2[2], c2[3])
                        inside = (loc[0] >= margin - 0.05 and loc[1] >= margin - 0.05
                                  and loc[0] + loc[2] <= W - margin + 0.05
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
                            if t["tht"]:
                                other = "front" if side == "back" else "back"
                                for ab in access_boxes(fp):
                                    ab2 = (ab[0] - X0, ab[1] - Y0, ab[2], ab[3])
                                    block(other, ab2)
                                    access[other].append(ab2)
                            ok = True
                            break
                    x += 0.5
                y += 0.5
            if not ok:
                board.Remove(fp)
    (placed if ok else failed).append(t["ref"])

print("\nplaced %d of %d" % (len(placed), len(todo)))
if failed:
    print("UNPLACED: %s" % ", ".join(sorted(failed)))

# ---- audit THT access from the final board -------------------------------
viol = []
for fp in board.GetFootprints():
    pads = [p for p in fp.Pads() if p.GetAttribute() == pcbnew.PAD_ATTRIB_PTH]
    if not pads:
        continue
    ref = str(fp.GetReference())
    body = "back" if fp.IsFlipped() else "front"
    solder = "front" if body == "back" else "back"
    for p in pads:
        c = p.GetPosition()
        sz = p.GetSize()
        px, py = pcbnew.ToMM(c.x) - X0, pcbnew.ToMM(c.y) - Y0
        pr = pcbnew.ToMM(min(sz.x, sz.y)) / 2
        acc = (px - pr - ACCESS, py - pr - ACCESS, 2 * (pr + ACCESS), 2 * (pr + ACCESS))
        for o in board.GetFootprints():
            oref = str(o.GetReference())
            if oref == ref:
                continue
            if ("back" if o.IsFlipped() else "front") != solder:
                continue
            oc = cy_of(o)
            obox = (pcbnew.ToMM(o.GetPosition().x) + oc[0] - X0,
                    pcbnew.ToMM(o.GetPosition().y) + oc[1] - Y0, oc[2], oc[3])
            if hits(acc, obox, 0.0):
                viol.append((ref, p.GetNumber(), oref))
                break

print("\nTHT access violations: %d" % len(viol))
for v in viol[:12]:
    print("   %s pad %s blocked by %s" % v)

if not viol:
    board.Save(OUT)
    print("SAVED %s" % OUT)
else:
    board.Save(OUT)
    print("saved WITH %d violations for inspection: %s" % (len(viol), OUT))
