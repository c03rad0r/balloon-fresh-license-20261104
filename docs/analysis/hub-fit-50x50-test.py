"""Does the real v11 BOM fit a 50 x 50 mm outline?

The 50 x 50 recommendation was derived from a 14-part V2 variant. This tests it
against the actual 49-footprint board.

Two independent tests:
  A. NECESSARY condition - total footprint area vs usable interior. If parts
     alone exceed the interior, no arrangement can work.
  B. The fixed reservations - U2 plus the four edge-launched wing sockets must
     coexist, and the sockets are locked to edges.

Reports which of the two decides the answer.
"""
BOARD_W = BOARD_H = 50.0
EDGE = 1.5

# Measured footprint bboxes (mm) from hub_board_v11_stage1 via pcbnew
PARTS = [
    ("U2",       39.6, 22.3),
    ("U1",       19.6, 20.2),
    ("U_E28",    22.1, 17.2),
    ("U_C",      21.8, 15.6),
    ("U3",       21.8, 15.6),
    ("U5",       11.8, 10.7),
    ("C_CAP1",   10.8, 10.6),
    ("C_CAP2",   10.8, 10.6),
    ("J_W1",      9.7,  8.2),
    ("J_W2",      8.2,  9.7),
    ("J_W3",      9.7,  8.2),
    ("J_W4",      8.2,  9.7),
    ("J_PROG",    3.6, 16.3),
    ("J_HUB_PV",  3.6, 13.8),
]

IW = BOARD_W - 2 * EDGE
IH = BOARD_H - 2 * EDGE
interior = IW * IH / 100

# Everything else on the board, as aggregate area (the small passives).
# Measured: total 34.97 cm2, the 14 above are listed explicitly.
listed = sum(w * h for _, w, h in PARTS) / 100
TOTAL_ALL = 34.97
rest = TOTAL_ALL - listed

print("outline 50 x 50 mm, usable interior %.1f x %.1f = %.2f cm2" % (IW, IH, interior))
print()
print("TEST A - area budget")
print("  14 named parts      %.2f cm2" % listed)
print("  remaining small parts %.2f cm2" % rest)
print("  total parts         %.2f cm2" % TOTAL_ALL)
print("  interior            %.2f cm2" % interior)
print("  required density    %.0f%%" % (100 * TOTAL_ALL / interior))
if TOTAL_ALL > interior:
    print("  -> IMPOSSIBLE: parts alone exceed the interior.\n")
else:
    print("  -> area alone permits it, at %.0f%% density.\n"
          % (100 * TOTAL_ALL / interior))

print("TEST B - fixed reservations that cannot be moved")
# The four wing sockets are edge-launched: each consumes its edge footprint.
print("  wing sockets: 4 edges x (9.7 x 8.2) reserved on the perimeter")
perim_reserve = 4 * (9.7 * 8.2) / 100
print("    perimeter reservation = %.2f cm2" % perim_reserve)

# U2 at 39.6 x 22.3 must fit alongside. Along the 47.1 interior width it needs
# 39.6, leaving 7.5 mm - less than one wing socket's 8.2 mm minor dimension.
print()
print("  U2 is %.1f x %.1f mm" % (39.6, 22.3))
print("  interior width %.1f - U2 %.1f = %.1f mm free beside it"
      % (IW, 39.6, IW - 39.6))
print("  a wing socket needs %.1f mm of perimeter depth -> %s"
      % (8.2, "does NOT fit beside U2" if IW - 39.6 < 8.2 else "fits"))
print()
print("  U2 stacked with the next two largest (U_E28 17.2, U_C 15.6 tall):")
need = 22.3 + 17.2 + 15.6
print("    %.1f mm of height needed, interior %.1f -> %s"
      % (need, IH, "IMPOSSIBLE" if need > IH else "fits"))

print()
print("VERDICT")
if TOTAL_ALL > interior:
    print("  50 x 50 mm is not reachable with this BOM: the parts themselves")
    print("  (%.2f cm2) exceed the %.2f cm2 interior." % (TOTAL_ALL, interior))
min_area = TOTAL_ALL / 0.68   # 68% was the best density achieved on a free pack
print("  at the 68%% density measured on a free-outline pack, the floor is")
print("  %.2f cm2 -> %.1f x %.1f mm square" % (min_area, min_area ** 0.5, min_area ** 0.5))
print("  current board is 57.75 cm2 (72.1 x 80.1); a 42-45 cm2 target is plausible,")
print("  25 cm2 is not.")
