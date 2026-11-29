"""THT accessibility audit: can every through-hole lead be soldered?

Cross-face collision is invisible to DRC and to any "0 courtyard overlaps" gate,
because courtyard checks are per-face. A through-hole part body on one face needs
its joint made on the OTHER face - so what matters is what sits on the far side at
that pad.

For each THT footprint:
  body side, required solder side, and on that solder side:
    - is the pad covered by another part's COURTYARD (assembly exclusion)?
    - is it covered by another part's BODY (impossible, physically)?
    - nearest obstruction distance from the pad edge

Body is taken from the fabrication layer when present, else the courtyard.
"""
import pcbnew

BOARDS = [
    ("v11 (flight board)", "tracker/hardware/hub_board_v11_stage1.kicad_pcb"),
    ("42x38 candidate (merged)", "/tmp/full_master.kicad_pcb"),
]


def box_of(fp, want_body):
    pos = fp.GetPosition()
    px, py = pcbnew.ToMM(pos.x), pcbnew.ToMM(pos.y)
    if want_body:
        best = None
        for lay in (pcbnew.F_Fab, pcbnew.B_Fab):
            try:
                s = fp.GetBoundingBox(False, False)
            except Exception:
                continue
        # approximate body with the union of pads + fab shapes when available
        xs, ys = [], []
        for p in fp.Pads():
            s = p.GetSize()
            c = p.GetPosition()
            xs += [pcbnew.ToMM(c.x) - pcbnew.ToMM(s.x) / 2,
                   pcbnew.ToMM(c.x) + pcbnew.ToMM(s.x) / 2]
            ys += [pcbnew.ToMM(c.y) - pcbnew.ToMM(s.y) / 2,
                   pcbnew.ToMM(c.y) + pcbnew.ToMM(s.y) / 2]
        for g in fp.GraphicalItems():
            if g.GetLayer() in (pcbnew.F_Fab, pcbnew.B_Fab):
                bb = g.GetBoundingBox()
                xs += [pcbnew.ToMM(bb.GetLeft()), pcbnew.ToMM(bb.GetRight())]
                ys += [pcbnew.ToMM(bb.GetTop()), pcbnew.ToMM(bb.GetBottom())]
        if xs and ys:
            return (min(xs) - px, min(ys) - py,
                    max(xs) - min(xs), max(ys) - min(ys))
    layer = pcbnew.B_CrtYd if fp.IsFlipped() else pcbnew.F_CrtYd
    for lay in (layer, pcbnew.F_CrtYd, pcbnew.B_CrtYd):
        try:
            cy = fp.GetCourtyard(lay)
        except Exception:
            continue
        if cy and cy.OutlineCount():
            b = cy.BBox()
            if b.GetWidth() > 0:
                return (pcbnew.ToMM(b.GetLeft()) - px, pcbnew.ToMM(b.GetTop()) - py,
                        pcbnew.ToMM(b.GetWidth()), pcbnew.ToMM(b.GetHeight()))
    return None


def dist(px, py, box):
    x, y, w, h = box
    inside = (x <= px <= x + w) and (y <= py <= y + h)
    dx = max(x - px, 0.0, px - (x + w))
    dy = max(y - py, 0.0, py - (y + h))
    return (0.0 if inside else (dx * dx + dy * dy) ** 0.5), inside


for label, path in BOARDS:
    print("=" * 74)
    print(label)
    print("=" * 74)
    b = pcbnew.LoadBoard(path)
    if b is None:
        print("  could not load")
        continue

    tht = []
    for fp in b.GetFootprints():
        pads = [p for p in fp.Pads() if p.GetAttribute() == pcbnew.PAD_ATTRIB_PTH]
        if pads:
            tht.append((fp, pads))

    if not tht:
        print("  no THT footprints")
        continue

    bad = 0
    for fp, pads in sorted(tht, key=lambda t: str(t[0].GetReference())):
        ref = str(fp.GetReference())
        body_side = "back" if fp.IsFlipped() else "front"
        solder = "front" if body_side == "back" else "back"
        print("\n  %-10s %-28s body on %-5s -> solder on %s"
              % (ref, str(fp.GetFPID().GetLibItemName())[:28], body_side, solder))

        for pad in pads:
            px = pcbnew.ToMM(pad.GetPosition().x)
            py = pcbnew.ToMM(pad.GetPosition().y)
            ps = pad.GetSize()
            pr = pcbnew.ToMM(min(ps.x, ps.y)) / 2

            cover_cy, cover_bd, near = [], [], None
            for other in b.GetFootprints():
                oref = str(other.GetReference())
                if oref == ref:
                    continue
                if ("back" if other.IsFlipped() else "front") != solder:
                    continue
                for want_body, acc in ((False, cover_cy), (True, cover_bd)):
                    ob = box_of(other, want_body)
                    if ob is None:
                        continue
                    opos = other.GetPosition()
                    box = (pcbnew.ToMM(opos.x) + ob[0], pcbnew.ToMM(opos.y) + ob[1],
                           ob[2], ob[3])
                    d, ins = dist(px, py, box)
                    if ins:
                        acc.append(oref)
                    if not want_body and (near is None or d < near[0]):
                        near = (d, oref)
            gap = (near[0] - pr) if near else 999
            tag = ""
            if cover_bd:
                tag = "  IMPOSSIBLE - body of %s is over this pad" % ",".join(cover_bd)
                bad += 1
            elif gap < 1.0:
                tag = "  TIGHT - %.1f mm from pad edge to nearest courtyard" % gap
                bad += 1
            print("      pad %-2s  nearest %-9s %6.2f mm%s"
                  % (pad.GetNumber(), near[1] if near else "-", gap, tag))

    print()
    print("  --> %d THT pads not comfortably accessible" % bad)
    print()
