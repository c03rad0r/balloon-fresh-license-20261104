"""RF keep-out figure, v2 - drawn so the geometry is actually visible.

v1 failed: at true scale a 0.88 mm gap in a 41.4 mm board is ~2 % of the width,
so it rendered as a hairline and the vision review could not see either gap or
corridor. This version:
  * panels A/B use a ZOOMED strip showing only the left edge region, so the
    clearance difference is legible, plus a full-board inset for context
  * panel C draws the corridor filled and labels it with a leader
"""
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle

OUT = "/home/c08r4d0r/reports/balloon-next-gen/rf_keepout.png"

MOD_W, MOD_H = 39.65, 22.30
EDGE = 1.2
BH = 34.60

fig = plt.figure(figsize=(18, 7.4))
gs = fig.add_gridspec(2, 3, height_ratios=[1.0, 1.0], hspace=0.42)


def board_panel(ax, W, title, ok):
    """Full board, module, and a hatched edge-clearance band on BOTH sides."""
    ax.add_patch(Rectangle((0, 0), W, BH, fill=False, lw=2.0, ec="black"))
    x = (W - MOD_W) / 2
    ax.add_patch(Rectangle((x, EDGE), MOD_W, MOD_H, fc="#08519c", ec="black", lw=0.7))
    ax.text(W / 2, EDGE + MOD_H / 2, "F33 envelope\n39.65 × 22.30",
            ha="center", va="center", color="white", fontsize=8.5, weight="bold")
    # clearance bands, both sides, coloured
    col = "#2ca02c" if ok else "#d62728"
    ax.add_patch(Rectangle((0, EDGE), x, MOD_H, fc=col, alpha=0.55, ec="none"))
    ax.add_patch(Rectangle((W - x, EDGE), x, MOD_H, fc=col, alpha=0.55, ec="none"))
    ax.set_aspect("equal")
    ax.set_xlim(-1.5, W + 1.5)
    ax.set_ylim(BH + 3, -2)
    ax.set_title(title, fontsize=10.5)
    ax.set_xlabel("mm"); ax.set_ylabel("mm")
    ax.grid(alpha=0.25, lw=0.3)


def zoom_panel(ax, W, title, ok):
    """Zoom on the LEFT edge only: module start + clearance band, true scale."""
    x = (W - MOD_W) / 2
    col = "#2ca02c" if ok else "#d62728"
    ax.add_patch(Rectangle((0, 0), x + 2.5, MOD_H, fc=col, alpha=0.45, ec="none"))
    ax.add_patch(Rectangle((x, 0), MOD_W, MOD_H, fc="#08519c", ec="black", lw=0.7))
    ax.plot([0, 0], [0, MOD_H], color="black", lw=2.6)   # board edge
    # dimension arrow for the gap
    ax.annotate("", xy=(0, MOD_H + 1.0), xytext=(x, MOD_H + 1.0),
                arrowprops=dict(arrowstyle="<->", color=col, lw=2.0))
    ax.text(x / 2, MOD_H - 1.2, "%.2f mm" % x, ha="center", va="top",
            fontsize=12, color="white", weight="bold",
            bbox=dict(boxstyle="round,pad=0.22", fc=col, ec="none"))
    ax.set_xlim(-1.0, x + 3.0)
    ax.set_ylim(MOD_H + 2.2, -1.0)
    ax.set_aspect("equal")
    ax.set_title(title, fontsize=9, color=col)
    ax.set_xlabel("mm (zoomed to the edge)")
    ax.grid(alpha=0.3, lw=0.4)


# ---- row 0: full boards ----
ax_a = fig.add_subplot(gs[0, 0])
board_panel(ax_a, 41.40, "A. 41.4 mm as quoted — clearance 0.88 mm", False)
ax_b = fig.add_subplot(gs[0, 1])
board_panel(ax_b, 42.05, "B. 42.05 mm corrected — clearance 1.20 mm", True)

# ---- row 1: zoomed edges ----
ax_az = fig.add_subplot(gs[1, 0])
zoom_panel(ax_az, 41.40, "zoom: 0.88 mm — BELOW the 1.2 mm rule", False)
ax_bz = fig.add_subplot(gs[1, 1])
zoom_panel(ax_bz, 42.05, "zoom: 1.20 mm — rule honoured", True)

# ---- panel C: the corridor, filled and labelled ----
ax_c = fig.add_subplot(gs[:, 2])
W = 42.05
DEPTH = 6.0
ax_c.add_patch(Rectangle((0, 0), W, BH, fill=False, lw=2.0, ec="black"))
x = (W - MOD_W) / 2
ax_c.add_patch(Rectangle((x, EDGE), MOD_W, MOD_H, fc="#08519c", ec="black", lw=0.7))
ax_c.text(x + MOD_W / 2 - 1.0, EDGE + MOD_H / 2,
          "F33\n34 mm is digital/power\n(no RF restriction)",
          ha="center", va="center", color="white", fontsize=8.5, weight="bold")
# the corridor: at the module's RIGHT end, full board height
ax_c.add_patch(Rectangle((W - DEPTH, 0), DEPTH, BH, fc="#d62728", alpha=0.45,
                         ec="#a00000", lw=1.4, ls="--"))
ax_c.annotate("RF keep-out corridor 6 mm\n2.08 cm² = 14 % of the board",
              xy=(W - DEPTH / 2, BH * 0.42),
              xytext=(W * 0.40, BH - 2.5), fontsize=9, color="#a00000",
              weight="bold", ha="center",
              arrowprops=dict(arrowstyle="->", color="#a00000", lw=1.6))
ax_c.annotate("ANT pads 9 / 10\nadjacent, 3.93 mm apart",
              xy=(W - DEPTH - 1.0, EDGE + MOD_H - 1.0),
              xytext=(W * 0.22, BH + 2.5), fontsize=8.5, color="#333333",
              ha="center",
              arrowprops=dict(arrowstyle="->", color="#333333", lw=1.2))
ax_c.text(W * 0.36, 3.0, "back face still\n86 % usable", fontsize=9.5,
          ha="center", color="#2ca02c", weight="bold")
ax_c.set_aspect("equal")
ax_c.set_xlim(-2, W + 2)
ax_c.set_ylim(BH + 5, -2)
ax_c.set_title("C. Keep-out is a corridor at ONE end,\nnot a blanket over the face",
               fontsize=10.5)
ax_c.set_xlabel("mm"); ax_c.set_ylabel("mm")
ax_c.grid(alpha=0.25, lw=0.3)

fig.suptitle("RF keep-out measured — a 6 mm corridor, not a blanket; but 41.4 mm "
             "breaks its own 1.2 mm edge rule", fontsize=13, weight="bold")
fig.savefig(OUT, dpi=150, bbox_inches="tight")
print("wrote", OUT)
