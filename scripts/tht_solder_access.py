#!/usr/bin/env python3
"""THT solder-access gate: can every through-hole joint actually be soldered?

WHY THIS EXISTS
    A through-hole footprint has pads on BOTH faces, but the part's BODY occupies
    only one. A radial supercap mounted on the back is therefore soldered from the
    front -- and if another footprint's body sits over those pads on the front, the
    joints cannot be reached with an iron.

    NO KICAD RULE EXPRESSES THIS. ``courtyards_overlap`` is a PER-FACE comparison:
    the cap's courtyard is on the back, the offending module's on the front, so the
    two are never compared and the board reports zero overlaps while a pad is 100%
    buried. That is exactly how two supercaps shipped in a layout with no accessible
    joint, with every count-based gate green.

    This gate asks the question the rules do not: for each plated through-hole pad,
    is any face clear of other parts' bodies?

VERDICTS
    OK          at least the face opposite the part's body is clear -> assemble normally
    TIGHT       opposite face blocked, but the part's own-body face is clear -> the
                body is in the iron's way; solderable only by working around it
    IMPOSSIBLE  both faces covered -> the joint cannot be made at all. Hard failure.

GEOMETRY, AND WHY IT IS NOT A BOUNDING BOX
    Round parts (cans, electrolytics) draw their body as an ``fp_circle``. The
    BOUNDING BOX of a circle is much larger than the circle: a pad near the box
    corner is well clear of a Ø8 can yet looks covered to a bbox test. An earlier
    version of this check accused a cap of burying two header pads whose true gaps
    were +1.10 mm and +0.10 mm. So circles are measured as circles (largest circle
    wins -- footprints also carry a small pin-1 marker circle).

    Non-circular bodies use their fab-layer bounding box. That OVERSTATES a
    non-rectangular part, so the gate errs toward flagging: a false alarm is
    recoverable, a hidden joint is not. Documented rather than silently assumed.

NON-PLATED HOLES ARE SKIPPED
    Nothing is soldered to an NPTH mounting hole, so it cannot be inaccessible.
    Counting them produced 10 false positives of 17 in the first audit.

EXIT CODES
    0  every THT pad accessible
    1  at least one IMPOSSIBLE (or TIGHT, with --strict)
    2  REFUSED -- pcbnew unavailable, so the check could not run
       (a check that cannot run is not a pass; the repo has a rule against
        vacuous green and this is its mirror)

Usage:
    python3 scripts/tht_solder_access.py BOARD.kicad_pcb [--strict] [--threshold 1.0]
"""
from __future__ import annotations

import argparse
import math
import sys

try:
    import pcbnew
except ImportError:  # pragma: no cover - exercised in CI without KiCad
    pcbnew = None

DEFAULT_THRESHOLD = 1.0  # mm of clear space from pad edge. Stated so it can be argued with.


def mm(v):
    return pcbnew.ToMM(v)


def largest_circle(fp):
    """(cx, cy, r) in BOARD mm for the footprint's body circle, else None.

    Largest wins: many footprints carry a small pin-1 marker circle, and taking the
    first circle picked the 0.30 mm marker as a body.

    COORDINATE FRAME -- a trap that produced a silently wrong verdict. Graphic
    shape centres are returned in LOCAL coordinates for an in-memory footprint and
    in ABSOLUTE coordinates for one loaded from disk:

        synthetic, fp at (20,20): GetCenter() -> (0, 0),   bbox -4.05..4.05
        loaded,    fp at (14.89, 24.39): GetCenter() -> (14.895, 24.395),
                                          bbox 10.85..18.95

    A gate that assumed absolute coordinates therefore measured every synthetic
    body at the board origin and reported pads as clear when they were buried.
    Detected by testing whether the shape sits at the local origin while the
    footprint does not, then normalised to board coordinates.
    """
    best = None
    for g in fp.GraphicalItems():
        if g.GetClass() != "PCB_SHAPE":
            continue
        try:
            if g.GetShape() != pcbnew.SHAPE_T_CIRCLE:
                continue
            bb = g.GetBoundingBox()
            c, e = g.GetCenter(), g.GetEnd()
        except Exception:
            continue
        if bb.GetWidth() <= 0:
            continue
        # Radius from centre->end is EXACT; the bbox is inflated by half the
        # stroke width on each side (a Ø8 body measures 4.05 not 4.00 in the box).
        r = math.hypot(mm(e.x) - mm(c.x), mm(e.y) - mm(c.y))
        if r <= 0.01:
            continue
        # The bbox CENTRE is the circle centre in whichever frame this shape
        # reports (see the frame note above); the box is symmetric about it.
        cx = mm(bb.GetLeft()) + mm(bb.GetWidth()) / 2.0
        cy = mm(bb.GetTop()) + mm(bb.GetHeight()) / 2.0
        if best is None or r > best[2]:
            best = (cx, cy, r)

    if best is None:
        return None

    px, py = mm(fp.GetPosition().x), mm(fp.GetPosition().y)
    at_local_origin = math.hypot(best[0], best[1]) < 1e-6
    fp_away_from_origin = math.hypot(px, py) > 1e-6
    if at_local_origin and fp_away_from_origin:
        return (best[0] + px, best[1] + py, best[2])
    return best


def body_rects(fp):
    """Board-mm rects approximating a non-circular body from its fab-layer shapes."""
    out = []
    for g in fp.GraphicalItems():
        layer = g.GetLayer()
        name = fp.GetBoard().GetLayerName(layer)
        if "Fab" not in name:
            continue
        try:
            bb = g.GetBoundingBox()
        except Exception:
            continue
        if bb.GetWidth() <= 0 or bb.GetHeight() <= 0:
            continue
        out.append((mm(bb.GetLeft()), mm(bb.GetTop()),
                    mm(bb.GetRight()), mm(bb.GetBottom())))
    return out


def circle_gap(px, py, pr, circ):
    """Signed gap from pad edge to circle edge; negative means the pad is under it."""
    cx, cy, r = circ
    return math.hypot(px - cx, py - cy) - r - pr


def rect_gap(px, py, pr, rect):
    """Signed gap from pad circle to an axis-aligned rect; negative means covered."""
    x0, y0, x1, y1 = rect
    dx = max(x0 - px, 0.0, px - x1)
    dy = max(y0 - py, 0.0, py - y1)
    d = math.hypot(dx, dy)
    inside = x0 <= px <= x1 and y0 <= py <= y1
    return (-pr if inside else d - pr)


def coverage_on_face(board, pad, face, exclude_ref):
    """(covered_by_list, min_gap) for one pad on one face."""
    px, py = mm(pad.GetPosition().x), mm(pad.GetPosition().y)
    pr = mm(min(pad.GetSize().x, pad.GetSize().y)) / 2
    covered, min_gap = [], None

    for other in board.GetFootprints():
        if str(other.GetReference()) == exclude_ref:
            continue
        if ("back" if other.IsFlipped() else "front") != face:
            continue

        circ = largest_circle(other)
        if circ is not None:
            g = circle_gap(px, py, pr, circ)
            if g < 0:
                covered.append(str(other.GetReference()))
            min_gap = g if min_gap is None else min(min_gap, g)
            continue

        for rect in body_rects(other):
            g = rect_gap(px, py, pr, rect)
            if g < 0:
                covered.append(str(other.GetReference()))
            min_gap = g if min_gap is None else min(min_gap, g)

    return covered, min_gap


def audit_board(board, threshold=DEFAULT_THRESHOLD):
    """List of findings: dicts with ref, pad, body_face, opposite, same, verdict, detail.

    Only plated through-hole pads are considered; NPTH holes are skipped because
    nothing is soldered to them.
    """
    findings = []
    for fp in board.GetFootprints():
        ref = str(fp.GetReference())
        pads = [p for p in fp.Pads()
                if p.GetAttribute() == pcbnew.PAD_ATTRIB_PTH
                and p.GetDrillSize().x > 0]
        if not pads:
            continue

        body_face = "back" if fp.IsFlipped() else "front"
        opposite = "front" if body_face == "back" else "back"

        for pad in pads:
            cov_opp, gap_opp = coverage_on_face(board, pad, opposite, ref)
            cov_same, gap_same = coverage_on_face(board, pad, body_face, ref)

            if cov_opp and cov_same:
                verdict = "IMPOSSIBLE"
                detail = ("both faces covered: %s (opposite) / %s (body side)"
                          % (",".join(sorted(set(cov_opp))),
                             ",".join(sorted(set(cov_same)))))
            elif cov_opp:
                verdict = "IMPOSSIBLE"
                detail = "opposite (%s) covered by %s" % (
                    opposite, ",".join(sorted(set(cov_opp))))
            elif gap_opp is not None and gap_opp < threshold:
                verdict = "TIGHT"
                detail = "opposite face clear by only %+.2f mm (threshold %.1f)" % (
                    gap_opp, threshold)
            else:
                verdict = "OK"
                detail = ("opposite face clear (%+.2f mm)"
                          % (gap_opp if gap_opp is not None else 999.0))

            findings.append({
                "ref": ref,
                "pad": str(pad.GetNumber()),
                "body_face": body_face,
                "solder_face": opposite,
                "verdict": verdict,
                "detail": detail,
                "gap": gap_opp,
            })
    return findings


def report(findings, threshold=DEFAULT_THRESHOLD):
    bad = [f for f in findings if f["verdict"] == "IMPOSSIBLE"]
    tight = [f for f in findings if f["verdict"] == "TIGHT"]
    for f in findings:
        if f["verdict"] != "OK":
            print("  %-11s %-10s pad %-3s body %-5s -> solder %-5s  %s"
                  % (f["verdict"], f["ref"], f["pad"], f["body_face"],
                     f["solder_face"], f["detail"]))
    print("\n  %d THT pads checked, %d IMPOSSIBLE, %d TIGHT (threshold %.1f mm)"
          % (len(findings), len(bad), len(tight), threshold))
    return bad, tight


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("boards", nargs="+")
    ap.add_argument("--threshold", type=float, default=DEFAULT_THRESHOLD)
    ap.add_argument("--strict", action="store_true",
                    help="treat TIGHT as a failure too")
    args = ap.parse_args(argv)

    if pcbnew is None:
        print("REFUSED: pcbnew is not importable, so no board was measured.\n"
              "         This is NOT a pass. Run under an interpreter with KiCad "
              "bindings (e.g. /usr/bin/python3).", file=sys.stderr)
        return 2

    failed = False
    for path in args.boards:
        board = pcbnew.LoadBoard(path)
        if board is None:
            print("REFUSED: cannot load %s" % path, file=sys.stderr)
            return 2
        print("=" * 74)
        print("%s  (%d footprints)" % (path, len(list(board.GetFootprints()))))
        print("=" * 74)
        findings = audit_board(board, args.threshold)
        bad, tight = report(findings, args.threshold)
        if bad:
            failed = True
        if args.strict and tight:
            failed = True

    print()
    print("RESULT: %s" % ("FAIL" if failed else "PASS"))
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
