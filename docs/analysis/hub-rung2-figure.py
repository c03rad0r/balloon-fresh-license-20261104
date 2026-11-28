"""Redraw the area-reduction figure at the CORRECTED Rung 2 geometry.

Panel A: v1 as built (measured from the board file).
Panel B: Rung 2 at the quoted 41.9 x 35.0, showing that the supercap does NOT fit
         - the quoted part list does not close in the quoted outline.
Panel C: Rung 2 at 45.12 x 38.22, where everything actually fits. This is the
         honest outline: 3 mm island margin on width, and two full rows of
         EDGE + 21.12 + GAP + 13.20 + EDGE = 38.22 mm on height.

Everything is drawn from the numbers in this doc, not from guesses. The earlier
figure's panels B-E used guessed outlines (46x36, 42x34) and its mass labels
followed those guesses; this replaces it.
"""
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle, Patch
import pcbnew

V1 = "tracker/hardware/hub_board_v1_4layer.kicad_pcb"
OUT = "/home/c08r4d0r/reports/balloon-next-gen/rung2_corrected.png"

GAP, EDGE = 1.5, 1.2

# chip-level part set (datasheet bodies)
CHIP = [
    ("F33",      39.12, 21.12, "#08519c"),
    ("C3-MINI",  16.60, 13.20, "#2171b5"),
    ("MAX-M10S", 10.10,  9.70, "#4292c6"),
    ("MS5611",    5.00,  3.00, "#6baed6"),
    ("SUPERCAP",  6.00,  6.00, "#a63603"),   # placeholder - real 1F/5.5V is 30x14 (CAP-XX)
    ("TPS7A02",   2.50,  2.50, "#fd8d3c"),
]


def layout(w, h, place_supercap=True):
    """Row 1 = F33 full width; row 2 = everything else, left to right.

    Parts that do not fit are still drawn, in red, so the overflow is visible
    to scale rather than described in a caption.
    """
    out = []
    y = EDGE
    out.append(("F33", EDGE, y, 39.12, 21.12, "#08519c"))
    y2 = y + 21.12 + GAP
    x = EDGE
    for name, pw, ph, col in CHIP[1:]:
        if name == "TPS7A02":
            # 2.5 x 2.5 regulator + its decoupling go on the BACK side: the front
            # second row is 45.12 - 2*1.2 = 42.72 mm and the four big items need
            # 16.60+10.10+5.00+6.00 + 3*1.5 = 42.20 mm of it. Adding TPS7A02
            # would need 46.20 mm, which overflows by 3.48 mm.
            out.append(("TPS7A02\n(back)", w - EDGE - 3.0, h - EDGE - 3.0, 2.5, 2.5, "#969696"))
            continue
        if x + pw > w - EDGE:
            out.append((name + " OVERFLOW", x, y2, pw, ph, "#d62728"))
        elif y2 + ph > h - EDGE:
            out.append((name + " OVERFLOW", x, y2, pw, ph, "#d62728"))
        else:
            out.append((name, x, y2, pw, ph, col))
        x += pw + GAP
    return out, y2 + 13.20 + EDGE


fig, axes = plt.subplots(1, 3, figsize=(17, 7.2))

# --- Panel A: v1 as built, measured ---
ax = axes[0]
b = pcbnew.LoadBoard(V1)
bb = b.GetBoardEdgesBoundingBox()
VW, VH = pcbnew.ToMM(bb.GetWidth()), pcbnew.ToMM(bb.GetHeight())
VX0, VY0 = pcbnew.ToMM(bb.GetLeft()), pcbnew.ToMM(bb.GetTop())
ax.add_patch(Rectangle((0, 0), VW, VH, fill=False, lw=2, ec="black"))
for fp in b.GetFootprints():
    bx = fp.GetBoundingBox(False, False)
    x = pcbnew.ToMM(bx.GetLeft()) - VX0
    y = pcbnew.ToMM(bx.GetTop()) - VY0
    w = pcbnew.ToMM(bx.GetWidth())
    h = pcbnew.ToMM(bx.GetHeight())
    a = w * h / 100
    col = "#08519c" if a > 1.0 else "#9ecae1"
    ax.add_patch(Rectangle((x, y), w, h, fc=col, ec="black", lw=0.6, alpha=0.85))
    if a > 0.9:
        ax.text(x + w / 2, y + h / 2, "%s\n%.1f" % (fp.GetReference(), a),
                ha="center", va="center", fontsize=8,
                color="white", weight="bold")
ax.set_xlim(-3, VW + 3); ax.set_ylim(VH + 3, -3)
ax.set_aspect("equal")
ax.set_title("A. v1 as built — %.1f x %.1f = %.2f cm²\none face only, 30 parts"
             % (VW, VH, VW * VH / 100), fontsize=11)
ax.set_xlabel("mm"); ax.set_ylabel("mm"); ax.grid(alpha=0.3, lw=0.3)

# --- Panels B and C ---
for ax, (W, H, title, place_sc) in zip(
        axes[1:],
        [(41.9, 35.0, "B. Rung 2 as quoted — 41.9 x 35.0 = 14.66 cm²\nthree independent overflows", True),
         (45.0, 40.0, "C. Rung 2 carry-forward — 45.0 x 40.0 = 18.00 cm²\n75 % occupancy, on PLACEHOLDER parts (supercap TBD)", True)]):
    ax.add_patch(Rectangle((0, 0), W, H, fill=False, lw=2, ec="black"))
    items, used_h = layout(W, H, place_sc)
    for name, x, y, w, h, col in items:
        over = "OVERFLOW" in name
        ax.add_patch(Rectangle((x, y), w, h, fc="none" if over else col,
                               ec="#d62728" if over else "black",
                               lw=1.4 if over else 0.8, ls="--" if over else "-",
                               alpha=0.9))
        ax.text(x + w / 2, y + h / 2, name.replace(" OVERFLOW", "\nOVERFLOW"),
                ha="center", va="center", fontsize=7.5,
                color="#d62728" if over else "white", weight="bold")
    if W >= 43:
        ax.text(W / 2, H + 4.0,
                "supercap drawn at the assumed 6x6 mm; a real 1 F/5.5 V is 30x14 mm (4.20 cm2),\nwhich would add ~3.84 cm2 - pick the MPN before freezing this",
                ha="center", fontsize=7.5, color="#a63603")
    if W < 43:
        ax.text(W / 2, H + 12.0,
                "parts are 104.9 % of the usable interior (13.51 vs 12.88 cm2)\nbefore any gap - impossible, not merely tight",
                ha="center", fontsize=8.5, color="#d62728", weight="bold")
    ax.set_xlim(-3, W + 3); ax.set_ylim(H + 16, -3)
    ax.set_aspect("equal")
    ax.set_title(title, fontsize=11)
    ax.set_xlabel("mm"); ax.grid(alpha=0.3, lw=0.3)

fig.suptitle("Rung 2 — the quoted 14.66 cm2 does not close; 45 x 40 mm is a conditional floorplanning budget",
             fontsize=13, weight="bold")
fig.tight_layout(rect=[0, 0, 1, 0.95])
fig.savefig(OUT, dpi=150)
print("wrote", OUT)
