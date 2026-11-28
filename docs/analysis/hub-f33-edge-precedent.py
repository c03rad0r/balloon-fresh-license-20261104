import pcbnew

b = pcbnew.LoadBoard("tracker/hardware/hub_board_v11_stage1.kicad_pcb")
bb = b.GetBoardEdgesBoundingBox()
X0, Y0 = pcbnew.ToMM(bb.GetLeft()), pcbnew.ToMM(bb.GetTop())
W, H = pcbnew.ToMM(bb.GetWidth()), pcbnew.ToMM(bb.GetHeight())

u2 = b.FindFootprintByReference("U2")
fb = u2.GetBoundingBox(False, False)
lx = pcbnew.ToMM(fb.GetLeft()) - X0
ly = pcbnew.ToMM(fb.GetTop()) - Y0
lw = pcbnew.ToMM(fb.GetWidth())
lh = pcbnew.ToMM(fb.GetHeight())

print("v11 board %.2f x %.2f mm ; U2 envelope at (%.2f, %.2f) %.2f x %.2f"
      % (W, H, lx, ly, lw, lh))
print("edge distances accepted on the COMMITTED board:")
print("  left  %.2f mm" % lx)
print("  top   %.2f mm" % ly)
print("  right %.2f mm" % (W - lx - lw))
print("  bottom %.2f mm" % (H - ly - lh))
print()

# tightest pad-to-edge distance, which is what a fab rule actually tests
best = None
for pad in u2.Pads():
    p = pad.GetPosition()
    px = pcbnew.ToMM(p.x) - X0
    py = pcbnew.ToMM(p.y) - Y0
    hw = pcbnew.ToMM(pad.GetSize().x) / 2
    hh = pcbnew.ToMM(pad.GetSize().y) / 2
    for d, name in ((px - hw, "left"), (W - (px + hw), "right"),
                    (py - hh, "top"), (H - (py + hh), "bottom")):
        if best is None or d < best[0]:
            best = (d, name, pad.GetNumber())
print("tightest U2 PAD to board edge on v11: %.2f mm (%s side, pad %s)"
      % best)
print()
print("So the project has already accepted %.2f mm pad-to-edge on this module."
      % best[0])
print("41.4 mm wide would give %.2f mm envelope-to-edge, i.e. %.2f mm pad-to-edge"
      % ((41.4 - lw) / 2, (41.4 - lw) / 2 + (lx - best[0])))
