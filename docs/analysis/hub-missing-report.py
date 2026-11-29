"""Report the honest shortfall: which v11 footprints are not on the 42x38 board."""
import pcbnew

OURS = "docs/analysis/chip-level-42x38-landfix/hub_chip_level_42x38_full.kicad_pcb"
V11 = "tracker/hardware/hub_board_v11_stage1.kicad_pcb"

ours = pcbnew.LoadBoard(OURS)
v11 = pcbnew.LoadBoard(V11)
have = {str(f.GetReference()) for f in ours.GetFootprints()}

missing = []
for f in v11.GetFootprints():
    r = str(f.GetReference())
    if r not in have:
        bb = f.GetBoundingBox(False, False)
        missing.append((r, str(f.GetValue()), str(f.GetFPID().GetLibItemName()),
                        pcbnew.ToMM(bb.GetWidth()), pcbnew.ToMM(bb.GetHeight())))
missing.sort()

print("MISSING %d of v11's %d footprints:" % (len(missing), len(v11.GetFootprints())))
tot = 0.0
for r, v, l, w, h in missing:
    print("  %-10s %-24s %-22s %5.2f x %5.2f" % (r, v[:24], l[:22], w, h))
    tot += w * h / 100
print("missing footprint area: %.2f cm2" % tot)

bb = ours.GetBoardEdgesBoundingBox()
print()
print("BOARD: %d footprints, bbox %.2f x %.2f mm = %.2f cm2"
      % (len(ours.GetFootprints()), pcbnew.ToMM(bb.GetWidth()),
         pcbnew.ToMM(bb.GetHeight()),
         pcbnew.ToMM(bb.GetWidth()) * pcbnew.ToMM(bb.GetHeight()) / 100))
