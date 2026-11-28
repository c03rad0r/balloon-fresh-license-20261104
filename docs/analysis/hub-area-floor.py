#!/usr/bin/python3
"""hub-area-floor.py -- minimum outline + 50x50 feasibility, two part sets.

Answers with arithmetic, not opinion:

  1. Does the v1 part set (F33 + C3 dev board + RP2040 + 2 SMA + breakouts) fit a
     50 x 50 mm outline, and do the two SMA launches coexist with the 39 mm module?
  2. Does the CURRENT flight board's part set (v11, four radio sites) fit 50x50?
  3. What stiffener-island area and bare-board mass result at each outline?

Bodies are datasheet/module dimensions, not footprint bounding boxes (which
include silk and text). Both faces are packed; free parts may rotate 90 deg,
edge-pinned parts may not.

Run: /usr/bin/python3 docs/analysis/hub-area-floor.py
"""
import itertools

GAP = 1.5      # part-to-part keep-out, mm
EDGE = 1.2     # part-to-board-edge keep-out, mm
STIFF_MARGIN = 1.5

M_FLEX = 0.0975   # g/cm2: 0.2 mm polyimide + 4x35um Cu @ 55%
M_STIFF = 0.074   # g/cm2: 0.4 mm FR-4 stiffener
M_GLUE = 0.08     # g per board

# name, w, h, must_be_on_edge, cannot_flex (needs rigid island)
V1_FRONT = [
    ("U2 LoRa2021F33-2G4",   39.00, 21.00, False, True),
    ("J1 SMA-433",            3.25,  7.00, True,  True),
    ("J2 SMA-2G4",            3.25,  7.00, True,  True),
    ("U3 MAX-M10S breakout", 19.00, 13.00, False, False),
    ("U4 MS5611 GY-63",      18.00, 14.00, False, False),
    ("power chain",          12.00,  5.00, False, False),
]
V1_BACK = [
    ("U ESP32-C3 dev board", 22.52, 18.00, False, True),
    ("U1 RP2040-Zero",       23.50, 18.00, False, True),
    ("SC 1F supercap D8",     8.00,  8.00, False, True),
]

V11_FRONT = [
    ("U2 LoRa2021F33-2G4",   39.69, 21.69, False, True),
    ("U1 ESP32-S3-WROOM-1U", 19.59, 20.24, False, True),
    ("U5 ublox MAX",         11.89, 10.69, False, True),
    ("C_CAP1 supercap",      10.59, 10.59, False, True),
    ("C_CAP2 supercap",      10.59, 10.59, False, True),
    ("J_PROG 1x06",           3.63, 16.33, False, True),
    ("J_HUB_PV 1x05",         3.63, 13.79, False, True),
]
V11_BACK = [
    ("U_E28 E28-2G4M27SX",   22.19, 17.29, False, True),
    ("U_C LoRa2021 LP",      20.50, 15.67, False, True),
    ("U3 LoRa2021 LP",       20.50, 15.67, False, True),
]
V11_EDGE = [
    ("J_W1 wing socket",      8.20,  9.65, True,  True),
    ("J_W2 wing socket",      9.65,  8.20, True,  True),
    ("J_W3 wing socket",      8.20,  9.65, True,  True),
    ("J_W4 wing socket",      9.65,  8.20, True,  True),
]


def variants(part):
    name, w, h, edge, rigid = part
    if edge or abs(w - h) < 1e-9:
        return [(name, w, h, edge, rigid)]
    return [(name, w, h, edge, rigid), (name, h, w, edge, rigid)]


def pack(items, width):
    if not items:
        return EDGE * 2, []
    ordered = sorted(items, key=lambda p: (-(p[1] * p[2]), -max(p[1], p[2])))
    x = y = EDGE
    row_h = 0.0
    out = []
    for name, w, h, edge, rigid in ordered:
        if x + w + EDGE > width and x > EDGE:
            y += row_h + GAP
            x = EDGE
            row_h = 0.0
        out.append((name, round(x, 2), round(y, 2), round(w, 2), round(h, 2), edge, rigid))
        x += w + GAP
        row_h = max(row_h, h)
    return y + row_h + EDGE, out


def best_pack(items, width):
    free = [p for p in items if not p[3]]
    pinned = [p for p in items if p[3]]
    combos = list(itertools.product(*[variants(p) for p in free])) if free else [()]
    best = None
    for combo in combos:
        height, place = pack(list(combo) + pinned, width)
        if best is None or height < best[0] - 1e-9:
            best = (height, place)
    assert best is not None
    return best


def rigid_area(placements):
    total = 0.0
    for name, x, y, w, h, edge, rigid in placements:
        if not rigid:
            continue
        total += (w + STIFF_MARGIN) * (h + STIFF_MARGIN) / 100.0
    return round(total, 2)


def mass(area, stiff):
    return round(area * M_FLEX + stiff * M_STIFF + M_GLUE, 2)


def edge_check(placements, width):
    pinned = [p for p in placements if p[5]]
    if not pinned:
        return None
    span = sum(p[3] for p in pinned) + GAP * max(0, len(pinned) - 1)
    free = width - span
    return dict(pinned=[p[0] for p in pinned], span=round(span, 2), width=width,
                spare=round(free, 2), coexists=free >= 2 * EDGE)


def report(label, front, back, edges, outlines):
    print("=" * 78)
    print(label)
    print("  front bodies %.2f cm2 | back bodies %.2f cm2" %
          (sum(p[1] * p[2] for p in front) / 100.0,
           sum(p[1] * p[2] for p in back) / 100.0))
    print()
    print("  %-9s %7s %8s %8s %-5s %8s %8s" %
          ("outline", "area", "need_h", "limit", "fits", "stiff", "mass"))
    rows = []
    for W, H in outlines:
        hf, pf = best_pack(front + edges, W)
        hb, pb = best_pack(back, W)
        need = max(hf, hb)
        a = W * H / 100.0
        st = rigid_area(pf + pb)
        fits = need <= H
        rows.append((W, H, a, need, fits, st, mass(a, st), pf, pb))
        print("  %-9s %6.2f %8.2f %8.1f %-5s %7.2f %8s" %
              ("%dx%d" % (W, H), a, need, H, "YES" if fits else "NO", st,
               "%.2f g" % mass(a, st)))
    for W, H, a, need, fits, st, m, pf, pb in rows:
        if (W, H) == (50, 50):
            ec = edge_check(pf, W)
            if ec:
                print()
                print("  50x50 RF-edge check: %s span %.2f of %.0f mm -> spare %.2f mm -> %s"
                      % (", ".join(ec["pinned"]), ec["span"], ec["width"], ec["spare"],
                         "COEXISTS" if ec["coexists"] else "DOES NOT FIT"))
            print("  50x50 front placements (x, y, w, h):")
            for p in pf:
                print("     %-24s %6.2f %6.2f  %5.2f x %5.2f" % (p[0], p[1], p[2], p[3], p[4]))
            print("  50x50 back placements:")
            for p in pb:
                print("     %-24s %6.2f %6.2f  %5.2f x %5.2f" % (p[0], p[1], p[2], p[3], p[4]))
    return rows


OUTLINES = [(50, 50), (46, 50), (50, 56), (44, 50), (56, 50)]

report("SET A -- v1 part set (F33 + C3 dev board + RP2040 + 2 SMA + breakouts)",
       V1_FRONT, V1_BACK, [], OUTLINES)
report("SET B -- v11 part set (4 radio sites + 4 wing sockets + 2 supercaps)",
       V11_FRONT, V11_BACK, V11_EDGE, OUTLINES)

print()
print("constants: GAP %.1f mm, EDGE %.1f mm, island margin %.1f mm, "
      "flex %.4f g/cm2, stiffener %.3f g/cm2, glue %.2f g"
      % (GAP, EDGE, STIFF_MARGIN, M_FLEX, M_STIFF, M_GLUE))
