#!/usr/bin/python3
"""fix_j_hub_pv_access.py -- give J_HUB_PV's five joints back.

J_HUB_PV is a 1x05 2.54 mm header, body on the FRONT, so its five joints are
soldered from the BACK. Three back-side parts sit over those pads:

    U7      SOT-23-5       x 17.65..21.84  y 22.65..26.14   IMPOSSIBLE (pad 1)
    HW3     STRING NPTH    x 31.55..34.05  y 22.55..25.05   TIGHT
    C_MON   10nF           x 31.65..33.56  y 25.65..26.66   TIGHT (pad 5)

The pads are at y 25.36, x 19.86..30.02. With the 1.0 mm clearance threshold the
back-side band y 24.4..26.4 must be clear of other bodies across x 18.0..31.9.

METHOD: deliberately dumb and measurable. Try a small set of candidate moves,
smallest part first, and after EACH candidate re-run the real accessibility check
plus the courtyard-overlap check; keep a move only if it strictly reduces the number
of inaccessible pads and adds no overlap. Nothing is accepted on reasoning alone --
three wrong cap offsets came from reasoning without re-measuring.

The measurement reuses hub-tht-audit.py's own box_of()/dist() helpers so this script
cannot disagree with the gate that reports the defect. (That file is a script, not a
library: importing it executes its report, so it is parsed for those two functions
rather than imported.)

Run: /usr/bin/python3 docs/analysis/fix_j_hub_pv_access.py [--apply]
"""
import ast
import json
import subprocess
import sys

import pcbnew

BOARD = "docs/analysis/chip-level-42x38-landfix/hub_chip_level_42x38_full.kicad_pcb"
AUDIT_SRC = "docs/analysis/hub-tht-audit.py"
THRESHOLD = 1.0     # mm clear from pad edge, matching hub-tht-audit.py

CANDIDATES = [
    ("C_MON", [(0, 3.0), (0, -3.0), (2.5, 0), (-2.5, 0), (0, 3.5)]),
    ("HW3", [(0, 3.5), (0, -3.5), (3.0, 0), (3.5, 0)]),
    ("U7", [(0, -4.0), (0, 4.0), (-4.0, 0), (4.0, 0), (0, -5.0)]),
]


def load_helpers():
    """Execute only box_of() and dist() from the audit, skipping its report loop."""
    src = open(AUDIT_SRC, encoding="utf-8").read()
    tree = ast.parse(src)
    keep = [n for n in tree.body
            if isinstance(n, ast.FunctionDef) and n.name in ("box_of", "dist")]
    ns = {"pcbnew": pcbnew}
    exec(compile(ast.Module(body=keep, type_ignores=[]), AUDIT_SRC, "exec"), ns)
    return ns["box_of"], ns["dist"]


box_of, dist = load_helpers()


def mm(v):
    return pcbnew.ToMM(v)


def inaccessible(board):
    """[(ref, padnum, blocker, gap)] -- pads with a body over them or < THRESHOLD clear."""
    tht = [(fp, [p for p in fp.Pads() if p.GetAttribute() == pcbnew.PAD_ATTRIB_PTH])
           for fp in board.GetFootprints()]
    tht = [(f, ps) for f, ps in tht if ps]

    out = []
    for fp, pads in tht:
        ref = str(fp.GetReference())
        solder = "front" if fp.IsFlipped() else "back"
        for pad in pads:
            px, py = mm(pad.GetPosition().x), mm(pad.GetPosition().y)
            pr = mm(min(pad.GetSize().x, pad.GetSize().y)) / 2
            covered, near = [], None
            for other in board.GetFootprints():
                oref = str(other.GetReference())
                if oref == ref:
                    continue
                if ("back" if other.IsFlipped() else "front") != solder:
                    continue
                ob = box_of(other, True)
                if ob is not None:
                    opos = other.GetPosition()
                    d, ins = dist(px, py, (mm(opos.x) + ob[0], mm(opos.y) + ob[1],
                                           ob[2], ob[3]))
                    if ins:
                        covered.append(oref)
                ob = box_of(other, False)
                if ob is None:
                    continue
                opos = other.GetPosition()
                d, _ = dist(px, py, (mm(opos.x) + ob[0], mm(opos.y) + ob[1],
                                     ob[2], ob[3]))
                if near is None or d < near[0]:
                    near = (d, oref)
            gap = (near[0] - pr) if near else 999.0
            if covered:
                out.append((ref, str(pad.GetNumber()), ",".join(covered), gap))
            elif gap < THRESHOLD:
                out.append((ref, str(pad.GetNumber()), near[1] if near else "-", gap))
    return out


def crt(fp):
    for lay in ((pcbnew.B_CrtYd if fp.IsFlipped() else pcbnew.F_CrtYd),
                pcbnew.F_CrtYd, pcbnew.B_CrtYd):
        try:
            cy = fp.GetCourtyard(lay)
            if cy and cy.OutlineCount():
                b = cy.BBox()
                if b.GetWidth() > 0:
                    return (mm(b.GetLeft()), mm(b.GetTop()),
                            mm(b.GetRight()), mm(b.GetBottom()))
        except Exception:
            continue
    bb = fp.GetBoundingBox(False, False)
    return (mm(bb.GetLeft()), mm(bb.GetTop()), mm(bb.GetRight()), mm(bb.GetBottom()))


def overlaps(board):
    out = []
    for side in (False, True):
        fp = [f for f in board.GetFootprints() if f.IsFlipped() == side]
        for i in range(len(fp)):
            for j2 in range(i + 1, len(fp)):
                a, c = crt(fp[i]), crt(fp[j2])
                ox = max(0.0, min(a[2], c[2]) - max(a[0], c[0]))
                oy = max(0.0, min(a[3], c[3]) - max(a[1], c[1]))
                if ox > 0.01 and oy > 0.01:
                    out.append((str(fp[i].GetReference()), str(fp[j2].GetReference())))
    return out


def drc_hard(path):
    out = "/tmp/_jhv_drc.json"
    subprocess.run(["kicad-cli", "pcb", "drc", "--format", "json", "--severity-all",
                    "--output", out, path], capture_output=True, text=True)
    try:
        d = json.load(open(out))
    except Exception:
        return 999
    hard = ("clearance", "shorting_items", "copper_edge_clearance",
            "courtyards_overlap", "solder_mask_bridge")
    return sum(1 for v in (d.get("violations") or []) if v.get("type") in hard)


def main():
    apply = "--apply" in sys.argv
    board = pcbnew.LoadBoard(BOARD)
    if board is None:
        raise SystemExit("REFUSED: cannot load %s" % BOARD)

    start = inaccessible(board)
    over0 = overlaps(board)
    print("%s  (%d footprints)" % (BOARD, len(list(board.GetFootprints()))))
    print("baseline: %d inaccessible THT pads, %d courtyard overlaps"
          % (len(start), len(over0)))
    for ref, pad, by, gap in start:
        print("   %-10s pad %-3s %-22s %+.2f mm" % (ref, pad, by, gap))
    print("DRC hard at baseline: %d" % drc_hard(BOARD))

    if not apply:
        print("\nwould try:")
        for ref, deltas in CANDIDATES:
            print("   %-8s %s" % (ref, deltas))
        print("\nDRY RUN.")
        return 0

    for ref, deltas in CANDIDATES:
        fp = next((f for f in board.GetFootprints() if str(f.GetReference()) == ref), None)
        if fp is None:
            print("  %s: absent, skip" % ref)
            continue
        orig = fp.GetPosition()
        best = None
        for dx, dy in deltas:
            fp.SetPosition(pcbnew.VECTOR2I(orig.x + pcbnew.FromMM(dx),
                                           orig.y + pcbnew.FromMM(dy)))
            now, ov = inaccessible(board), overlaps(board)
            if len(ov) <= len(over0) and len(now) < len(start):
                if best is None or len(now) < best[0]:
                    best = (len(now), dx, dy, now, ov)
        if best is None:
            fp.SetPosition(orig)
            print("  %-8s no candidate helped, left in place" % ref)
            continue
        fp.SetPosition(pcbnew.VECTOR2I(orig.x + pcbnew.FromMM(best[1]),
                                       orig.y + pcbnew.FromMM(best[2])))
        print("  %-8s moved (%+.1f, %+.1f) -> %d inaccessible (was %d)"
              % (ref, best[1], best[2], best[0], len(start)))
        start, over0 = best[3], best[4]

    board.Save(BOARD)
    print("\nSAVED")

    chk = pcbnew.LoadBoard(BOARD)
    left, ov = inaccessible(chk), overlaps(chk)
    print("\nverification, re-loaded:")
    print("  inaccessible THT pads: %d" % len(left))
    for ref, pad, by, gap in left:
        print("    %-10s pad %-3s %-22s %+.2f mm" % (ref, pad, by, gap))
    print("  courtyard overlaps: %d" % len(ov))
    hard = drc_hard(BOARD)
    print("  DRC hard issues: %d" % hard)

    ok = not left and not ov and hard == 0
    print("\nRESULT: %s" % ("PASS" if ok else "PARTIAL"))
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
