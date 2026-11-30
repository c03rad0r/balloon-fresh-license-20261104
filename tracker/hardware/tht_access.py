"""Gate: every through-hole joint must be reachable on the face it is soldered on.

WHY THIS EXISTS
    A radial through-hole part has no choice about where its joint goes. The body
    sits on one face; the lead passes through; the solder is made on the OTHER face.
    So what decides whether a part can be assembled is not its own courtyard - it is
    what occupies the FAR face at each pad.

    No KiCad rule expresses that, and ``courtyards_overlap`` cannot: it is a
    per-face rule, so a part on the front and a part on the back are never compared
    at all. Measured on this project, 2026-11-29:

        C_CAP1  pads 1,2  body on BACK  ->  both pads entirely inside the
                                           courtyard AND BODY of U3 (MAX-M10S) on
                                           the front
        C_CAP2  pads 1,2  body on BACK  ->  D_BP3 over the pads on the front
        J_HUB_PV pads 1,2,5              ->  U7, C_MON on the joint face

    The board passed with zero courtyard overlaps and was unbuildable at the bench.

WHAT IT DISTINGUISHES
    IMPOSSIBLE  another part's physical BODY covers the pad. No iron, no paste, no
                reflow profile fixes this. This is the blocking verdict.
    TIGHT       the pad is clear of all bodies but another part's courtyard is
                within TIGHT_MM. Courtyards carry deliberate margin, so this is a
                hand-access warning. Reported, never blocking.

WHY IT PARSES TEXT INSTEAD OF USING pcbnew
    The footprint-land gate in this repo reported FAIL when pcbnew was absent, which
    red-lit every PR while proving nothing. The opposite failure is worse: a skipif
    on a missing binding makes the gate silently not run. A .kicad_pcb is
    S-expression text; pad geometry, drills and courtyard rectangles are all
    parseable with the standard library. So this gate has NO native dependency and
    cannot be skipped - it runs on every CI run, on any host.

    If the file cannot be parsed the gate REFUSES (exit 2), because "I could not
    read it" is not the same finding as "the land is wrong" (exit 1).

USAGE
    python3 tracker/hardware/tht_access.py <board.kicad_pcb> [...]
    Exit 0 = every THT pad clear of bodies. 1 = at least one IMPOSSIBLE.
    2 = REFUSED (unparseable).

SELF-TEST
    tests/test_tht_access.py asserts both directions against real boards: the
    42x38 candidate must be RED (it has the C_CAP1 defect) and the 46 mm board must
    be GREEN. A gate that cannot fail is not a gate.
"""
from __future__ import annotations

import math
import re
import sys

TIGHT_MM = 1.0


# --------------------------------------------------------------------------
# S-expression scanning: find balanced (key ...) blocks without building a tree.
# --------------------------------------------------------------------------
def _balanced(text: str, start: int) -> int:
    """Index just past the balanced close of the '(' at ``start``."""
    depth = 0
    i = start
    n = len(text)
    in_str = False
    while i < n:
        c = text[i]
        if in_str:
            if c == "\\":
                i += 2
                continue
            if c == '"':
                in_str = False
        elif c == '"':
            in_str = True
        elif c == "(":
            depth += 1
        elif c == ")":
            depth -= 1
            if depth == 0:
                return i + 1
        i += 1
    raise ValueError("unbalanced parentheses")


def _blocks(text: str, key: str):
    """Yield the inner text of every (key ...) block at any depth."""
    pat = re.compile(r"\(%s(?=[\s(])" % re.escape(key))
    for m in pat.finditer(text):
        end = _balanced(text, m.start())
        yield text[m.start() + 1 + len(key):end - 1]


def _first(block: str, key: str):
    m = re.search(r"\(%s(?=[\s(])" % re.escape(key), block)
    if not m:
        return None
    end = _balanced(block, m.start())
    return block[m.start() + 1 + len(key):end - 1]


def _nums(s: str) -> list[float]:
    return [float(x) for x in re.findall(r"-?\d+(?:\.\d+)?", s)]


# --------------------------------------------------------------------------
# Board model
# --------------------------------------------------------------------------
class Footprint:
    __slots__ = ("ref", "lib", "side", "rot", "x", "y", "pads", "body", "court",
                 "circle")

    def __init__(self):
        self.ref: str = ""
        self.lib: str = ""
        self.side: str = "front"
        self.rot: float = 0.0
        self.x: float = 0.0
        self.y: float = 0.0
        self.pads: list = []        # (number, kind, dx, dy, w, h, drill)
        self.body = None            # (x0, y0, x1, y1) absolute
        self.court = None           # (x0, y0, x1, y1) absolute
        self.circle = None          # (cx, cy, r) for a ROUND body, else None

    def to_abs(self, dx, dy):
        """Rotate a footprint-relative offset into board coordinates."""
        a = math.radians(self.rot)
        ca, sa = math.cos(a), math.sin(a)
        rx = dx * ca + dy * sa
        ry = -dx * sa + dy * ca
        return self.x + rx, self.y + ry


def _circles(graphics, fp: Footprint):
    """(cx, cy, r) in board mm for every Fab/CrtYd CIRCLE, largest first.

    A circle's ``center`` and ``end`` are COLLINEAR - the centre and one point on
    the rim - so an extractor that collects only those two points collapses a disc
    to a line. Measured on a synthetic Ø10 can: the body came out 5.10 x 0.10 mm
    instead of a 10 mm disc, and a pad genuinely buried under the can read as
    clear. That is a FALSE NEGATIVE in the dangerous direction.

    The radius is the centre->end distance; the stroke width is added because
    pcbnew reports the outer edge.
    """
    out = []
    for g in graphics:
        if not re.search(r"^\s*\(fp_circle", g):
            continue
        c = _first(g, "center")
        e = _first(g, "end")
        if not c or not e:
            continue
        cv, ev = _nums(c), _nums(e)
        if len(cv) < 2 or len(ev) < 2:
            continue
        stroke = _first(g, "stroke")
        width = 0.0
        if stroke:
            wv = _nums(_first(stroke, "width") or "")
            if wv:
                width = wv[0]
        cx, cy = fp.to_abs(cv[0], cv[1])
        ex, ey = fp.to_abs(ev[0], ev[1])
        r = math.hypot(ex - cx, ey - cy) + width / 2.0
        if r > 0.01:
            out.append((cx, cy, r))
    out.sort(key=lambda t: -t[2])
    return out


def _extent(graphics, fp: Footprint):
    """Bounding box of graphic primitives, in board coordinates.

    Circles are expanded to their true disc extent, not to their two defining
    points (see ``_circles``). Everything else uses its points.

    The stroke WIDTH is included. A courtyard drawn as a 1.82 x 0.92 rect with a
    0.05 mm stroke physically occupies more than its centreline: pcbnew's BBox
    reports the outer edge, and ignoring the width made this gate measure 0.045 mm
    tighter than KiCad on a 0402. Including it also errs in the safe direction -
    a slightly larger exclusion can only add warnings, never hide a violation.
    """
    xs, ys = [], []
    for g in graphics:
        width = 0.0
        stroke = _first(g, "stroke")
        if stroke:
            wv = _nums(_first(stroke, "width") or "")
            if wv:
                width = wv[0]
        half = width / 2.0

        if re.search(r"^\s*\(fp_circle", g):
            c = _first(g, "center")
            e = _first(g, "end")
            if c and e:
                cv, ev = _nums(c), _nums(e)
                if len(cv) >= 2 and len(ev) >= 2:
                    cx, cy = fp.to_abs(cv[0], cv[1])
                    ex, ey = fp.to_abs(ev[0], ev[1])
                    r = math.hypot(ex - cx, ey - cy)
                    xs += [cx - r - half, cx + r + half]
                    ys += [cy - r - half, cy + r + half]
            continue

        for key in ("start", "end", "center", "xy"):
            for b in _blocks(g, key):
                v = _nums(b)
                if len(v) >= 2:
                    ax, ay = fp.to_abs(v[0], v[1])
                    xs += [ax - half, ax + half]
                    ys += [ay - half, ay + half]
        at = _first(g, "at")
        if at:
            v = _nums(at)
            if len(v) >= 2:
                ax, ay = fp.to_abs(v[0], v[1])
                xs += [ax - half, ax + half]
                ys += [ay - half, ay + half]
    if not xs:
        return None
    return (min(xs), min(ys), max(xs), max(ys))


def parse_board(path: str):
    text = open(path, encoding="utf-8", errors="replace").read()
    if "(kicad_pcb" not in text[:400]:
        raise ValueError("not a .kicad_pcb: %s" % path)

    fps = []
    for blk in _blocks(text, "footprint"):
        fp = Footprint()
        m = re.match(r'\s*"([^"]*)"', blk)
        fp.lib = m.group(1) if m else ""

        layer = _first(blk, "layer")
        fp.side = "back" if layer and "B.Cu" in layer else "front"

        at = _first(blk, "at")
        if at:
            v = _nums(at)
            if len(v) >= 2:
                fp.x, fp.y = v[0], v[1]
            if len(v) >= 3:
                fp.rot = v[2]

        prop = None
        for p in _blocks(blk, "property"):
            mm = re.match(r'\s*"Reference"\s+"([^"]*)"', p)
            if mm:
                prop = mm.group(1)
                break
        if prop is None:
            for p in _blocks(blk, "fp_text"):
                mm = re.search(r'"([^"]*)"', p)
                if mm and "reference" in p[:60]:
                    prop = mm.group(1)
                    break
        fp.ref = prop or "?"

        body_g, court_g = [], []
        for key, sink in (("fp_rect", None), ("fp_line", None), ("fp_poly", None),
                          ("fp_circle", None), ("fp_arc", None)):
            for g in _blocks(blk, key):
                lay = _first(g, "layer") or ""
                if ".Fab" in lay:
                    body_g.append("(%s %s)" % (key, g))
                elif ".CrtYd" in lay:
                    court_g.append("(%s %s)" % (key, g))

        for p in _blocks(blk, "pad"):
            head = re.match(r'\s*"([^"]*)"\s+(\w+)\s+(\w+)', p)
            if not head:
                continue
            num, kind, _shape = head.group(1), head.group(2), head.group(3)
            pat = _first(p, "at") or ""
            v = _nums(pat)
            dx = v[0] if len(v) > 0 else 0.0
            dy = v[1] if len(v) > 1 else 0.0
            sz = _nums(_first(p, "size") or "")
            w = sz[0] if sz else 0.0
            h = sz[1] if len(sz) > 1 else w
            dr = _nums(_first(p, "drill") or "")
            drill = dr[0] if dr else 0.0
            fp.pads.append((num, kind, dx, dy, w, h, drill))

        fab_layer = "B.Fab" if fp.side == "back" else "F.Fab"
        fab_g = [g for g in body_g if fab_layer in g]
        # A round body is measured as a DISC. Its Fab circle is the body; a
        # footprint may also carry a small pin-1 marker circle, so the largest wins.
        circ = _circles(fab_g, fp)
        fp.circle = circ[0] if circ else None
        fp.body = _extent(fab_g, fp)
        if fp.body is None:
            xs, ys = [], []
            for (_n, _k, dx, dy, w, h, _d) in fp.pads:
                ax, ay = fp.to_abs(dx, dy)
                xs += [ax - w / 2, ax + w / 2]
                ys += [ay - h / 2, ay + h / 2]
            if xs:
                fp.body = (min(xs), min(ys), max(xs), max(ys))
        fp.court = _extent(court_g, fp)
        fps.append(fp)

    if not fps:
        raise ValueError("no footprints parsed from %s" % path)
    return fps


# --------------------------------------------------------------------------
# Audit
# --------------------------------------------------------------------------
def _dist(px, py, box):
    x0, y0, x1, y1 = box
    dx = max(x0 - px, 0.0, px - x1)
    dy = max(y0 - py, 0.0, py - y1)
    return math.hypot(dx, dy)


def _inside(px, py, box):
    x0, y0, x1, y1 = box
    return x0 <= px <= x1 and y0 <= py <= y1


def audit(fps):
    impossible, tight, tht_pads = [], [], 0
    for fp in fps:
        # Only PLATED through-holes take a solder joint. An np_thru_hole is a
        # mounting/string hole: it is drilled, not soldered, so nothing about the
        # far face matters. Counting them produced false "impossible" verdicts on
        # HW1/H2/HW2/H3 against U2 and J1 - the exact kind of noise that teaches
        # people to ignore a gate.
        thru = [p for p in fp.pads if p[1] == "thru_hole"]
        if not thru:
            continue
        solder = "front" if fp.side == "back" else "back"
        for (num, _kind, dx, dy, w, h, drill) in thru:
            tht_pads += 1
            px, py = fp.to_abs(dx, dy)
            pr = min(w, h) / 2
            for o in fps:
                if o is fp or o.side != solder:
                    continue
                covered = False
                if o.circle is not None:
                    # Round body: compare against the DISC, not its bounding box.
                    cx, cy, r = o.circle
                    if math.hypot(px - cx, py - cy) <= r + pr:
                        covered = True
                elif o.body and _inside(px, py, o.body):
                    covered = True
                if covered:
                    impossible.append((fp.ref, num, o.ref, "body"))
                elif o.court:
                    d = _dist(px, py, o.court) - pr
                    if d < TIGHT_MM:
                        tight.append((fp.ref, num, o.ref, d))
    return tht_pads, impossible, tight


def main(argv):
    if len(argv) < 2:
        print("usage: tht_access.py <board.kicad_pcb> [...]")
        return 2
    bad = 0
    for path in argv[1:]:
        print("THT solder-access audit: %s" % path)
        try:
            fps = parse_board(path)
        except Exception as e:
            print("  REFUSED: %s" % e)
            print("  RESULT: REFUSED")
            return 2
        pads, imp, tig = audit(fps)
        print("  footprints %d, through-hole pads %d" % (len(fps), pads))
        if imp:
            print("  IMPOSSIBLE -- another part's BODY covers the pad:")
            for ref, num, by, _ in imp:
                print("    %-10s pad %-3s covered by %s" % (ref, num, by))
            bad += len(imp)
        if tig:
            print("  TIGHT -- clear of bodies, courtyard within %.1f mm:" % TIGHT_MM)
            for ref, num, by, d in sorted(tig, key=lambda t: t[3])[:12]:
                print("    %-10s pad %-3s %-10s %+.2f mm" % (ref, num, by, d))
        if not imp:
            print("  RESULT: PASS")
        else:
            print("  RESULT: FAIL -- %d unreachable through-hole pad(s)" % len(imp))
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
