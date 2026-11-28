#!/usr/bin/python3
"""hub-supercap-orientation.py -- settle the landing pattern and the outline.

Resolves the three open items on the supercap: which land pattern is real, what
orientation it implies, and what the outline becomes for each.

MEASURED FACTS (not assumptions)

  Datasheet (KYOCERA AVX SCC series, radial-lead table):
      SCCR20B335SRB | diameter 8 | length 20 | capacitance 3.3 F
  Distributor (TME, same MPN): "THT; 3.3F; 2.7VDC; diameter 8x20mm; Pitch: 3.5mm"

  So the part is a dia 8 mm x 20 mm RADIAL-LEAD can on a 3.50 mm lead pitch.
  There is NO 3.3 F part in a 10 mm can -- the diameter code letter selects the
  can, and 10 mm cans (SCCS) start at 5 F.

  KiCad canonical footprints, courtyard measured from the library:
      CP_Radial_D8.0mm_P3.50mm   8.592 x 8.592 = 0.738 cm2   <- MATCHES the part
      CP_Radial_D10.0mm_P5.00mm 10.588 x 10.585 = 1.121 cm2   <- what v11 carries

  v11 (hub_board_v11_stage1) carries C_CAP1/C_CAP2 on CP_Radial_D10.0mm_P5.00mm
  at 5.000 mm measured lead pitch, holes 1.00 mm. That footprint is for a 10 mm
  can on a 5 mm pitch. The 3.3 F part is 8 mm on 3.5 mm -- IT DOES NOT FIT.

STACK ARITHMETIC (the 0.89 mm self-contradiction)

  The stack line and the packed table used different module heights:
      21.69  = 21.00 body + 0.80 pad protrusion - 0.11  (NOT the envelope)
      21.00+0.80 = 21.80, and the measured envelope on v11 is 21.69
  Both are defensible; they were mixed. This script uses ONE value (21.69).

Run: python3 docs/analysis/hub-supercap-orientation.py
"""
import itertools

E, G = 1.2, 1.5                       # edge keep-out, part gap (mm)

MODULE_ENVELOPE = ("F33", 39.65, 21.69)   # measured on v11, matches PR #589/#590

# land patterns, courtyard measured from the KiCad library
CAP_D8 = ("cap", 8.592, 8.592)        # CP_Radial_D8.0mm_P3.50mm  -- the real part
CAP_D10 = ("cap", 10.588, 10.585)     # CP_Radial_D10.0mm_P5.00mm -- what v11 has
CAP_FLAT = ("cap", 20.0, 8.6)         # hypothetical 8x20 lying down (NOT what a
                                      # radial-lead part does -- shown for contrast)

FRONT = [MODULE_ENVELOPE,
         ("MAX-M10S", 9.70, 10.10),
         ("MS5611", 5.00, 3.00),
         ("power", 12.00, 5.00),
         ("SMA-433", 3.25, 7.00),
         ("SMA-2G4", 3.25, 7.00)]
BACK = [("RP2040-Zero", 23.50, 18.00),
        ("ESP32-C3-MINI-1", 13.20, 16.60),
        ("passives", 20.00, 4.00)]


def pack(items, width):
    order = sorted(items, key=lambda p: -(p[1] * p[2]))
    x = y = E
    row_h = 0.0
    for _n, w, h in order:
        if w + 2 * E > width:
            return None
        if x + w + E > width and x > E:
            y += row_h + G
            x = E
            row_h = 0.0
        x += w + G
        row_h = max(row_h, h)
    return y + row_h + E


def rots(p):
    n, w, h = p
    return [(n, w, h)] if abs(w - h) < 1e-9 else [(n, w, h), (n, h, w)]


def best(items, width):
    b = None
    for combo in itertools.product(*[rots(p) for p in items]):
        h = pack(list(combo), width)
        if h and (b is None or h < b):
            b = h
    return b


def sweep(cap, n_cells, min_width):
    print("\n  land pattern %-40s x %d cell%s" %
          ("%.3f x %.3f (%.3f cm2)" % (cap[1], cap[2], cap[1] * cap[2] / 100),
           n_cells, "" if n_cells == 1 else "s"))
    print("  %-7s %8s %8s %10s" % ("width", "front_h", "back_h", "area"))
    rows = []
    W = min_width
    while W <= min_width + 10:
        fh = best(FRONT, W)
        bh = best(BACK + [("cap%d" % i, cap[1], cap[2]) for i in range(n_cells)], W)
        if fh is None or bh is None:
            W += 1
            continue
        need = max(fh, bh)
        area = W * need / 100.0
        rows.append((W, need, area))
        print("  %-7.2f %8.2f %8.2f %8.2f cm2" % (W, fh, bh, area))
        W += 1
    if not rows:
        print("    no width in range closes")
        return None
    W, need, area = min(rows, key=lambda r: r[2])
    print("  -> MINIMUM %.2f x %.2f mm = %.2f cm2" % (W, need, area))
    return (W, need, area)


def main():
    min_w = 39.65 + 2 * E + 0.01
    print("Settling the supercap land pattern, orientation, and outline.")
    print("Minimum width is fixed by the module: 39.65 + 2 x %.1f = %.2f mm"
          % (E, min_w - 0.01))

    print("\n" + "=" * 72)
    print("A. THE PART THE DATASHEET SPECIFIES (dia 8 x 20, 3.50 pitch)")
    print("=" * 72)
    a = sweep(CAP_D8, 2, min_w)

    print("\n" + "=" * 72)
    print("B. WHAT v11 CARRIES (dia 10, 5.00 pitch) -- WRONG FOOTPRINT FOR THIS PART")
    print("=" * 72)
    b = sweep(CAP_D10, 2, min_w)

    print("\n" + "=" * 72)
    print("C. HYPOTHETICAL FLAT CELL (8 x 20 lying down) -- NOT a radial-lead part")
    print("=" * 72)
    c = sweep(CAP_FLAT, 2, min_w)

    print("\n" + "=" * 72)
    print("CONCLUSION")
    print("=" * 72)
    for label, r in (("dia 8 / 3.50 pitch (REAL PART)", a),
                     ("dia 10 / 5.00 pitch (v11 footprint)", b),
                     ("flat 8x20 (hypothetical)", c)):
        if r:
            print("  %-38s %.2f x %.2f = %.2f cm2" % (label, r[0], r[1], r[2]))
    if a and b:
        print("\n  The real part's smaller can saves %.2f cm2 vs the v11 footprint."
              % (b[2] - a[2]))

    print("\n  ORIENTATION, settled by the land pattern rather than chosen:")
    print("  a radial-lead can STANDS. Its plan area is the can diameter plus the")
    print("  courtyard; its 20 mm case length is HEIGHT above the board, not area.")
    print("  The 'flat' case is a different family (welded/lug lead) and is not")
    print("  the part ADR-006 cites.")


if __name__ == "__main__":
    main()
