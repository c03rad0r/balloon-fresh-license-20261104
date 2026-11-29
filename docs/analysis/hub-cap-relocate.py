"""Move the supercaps so their through-hole joints are actually solderable.

THE DEFECT (found by reading the board, not by DRC)
Both caps have their BODY on the back face, so every joint must be made on the
FRONT. On the merged 42x38 board U3 (MAX-M10S) sits on the front with its courtyard
spanning x 0.91..11.59, y 24.09..34.38 - which contains all four cap pads
(8.10/4.89 and 20.20/17.00 at y 31.49 for C_CAP1... specifically C_CAP1's two pads).
C_CAP2's pad 2 is under D_BP3.

So the caps cannot be soldered as placed. DRC reports nothing because courtyard
overlap rules are per-face and the caps' courtyards are on the back.

THE FIX
Search the FRONT face for a rectangle that is clear of every front-face courtyard
by ACCESS_MM at each pad, place the caps there with the body on the back, and prove
the result by re-running the audit. If no such place exists at this height, report
that honestly rather than moving the part somewhere equally bad.
"""
import pcbnew

SRC = "docs/analysis/chip-level-42x46-landfix/base_42x46.kicad_pcb"
OUT = "/tmp/caps46.kicad_pcb"
ACCESS = 1.5          # clearance around each pad on the solder face
CAPS = ("C_CAP1", "C_CAP2")

b = pcbnew.LoadBoard(SRC)
bb = b.GetBoardEdgesBoundingBox()
X0, Y0 = pcbnew.ToMM(bb.GetLeft()), pcbnew.ToMM(bb.GetTop())
W, H = pcbnew.ToMM(bb.GetWidth()), pcbnew.ToMM(bb.GetHeight())
print("board %.2f x %.2f mm" % (W, H))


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
            bx = c.BBox()
            if bx.GetWidth() > 0:
                return (pcbnew.ToMM(bx.GetLeft()) - px, pcbnew.ToMM(bx.GetTop()) - py,
                        pcbnew.ToMM(bx.GetWidth()), pcbnew.ToMM(bx.GetHeight()))
    return None


def pad_offsets(fp):
    """Pad centres relative to the footprint origin."""
    pos = fp.GetPosition()
    px, py = pcbnew.ToMM(pos.x), pcbnew.ToMM(pos.y)
    out = []
    for p in fp.Pads():
        c = p.GetPosition()
        sz = p.GetSize()
        out.append((pcbnew.ToMM(c.x) - px, pcbnew.ToMM(c.y) - py,
                    pcbnew.ToMM(min(sz.x, sz.y)) / 2))
    return out


# front-face obstacles, excluding the caps themselves
front_obs = []
for fp in b.GetFootprints():
    if fp.IsFlipped() or str(fp.GetReference()) in CAPS:
        continue
    cy = cy_of(fp)
    if cy is None:
        continue
    pos = fp.GetPosition()
    front_obs.append((pcbnew.ToMM(pos.x) + cy[0] - X0, pcbnew.ToMM(pos.y) + cy[1] - Y0,
                      cy[2], cy[3], str(fp.GetReference())))

print("front-face obstacles: %d" % len(front_obs))


def clear_pad(px, py, pr):
    for (x, y, w, h, ref) in front_obs:
        if (x - ACCESS <= px <= x + w + ACCESS) and (y - ACCESS <= py <= y + h + ACCESS):
            return ref
    if not (0 <= px <= W and 0 <= py <= H):
        return "off-board"
    return None


MOVES = {}
for ref in CAPS:
    fp = b.FindFootprintByReference(ref)
    cyw, cyh, dx, dy = None, None, None, None
    c = cy_of(fp)
    cyw, cyh, dx, dy = c[2], c[3], c[0], c[1]
    offs = pad_offsets(fp)
    found = None
    y = 1.2
    while y + cyh <= H - 1.2 and not found:
        x = 1.2
        while x + cyw <= W - 1.2:
            cx, cyy = x + cyw / 2, y + cyh / 2
            ok = True
            for (odx, ody, pr) in offs:
                blocker = clear_pad(cx + odx, cyy + ody, pr)
                if blocker:
                    ok = False
                    break
            # also must not collide with an already-moved cap
            if ok:
                for (mx, my, mw, mh) in MOVES.values():
                    if (x < mx + mw and mx < x + cyw and y < my + mh and my < y + cyh):
                        ok = False
                        break
            if ok:
                found = (x, y, cx, cyy)
                break
            x += 0.5
        y += 0.5
    if found:
        MOVES[ref] = (found[0], found[1], cyw, cyh)
        print("%s -> courtyard (%.1f, %.1f)  centre (%.2f, %.2f)"
              % (ref, found[0], found[1], found[2], found[3]))
    else:
        print("%s -> NO CLEAR POSITION on the front access face" % ref)

if len(MOVES) == len(CAPS):
    for ref, (mx, my, mw, mh) in MOVES.items():
        fp = b.FindFootprintByReference(ref)
        cx, cyy = mx + mw / 2 + X0, my + mh / 2 + Y0
        # keep the body on the back: it is already flipped, so just move it
        cur = fp.GetPosition()
        curx, cury = pcbnew.ToMM(cur.x), pcbnew.ToMM(cur.y)
        c = cy_of(fp)
        target_x = cx - (c[0] + c[2] / 2)
        target_y = cyy - (c[1] + c[3] / 2)
        fp.SetPosition(pcbnew.VECTOR2I(int(pcbnew.FromMM(target_x)),
                                       int(pcbnew.FromMM(target_y))))
        print("moved %s to (%.2f, %.2f)" % (ref, target_x, target_y))
    b.Save(OUT)
    print("saved %s" % OUT)
else:
    print("NOT SAVED - no clear position for every cap")
