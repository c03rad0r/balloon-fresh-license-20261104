#!/usr/bin/python3
"""footprint_textparse.py -- read a .kicad_mod WITHOUT KiCad.

A `.kicad_mod` is S-expression text. Pitches, drills and courtyard rectangles all
parse with stdlib alone, so the footprint<->part gate can MEASURE on a machine with
no pcbnew (CI).

Why this exists: the gate originally called pcbnew and, when the import failed on
CI, reported

    FAIL  footprint could not be loaded (check cannot run => refuse)

— a VACUOUS FAILURE. "The check could not run" is not evidence the land is wrong;
it red-lit every PR while proving nothing. That is the mirror of the vacuous green
this repo already has a rule against. The fix is not to refuse more loudly, it is
to measure with a tool that is actually present.

The pcbnew path is kept and preferred where available; this is the fallback. The
test suite asserts the two agree to 0.001 mm on the registered footprint, so the
fallback cannot quietly drift from the real loader.

Run:  /usr/bin/python3 docs/analysis/footprint_textparse.py <file.kicad_mod>
"""
import math
import re
import sys


def _blocks(text, head):
    """Yield the inner text of every balanced (head ...) block."""
    pat = re.compile(r"\(" + re.escape(head) + r"[\s\"]")
    i = 0
    while True:
        m = pat.search(text, i)
        if not m:
            return
        start = m.start()
        depth = 0
        j = start
        in_str = False
        while j < len(text):
            ch = text[j]
            if ch == '"' and text[j - 1] != "\\":
                in_str = not in_str
            if not in_str:
                if ch == "(":
                    depth += 1
                elif ch == ")":
                    depth -= 1
                    if depth == 0:
                        yield text[start:j + 1]
                        i = j + 1
                        break
            j += 1
        else:
            return


# pcbnew expands courtyard graphics by stroke; see the note in parse_footprint().
COURTYARD_TOL = 0.15    # mm


def _num(tok):
    return float(tok)


def _at(block):
    """(at x y [rot]) -- pad/library position."""
    m = re.search(r"\(at ([-\d.]+) ([-\d.]+)", block)
    if not m:
        return None
    return _num(m.group(1)), _num(m.group(2))


def _drill(block):
    """(drill d) or (drill oval w h) -- return the larger dimension."""
    m = re.search(r"\(drill\s+(?:oval\s+)?([-\d.]+)(?:\s+([-\d.]+))?", block)
    if not m:
        return 0.0
    a = _num(m.group(1))
    b = _num(m.group(2)) if m.group(2) else a
    return max(a, b)


def parse_footprint(path):
    """Return dict(pitch, drill, cw, ch) from a .kicad_mod, stdlib only."""
    text = open(path, encoding="utf-8").read()

    pads = []
    for blk in _blocks(text, "pad"):
        num = re.search(r'\(pad "([^"]*)"', blk)
        at = _at(blk)
        if at is None:
            continue
        pads.append(dict(num=num.group(1) if num else "", x=at[0], y=at[1],
                         drill=_drill(blk),
                         tht="thru_hole" in blk))

    if not pads:
        return None

    # pitch: distance between the first two pads. Footprint-local coordinates, and
    # a pad's own rotation does not move its centre -- so this is exact.
    pitch = 0.0
    if len(pads) >= 2:
        a, b = pads[0], pads[1]
        pitch = math.hypot(b["x"] - a["x"], b["y"] - a["y"])

    drills = [p["drill"] for p in pads if p["drill"] > 0]
    drill = max(drills) if drills else 0.0

    # courtyard: every graphic on F/B.CrtYd, bounding box of its endpoints
    xs, ys = [], []
    for blk in _blocks(text, "fp_line"):
        if "CrtYd" not in blk:
            continue
        m = re.search(r"\(start ([-\d.]+) ([-\d.]+)\) \(end ([-\d.]+) ([-\d.]+)\)", blk)
        if m:
            xs += [_num(m.group(1)), _num(m.group(3))]
            ys += [_num(m.group(2)), _num(m.group(4))]
    for blk in _blocks(text, "fp_rect"):
        if "CrtYd" not in blk:
            continue
        m = re.search(r"\(start ([-\d.]+) ([-\d.]+)\) \(end ([-\d.]+) ([-\d.]+)\)", blk)
        if m:
            xs += [_num(m.group(1)), _num(m.group(3))]
            ys += [_num(m.group(2)), _num(m.group(4))]
    for blk in _blocks(text, "fp_circle"):
        if "CrtYd" not in blk:
            continue
        m = re.search(r"\(center ([-\d.]+) ([-\d.]+)\)\s*\(end ([-\d.]+) ([-\d.]+)\)", blk)
        if m:
            cx, cy, ex, ey = (_num(m.group(i)) for i in (1, 2, 3, 4))
            r = math.hypot(ex - cx, ey - cy)
            xs += [cx - r, cx + r]
            ys += [cy - r, cy + r]

    cw = (max(xs) - min(xs)) if xs else 0.0
    ch = (max(ys) - min(ys)) if ys else 0.0

    # CONVENTION NOTE, measured not assumed: this returns the CENTRELINE span of
    # the courtyard graphics. pcbnew's GetCourtyard().BBox() reports a slightly
    # larger box (+0.09 mm on a 0.05 mm-stroke rectangle at +-4.25: endpoints span
    # 8.50, pcbnew reports 8.59). The extra is stroke/outline expansion inside
    # KiCad's polygon builder. It does NOT affect pitch or drill, which agree to
    # 0.000 exactly. Consumers must therefore compare courtyard with a tolerance
    # (COURTYARD_TOL below) and treat pitch/drill as exact.
    return dict(pitch=round(pitch, 4), drill=round(drill, 4),
                cw=round(cw, 4), ch=round(ch, 4),
                pads=len(pads), tht=any(p["tht"] for p in pads))


if __name__ == "__main__":
    if len(sys.argv) < 2:
        raise SystemExit("usage: footprint_textparse.py <file.kicad_mod>")
    r = parse_footprint(sys.argv[1])
    if r is None:
        print("could not parse")
        raise SystemExit(1)
    print("pads %d  tht=%s" % (r["pads"], r["tht"]))
    print("pitch     %.4f" % r["pitch"])
    print("drill     %.4f" % r["drill"])
    print("courtyard %.4f x %.4f = %.4f cm2"
          % (r["cw"], r["ch"], r["cw"] * r["ch"] / 100.0))
