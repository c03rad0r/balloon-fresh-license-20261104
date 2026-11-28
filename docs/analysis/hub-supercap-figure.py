"""Supercap: the footprint/part mismatch, and why upright is not a choice.

Panel A: top view of the committed D10/P5.0 land vs the D8/P3.2 part overlaid -
         the leads do not reach the holes.
Panel B: side view - a radial THT cell is upright by construction; its 20 mm
         length is vertical. The "flat" option the operative outline assumed does
         not exist for a 3.3 F part.
Panel C: the settled outline, height 37.69 mm.
"""
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle, Circle

OUT = "/home/c08r4d0r/reports/balloon-next-gen/supercap_settled.png"

FP_P, FP_D = 5.00, 10.81      # committed footprint pitch / bbox
PT_P, PT_D, PT_L = 3.20, 8.00, 20.0   # datasheet SCCR20B335SRB

fig = plt.figure(figsize=(17, 6.4))
gs = fig.add_gridspec(1, 3, width_ratios=[1.0, 1.0, 1.25])

# ---------------- A: top view mismatch -------------------------------
ax = fig.add_axes([0.04, 0.12, 0.24, 0.72])
cx = 0.0
# footprint body outline (D10.81)
ax.add_patch(Rectangle((cx - FP_D / 2, -FP_D / 2), FP_D, FP_D,
                       fc="#dbe9f6", ec="#08519c", lw=1.6, ls="--"))
# part body (D8)
ax.add_patch(Circle((cx, 0), PT_D / 2, fc="#08519c", ec="black", lw=1.2, alpha=0.85))
# footprint holes at +/- 2.5 mm
for sx in (-1, 1):
    ax.add_patch(Circle((cx + sx * FP_P / 2, 0), 0.5, fc="white",
                        ec="#08519c", lw=1.6))
# part leads at +/- 1.6 mm
for sx in (-1, 1):
    ax.plot([cx + sx * PT_P / 2], [0], marker="o", ms=7, mfc="#d62728",
            mec="black", mew=0.8, ls="none")
ax.annotate("", xy=(cx - FP_P / 2, -5.6), xytext=(cx + FP_P / 2, -5.6),
            arrowprops=dict(arrowstyle="<->", color="#08519c", lw=1.4))
ax.text(cx, -6.4, "footprint pitch 5.00 mm", ha="center", fontsize=8.5,
        color="#08519c")
ax.annotate("", xy=(cx - PT_P / 2, -3.6), xytext=(cx + PT_P / 2, -3.6),
            arrowprops=dict(arrowstyle="<->", color="#d62728", lw=1.4))
ax.text(cx, -3.0, "part pitch 3.20 mm", ha="center", fontsize=8.5, color="#d62728")
ax.text(0, 7.6, "leads (red) do NOT reach\nthe holes (blue)", ha="center",
        fontsize=9, color="#d62728", weight="bold")
ax.set_xlim(-8, 8); ax.set_ylim(-8.5, 9.5)
ax.set_aspect("equal"); ax.axis("off")
ax.set_title("A. Committed land vs the specified part\n"
             "CP_Radial_D10.0mm_P5.00mm  ≠  SCCR20B335SRB (D8, P3.2)",
             fontsize=10)

# ---------------- B: side view, upright ------------------------------
ax = fig.add_axes([0.31, 0.12, 0.24, 0.72])
# board
ax.add_patch(Rectangle((-6, 0), 12, 0.8, fc="#2ca02c", ec="black", lw=0.8))
# upright cell: body above the board, 20 mm long
ax.add_patch(Rectangle((-PT_D / 2, 0.8), PT_D, PT_L,
                       fc="#08519c", ec="black", lw=1.2, alpha=0.85))
ax.text(0, 0.8 + PT_L / 2, "3.3 F cell\nD8 × L20\nupright", ha="center",
        va="center", color="white", fontsize=8.5, weight="bold")
# leads down through the board
for sx in (-1, 1):
    ax.plot([sx * PT_P / 2, sx * PT_P / 2], [-1.2, 0.8], color="#d62728", lw=2.0)
ax.annotate("", xy=(-5.4, 0.8), xytext=(-5.4, PT_L + 0.8),
            arrowprops=dict(arrowstyle="<->", color="#d62728", lw=1.5))
ax.text(-6.6, (PT_L + 0.8) / 2, "20 mm\nVERTICAL", rotation=90, va="center",
        ha="center", fontsize=9, color="#d62728", weight="bold")
ax.text(0, -2.6, "board", ha="center", fontsize=8, color="#2ca02c")
ax.text(0, PT_L + 3.2, "upright is the only format:\nSCC has no horizontal part ≤ 10 F",
        ha="center", fontsize=9, color="#333333", weight="bold")
ax.set_xlim(-9, 9); ax.set_ylim(-4, PT_L + 6.5)
ax.set_aspect("equal"); ax.axis("off")
ax.set_title("B. Radial THT ⇒ body perpendicular to the board\n"
             "the 'flat 8 × 20' footprint does not exist", fontsize=10)

# ---------------- C: settled outline --------------------------------
ax = fig.add_axes([0.60, 0.12, 0.37, 0.72])
W, H = 42.05, 37.69
EDGE, GAP = 1.2, 1.5
F33_H, ROW = 21.69, 12.10
ax.add_patch(Rectangle((0, 0), W, H, fill=False, lw=2.2, ec="black"))
# F33
ax.add_patch(Rectangle((EDGE, EDGE), W - 2 * EDGE, F33_H,
                       fc="#08519c", ec="black", lw=0.8))
ax.text(W / 2, EDGE + F33_H / 2, "F33 envelope  39.65 × 21.69",
        ha="center", va="center", color="white", fontsize=9, weight="bold")
# sensor/power row with upright caps inside it
ry = EDGE + F33_H + GAP
ax.add_patch(Rectangle((EDGE, ry), W - 2 * EDGE, ROW,
                       fc="#e8e8e8", ec="#666666", lw=0.8, ls="--"))
ax.text(W - EDGE - 1.5, ry + ROW - 1.6, "sensor / power row  12.10",
        ha="right", va="top", fontsize=8.5, color="#333333")
# the two upright caps drawn as D8 discs sitting in that row
for i, cx in enumerate((EDGE + 5.0, EDGE + 5.0 + 8.6)):
    ax.add_patch(Circle((cx, ry + ROW / 2), 4.0, fc="#a63603", ec="black",
                        lw=1.0, alpha=0.8))
    ax.text(cx, ry + ROW / 2, "cap", ha="center", va="center", color="white",
            fontsize=7.5, weight="bold")
ax.annotate("", xy=(W + 1.4, 0), xytext=(W + 1.4, H),
            arrowprops=dict(arrowstyle="<->", color="#d62728", lw=1.5))
ax.text(W + 2.2, H / 2, "37.69 mm", rotation=90, va="center", fontsize=9,
        color="#d62728", weight="bold")
ax.annotate("", xy=(0, -1.8), xytext=(W, -1.8),
            arrowprops=dict(arrowstyle="<->", color="#d62728", lw=1.5))
ax.text(W / 2, -3.0, "42.05 mm", ha="center", fontsize=9, color="#d62728",
        weight="bold")
ax.text(W / 2, H + 2.0, "42.05 × 37.69 = 15.85 cm²",
        ha="center", fontsize=11, weight="bold", color="#333333")
ax.set_xlim(-3, W + 7); ax.set_ylim(H + 5, -5)
ax.set_aspect("equal")
ax.set_title("C. Settled outline — caps sit INSIDE the sensor row,\n"
             "so they add height (Z) but no in-plane area", fontsize=10)
ax.set_xlabel("mm"); ax.set_ylabel("mm"); ax.grid(alpha=0.25, lw=0.3)

fig.suptitle("Supercap land pattern, orientation, and the settled outline",
             fontsize=13, weight="bold", y=0.99)
fig.savefig(OUT, dpi=150, bbox_inches="tight")
print("wrote", OUT)
