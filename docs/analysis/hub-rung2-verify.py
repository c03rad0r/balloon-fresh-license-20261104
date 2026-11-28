"""Verify the Rung 2 claim: does the chip-level part set fit 41.9 x 35.0 mm?

Inputs as quoted in the prior pass (vendor datasheets, not board files):
  LoRa2021F33-2G4   39.12 x 21.12
  ESP32-C3-MINI-1   13.20 x 16.60
  MAX-M10S (bare)    9.70 x 10.10
  MS5611-01BA03      5.00 x  3.00
  SMD supercap       ~6.00 x  6.00  (placeholder - see caveat)
  TPS7A02            2.50 x  2.50
  passives (rest)   ~1.50 cm2 aggregate

Also tests the margin claims against the outline, because they cannot all hold:
  claim A: outline 41.9 x 35.0
  claim B: F33 island is "39 x 21 plus >= 3 mm margin"
  claim C: edge/gap of 1.2-1.5 mm used in the pack
"""
GAP = 1.5
EDGE = 1.2

PARTS = {
    "F33":        (39.12, 21.12),
    "C3_MINI":    (13.20, 16.60),
    "M10S":       (9.70, 10.10),
    "MS5611":     (5.00, 3.00),
    "SUPERCAP":   (6.00, 6.00),
    "TPS7A02":    (2.50, 2.50),
}
PASSIVE_AREA = 1.50  # cm2

W, H = 41.9, 35.0
area = W * H / 100

parts_area = sum(w * h for w, h in PARTS.values()) / 100 + PASSIVE_AREA
print("outline %.1f x %.1f = %.2f cm2" % (W, H, area))
print("parts   %.2f cm2 (+%.2f passives) -> required density %.0f%%"
      % (sum(w * h for w, h in PARTS.values()) / 100, PASSIVE_AREA,
         100 * parts_area / area))
print()

# --- margin consistency ---
f33_w, f33_h = PARTS["F33"]
print("MARGIN CHECKS")
print("  F33 is %.2f mm wide in a %.1f mm outline" % (f33_w, W))
print("    total horizontal slack = %.2f mm -> %.2f mm per side"
      % (W - f33_w, (W - f33_w) / 2))
print("    claim '>= 3 mm margin' needs %.2f mm wide  -> %s"
      % (f33_w + 6, "CONTRADICTS 41.9" if f33_w + 6 > W else "ok"))
print("  F33 is %.2f mm tall in a %.1f mm outline" % (f33_h, H))
print("    remaining row = %.2f mm" % (H - f33_h))
print("    C3_MINI rotated is 16.60 wide x 13.20 tall -> %s"
      % ("fits" if 13.20 <= H - f33_h else "DOES NOT FIT"))
print()

# --- the only arrangement that works, stated explicitly ---
row2 = H - f33_h
print("ARRANGEMENT (the one that closes)")
print("  row 1 (y 0..%.2f): F33 alone, full width" % f33_h)
print("  row 2 (y %.2f..%.1f): C3_MINI rotated 16.60 x 13.20, then sensors"
      % (f33_h, H))
used_w = 16.60 + GAP
for name in ("M10S", "MS5611", "SUPERCAP"):
    w, h = PARTS[name]
    if h > w:
        w, h = h, w
    if row2 >= h and used_w + w + GAP <= W - 2 * EDGE:
        print("     + %-9s %.2f x %.2f -> x %.2f..%.2f"
              % (name, w, h, used_w, used_w + w))
        used_w += w + GAP
    else:
        print("     %-9s %.2f x %.2f -> NO ROOM (row height %.2f)"
              % (name, w, h, row2))
print("  row 2 uses %.2f of %.2f mm width" % (used_w, W - 2 * EDGE))
print()

# --- what it would take if the 3 mm island margin is honoured ---
print("IF the >= 3 mm island margin is mandatory:")
print("  minimum width  = %.2f + 6 = %.2f mm" % (f33_w, f33_w + 6))
min_h = f33_h + 13.20 + EDGE
print("  minimum height = %.2f + 13.20 + %.1f = %.2f mm" % (f33_h, EDGE, min_h))
print("  minimum area   = %.2f cm2" % (f33_w + 6) * (min_h) / 100 if False else
      "  minimum area   = %.2f cm2" % ((f33_w + 6) * min_h / 100))
print("  vs quoted 41.9 x 35.0 = %.2f cm2 -> the 3 mm margin adds %.2f cm2"
      % (area, (f33_w + 6) * min_h / 100 - area))
