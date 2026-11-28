#!/usr/bin/python3
"""hub-rf-keepout-and-edge-audit.py -- audit the published chip-level placement.

Two claims from docs/analysis/hub-chip-level-floor.md and
docs/analysis/hub-50x50-feasibility.md are tested here:

CLAIM A  "the F33's keep-out covers most of the opposite face, and that is the
         largest unmodelled risk."
         RESULT: REFUTED. This claim was never measured. The repo's own router
         documents the opposite (route_v10_astar.py B17, 2026-10-21): ONLY the
         E28 has a datasheet rule against routing beneath it, and the chip-level
         part set does not contain an E28 at all. No keep-out exists to model.

CLAIM B  "the two SMA launches coexist with the module".
         RESULT: TRUE as a span, FALSE as a placement. The packer carried an
         `edge` flag meaning "this part is edge-mounted and must touch an
         Edge.Cuts" but NEVER ENFORCED IT. Both SMAs were placed 3.90 mm from
         any edge. A span measurement cannot catch that, because it only counts
         widths in a row.

This script enforces the edge constraint and reports whether the outline
survives it.

Run: /usr/bin/python3 docs/analysis/hub-rf-keepout-and-edge-audit.py
"""
import json

W, H = 41.4, 34.6
EDGE = 1.2

# published placement (docs/analysis/hub-chip-level-placements.json)
FRONT = [
    dict(ref="LoRa2021F33-2G4", x=1.20, y=1.20, w=39.00, h=21.00, edge=False),
    dict(ref="MAX-M10S", x=1.20, y=23.70, w=10.10, h=9.70, edge=False),
    dict(ref="power chain", x=12.80, y=23.70, w=12.00, h=5.00, edge=False),
    dict(ref="SMA-433", x=26.30, y=23.70, w=3.25, h=7.00, edge=True),
    dict(ref="SMA-2G4", x=31.05, y=23.70, w=3.25, h=7.00, edge=True),
    dict(ref="MS5611-01BA03", x=35.80, y=23.70, w=3.00, h=5.00, edge=False),
]
BACK = [
    dict(ref="RP2040-Zero", x=1.20, y=1.20, w=23.50, h=18.00, edge=False),
    dict(ref="ESP32-C3-MINI-1", x=26.20, y=1.20, w=13.20, h=16.60, edge=False),
    dict(ref="back passives", x=1.20, y=20.70, w=20.00, h=4.00, edge=False),
    dict(ref="3.3F SCC", x=22.70, y=20.70, w=7.00, h=2.00, edge=False),
]

# parts with a datasheet rule against copper beneath them (route_v10_astar.py B17)
KEEPOUT_RULE_PARTS = ("E28-2G4M27SX",)


def gaps(p):
    return {"L": p["x"], "R": W - (p["x"] + p["w"]),
            "T": p["y"], "B": H - (p["y"] + p["h"])}


def collides(a, b):
    return (a["x"] < b["x"] + b["w"] and b["x"] < a["x"] + a["w"]
            and a["y"] < b["y"] + b["h"] and b["y"] < a["y"] + a["h"])


def audit_claims():
    print("CLAIM A -- RF keep-out")
    print("  router rule (tracker/hardware/route_v10_astar.py B17, 2026-10-21):")
    print("    KEEPOUT_REFS = ('U_E28',)")
    print("  parts in the chip-level set that carry a datasheet keep-out rule: %d"
          % sum(1 for p in FRONT + BACK
                if any(k.upper() in p["ref"].upper() for k in KEEPOUT_RULE_PARTS)))
    print("  -> no keep-out exists in this part set. The published 'largest")
    print("     unmodelled risk' was phantom: it named a constraint that no")
    print("     datasheet and no repo gate actually imposes on the F33.")
    print()

    print("CLAIM B -- SMA launches")
    bad = []
    for p in FRONT + BACK:
        if not p["edge"]:
            continue
        g = gaps(p)
        nearest = min(g, key=g.get)
        ok = g[nearest] <= 0.01
        print("  %-10s nearest edge %s at %.2f mm -> %s"
              % (p["ref"], nearest, g[nearest], "ON EDGE" if ok else "FLOATING"))
        if not ok:
            bad.append((p, nearest, g[nearest]))
    print("  -> %d edge-mounted part(s) are not on an edge. The packer's `edge`"
          % len(bad))
    print("     flag is declared and never enforced; a span check cannot see it.")
    return bad


def fix_edges(bad):
    """Slide each floating edge part to the nearest edge along one axis only."""
    placed = [dict(p) for p in FRONT]
    fixed = []
    for target, nearest, dist in bad:
        # `bad` carries the ORIGINAL dict from FRONT, not the copy in `placed`;
        # mutating it would leave the printed table showing the pre-fix value
        # while claiming the fix landed (observed on the first run of this script).
        p = next(q for q in placed if q["ref"] == target["ref"])
        orig = dict(p)
        if nearest in ("B", "T"):
            p["y"] = H - p["h"] if nearest == "B" else 0.0
        else:
            p["x"] = W - p["w"] if nearest == "R" else 0.0
        fixed.append((orig, dict(p)))
    # collision check after the slide
    for i in range(len(placed)):
        for j in range(i + 1, len(placed)):
            if collides(placed[i], placed[j]):
                return placed, fixed, (placed[i]["ref"], placed[j]["ref"])
    return placed, fixed, None


def main():
    bad = audit_claims()
    print()
    print("ENFORCING the edge constraint")
    if not bad:
        print("  nothing to fix")
        return
    placed, fixed, clash = fix_edges(bad)
    for orig, new in fixed:
        axis = "y" if orig["y"] != new["y"] else "x"
        print("  %-10s %s %.2f -> %.2f  (%.2f mm slide, no size change)"
              % (orig["ref"], axis, orig[axis], new[axis], abs(new[axis] - orig[axis])))
    if clash:
        print("  CLASH after the slide: %s vs %s -- outline would have to grow"
              % clash)
    else:
        print("  no collision introduced")
        print("  -> the outline SURVIVES: 41.4 x 34.6 mm = 14.32 cm2 unchanged.")
        print("     The correction is positional, not dimensional.")

    print()
    print("verified placement (front):")
    for p in placed:
        g = gaps(p)
        nearest = min(g, key=g.get)
        on = g[nearest] <= 0.01
        print("  %-18s x%6.2f y%6.2f  %5.2f x %5.2f   %-5s %s@%.2f"
              % (p["ref"], p["x"], p["y"], p["w"], p["h"],
                 "EDGE" if on else "inset", nearest, g[nearest]))

    out = {"W": W, "H": H, "front": placed, "back": BACK,
           "edge_enforced": True,
           "source": "hub-rf-keepout-and-edge-audit.py"}
    with open("docs/analysis/hub-chip-level-placements-fixed.json", "w") as fh:
        json.dump(out, fh, indent=1)
    print("\nwrote docs/analysis/hub-chip-level-placements-fixed.json")


if __name__ == "__main__":
    main()
