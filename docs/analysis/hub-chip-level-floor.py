#!/usr/bin/python3
"""hub-chip-level-floor.py -- corrected minimum outline for the chip-level set.

This SUPERSEDES the "41.9 x 35.0 = 14.66 cm2" figure quoted in the 2026-11-28
area report. Two defects in the earlier packing run are fixed here:

  BUG 1  the packer placed an item that did not fit in ANY row (the first item
         in a row was placed without checking `x + w + EDGE <= W`), so a
         width narrower than (part + 2 x edge) still produced a "fit". That is
         how 40 mm and 38 mm appeared to work with a 39 mm module on board.
         FIX: a width narrower than (max_part_width + 2*EDGE) is rejected.

  BUG 2  stiffener area was the SUM of (part + 2*margin) per part, which both
         double-counted the margin and ignored that adjacent islands merge.
         FIX: rasterised TRUE UNION, clamped to the board.

The consequence of BUG 2 is the real finding of this script, and it is not
about millimetres:

    LoRa2021F33-2G4 island   42.0 x 24.0 = 10.08 cm2
    RP2040-Zero island       26.5 x 21.0 =  5.57 cm2
    -------------------------------------------------
    two parts alone                       15.65 cm2

On a 14.5 cm2 board that is more rigid island than board. **The flex framing
collapses for this part set**: a "flex board with local stiffeners" is a rigid
board with extra steps. Thin rigid FR-4 is lighter, cheaper and simpler.

Run: /usr/bin/python3 docs/analysis/hub-chip-level-floor.py
"""
import itertools
import os

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle

GAP, EDGE, MARGIN = 1.5, 1.2, 1.5

# name, w, h, edge-pinned, cannot-flex
FRONT = [
    ("U2", "LoRa2021F33-2G4", 39.00, 21.00, False, True, "#c0392b"),
    ("U3", "MAX-M10S",        9.70, 10.10, False, True, "#16a085"),
    ("U4", "MS5611-01BA03",   5.00,  3.00, False, True, "#d35400"),
    ("PWR", "power chain",   12.00,  5.00, False, False, "#34495e"),
]
SMAS = [
    ("J1", "SMA-433", 3.25, 7.00, True, True, "#f39c12"),
    ("J2", "SMA-2G4", 3.25, 7.00, True, True, "#e67e22"),
]
BACK = [
    ("U", "ESP32-C3-MINI-1", 13.20, 16.60, False, True, "#2980b9"),
    ("U1", "RP2040-Zero",    23.50, 18.00, False, True, "#8e44ad"),
    ("SC", "3.3F SCC",        7.00,  2.00, False, True, "#7f8c8d"),
    ("PAS", "back passives", 20.00,  4.00, False, False, "#95a5a6"),
]


def variants(p):
    _, _, w, h, edge, _r, _c = p
    if edge or abs(w - h) < 1e-9:
        return [p]
    return [p, (p[0], p[1], h, w, edge, p[5], p[6])]


def min_width(items):
    return max(p[2] for p in items) + 2 * EDGE


def pack(items, width):
    """Shelf-pack. Returns (height, placements) or None if a part cannot fit."""
    if not items:
        return EDGE * 2, []
    ordered = sorted(items, key=lambda p: (-(p[2] * p[3]), -max(p[2], p[3])))
    x = y = EDGE
    row_h = 0.0
    out = []
    for it in ordered:
        _, ref, w, h, edge, rigid, col = it
        if w + 2 * EDGE > width:
            return None                       # FIX for BUG 1
        if x + w + EDGE > width and x > EDGE:
            y += row_h + GAP
            x = EDGE
            row_h = 0.0
        out.append((ref, x, y, w, h, edge, rigid, col))
        x += w + GAP
        row_h = max(row_h, h)
    return y + row_h + EDGE, out


def best(items, width):
    free = [p for p in items if not p[4]]
    pinned = [p for p in items if p[4]]
    combos = list(itertools.product(*[variants(p) for p in free])) if free else [()]
    bestv = None
    for combo in combos:
        r = pack(list(combo) + pinned, width)
        if r is None:
            continue
        h, pl = r
        if bestv is None or h < bestv[0] - 1e-9:
            bestv = (h, pl)
    return bestv


def island_union(placements, W, H, margin=MARGIN, step=0.05):
    cells = set()
    nx, ny = int(W / step), int(H / step)
    for ref, x, y, w, h, edge, rigid, col in placements:
        if not rigid:
            continue
        x0, y0 = max(0.0, x - margin), max(0.0, y - margin)
        x1, y1 = min(W, x + w + margin), min(H, y + h + margin)
        for i in range(max(0, int(x0 / step)), min(nx, int(x1 / step) + 1)):
            for j in range(max(0, int(y0 / step)), min(ny, int(y1 / step) + 1)):
                cx, cy = (i + 0.5) * step, (j + 0.5) * step
                if x0 <= cx <= x1 and y0 <= cy <= y1:
                    cells.add((i, j))
    return len(cells) * step * step / 100.0


def g_per_cm2(t_mm, layers):
    return (t_mm / 10.0) * 1.85 + layers * 0.0035 * 8.96 * 0.55


def main():
    allfront = FRONT + SMAS
    wmin = max(min_width(allfront), min_width(BACK))
    print("minimum width = 39.00 module + 2 x %.1f mm edge = %.2f mm" % (EDGE, wmin))
    print()
    print("  width   front_h  back_h   need_h    area      island_union")
    rows = []
    for W in [40, 41, 41.4, 42, 44, 46, 50]:
        bf, bb = best(allfront, W), best(BACK, W)
        if bf is None or bb is None:
            print("  %5.1f   REJECTED -- a part is wider than the usable width" % W)
            continue
        need = max(bf[0], bb[0])
        area = W * need / 100.0
        un = island_union(bf[1] + bb[1], W, need)
        rows.append((W, need, area, un, bf[1], bb[1]))
        print("  %5.1f   %6.2f  %6.2f   %6.2f  %6.2f cm2   %5.2f cm2 (%.0f%%)"
              % (W, bf[0], bb[0], need, area, un, 100 * un / area))

    # the chosen outline: MINIMUM AREA across the swept widths, not the first one
    W, need, area, un, pf, pb = min(rows, key=lambda r: r[2])
    print()
    print("CHOSEN: %.1f x %.2f mm = %.2f cm2, rigid island union %.2f cm2 (%.0f%% of board)"
          % (W, need, area, un, 100 * un / area))

    print()
    print("  island breakdown, two largest parts (before union):")
    f33 = (39.00 + 2 * MARGIN) * (21.00 + 2 * MARGIN) / 100
    rz = (23.50 + 2 * MARGIN) * (18.00 + 2 * MARGIN) / 100
    print("    LoRa2021F33-2G4  %.2f x %.2f = %5.2f cm2" % (39 + 2 * MARGIN, 21 + 2 * MARGIN, f33))
    print("    RP2040-Zero      %.2f x %.2f = %5.2f cm2" % (23.5 + 2 * MARGIN, 18 + 2 * MARGIN, rz))
    print("    ------------------------------------------------")
    print("    two parts alone                %5.2f cm2  vs board %.2f cm2" % (f33 + rz, area))

    print()
    print("  mass, one model, bare board (no parts, no stiffener glue):")
    for t in (0.4, 0.6, 0.8):
        g = area * g_per_cm2(t, 4)
        print("    rigid FR-4 %.1f mm, 4L   %.2f g" % (t, g))
    flex = area * 0.0975
    print("    0.2 mm polyimide flex    %.2f g  + stiffener (see note)" % flex)
    print("    NOTE: stiffener must cover %.0f%% of the board, so the flex" % (100 * un / area))
    print("          construction is a rigid board with extra process steps.")
    print("          Quote the thin-rigid number, not the flex number.")

    draw(W, need, area, un, pf, pb, f33 + rz)


def draw(W, H, area, union, pf, pb, two_parts):
    fig = plt.figure(figsize=(12.6, 7.2))
    gs = fig.add_gridspec(2, 3, width_ratios=[1, 1, 1.15], hspace=0.3, wspace=0.24)

    def panel(ax, items, title, islands):
        ax.add_patch(Rectangle((0, 0), W, H, fill=False, ec="black", lw=1.8, zorder=6))
        if islands:
            for ref, x, y, w, h, edge, rigid, col in items:
                if rigid:
                    ax.add_patch(Rectangle((max(0, x - MARGIN), max(0, y - MARGIN)),
                                           min(W, w + 2 * MARGIN), min(H, h + 2 * MARGIN),
                                           facecolor="#f5b041", alpha=0.34, ec="#b9770e",
                                           lw=0.8, ls="--", zorder=1))
        for ref, x, y, w, h, edge, rigid, col in items:
            ax.add_patch(Rectangle((x, y), w, h, facecolor=col, alpha=0.72,
                                   ec=col, lw=1.1, zorder=3))
            # a label only goes INSIDE the box if the box is big enough to hold
            # it; otherwise it sits outside on a leader. Two 3.25 x 7.00 SMA
            # boxes at this scale overlap if labelled in place (measured on the
            # first render of this figure).
            if w >= 7.0 and h >= 4.0:
                ax.text(x + w / 2, y + h / 2, ref, ha="center", va="center",
                        fontsize=7.5, fontweight="bold", color="white", zorder=8)
            else:
                lx, ly = x + w + 0.8, y + h / 2
                ax.annotate(ref, xy=(x + w, y + h / 2), xytext=(lx, ly),
                            fontsize=6.2, fontweight="bold", color="#111",
                            va="center", ha="left", zorder=9,
                            arrowprops=dict(arrowstyle="-", lw=0.6, color="#111"))
        ax.set_xlim(-2, W + 2)
        ax.set_ylim(-2, H + 2)
        ax.set_aspect("equal")
        ax.set_title(title, fontsize=9, pad=6)
        ax.set_xlabel("mm", fontsize=7)
        ax.set_ylabel("mm", fontsize=7)
        ax.tick_params(labelsize=6.5)
        ax.grid(True, ls=":", lw=0.3, alpha=0.5, zorder=0)

    panel(fig.add_subplot(gs[0, 0]), pf, "A  front — %.1f x %.1f mm" % (W, H), False)
    panel(fig.add_subplot(gs[0, 1]), pb, "B  back — %.1f x %.1f mm" % (W, H), False)
    ax_c = fig.add_subplot(gs[1, 0])
    panel(ax_c, pf, "C  front rigid islands (dashed)", True)

    ax = fig.add_subplot(gs[:, 2])
    labels = ["v1 as built\n50.2 x 40.2\nFR-4 0.6", "v11 today\n72.1 x 80.1\nFR-4 1.6",
              "chip-level\n%.1f x %.1f\nFR-4 0.4" % (W, H)]
    areas = [20.14, 57.75, area]
    masses = [20.14 * g_per_cm2(0.6, 4), 57.75 * g_per_cm2(1.6, 4),
              area * g_per_cm2(0.4, 4)]
    xs = range(3)
    ax.bar([i - 0.19 for i in xs], areas, width=0.36, color="#2980b9", label="board area (cm²)")
    ax.bar([i + 0.19 for i in xs], masses, width=0.36, color="#c0392b", label="bare board (g)")
    for i, (a, m) in enumerate(zip(areas, masses)):
        ax.text(i - 0.19, a + 1.0, "%.1f" % a, ha="center", fontsize=7)
        ax.text(i + 0.19, m + 1.0, "%.1f" % m, ha="center", fontsize=7)
    ax.set_xticks(list(xs))
    ax.set_xticklabels(labels, fontsize=6.8)
    ax.set_ylabel("cm²   /   g", fontsize=8)
    ax.set_ylim(0, max(max(areas), max(masses)) * 1.18)   # both series must fit
    ax.set_title("D  area and bare-board mass, one model", fontsize=9, pad=6)
    ax.legend(fontsize=7, loc="upper left", frameon=False)
    ax.tick_params(labelsize=7)
    ax.grid(True, axis="y", ls=":", lw=0.3, alpha=0.5)

    fig.suptitle("Chip-level floor: %.1f x %.1f mm = %.2f cm² — rigid islands cover %.0f%% of it"
                 % (W, H, area, 100 * union / area), fontsize=10.5, y=0.98)
    fig.text(0.5, 0.015,
             "F33 island + RP2040 island alone = %.2f cm², more than the board. "
             "The flex construction is therefore a rigid board; quote thin rigid FR-4.  "
             "Concept placement, not routed, not gate-signed." % two_parts,
             ha="center", fontsize=6.6, color="#555")

    out = os.path.join(os.path.dirname(os.path.abspath(__file__)), "hub-chip-level-floor.png")
    fig.savefig(out, dpi=200, bbox_inches="tight", facecolor="white")
    print("\nrender ->", out)


if __name__ == "__main__":
    main()
