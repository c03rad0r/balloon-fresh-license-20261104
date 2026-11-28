#!/usr/bin/python3
"""hub-supercap-correction.py -- what the REAL supercap class does to the outline.

The chip-level placement set was built with a 7.00 x 2.00 mm surface-mount cell
(0.14 cm2). The design's actual part is an AVX/KYOCERA SCC radial-lead
cylindrical cell, and ADR-006 specifies TWO of them in series.

This script recomputes the floor with the real part and prints the comparison.

Run: python3 docs/analysis/hub-supercap-correction.py
"""
import itertools

E, G = 1.2, 1.5          # edge keep-out, part gap (mm)

F33 = ("F33", 39.0, 21.0)
FRONT = [F33,
         ("MAX-M10S", 9.7, 10.1),
         ("MS5611", 5.0, 3.0),
         ("power", 12.0, 5.0),
         ("SMA-433", 3.25, 7.0),
         ("SMA-2G4", 3.25, 7.0)]
BACK = [("RP2040-Zero", 23.5, 18.0),
        ("ESP32-C3-MINI-1", 13.2, 16.6),
        ("passives", 20.0, 4.0)]

# measured courtyard of CP_Radial_D10.0mm_P5.00 on hub_board_v11_stage1
SC_REAL = (10.59, 10.59)
SC_WRONG = (7.00, 2.00)          # what the placement set assumed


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


def sweep(n_cells, cell, label):
    print("\n%s  (%d cell%s at %.2f x %.2f mm)" %
          (label, n_cells, "" if n_cells == 1 else "s", cell[0], cell[1]))
    print("  %-7s %8s %8s %10s %-6s" % ("width", "front_h", "back_h", "area", "fits"))
    rows = []
    for W in (41.4, 44.0, 46.0, 48.0, 50.0):
        fh = best(FRONT, W)
        back = BACK + [("SC%d" % i, cell[0], cell[1]) for i in range(n_cells)]
        bh = best(back, W)
        if fh is None or bh is None:
            print("  %-7.1f  REJECTED -- a part is wider than the usable width" % W)
            continue
        need = max(fh, bh)
        area = W * need / 100.0
        rows.append((W, need, area))
        print("  %-7.1f %8.2f %8.2f %8.2f cm2" % (W, fh, bh, area))
    W, need, area = min(rows, key=lambda r: r[2])
    print("  -> minimum %.1f x %.2f mm = %.2f cm2" % (W, need, area))
    return W, need, area


def main():
    print("The board footprint already in the repo:")
    print("  CP_Radial_D10.0mm_P5.00 -> courtyard %.2f x %.2f = %.2f cm2"
          % (SC_REAL[0], SC_REAL[1], SC_REAL[0] * SC_REAL[1] / 100))
    print("The part the placement set assumed:")
    print("  7.00 x 2.00 = %.2f cm2   (understated by %.2f cm2, factor %.1f)"
          % (SC_WRONG[0] * SC_WRONG[1] / 100,
             (SC_REAL[0] * SC_REAL[1] - SC_WRONG[0] * SC_WRONG[1]) / 100,
             (SC_REAL[0] * SC_REAL[1]) / (SC_WRONG[0] * SC_WRONG[1])))

    sweep(1, SC_WRONG, "AS PUBLISHED (wrong part, one cell)")
    sweep(1, SC_REAL, "CORRECTED (real part, one cell)")
    w1, h1, a1 = sweep(2, SC_REAL, "CORRECTED (real part, TWO cells -- ADR-006)")

    print("\nVERDICT")
    print("  ADR-006 specifies 2 cells in series (1.65 F @ 5.4 V).")
    print("  Operative outline: %.1f x %.2f mm = %.2f cm2" % (w1, h1, a1))
    print("  vs v1 as built 20.14 cm2 -> %.0f%% reduction"
          % (100 * (1 - a1 / 20.14)))
    print("  vs v11 today 57.75 cm2 -> %.0f%% reduction"
          % (100 * (1 - a1 / 57.75)))

    print("\nMASS, and why the component term swamps the substrate")
    def g_per_cm2(t_mm):
        return (t_mm / 10.0) * 1.85 + 4 * 0.0035 * 8.96 * 0.55
    for t in (0.4, 0.6):
        bare = a1 * g_per_cm2(t)
        print("  bare board %.1f mm 4L: %.2f g   + 2x supercap 3.00 g = %.2f g"
              % (t, bare, bare + 3.00))
    print("  -> the cell bank is %.0f%% of that total at 0.4 mm"
          % (100 * 3.00 / (a1 * g_per_cm2(0.4) + 3.00)))


if __name__ == "__main__":
    main()
