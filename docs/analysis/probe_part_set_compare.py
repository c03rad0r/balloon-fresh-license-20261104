"""Is v1 a comparable board to the 42x52 candidate, or an incomplete one?

The '9 % larger than v1' comparison is only a tradeoff if both boards carry the
same function. Measure the part sets.
"""
import pcbnew

V1 = "tracker/hardware/hub_board_v1_4layer.kicad_pcb"
C52 = "docs/analysis/chip-level-42x52-landfix/hub_chip_level_42x52_full.kicad_pcb"
V11 = "tracker/hardware/hub_board_v11_stage1.kicad_pcb"

sets = {}
areas = {}
for label, path in (("v1", V1), ("42x52", C52), ("v11", V11)):
    b = pcbnew.LoadBoard(path)
    if b is None:
        print("%-6s UNREADABLE" % label)
        continue
    refs = {str(f.GetReference()) for f in b.GetFootprints()}
    sets[label] = refs
    mm = pcbnew.ToMM
    be = b.GetBoardEdgesBoundingBox()
    areas[label] = mm(be.GetWidth()) * mm(be.GetHeight()) / 100.0
    print("%-6s %2d parts  %6.2f cm2  %5.3f cm2/part" %
          (label, len(refs), areas[label], areas[label] / len(refs)))

if len(sets) >= 2:
    print()
    missing = sorted(sets["42x52"] - sets["v1"])
    print("parts the 42x52 board has that v1 does NOT (%d):" % len(missing))
    for r in missing:
        print("   ", r)
    extra = sorted(sets["v1"] - sets["42x52"])
    if extra:
        print("\nparts v1 has that 42x52 does NOT (%d): %s"
              % (len(extra), ", ".join(extra)))
