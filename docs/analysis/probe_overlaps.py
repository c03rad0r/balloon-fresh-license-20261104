"""Check courtyard overlaps on a board, per face, and report the worst pair."""
import sys
import pcbnew

path = sys.argv[1] if len(sys.argv) > 1 else "/tmp/regen46.kicad_pcb"
b = pcbnew.LoadBoard(path)
mm = pcbnew.ToMM


def court(fp):
    for lay in ((pcbnew.B_CrtYd if fp.IsFlipped() else pcbnew.F_CrtYd),
                pcbnew.F_CrtYd, pcbnew.B_CrtYd):
        try:
            cy = fp.GetCourtyard(lay)
            if cy and cy.OutlineCount():
                bb = cy.BBox()
                if bb.GetWidth() > 0:
                    return (mm(bb.GetLeft()), mm(bb.GetTop()),
                            mm(bb.GetRight()), mm(bb.GetBottom()))
        except Exception:
            continue
    bb = fp.GetBoundingBox(False, False)
    return (mm(bb.GetLeft()), mm(bb.GetTop()), mm(bb.GetRight()), mm(bb.GetBottom()))


fps = list(b.GetFootprints())
print("%s: %d footprints" % (path, len(fps)))
bad = []
for side in (False, True):
    group = [f for f in fps if f.IsFlipped() == side]
    for i in range(len(group)):
        for j in range(i + 1, len(group)):
            a, c = court(group[i]), court(group[j])
            ox = min(a[2], c[2]) - max(a[0], c[0])
            oy = min(a[3], c[3]) - max(a[1], c[1])
            if ox > 0.01 and oy > 0.01:
                bad.append((str(group[i].GetReference()), str(group[j].GetReference()),
                            round(ox, 2), round(oy, 2), "back" if side else "front"))
print("courtyard overlaps: %d" % len(bad))
for row in bad[:20]:
    print("   %-9s <-> %-9s  %.2f x %.2f mm  (%s)" % row)
