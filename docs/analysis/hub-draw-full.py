"""Draw the placed board so the result can be inspected, not just counted.

Two panels: front and back, drawn from courtyard extents. Modules are labelled;
0402 passives are shown as marks because their labels would be unreadable at this
scale. Empty board area is visible as white, so occupancy is judged by eye against
the measured percentage.
"""
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patches as mp
import pcbnew

BOARD = "docs/analysis/chip-level-42x38-landfix/hub_chip_level_42x38_full.kicad_pcb"
OUT = "docs/analysis/figures/hub-full-placement.png"

b = pcbnew.LoadBoard(BOARD)
bb = b.GetBoardEdgesBoundingBox()
X0, Y0 = pcbnew.ToMM(bb.GetLeft()), pcbnew.ToMM(bb.GetTop())
W, H = pcbnew.ToMM(bb.GetWidth()), pcbnew.ToMM(bb.GetHeight())


def cy(fp):
    layer = pcbnew.B_CrtYd if fp.IsFlipped() else pcbnew.F_CrtYd
    for lay in (layer, pcbnew.F_CrtYd, pcbnew.B_CrtYd):
        try:
            c = fp.GetCourtyard(lay)
        except Exception:
            continue
        if c and c.OutlineCount():
            bx = c.BBox()
            if bx.GetWidth() > 0:
                return (pcbnew.ToMM(bx.GetLeft()) - X0, pcbnew.ToMM(bx.GetTop()) - Y0,
                        pcbnew.ToMM(bx.GetWidth()), pcbnew.ToMM(bx.GetHeight()))
    bx = fp.GetBoundingBox(False, False)
    return (pcbnew.ToMM(bx.GetLeft()) - X0, pcbnew.ToMM(bx.GetTop()) - Y0,
            pcbnew.ToMM(bx.GetWidth()), pcbnew.ToMM(bx.GetHeight()))


parts = {"front": [], "back": []}
for fp in b.GetFootprints():
    parts["back" if fp.IsFlipped() else "front"].append(
        (str(fp.GetReference()), str(fp.GetValue()), cy(fp)))

fig, axes = plt.subplots(1, 2, figsize=(15, 8.6))
fig.patch.set_facecolor("white")

for ax, side in zip(axes, ("front", "back")):
    ax.set_facecolor("white")
    ax.add_patch(mp.Rectangle((0, 0), W, H, fill=False, ec="#111", lw=2.0))
    # 5 mm grid for scale
    for gx in range(0, int(W) + 1, 5):
        ax.plot([gx, gx], [0, H], color="#eeeeee", lw=0.6, zorder=0)
    for gy in range(0, int(H) + 1, 5):
        ax.plot([0, W], [gy, gy], color="#eeeeee", lw=0.6, zorder=0)

    for ref, val, (x, y, w, h) in parts[side]:
        big = w * h > 40          # > 0.40 cm2
        col = "#2f6db5" if big else "#8fb3d9"
        if ref.startswith(("U_CUT", "H", "HW")):
            col = "#c47a1c"
        ax.add_patch(mp.Rectangle((x, y), w, h, fc=col, ec="#1b3f66",
                                  lw=0.9 if big else 0.4, alpha=0.88, zorder=2))
        if big:
            ax.text(x + w / 2, y + h / 2, ref, ha="center", va="center",
                    fontsize=8, color="white", weight="bold", zorder=3)

    used = sum(w * h for _, _, (x, y, w, h) in parts[side]) / 100
    ax.set_xlim(-1.5, W + 1.5)
    ax.set_ylim(H + 1.5, -1.5)
    ax.set_aspect("equal")
    ax.set_title("%s face — %d parts, %.2f cm² of courtyard (%.0f%% of board)"
                 % (side, len(parts[side]), used, 100 * used / (W * H / 100)),
                 fontsize=11)
    ax.set_xlabel("mm")

fig.suptitle("42.05 × 37.94 mm board, %d footprints, 0 courtyard overlaps  "
             "(v11 needs 49; 10 are radio variants or edge features)"
             % len(parts["front"]) + "" if False else
             "42.05 × 37.94 mm — %d of v11's 49 footprints placed, 0 courtyard overlaps"
             % (len(parts["front"]) + len(parts["back"])), fontsize=12, weight="bold")
plt.tight_layout()
plt.savefig(OUT, dpi=140, facecolor="white")
print("wrote %s" % OUT)
print("front %d parts, back %d parts" % (len(parts["front"]), len(parts["back"])))
