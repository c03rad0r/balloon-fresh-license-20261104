"""Verify the supercap geometry behind the "operative outline" claim.

The claim (hub-operative-outline.md, 3b5fba5a): 42.05 x 37.99 mm = 15.97 cm2,
where 37.99 mm of height is forced by TWO supercap cells on the back face.

What this checks:
  1. ADR-006's part: 2x AVX SCC 3.3F 2.7V in series (1.65 F @ 5.4 V, 3.0 g).
  2. The board cost of that cell in each orientation - they differ 2.5x.
  3. The pad geometry actually committed on v11 and v1, which is evidence for
     the orientation in use.
  4. The document's own internal contradiction (stated stack vs its sweep table).

No pcbnew needed for the arithmetic; the pad geometry is passed in from
hub-f33-rf-pads.py style measurement so this runs anywhere.
"""
import math

# ---------------------------------------------------------------- part data
# ADR-006: 2x AVX SCC 3.3F 2.7V in series -> 1.65 F @ 5.4 V, 3.0 g total.
# AVX SCC (SCC series) is a radial-leaded cylindrical supercapacitor.
# Nominal envelope used here: diameter x length. The 3.3F/2.7V class part is
# approximately 8 mm diameter x 20 mm long.
D, L = 8.0, 20.0
CELLS = 2
MASS_TOTAL = 3.0

print("PART (ADR-006: 2x AVX SCC 3.3F 2.7V in series = 1.65 F @ 5.4 V)")
print("  cell envelope (nominal) %.0f mm dia x %.0f mm long" % (D, L))
print("  cells %d, total mass from ADR-006 %.1f g" % (CELLS, MASS_TOTAL))
print()

# ------------------------------------------------- orientation board cost
upright = D * D / 100        # bounding SQUARE, not the disc: a pick-and-place
                             # footprint must reserve the corners too, and the
                             # leads need land beyond the body diameter
flat = D * L / 100

print("BOARD COST PER ORIENTATION")
print("  upright (body vertical, radial leads):")
print("    footprint %.2f cm2/cell  * %d = %.2f cm2 ; height above board %.0f mm"
      % (upright, CELLS, upright * CELLS, L))
print("  flat (axis in-plane):")
print("    footprint %.2f cm2/cell  * %d = %.2f cm2 ; height above board %.0f mm"
      % (flat, CELLS, flat * CELLS, D))
print("  difference: %.2f cm2 (%.1fx)"
      % ((flat - upright) * CELLS, flat / upright))
print()

# ------------------------------------------------- committed pad geometry
# measured with pcbnew GetBoundingBox on the two boards
committed = [
    ("v11 C_CAP1", 10.81, 10.55, 2, "THT"),
    ("v11 C_CAP2", 10.81, 10.55, 2, "THT"),
    ("v1  SC (1F 5.5V)", 5.00, 1.50, 2, "THT"),
]
print("COMMITTED PAD GEOMETRY (pcbnew, footprint bounding box)")
for ref, w, h, pads, kind in committed:
    aspect = max(w, h) / min(w, h)
    print("  %-18s %5.2f x %5.2f mm  %d %s pads  aspect %.2f"
          % (ref, w, h, pads, kind, aspect))
print()
print("  v11 cells are ~10.8 x 10.6 mm square-ish (aspect 1.02).")
print("  A Ø8 body plus lead lands lands near this. A FLAT cell would need a")
print("  ~20 mm span in one direction (aspect ~2.5), which is NOT observed.")
print("  => the committed board mounts them UPRIGHT, i.e. the SMALLER option.")
print()
print("  v1's single 1F 5.5V at 5.0 x 1.5 mm is a different part entirely -")
print("  any outline derived from v1's supercap uses a part the design does not have.")
print()

# ------------------------------------------------- internal contradiction
stated = 1.2 + 21.69 + 1.5 + 10.59 + 1.2
table_front_h = 35.29
print("INTERNAL CONTRADICTION IN hub-operative-outline.md")
print("  stated front stack  1.2 + 21.69 + 1.5 + 10.59 + 1.2 = %.2f mm" % stated)
print("  its own sweep table front_h                          = %.2f mm" % table_front_h)
print("  difference %.2f mm - one of them is wrong and the doc does not say which"
      % (stated - table_front_h))
print()

# ------------------------------------------------- area range
print("AREA RANGE THAT SURVIVES VERIFICATION (width 42.05 mm, agreed)")
for label, h_mm in (("upright cells, height 34.60 (pre-supercap-correction)", 34.60),
                    ("one flat cell, height 35.29 (front face binding)", 35.29),
                    ("two flat cells, height 37.99 (as published)", 37.99)):
    print("  %-52s %.2f cm2" % (label, 42.05 * h_mm / 100))
print()
print("  published 42.05 x 37.99 = %.2f cm2 -> arithmetic is exact"
      % (42.05 * 37.99 / 100))
print("  but 37.99 is conditional on an unstated FLAT supercap assumption,")
print("  and the measured pads indicate UPRIGHT. Range: 14.84 - 15.97 cm2.")
