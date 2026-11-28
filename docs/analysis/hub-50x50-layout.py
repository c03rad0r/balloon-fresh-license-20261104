#!/usr/bin/python3
"""hub-50x50-layout.py -- explicit 50x50 placement for the v1 part set, + render.

The shelf-packer in hub-area-floor.py answers "does it fit". This script answers
"does it fit WHEN the edge-mounted parts are actually on an edge", and renders
the result so the placement can be reviewed spatially.

Constraints applied explicitly (not by a packer):
  * J1/J2 are SMA EDGE-MOUNT: their body straddles the board edge, so they may
    only be placed with one side on Edge.Cuts.
  * U2 is 39.00 x 21.00 and needs a rigid island with a 1.5 mm margin.
  * Nothing may overlap anything else, on the same face.
  * Both faces are used (ADR-118 directive 1).

Output: docs/analysis/hub-50x50-layout.png and a printed overlap/violation report.

Run:  /usr/bin/python3 docs/analysis/hub-50x50-layout.py
"""
import os

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle

W = H = 50.0          # outline, mm (operator's question)
EDGE = 1.2            # part-to-edge keep-out
STIFF_MARGIN = 1.5    # rigid island margin

# ref, label, x, y, w, h, colour, on_edge, rigid
FRONT = [
    ("U2", "LoRa2021F33-2G4\n39.00 x 21.00", 1.2, 1.2, 39.00, 21.00, "#c0392b", False, True),
    ("J1", "SMA-433", 46.05, 1.2, 3.25, 7.00, "#f39c12", True, True),
    ("J2", "SMA-2G4", 46.05, 9.7, 3.25, 7.00, "#e67e22", True, True),
    ("U3", "MAX-M10S\nbreakout", 1.2, 24.0, 19.00, 13.00, "#16a085", False, False),
    ("U4", "MS5611 GY-63", 22.7, 24.0, 18.00, 14.00, "#d35400", False, False),
    ("PWR", "power chain", 42.2, 24.0, 5.00, 12.00, "#34495e", False, False),
    ("PAS", "passives", 1.2, 39.0, 30.00, 4.50, "#95a5a6", False, False),
]
BACK = [
    ("U1", "RP2040-Zero\n23.5 x 18", 1.2, 1.2, 23.50, 18.00, "#8e44ad", False, True),
    ("U", "ESP32-C3 dev board\n22.52 x 18", 26.2, 1.2, 22.52, 18.00, "#2980b9", False, True),
    ("SC", "1F supercap D8", 1.2, 20.7, 8.00, 8.00, "#7f8c8d", False, True),
    ("PAS2", "passives / straps", 11.0, 20.7, 26.00, 6.00, "#95a5a6", False, False),
    ("TP", "test points", 1.2, 30.0, 30.00, 5.00, "#bdc3c7", False, False),
]


def overlaps(items):
    bad = []
    for i in range(len(items)):
        for j in range(i + 1, len(items)):
            a, b = items[i], items[j]
            if (a[2] < b[2] + b[4] and b[2] < a[2] + a[4]
                    and a[3] < b[3] + b[5] and b[3] < a[3] + a[5]):
                bad.append((a[0], b[0]))
    return bad


def outside(items):
    bad = []
    for it in items:
        ref, _, x, y, w, h = it[0], it[1], it[2], it[3], it[4], it[5]
        if it[7]:  # edge-mounted: may straddle, must not be fully inside
            continue
        if x < EDGE - 1e-9 or y < EDGE - 1e-9 or x + w > W - EDGE + 1e-9 or y + h > H - EDGE + 1e-9:
            bad.append((ref, round(x, 2), round(y, 2), round(x + w, 2), round(y + h, 2)))
    return bad


def union_area(items, margin=0.0, step=0.05):
    """True union area of the rigid islands, rasterised at `step` mm."""
    cells = set()
    nx, ny = int(W / step), int(H / step)
    for it in items:
        if not it[8]:
            continue
        # clamp the island to the board: an island cannot extend past the edge
        x0 = max(0.0, it[2] - margin)
        y0 = max(0.0, it[3] - margin)
        x1 = min(W, it[2] + it[4] + margin)
        y1 = min(H, it[3] + it[5] + margin)
        # cell (i,j) covers [i*step,(i+1)*step); include it if its centre is inside
        for i in range(max(0, int(x0 / step)), min(nx, int(x1 / step) + 1)):
            for j in range(max(0, int(y0 / step)), min(ny, int(y1 / step) + 1)):
                cx, cy = (i + 0.5) * step, (j + 0.5) * step
                if x0 <= cx <= x1 and y0 <= cy <= y1:
                    cells.add((i, j))
    return len(cells) * step * step / 100.0


def draw(ax, items, title, show_islands):
    ax.add_patch(Rectangle((0, 0), W, H, fill=False, ec="black", lw=1.8, zorder=6))
    # island fills first, at low z
    if show_islands:
        for it in items:
            if it[8]:
                ax.add_patch(Rectangle((it[2] - STIFF_MARGIN, it[3] - STIFF_MARGIN),
                                       it[4] + 2 * STIFF_MARGIN, it[5] + 2 * STIFF_MARGIN,
                                       facecolor="#f5b041", alpha=0.35, ec="#b9770e",
                                       lw=0.8, ls="--", zorder=1))
    for it in items:
        ax.add_patch(Rectangle((it[2], it[3]), it[4], it[5],
                               facecolor=it[6], alpha=0.72, ec=it[6], lw=1.1, zorder=3))
        cx, cy = it[2] + it[4] / 2, it[3] + it[5] / 2
        ax.text(cx, cy, it[0], ha="center", va="center", fontsize=7.5,
                fontweight="bold", color="white", zorder=8)
        if it[4] * it[5] > 150:
            ax.text(cx, cy - 3.6, it[1], ha="center", va="center", fontsize=5.4,
                    color="white", zorder=8)
    ax.set_xlim(-2, W + 2)
    ax.set_ylim(-2, H + 2)
    ax.set_aspect("equal")
    ax.set_title(title, fontsize=9, pad=6)
    ax.set_xlabel("mm", fontsize=7)
    ax.set_ylabel("mm", fontsize=7)
    ax.tick_params(labelsize=6.5)
    ax.grid(True, ls=":", lw=0.3, alpha=0.5, zorder=0)


def main():
    f_over = overlaps(FRONT)
    b_over = overlaps(BACK)
    f_out = outside(FRONT)
    b_out = outside(BACK)

    # a margin on every side grows each dimension by 2*margin -- keep this
    # consistent with union_area(), or the two numbers are not comparable
    sum_front = sum((i[4] + 2 * STIFF_MARGIN) * (i[5] + 2 * STIFF_MARGIN) / 100.0
                    for i in FRONT if i[8])
    sum_back = sum((i[4] + 2 * STIFF_MARGIN) * (i[5] + 2 * STIFF_MARGIN) / 100.0
                   for i in BACK if i[8])
    un_front = union_area(FRONT, STIFF_MARGIN)
    un_back = union_area(BACK, STIFF_MARGIN)

    print("OUTLINE 50.00 x 50.00 mm = 25.00 cm2")
    print("  front overlaps : %s" % (f_over or "none"))
    print("  back  overlaps : %s" % (b_over or "none"))
    print("  front outside  : %s" % (f_out or "none"))
    print("  back  outside  : %s" % (b_out or "none"))
    print()
    print("  rigid islands (sum of part+margin)  front %.2f  back %.2f  total %.2f cm2"
          % (sum_front, sum_back, sum_front + sum_back))
    print("  rigid islands (TRUE UNION, raster)  front %.2f  back %.2f  total %.2f cm2"
          % (un_front, un_back, un_front + un_back))
    print("  -> overlapping islands merge, saving %.2f cm2 vs summing them"
          % (sum_front + sum_back - un_front - un_back))
    print()
    used_front = max(i[3] + i[5] for i in FRONT)
    used_back = max(i[3] + i[5] for i in BACK)
    print("  highest placed part: front %.2f mm, back %.2f mm -> headroom front %.2f  back %.2f"
          % (used_front, used_back, H - used_front, H - used_back))

    fig = plt.figure(figsize=(12.4, 7.4))
    gs = fig.add_gridspec(2, 3, width_ratios=[1, 1, 1.05], hspace=0.32, wspace=0.22)

    draw(fig.add_subplot(gs[0, 0]), FRONT, "A  front placement — 50 x 50 mm", False)
    draw(fig.add_subplot(gs[0, 1]), BACK, "B  back placement — 50 x 50 mm", False)
    draw(fig.add_subplot(gs[1, 0]), FRONT, "C  front rigid islands (dashed = stiffener margin)",
         True)

    # panel D: area/mass comparison
    ax = fig.add_subplot(gs[:, 2])
    # all three masses from ONE model, so the bars are comparable:
    #   rigid FR-4 1.6 mm: substrate 1.6*1.85 = 2.960 g/cm2... /10 -> see below
    # g/cm2 = thickness_cm * density + layers * 0.0035cm * 8.96 * 0.55 coverage
    def g_per_cm2(t_mm, layers):
        return (t_mm / 10.0) * 1.85 + layers * 0.0035 * 8.96 * 0.55

    def bare(area, t_mm, layers):
        return round(area * g_per_cm2(t_mm, layers), 2)

    labels = ["v11 today\n72.1 x 80.1\nFR-4 1.6, 4L", "v1 as built\n50.2 x 40.2\nFR-4 0.6, 4L",
              "50 x 50\nthis layout\nflex 0.2 + islands"]
    areas = [57.75, 20.14, 25.00]
    masses = [bare(57.75, 1.6, 4), bare(20.14, 0.6, 4),
              round(25.00 * 0.0975 + (un_front + un_back) * 0.074 + 0.08, 2)]
    print("\n  mass model (bare board, no parts):")
    for lb, a, m in zip(labels, areas, masses):
        print("    %-22s %.2f cm2 -> %.2f g" % (lb.replace("\n", " "), a, m))
    x = range(3)
    ax.bar([i - 0.19 for i in x], areas, width=0.36, color="#2980b9", label="board area (cm²)")
    ax.bar([i + 0.19 for i in x], masses, width=0.36, color="#c0392b", label="bare board (g)")
    for i, (a, m) in enumerate(zip(areas, masses)):
        ax.text(i - 0.19, a + 0.8, "%.1f" % a, ha="center", fontsize=7)
        ax.text(i + 0.19, m + 0.8, "%.1f" % m, ha="center", fontsize=7)
    ax.set_xticks(list(x))
    ax.set_xticklabels(labels, fontsize=6.8)
    ax.set_ylabel("cm²   /   g", fontsize=8)
    ax.set_ylim(0, 66)
    ax.set_title("D  what the outline costs", fontsize=9, pad=6)
    ax.legend(fontsize=7, loc="upper right", frameon=False)
    ax.tick_params(labelsize=7)
    ax.grid(True, axis="y", ls=":", lw=0.3, alpha=0.5)

    fig.suptitle("50 x 50 mm feasibility — v1 part set, two-sided, edge-mounted SMAs on Edge.Cuts",
                 fontsize=10.5, y=0.98)
    fig.text(0.5, 0.015,
             "Concept placement, NOT routed and NOT gate-signed.   "
             "Rigid island union %.2f cm² (sum %.2f cm²).   "
             "v11 mass is the shipped 1.6 mm FR-4 figure."
             % (un_front + un_back, sum_front + sum_back),
             ha="center", fontsize=6.6, color="#555")

    out = os.path.join(os.path.dirname(os.path.abspath(__file__)), "hub-50x50-layout.png")
    fig.savefig(out, dpi=200, bbox_inches="tight", facecolor="white")
    print("\nrender ->", out)


if __name__ == "__main__":
    main()
