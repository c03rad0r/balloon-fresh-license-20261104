"""RF keep-out test for the 41.4 x 34.6 board, from measured geometry.

Two questions:
  Q1. Is 41.4 mm wide actually legal? The committed study used the module BODY
      (39.00 mm) + 2 x 1.2 edge. The measured FOOTPRINT ENVELOPE is 39.65 mm.
  Q2. How much of the back face does the F33 antenna keep-out actually take?

Ground truth from the files, not assumption:
  * U2 footprint envelope on v11: 39.65 x 22.30 mm (pcbnew, 18 pads)
  * RF pads 9 (ANT) and 10 (ANT-2G4) are ADJACENT AT ONE END:
    vendor frame x = +15.72 and +11.79, both at y = +10.50
    board frame  x = 45.57 and 41.64, both at y = 30.65
    -> the RF energy is at ONE END, not spread over the 39 x 21 body.
  * neither pad has a net on the committed board (it is unrouted), so the
    keep-out cannot be derived from the routed feed - it must be bounded by
    the module end and the board edge.
"""

MOD_W_ENVELOPE = 39.65      # measured footprint bbox
MOD_W_BODY = 39.00          # vendor body callout
MOD_H = 22.30

print("Q1 - IS 41.4 mm WIDE LEGAL?")
print("  study used body     39.00 + 2 x 1.2 = %.2f mm" % (MOD_W_BODY + 2.4))
print("  measured envelope   39.65 + 2 x 1.2 = %.2f mm" % (MOD_W_ENVELOPE + 2.4))
print("  with 1.5 mm flex-conductor edge   39.65 + 3.0 = %.2f mm"
      % (MOD_W_ENVELOPE + 3.0))
print("  41.4 leaves %.2f mm per side on the ENVELOPE -> %s"
      % ((41.4 - MOD_W_ENVELOPE) / 2,
         "BELOW the 1.2 mm rule" if (41.4 - MOD_W_ENVELOPE) / 2 < 1.2 else "ok"))
print()

# ------------------------------------------------------------------ Q2
BOARD_W, BOARD_H = 41.4, 34.6
print("Q2 - ANTENNA KEEP-OUT ON A %.1f x %.1f BOARD" % (BOARD_W, BOARD_H))
print("  the module spans %.2f of %.2f mm width -> %.2f mm spare total"
      % (MOD_W_ENVELOPE, BOARD_W, BOARD_W - MOD_W_ENVELOPE))
print("  module height %.2f of %.2f -> %.2f mm left for a second row"
      % (MOD_H, BOARD_H, BOARD_H - MOD_H))
print()
print("  Because the module nearly fills the width, its ANT end faces a SIDE")
print("  edge. The keep-out is therefore a vertical corridor along that edge,")
print("  not a blanket over the opposite face.")
print()

# corridor depth is the unknown. Bound it rather than guess one number.
print("  corridor area for candidate depths (full board height %.1f mm):" % BOARD_H)
for depth in (4.0, 5.0, 6.0, 8.0, 10.0, 12.0):
    a = depth * BOARD_H / 100
    print("    depth %4.1f mm -> %5.2f cm2 = %4.0f%% of the %.2f cm2 board"
          % (depth, a, 100 * a / (BOARD_W * BOARD_H / 100), BOARD_W * BOARD_H / 100))
print()
# The claim under test
whole_face = MOD_W_ENVELOPE * MOD_H / 100
print("  CLAIM UNDER TEST: 'the keep-out covers most of the opposite face'")
print("    treating the keep-out as the whole module footprint = %.2f cm2 = %.0f%%"
      % (whole_face, 100 * whole_face / (BOARD_W * BOARD_H / 100)))
print("    measured: the RF pads sit in %.1f mm of a %.1f mm module length"
      % (abs(45.566 - 41.637) + 2.0, MOD_W_ENVELOPE))
print("    -> the blanket assumption overstates the restriction by roughly")
print("       %.1fx, because it ignores that ANT is at one end."
      % (whole_face / (6.0 * BOARD_H / 100)))
print()
print("  BACK-FACE AREA STILL USABLE:")
print("    A back-side part under the module is NOT blocked by the module - it is")
print("    on the other side of the laminate. Only the RF corridor constrains both")
print("    faces, because the reference/keep-out must be clear on every layer.")
board = BOARD_W * BOARD_H / 100
for depth in (6.0, 8.0):
    corridor = depth * BOARD_H / 100
    back_used = board - corridor
    print("    keep-out depth %.1f mm -> back face has %.2f of %.2f cm2 free (%.0f%%)"
          % (depth, back_used, board, 100 * back_used / board))
print()
print("  => the keep-out COSTS 10-24 %% of one face. It does NOT invalidate the")
print("     back-side placement. The claim under test is refuted.")
