"""Distinguish IMPOSSIBLE from TIGHT on THT solder joints.

The previous audit used one radius (1.0 or 1.5 mm) for everything, so the verdict
flipped depending on the threshold. That is not a measurement, it is a policy
wearing a measurement's clothes. Two different questions:

  IMPOSSIBLE - another part's physical BODY covers the pad. No iron, no paste, no
               reflow profile fixes this. Body is taken from the fab layer where the
               footprint has one, else from the pad extents (the copper is the
               irreducible physical footprint of the part).

  TIGHT      - the pad is clear but another part's courtyard comes within N mm.
               Courtyards carry deliberate margin, so this is a warning about hand
               access, not a fabrication blocker. Reported with the actual distance
               so the threshold can be judged rather than trusted.
"""
import pcbnew

BOARDS = [
    ("42x46 full (41 parts)", "docs/analysis/chip-level-42x46-landfix/hub_chip_level_42x46_full.kicad_pcb"),
]
TIGHT_MM = 1.0


def courtyard(fp):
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
                return (pcbnew.ToMM(b.GetLeft()), pcbnew.ToMM(b.GetTop()),
                        pcbnew.ToMM(b.GetWidth()), pcbnew.ToMM(b.GetHeight()))
    return None


def body(fp):
    """Physical body extent: fab-layer graphics if present, else pad extents."""
    xs, ys = [], []
    fab = pcbnew.B_Fab if fp.IsFlipped() else pcbnew.F_Fab
    for g in fp.GraphicalItems():
        if g.GetLayer() == fab:
            b = g.GetBoundingBox()
            xs += [pcbnew.ToMM(b.GetLeft()), pcbnew.ToMM(b.GetRight())]
            ys += [pcbnew.ToMM(b.GetTop()), pcbnew.ToMM(b.GetBottom())]
    if len(xs) >= 4:
        return (min(xs), min(ys), max(xs) - min(xs), max(ys) - min(ys))
    # fall back to copper extents
    xs, ys = [], []
    for p in fp.Pads():
        c = p.GetPosition()
        s = p.GetSize()
        xs += [pcbnew.ToMM(c.x) - pcbnew.ToMM(s.x) / 2,
               pcbnew.ToMM(c.x) + pcbnew.ToMM(s.x) / 2]
        ys += [pcbnew.ToMM(c.y) - pcbnew.ToMM(s.y) / 2,
               pcbnew.ToMM(c.y) + pcbnew.ToMM(s.y) / 2]
    if not xs:
        return None
    return (min(xs), min(ys), max(xs) - min(xs), max(ys) - min(ys))


def inside(px, py, box, pad=0.0):
    x, y, w, h = box
    return (x - pad <= px <= x + w + pad) and (y - pad <= py <= y + h + pad)


def clear_dist(px, py, box):
    x, y, w, h = box
    dx = max(x - px, 0.0, px - (x + w))
    dy = max(y - py, 0.0, py - (y + h))
    return (dx * dx + dy * dy) ** 0.5


for label, path in BOARDS:
    print("=" * 70)
    print(label)
    b = pcbnew.LoadBoard(path)
    if b is None:
        print("  load failed")
        continue
    print("  %d footprints" % len(b.GetFootprints()))

    impossible, tight = [], []
    for fp in b.GetFootprints():
        pads = [p for p in fp.Pads() if p.GetAttribute() == pcbnew.PAD_ATTRIB_PTH]
        if not pads:
            continue
        ref = str(fp.GetReference())
        body_side = "back" if fp.IsFlipped() else "front"
        solder = "front" if body_side == "back" else "back"
        for p in pads:
            c = p.GetPosition()
            s = p.GetSize()
            px, py = pcbnew.ToMM(c.x), pcbnew.ToMM(c.y)
            pr = pcbnew.ToMM(min(s.x, s.y)) / 2
            for o in b.GetFootprints():
                oref = str(o.GetReference())
                if oref == ref:
                    continue
                if ("back" if o.IsFlipped() else "front") != solder:
                    continue
                bd = body(o)
                if bd and inside(px, py, bd, 0.0):
                    impossible.append((ref, p.GetNumber(), oref, "body"))
                    continue
                cy = courtyard(o)
                if cy:
                    d = clear_dist(px, py, cy) - pr
                    if d < TIGHT_MM:
                        tight.append((ref, p.GetNumber(), oref, d))

    print("\n  IMPOSSIBLE (another part's body covers the pad): %d" % len(impossible))
    seen = set()
    for ref, pad, by, _ in impossible:
        key = (ref, by)
        if key in seen:
            continue
        seen.add(key)
        print("    %-10s pad %-2s  covered by %s body" % (ref, pad, by))

    print("\n  TIGHT (clear of bodies, courtyard within %.1f mm): %d" % (TIGHT_MM, len(tight)))
    for ref, pad, by, d in sorted(tight, key=lambda t: t[3])[:14]:
        print("    %-10s pad %-2s  %-10s %+.2f mm from pad edge" % (ref, pad, by, d))
    if len(tight) > 14:
        print("    ... and %d more" % (len(tight) - 14))
    print()
