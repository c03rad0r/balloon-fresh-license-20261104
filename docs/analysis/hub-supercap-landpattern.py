"""Confirm the supercap land pattern against ADR-006's part, from both sides.

Side 1: the footprint actually committed on the board (pcbnew - definitive).
Side 2: what the AVX SCC datasheet says the 3.3 F / 2.7 V radial part measures.

They do not agree. This script prints both so the mismatch is auditable rather
than asserted.
"""
import os
import pcbnew

# Resolve the board from the repo root so the script runs from anywhere.
_HERE = os.path.dirname(os.path.abspath(__file__))
_REPO = os.path.abspath(os.path.join(_HERE, "..", ".."))
BOARD = os.path.join(_REPO, "tracker", "hardware", "hub_board_v11_stage1.kicad_pcb")


# --- Side 2: datasheet, SCC series ratings table, radial-lead block.
# Source: https://farnell.com/datasheets/2194051.pdf  ("SCCR20B335SRB  8  20  3.3")
# Mechanical table: D 8 -> P 3.2 -> d 0.6 ; D 10 -> P 5.0 -> d 0.6
DS = dict(part="SCCR20B335SRB", D=8.0, L=20.0, P=3.2, d=0.6, F=3.3, V=2.7)

print("=== ADR-006's specified part (AVX SCC datasheet) ===")
print("  %s : D=%.0f mm  L=%.0f mm  lead pitch P=%.1f mm  lead d=%.1f mm  %.1f F / %.1f V"
      % (DS["part"], DS["D"], DS["L"], DS["P"], DS["d"], DS["F"], DS["V"]))
print()

b = pcbnew.LoadBoard(BOARD)
print("=== footprint committed on v11 ===")
refs = [fp for fp in b.GetFootprints() if fp.GetReference() in ("C_CAP1", "C_CAP2")]
if not refs:
    print("  no C_CAP1/C_CAP2 found")
for fp in refs:
    lib = fp.GetFPID().GetLibItemName()
    pads = list(fp.Pads())
    sizes = [(pcbnew.ToMM(p.GetSize().x), pcbnew.ToMM(p.GetSize().y)) for p in pads]
    drills = [pcbnew.ToMM(p.GetDrillSize().x) for p in pads]
    if len(pads) >= 2:
        a, c = pads[0].GetPosition(), pads[-1].GetPosition()
        import math
        pitch = math.hypot(pcbnew.ToMM(c.x - a.x), pcbnew.ToMM(c.y - a.y))
    else:
        pitch = float("nan")
    f = fp.GetBoundingBox(False, False)
    print("  %s  %s" % (fp.GetReference(), lib))
    print("     pads %d, %s, pitch %.2f mm, drill %.2f mm, pad %.2f x %.2f"
          % (len(pads),
             "PTH" if pads[0].GetAttribute() == pcbnew.PAD_ATTRIB_PTH else "SMD",
             pitch, drills[0], sizes[0][0], sizes[0][1]))
    print("     footprint bbox %.2f x %.2f mm ; face: %s"
          % (pcbnew.ToMM(f.GetWidth()), pcbnew.ToMM(f.GetHeight()),
             "BACK" if fp.IsFlipped() else "FRONT"))
print()

# --- comparison
print("=== verdict ===")
fp_pitch = pitch
print("  datasheet pitch %.1f mm  vs  committed footprint pitch %.1f mm -> %s"
      % (DS["P"], fp_pitch,
         "MISMATCH - the specified part cannot seat"
         if abs(DS["P"] - fp_pitch) > 0.3 else "match"))
print("  datasheet body D %.0f mm  vs  footprint name D 10.0 mm -> %s"
      % (DS["D"], "MISMATCH" if abs(DS["D"] - 10.0) > 0.3 else "match"))
print()
print("  Orientation: a radial-leaded cylindrical cell mounts with its body")
print("  PERPENDICULAR to the board. L=20 mm is vertical (Z). There is no")
print("  in-plane 20 mm axis, so the 'flat 8 x 20' footprint does not exist")
print("  for this part class. The SCC series offers solder-pin / lug formats")
print("  only from 100 F upward.")
print()
print("  Board area per upright cell: D x D = %.2f cm2 (D8); the D10 footprint"
      % (DS["D"] ** 2 / 100))
print("  as committed reserves %.2f cm2" % (10.81 * 10.55 / 100))
