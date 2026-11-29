"""Grow the board outline to 42.05 x 46.00, then place the full part set.

The packer works on a grid sized BOARD_H; the Edge.Cuts rectangle must match it or
parts end up outside the board. This rewrites the outline to a rectangle of the
target size, anchored at the existing top-left corner, keeping the layer and width.
"""
import pcbnew

SRC = "docs/analysis/chip-level-42x38-landfix/hub_chip_level_42x38_landfixed.kicad_pcb"
OUT = "docs/analysis/chip-level-42x46-landfix/base_42x46.kicad_pcb"
W_TARGET, H_TARGET = 42.05, 46.00

b = pcbnew.LoadBoard(SRC)
bb = b.GetBoardEdgesBoundingBox()
x0 = pcbnew.ToMM(bb.GetLeft())
y0 = pcbnew.ToMM(bb.GetTop())
w_old, h_old = pcbnew.ToMM(bb.GetWidth()), pcbnew.ToMM(bb.GetHeight())
print("old outline: %.2f x %.2f at (%.2f, %.2f)" % (w_old, h_old, x0, y0))

# delete existing drawings on Edge.Cuts
for d in list(b.GetDrawings()):
    if d.GetLayer() == pcbnew.Edge_Cuts:
        b.Remove(d)

def line(x1, y1, x2, y2):
    s = pcbnew.PCB_SHAPE(b)
    s.SetShape(pcbnew.SHAPE_T_SEGMENT)
    s.SetStart(pcbnew.VECTOR2I(int(pcbnew.FromMM(x1)), int(pcbnew.FromMM(y1))))
    s.SetEnd(pcbnew.VECTOR2I(int(pcbnew.FromMM(x2)), int(pcbnew.FromMM(y2))))
    s.SetLayer(pcbnew.Edge_Cuts)
    s.SetWidth(int(pcbnew.FromMM(0.1)))
    b.Add(s)

pts = [(x0, y0), (x0 + W_TARGET, y0), (x0 + W_TARGET, y0 + H_TARGET), (x0, y0 + H_TARGET)]
for i in range(4):
    line(*pts[i], *pts[(i + 1) % 4])

b.Save(OUT)
c = pcbnew.LoadBoard(OUT)
nb = c.GetBoardEdgesBoundingBox()
print("new outline: %.2f x %.2f mm = %.2f cm2"
      % (pcbnew.ToMM(nb.GetWidth()), pcbnew.ToMM(nb.GetHeight()),
         pcbnew.ToMM(nb.GetWidth()) * pcbnew.ToMM(nb.GetHeight()) / 100))
print("footprints carried: %d" % len(c.GetFootprints()))
