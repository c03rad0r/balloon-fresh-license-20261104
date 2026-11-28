"""Which face binds the board height on v11: front or back?

This replaces an assumption with a measurement. The operative outline claimed
37.99 mm because two supercap cells "need it on the back face"; the cells are
radial THT and sit on the FRONT face. This prints each face separately.

The operative outline claims 37.99 mm because "two supercap cells need it on the
back face". Two things are now known to be wrong with that premise:
  * the cells are RADIAL through-hole (CP_Radial_D10.0mm_P5.00mm), so their
    20 mm length is VERTICAL (Z), not in-plane
  * they are on the FRONT face on v11, not the back

This measures each face separately so the binding constraint is a measurement.
"""
import os
import pcbnew

# Resolve the board from the repo root so the script runs from anywhere.
_HERE = os.path.dirname(os.path.abspath(__file__))
_REPO = os.path.abspath(os.path.join(_HERE, "..", ".."))
BOARD = os.path.join(_REPO, "tracker", "hardware", "hub_board_v11_stage1.kicad_pcb")

b = pcbnew.LoadBoard(BOARD)
if b is None:
    raise SystemExit("could not load %s" % BOARD)
bb = b.GetBoardEdgesBoundingBox()
X0, Y0 = pcbnew.ToMM(bb.GetLeft()), pcbnew.ToMM(bb.GetTop())
W, H = pcbnew.ToMM(bb.GetWidth()), pcbnew.ToMM(bb.GetHeight())

faces = {"front": [], "back": []}
for fp in b.GetFootprints():
    f = fp.GetBoundingBox(False, False)
    rec = dict(ref=fp.GetReference(), val=fp.GetValue(),
               x=pcbnew.ToMM(f.GetLeft()) - X0, y=pcbnew.ToMM(f.GetTop()) - Y0,
               w=pcbnew.ToMM(f.GetWidth()), h=pcbnew.ToMM(f.GetHeight()))
    faces["back" if fp.IsFlipped() else "front"].append(rec)

for name, parts in faces.items():
    if not parts:
        print("%s face: EMPTY" % name)
        continue
    x0 = min(p["x"] for p in parts); x1 = max(p["x"] + p["w"] for p in parts)
    y0 = min(p["y"] for p in parts); y1 = max(p["y"] + p["h"] for p in parts)
    print("%s face: %d parts" % (name, len(parts)))
    print("  populated extent X %.2f .. %.2f = %.2f mm" % (x0, x1, x1 - x0))
    print("  populated extent Y %.2f .. %.2f = %.2f mm" % (y0, y1, y1 - y0))
    tall = sorted(parts, key=lambda p: -p["h"])[:4]
    print("  tallest (drives Y):")
    for p in tall:
        print("    %-9s %-18s h=%5.2f  y %.2f..%.2f"
              % (p["ref"], p["val"][:18], p["h"], p["y"], p["y"] + p["h"]))
    print()

print("supercap face check:")
for fp in b.GetFootprints():
    if fp.GetReference() in ("C_CAP1", "C_CAP2"):
        print("  %s on %s face" % (fp.GetReference(),
                                   "BACK" if fp.IsFlipped() else "FRONT"))
