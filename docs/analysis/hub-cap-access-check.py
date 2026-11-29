"""Final accessibility check for the supercap THT joints.

Answers one question: given the body is on the BACK, is the FRONT clear at each pad?
Uses courtyard boxes measured from the board itself.
"""
import sys
import pcbnew

BOARDS = [
    ("42x38 (merged, as committed)", "/tmp/full_master.kicad_pcb"),
    ("42x46 (caps relocated)", "/tmp/caps46.kicad_pcb"),
]
CAPS = ("C_CAP1", "C_CAP2")
ACCESS = 1.0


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
            bx = c.BBox()
            if bx.GetWidth() > 0:
                return (pcbnew.ToMM(bx.GetLeft()), pcbnew.ToMM(bx.GetTop()),
                        pcbnew.ToMM(bx.GetWidth()), pcbnew.ToMM(bx.GetHeight()))
    return None


for label, path in BOARDS:
    print("=" * 66)
    print(label)
    b = pcbnew.LoadBoard(path)
    if b is None:
        print("  load failed")
        continue
    for ref in CAPS:
        fp = b.FindFootprintByReference(ref)
        if fp is None:
            print("  %s absent" % ref)
            continue
        body = "BACK" if fp.IsFlipped() else "FRONT"
        solder = "front" if body == "BACK" else "back"
        pos = fp.GetPosition()
        print("\n  %s at (%.2f, %.2f)  body %s -> solder %s"
              % (ref, pcbnew.ToMM(pos.x), pcbnew.ToMM(pos.y), body, solder))
        for p in fp.Pads():
            c = p.GetPosition()
            sz = p.GetSize()
            px, py = pcbnew.ToMM(c.x), pcbnew.ToMM(c.y)
            pr = pcbnew.ToMM(min(sz.x, sz.y)) / 2
            hits = []
            for o in b.GetFootprints():
                oref = str(o.GetReference())
                if oref == ref:
                    continue
                if ("back" if o.IsFlipped() else "front") != solder:
                    continue
                ob = cy_box(o)
                if ob is None:
                    continue
                x0, y0, w, h = ob
                if (x0 - ACCESS <= px <= x0 + w + ACCESS
                        and y0 - ACCESS <= py <= y0 + h + ACCESS):
                    # actual distance from pad edge to box
                    dx = max(x0 - px, 0, px - (x0 + w))
                    dy = max(y0 - py, 0, py - (y0 + h))
                    hits.append((oref, (dx * dx + dy * dy) ** 0.5 - pr))
            if hits:
                hits.sort(key=lambda t: t[1])
                print("    pad %s: BLOCKED by %-9s (%+.2f mm from pad edge)"
                      % (p.GetNumber(), hits[0][0], hits[0][1]))
            else:
                print("    pad %s: clear on the %s face" % (p.GetNumber(), solder))
    print()
