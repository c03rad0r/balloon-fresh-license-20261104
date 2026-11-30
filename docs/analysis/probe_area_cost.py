"""What the 9% growth over v1 actually costs, in grams and in integration terms.

Mass model: thin rigid FR-4 at 0.1432 g/cm2 (measured earlier this project as
2.05 g for 14.32 cm2, 0.4 mm 4-layer incl. copper). Reported against the
established ~42 g payload so the percentage is honest.
"""
import pcbnew

BOARDS = [
    ("v1 (2-layer, 1.6 mm FR-4)", "tracker/hardware/hub_board_v1_4layer.kicad_pcb"),
    ("42x52 candidate", "docs/analysis/chip-level-42x52-landfix/hub_chip_level_42x52_full.kicad_pcb"),
]
G_PER_CM2 = 0.1432          # 0.4 mm 4-layer FR-4, measured
PAYLOAD_G = 42.0

out = []
for label, path in BOARDS:
    b = pcbnew.LoadBoard(path)
    if b is None:
        print("%-28s UNREADABLE (%s)" % (label, path))
        continue
    mm = pcbnew.ToMM
    be = b.GetBoardEdgesBoundingBox()
    W, H = mm(be.GetWidth()), mm(be.GetHeight())
    a = W * H / 100.0
    out.append((label, W, H, a, a * G_PER_CM2, len(list(b.GetFootprints()))))

print("%-28s %8s %8s %9s %8s %6s" % ("board", "W mm", "H mm", "cm2", "mass g", "parts"))
for label, W, H, a, g, n in out:
    print("%-28s %8.2f %8.2f %9.2f %8.2f %6d" % (label, W, H, a, g, n))

if len(out) == 2:
    a1, a2 = out[0][3], out[1][3]
    g1, g2 = out[0][4], out[1][4]
    print()
    print("area delta   %+.2f cm2 (%+.1f %%)" % (a2 - a1, 100.0 * (a2 - a1) / a1))
    print("mass delta   %+.2f g   = %.2f %% of a %.0f g payload"
          % (g2 - g1, 100.0 * (g2 - g1) / PAYLOAD_G, PAYLOAD_G))
    print()
    print("Enclosure note: a %.0f mm taller board needs a %.0f mm taller cavity plus"
          % (out[1][2] - out[0][2], out[1][2] - out[0][2]))
    print("wall, inertance and seal length -- not counted above.")
