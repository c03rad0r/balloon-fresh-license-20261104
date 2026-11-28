import pcbnew

b = pcbnew.LoadBoard("tracker/hardware/hub_board_v11_stage1.kicad_pcb")
bb = b.GetBoardEdgesBoundingBox()
W = pcbnew.ToMM(bb.GetWidth())
H = pcbnew.ToMM(bb.GetHeight())
print("REAL stage-1 board: %.1f x %.1f mm = %.2f cm2, %d footprints"
      % (W, H, W * H / 100, len(b.GetFootprints())))

areas = []
for fp in b.GetFootprints():
    f = fp.GetBoundingBox(False, False)
    w = pcbnew.ToMM(f.GetWidth())
    h = pcbnew.ToMM(f.GetHeight())
    areas.append((fp.GetReference(), fp.GetValue(), w, h, w * h / 100))
areas.sort(key=lambda t: -t[4])
tot = sum(a[4] for a in areas)
print("sum of footprints = %.2f cm2 on %.2f cm2 board -> %.0f%%"
      % (tot, W * H / 100, 100 * tot / (W * H / 100)))
print()
print("top 14 by area:")
for r in areas[:14]:
    print("  %-8s %-24s %5.1f x %5.1f  %5.2f cm2" % (r[0], r[1][:24], r[2], r[3], r[4]))
