import pcbnew

BOARD = "tracker/hardware/hub_board_v11_stage1.kicad_pcb"
b = pcbnew.LoadBoard(BOARD)
bb = b.GetBoardEdgesBoundingBox()
X0, Y0 = pcbnew.ToMM(bb.GetLeft()), pcbnew.ToMM(bb.GetTop())
W, H = pcbnew.ToMM(bb.GetWidth()), pcbnew.ToMM(bb.GetHeight())

u2 = b.FindFootprintByReference("U2")
fb = u2.GetBoundingBox(False, False)
lx = pcbnew.ToMM(fb.GetLeft()) - X0
ly = pcbnew.ToMM(fb.GetTop()) - Y0
lw = pcbnew.ToMM(fb.GetWidth())
lh = pcbnew.ToMM(fb.GetHeight())
print("U2 %s : at (%.2f, %.2f) %.2f x %.2f mm, %d pads"
      % (u2.GetValue(), lx, ly, lw, lh, u2.GetPadCount()))
print()

pads = {}
for pad in u2.Pads():
    p = pad.GetPosition()
    n = pad.GetNumber()
    pads[n] = (pcbnew.ToMM(p.x) - X0, pcbnew.ToMM(p.y) - Y0)
for n in ("1", "8", "9", "10", "17", "18"):
    if n in pads:
        print("  pad %-2s at (%.3f, %.3f)" % (n, pads[n][0], pads[n][1]))

if "9" in pads and "10" in pads:
    x9, y9 = pads["9"]
    x10, y10 = pads["10"]
    print("\n  RF pads 9/10: x = %.2f and %.2f  -> same end: %s"
          % (x9, x10, "YES" if abs(x9 - x10) < 6.0 else "NO"))
    print("  module x span: %.2f .. %.2f" % (lx, lx + lw))
    print("  ANT end is at %s side of the module"
          % ("RIGHT" if (x9 + x10) / 2 > lx + lw / 2 else "LEFT"))

print("\nall connectors (pads<=6, value hints):")
for fp in b.GetFootprints():
    v = fp.GetValue().upper()
    if fp.GetPadCount() <= 6 and ("SMA" in v or "UFL" in v or "U.FL" in v
                                  or "ANT" in v or "COAX" in v or "CONN" in v):
        f2 = fp.GetBoundingBox(False, False)
        print("  %-9s %-16s at (%.2f, %.2f) %.2f x %.2f"
              % (fp.GetReference(), fp.GetValue()[:16],
                 pcbnew.ToMM(f2.GetLeft()) - X0, pcbnew.ToMM(f2.GetTop()) - Y0,
                 pcbnew.ToMM(f2.GetWidth()), pcbnew.ToMM(f2.GetHeight())))

# nets on the RF pads - tells us where the antenna actually goes
print("\nnets on U2 pads 9/10:")
for pad in u2.Pads():
    if pad.GetNumber() in ("9", "10"):
        nt = pad.GetNetname()
        print("  pad %s net = %r" % (pad.GetNumber(), nt))
        if nt:
            L = 0.0
            for t in b.GetTracks():
                if t.GetNetname() == nt and t.Type() == pcbnew.PCB_TRACE_T:
                    L += pcbnew.ToMM(t.GetLength())
            print("     track length on this net = %.1f mm" % L)
