"""For each wing socket, report the best legal spot and WHY the others fail.

Separates the three constraints so an over-constrained search can be diagnosed
instead of loosened blindly:
  A) socket inside the outline
  B) no pad within CLEAR of another footprint's pad
  C) courtyard not overlapping another footprint's courtyard
"""
import pcbnew

P = "docs/analysis/chip-level-42x52-landfix/hub_chip_level_42x52_full.kicad_pcb"
CLEAR = 0.25
STEP = 0.5
WINGS = ("J_W1", "J_W2", "J_W3", "J_W4")
b = pcbnew.LoadBoard(P)
mm = pcbnew.ToMM
be = b.GetBoardEdgesBoundingBox()
X0, Y0 = mm(be.GetLeft()), mm(be.GetTop())
W, H = mm(be.GetWidth()), mm(be.GetHeight())


def padboxes(board, exclude):
    out = []
    for f in board.GetFootprints():
        if str(f.GetReference()) in exclude:
            continue
        for p in f.Pads():
            bb = p.GetBoundingBox()
            out.append((mm(bb.GetLeft()), mm(bb.GetTop()),
                        mm(bb.GetRight()), mm(bb.GetBottom())))
    return out


def courtbox(f):
    for lay in (pcbnew.F_CrtYd, pcbnew.B_CrtYd):
        try:
            cy = f.GetCourtyard(lay)
            if cy and cy.OutlineCount():
                bb = cy.BBox()
                if bb.GetWidth() > 0:
                    return (mm(bb.GetLeft()), mm(bb.GetTop()),
                            mm(bb.GetRight()), mm(bb.GetBottom()))
        except Exception:
            continue
    return None


def hits(a, bx, gap=0.0):
    return (a[0] < bx[2] + gap and a[2] > bx[0] - gap
            and a[1] < bx[3] + gap and a[3] > bx[1] - gap)


fixedpads = padboxes(b, set(WINGS))
courts = []
for f in b.GetFootprints():
    if str(f.GetReference()) in WINGS:
        continue
    cb = courtbox(f)
    if cb:
        courts.append(cb)

print("board %.2f x %.2f, %d fixed pads, %d courtyards"
      % (W, H, len(fixedpads), len(courts)))
tot = (int(W / STEP) + 1) * (int(H / STEP) + 1)
print("grid points: %d\n" % tot)

for ref in WINGS:
    fp = next(f for f in b.GetFootprints() if str(f.GetReference()) == ref)
    sp = sorted({(mm(p.GetBoundingBox().GetLeft()), mm(p.GetBoundingBox().GetTop()),
                  mm(p.GetBoundingBox().GetRight()), mm(p.GetBoundingBox().GetBottom()))
                 for p in fp.Pads() if str(p.GetNumber()) in ("1", "2", "3", "4")})
    cb = courtbox(fp)
    sx0 = min(s[0] for s in sp)
    sy0 = min(s[1] for s in sp)
    failA = failB = failC = ok = 0
    first_ok = None
    for gy in range(0, int(H / STEP) + 1):
        for gx in range(0, int(W / STEP) + 1):
            dx = X0 + gx * STEP - sx0
            dy = Y0 + gy * STEP - sy0
            mv = [(s[0] + dx, s[1] + dy, s[2] + dx, s[3] + dy) for s in sp]
            if any(s[0] < X0 or s[1] < Y0 or s[2] > X0 + W or s[3] > Y0 + H for s in mv):
                failA += 1
                continue
            if any(hits(m, fp2, CLEAR) for m in mv for fp2 in fixedpads):
                failB += 1
                continue
            if cb:
                mc = (cb[0] + dx, cb[1] + dy, cb[2] + dx, cb[3] + dy)
                if (mc[0] < X0 or mc[1] < Y0 or mc[2] > X0 + W or mc[3] > Y0 + H):
                    failA += 1
                    continue
                if any(hits(mc, c) for c in courts):
                    failC += 1
                    continue
            ok += 1
            if first_ok is None:
                first_ok = (gx * STEP + X0, gy * STEP + Y0)
    print("%-5s pads x %.2f..%.2f y %.2f..%.2f" %
          (ref, min(s[0] for s in sp), max(s[2] for s in sp),
           min(s[1] for s in sp), max(s[3] for s in sp)))
    print("      fail A (outline) %5d | fail B (pad) %5d | fail C (courtyard) %5d | OK %5d"
          % (failA, failB, failC, ok))
    if first_ok:
        print("      first legal spot at (%.1f, %.1f)" % first_ok)
    print()
