"""Render a top-down layout figure from MEASURED pcbnew geometry.

Why not kicad-cli pcb render: the census shows U2 (LoRa2021) and U_E28 have no
3D model, and 4 more models are (hide yes). A 3D render silently omits them, so
it shows the two LARGEST parts as empty board. scripts/model_resolution_census.py
exits 1 on this board for exactly that reason.

This draws footprint bounding boxes from the real file instead, so every part is
present by construction. Also draws the board outline, wing-socket cavities, and
marks the largest empty rectangle measured in hub-density-1b.py.
"""
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle
import pcbnew

BOARD = "tracker/hardware/hub_board_v11_stage1.kicad_pcb"
OUT = "/home/c08r4d0r/reports/balloon-next-gen/v11_layout_measured.png"

b = pcbnew.LoadBoard(BOARD)
bb = b.GetBoardEdgesBoundingBox()
X0 = pcbnew.ToMM(bb.GetLeft())
Y0 = pcbnew.ToMM(bb.GetTop())
W = pcbnew.ToMM(bb.GetWidth())
H = pcbnew.ToMM(bb.GetHeight())

# Big parts get a distinct colour; reservations get another.
RESERVE_PREFIX = ("J_W",)
RESERVE_EXTRA = {"J_PROG", "J_HUB_PV", "J_VCC"}

fig, ax = plt.subplots(figsize=(10, 11))
ax.add_patch(Rectangle((0, 0), W, H, fill=False, lw=2.2, ec="black"))

front_n = back_n = 0
tot_f = tot_b = 0.0
for fp in b.GetFootprints():
    f = fp.GetBoundingBox(False, False)
    x = pcbnew.ToMM(f.GetLeft()) - X0
    y = pcbnew.ToMM(f.GetTop()) - Y0
    w = pcbnew.ToMM(f.GetWidth())
    h = pcbnew.ToMM(f.GetHeight())
    ref = fp.GetReference()
    flipped = fp.IsFlipped()
    if flipped:
        back_n += 1
        tot_b += w * h / 100
        fc, ec, ls = "#c9c9c9", "#666666", "--"
    else:
        front_n += 1
        tot_f += w * h / 100
        fc, ec, ls = "#9ecae1", "#08519c", "-"
    if ref.startswith(RESERVE_PREFIX) or ref in RESERVE_EXTRA:
        fc, ec = ("#fdd0a2" if not flipped else "#f6e0c8"), "#a63603"
    # emphasise the big ones
    area = w * h / 100
    if area > 1.0:
        fc, ec = ("#08519c" if not flipped else "#777777"), "black"
    ax.add_patch(Rectangle((x, y), w, h, facecolor=fc, edgecolor=ec,
                           lw=1.0, ls=ls, alpha=0.85))
    if area > 0.40:
        ax.text(x + w / 2, y + h / 2, "%s\n%.1f" % (ref, area),
                ha="center", va="center", fontsize=7.5,
                color="white" if area > 1.0 else "black", weight="bold")

# largest empty rectangle measured by hub-density-1b.py (grid-derived)
ax.add_patch(Rectangle((0, 0), 16.0, 35.0, facecolor="none",
                       edgecolor="#00a000", lw=1.6, ls=":"))
ax.text(8.0, 36.5, "largest empty rect\n16.0 x 35.0 mm = 5.60 cm2",
        ha="center", va="bottom", fontsize=8, color="#006000")

ax.set_xlim(-6, W + 6)
ax.set_ylim(H + 6, -6)          # top-down: y grows downward
ax.set_aspect("equal")
ax.set_xlabel("mm")
ax.set_ylabel("mm")
ax.set_title(
    "hub_board_v11_stage1 — measured footprint geometry (pcbnew)\n"
    "%.1f x %.1f mm = %.2f cm² | front %d parts / back %d | courtyard %.2f cm² (%.0f%% union)"
    % (W, H, W * H / 100, front_n, back_n, tot_f + tot_b,
       53), fontsize=10)
ax.grid(True, lw=0.3, alpha=0.4)
fig.tight_layout()
fig.savefig(OUT, dpi=150)
print("wrote", OUT)
print("front %d / back %d ; front courtyard %.2f / back %.2f cm2"
      % (front_n, back_n, tot_f, tot_b))
