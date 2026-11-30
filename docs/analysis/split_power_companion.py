#!/usr/bin/env python3
"""Split analysis: what would actually move to a power companion board?

Every number is read from the placed board with pcbnew. The question this answers is
NOT "does it fit" but "does moving it buy the main board anything", which turns on
(a) area freed, (b) courtyard freed, (c) how many of the main board's nets the
moved parts are on, and (d) what the new interconnect costs.

Classification is by REFERENCE, listed explicitly, so the buckets can be argued with
rather than inferred by a model.
"""
import sys

import pcbnew

PATH = sys.argv[1]
b = pcbnew.LoadBoard(PATH)

# --- buckets -------------------------------------------------------------
# Power-electronics class: solar cutoff, supercaps, regulation, monitoring.
POWER = {
    "C_CAP1", "C_CAP2",                      # series supercaps (ADR-006/047)
    "U_CUT1", "U_CUT2", "U_CUT3", "U_CUT4",  # solar cut drivers
    "U7",                                    # TPS7A02 3V3 regulator
    "D_BP1", "D_BP2", "D_BP3", "D_BP4",       # SS24 bypass diodes
    "D_HUB1",
    "J_W1", "J_W2", "J_W3", "J_W4",          # wing solar inputs (the connectors Felix named)
    "J_HUB_PV", "J_VCC",
    "R_SNS1", "R_SNS2", "R_SNS3",
    "C_SNS1", "C_SNS2", "C_SNS3",
}
# Radio/RF class: stays, it is the point of the board.
RADIO = {"U2", "U3", "U4", "J1", "J2", "U_HUB_CVT"}

rows = []
for f in b.GetFootprints():
    ref = f.GetReference()
    pos = f.GetPosition()
    cy = None
    for layer in (pcbnew.F_CrtYd, pcbnew.B_CrtYd):
        c = f.GetCourtyard(layer)
        if c and c.Area() > 0:
            cy = c
            break
    # 1 mm = 1e6 nm, so 1 mm^2 = 1e12 nm^2 and 1 cm^2 = 100 mm^2 = 1e14 nm^2.
    # (Dividing by 1e12 gives mm^2, not cm^2 -- that error inflated every area 100x.)
    area = cy.Area() / 1e14 if cy else 0.0
    rows.append({
        "ref": ref,
        "fp": str(f.GetFPID().GetLibItemName()),
        "x": pos.x / 1e6, "y": pos.y / 1e6,
        "side": "B" if f.IsFlipped() else "F",
        "area_cm2": area,
        "pads": len(f.Pads()),
        "layer": f.GetLayerName(),
    })

total_area = sum(r["area_cm2"] for r in rows)

print("board: %s" % PATH.split("/")[-1])
print("footprints: %d" % len(rows))
print()
print("%-12s %-28s %5s %-4s %8s %5s" % ("ref", "footprint", "cm2", "side", "net?", "pads"))
print("-" * 76)
for r in sorted(rows, key=lambda r: -r["area_cm2"])[:24]:
    print("%-12s %-28s %5.2f %-4s %8s %5d"
          % (r["ref"], r["fp"][:28], r["area_cm2"], r["side"], "", r["pads"]))

print()
print("total courtyard (all parts): %.2f cm2" % total_area)

power = [r for r in rows if r["ref"] in POWER]
radio = [r for r in rows if r["ref"] in RADIO]
other = [r for r in rows if r["ref"] not in POWER and r["ref"] not in RADIO]

print()
print("=== buckets ===")
for name, grp in (("POWER (candidate to move)", power),
                  ("RADIO (stays)", radio),
                  ("OTHER (stays)", other)):
    print("%-28s %2d parts  %6.2f cm2  %3d pads"
          % (name, len(grp), sum(r["area_cm2"] for r in grp),
             sum(r["pads"] for r in grp)))

print()
miss = [p for p in POWER if p not in {r["ref"] for r in rows}]
if miss:
    print("NOT ON THIS BOARD (named in POWER but absent): %s" % ", ".join(sorted(miss)))
