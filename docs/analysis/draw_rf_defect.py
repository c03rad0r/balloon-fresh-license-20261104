"""Draw the v11 radio area, marking every antenna pad that has no net.

WHY AN IMAGE
    The defect is "these pads lead nowhere". That is a statement about absence, and absence is
    exactly what a netlist print-out shows badly. A drawing makes it visible.

LAYOUT RULES (learned from the first attempt, which vision review rejected as unreadable)
    1. Each module gets its ANT pads labelled ONCE, as a single grouped annotation placed
       ABOVE the module, never as one callout per pad -- two pads 0.4 mm apart produced
       "NO NETNO NET" printed on top of itself.
    2. The view is cropped to the module band, not the whole board. Half an empty page is
       not neutral, it makes the detail too small to read.
    3. The legend must not mention a colour that does not appear. The first version claimed
       "green = connected onward" with zero green pixels in the image.
"""
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle
import pcbnew

BOARD = "tracker/hardware/hub_board_v11_stage1.kicad_pcb"
OUT = "docs/analysis/figures/v11-rf-port-defect.png"

# ADR-034: LoRa2021 antenna ports. E28 is deliberately absent -- its RF pin is not recorded
# anywhere in this repo, and drawing a guess would be worse than drawing nothing.
ANT_PINS = {"LoRa2021F33_2G4": ("9", "10"), "LoRa2021_Castellated": ("9", "10")}

b = pcbnew.LoadBoard(BOARD)

members = {}
for f in b.GetFootprints():
    for p in f.Pads():
        if p.GetNetCode() > 0:
            members.setdefault(p.GetNetCode(), set()).add(
                (str(f.GetReference()), str(p.GetNumber())))

fig, ax = plt.subplots(figsize=(15, 7.2), facecolor="#0d1117")
ax.set_facecolor("#0d1117")

rows = []
for f in b.GetFootprints():
    fpid = str(f.GetFPID().GetLibItemName())
    if fpid not in ANT_PINS:
        continue
    ref = str(f.GetReference())
    bb = f.GetBoundingBox(False, False)
    fx, fy = pcbnew.ToMM(bb.GetX()), pcbnew.ToMM(bb.GetY())
    fw, fh = pcbnew.ToMM(bb.GetWidth()), pcbnew.ToMM(bb.GetHeight())

    bad, good = [], []
    for p in f.Pads():
        num = str(p.GetNumber())
        px, py = pcbnew.ToMM(p.GetPosition().x), pcbnew.ToMM(p.GetPosition().y)
        if num in ANT_PINS[fpid]:
            nc = p.GetNetCode()
            (good if (nc > 0 and len(members.get(nc, ())) >= 2) else bad).append((num, px, py))
        else:
            ax.plot(px, py, ".", ms=2.0, color="#30363d")
    rows.append((ref, fpid, fx, fy, fw, fh, bad, good))

# lay the modules out left to right with generous spacing, ignoring true coordinates: the
# point of this figure is WHICH pads are dead, not where the modules sit on the board.
y = 0.0
PITCH = 12.0
for i, (ref, fpid, fx, fy, fw, fh, bad, good) in enumerate(rows):
    ox = i * PITCH
    ax.add_patch(Rectangle((ox, 0), 9.0, 5.6, fill=True, fc="#161b22",
                           ec="#8b949e", lw=1.6, alpha=0.95))
    short = fpid.replace("LoRa2021", "LoRa2021 ").replace("_", " ").strip()
    ax.text(ox + 4.5, 6.4, "%s\n%s" % (ref, short), color="#c9d1d9",
            ha="center", va="bottom", fontsize=10, family="monospace", linespacing=1.4)

    # pad dots, schematic arrangement (not true geometry)
    for j, (num, px, py) in enumerate(bad):
        cx = ox + 1.8 + j * 2.6
        ax.plot(cx, 2.4, "o", ms=13, mfc="none", mec="#f85149", mew=2.0)
        ax.plot(cx, 2.4, "o", ms=4.5, mfc="#f85149", mec="none")
        ax.text(cx, 1.35, "pad %s" % num, color="#f85149", ha="center",
                fontsize=8.5, family="monospace")
    for j, (num, px, py) in enumerate(good):
        cx = ox + 1.8 + j * 2.6
        ax.plot(cx, 4.4, "o", ms=9, mfc="#3fb950", mec="#3fb950")
        ax.text(cx, 3.55, "pad %s" % num, color="#3fb950", ha="center",
                fontsize=8.5, family="monospace")

    if bad:
        ax.text(ox + 4.5, -1.9, "NO NET — leads nowhere", color="#f85149",
                ha="center", fontsize=10.5, family="monospace", weight="bold")

total_bad = sum(len(r[6]) for r in rows)
total_good = sum(len(r[7]) for r in rows)

# legend that only names colours actually present
legend_y = -4.6
ax.plot(0.35, legend_y, "o", ms=11, mfc="none", mec="#f85149", mew=2.0)
ax.text(1.0, legend_y, "documented antenna pad with NO NET  (%d in this image)" % total_bad,
        color="#c9d1d9", va="center", fontsize=9.5, family="monospace")
if total_good:
    ax.plot(0.35, legend_y - 1.5, "o", ms=9, mfc="#3fb950", mec="#3fb950")
    ax.text(1.0, legend_y - 1.5, "antenna pad connected onward  (%d)" % total_good,
            color="#c9d1d9", va="center", fontsize=9.5, family="monospace")

ax.set_xlim(-0.8, 3 * PITCH - 2.2)
ax.set_ylim(-7.4, 10.6)
ax.set_aspect("equal")
ax.axis("off")

ax.set_title(
    "hub_board_v11_stage1 — every radio antenna pad is unnetted\n"
    "pad numbers from ADR-034 (LoRa2021: pin 9 ANT sub-GHz, pin 10 ANT-2G4).  "
    "SPI and control lines ARE wired; the RF ports are not.",
    color="#c9d1d9", fontsize=11.5, family="monospace", pad=16, linespacing=1.6)

plt.tight_layout()
plt.savefig(OUT, dpi=130, facecolor="#0d1117")
print("wrote %s  (%d unnetted antenna pads, %d connected)" % (OUT, total_bad, total_good))
