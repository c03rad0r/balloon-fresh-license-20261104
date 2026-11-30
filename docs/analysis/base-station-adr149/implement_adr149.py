"""Base station: remove the RF chain ADR-149 retired, then re-pack and measure.

WHY THIS IS THE RIGHT NEXT STEP
    ADR-149 (accepted 2026-11-11) retired the entire analogue receive chain in favour of a
    purchased SX1276-class SPI module. The board of record still has all of it. So this is
    not a design decision -- the decision is already made and simply was never implemented
    in geometry. Removing it is compliance work, not judgement, which is exactly the kind
    of step that should be done before anything speculative.

WHAT RETIRES, AND WHY (ADR-149 D2/D3)
    The 433 MHz front end becomes a module on SMA. No RF copper is laid out on this board.
    That retires the detector, the VGA, the two SAW filters, both bias tees, the LNA switch
    and its current-set resistor, the directional coupler, the masthead coax feed, and the
    decoupling that existed only to serve those parts.

WHAT STAYS
    The digital core (RP2040 + QSPI flash + crystal + its decoupling), the power tree
    (buck, LDO, reverse-polarity and TVS protection, bulk caps), the connectors, the test
    points, and the two SMA sockets that the purchased modules will use.

MEASUREMENT DISCIPLINE
    The packer is not the authority. Every candidate placement is verified against the real
    board by re-reading courtyards, and the final verdict is kicad-cli DRC. Courtyard
    overlaps must reach 0 before any area figure is quoted.
"""
import os
import re
import subprocess
import sys
from collections import Counter

import pcbnew

SRC = "tracker/hardware/base_station/base_station_v1_placed_v2.kicad_pcb"
OUT_DIR = "docs/analysis/base-station-adr149"
EDGE, GAP, RES = 1.20, 0.30, 0.25

# ADR-149 D2/D3 -- the purchased-module decision retires every part of the analogue path.
RETIRE = {
    # AD8318 log detector and its decoupling
    "U_DET", "C_DET1", "C_DET2", "FB_DET",
    # ADL5240 variable-gain amplifier and its decoupling
    "U_VGA", "C_VGA1", "C_VGA2", "FB_VGA",
    # SAW band-pass filters
    "FLT_433_A", "FLT_433_B",
    # bias tees and the masthead coax feed that carried DC-over-coax
    "TEE1", "TEE2", "J_LNA_FEED",
    # LNA load switch, its current-set resistor, and the DC-injection network
    "Q_LNA_SW", "R_LNA_ILIM", "C_LNA1", "C_LNA2",
    # directional coupler tap
    "C_TAP",
}

b = pcbnew.LoadBoard(SRC)
assert b is not None, "base station board failed to load"

# ---- PHASE 1: drop zone fills, save, reload -------------------------------------------
# A placement board must not carry copper fills. A stale GND plane keeps the coordinates it was
# filled at and shorts to every pad that moves underneath it -- measured 2026-11-30 as 77
# clearance violations all reporting "actual 0.0000 mm". ADR-120 R3.
if b.Zones():
    print("phase 1: dropping %d zone(s) before any placement work" % len(b.Zones()))
    z0 = list(b.Zones())
    for z in z0:
        b.Remove(z)
    del z0
    _P1 = "/tmp/_phase1_adr149.kicad_pcb"
    b.Save(_P1)
    del b
    b = pcbnew.LoadBoard(_P1)
    print("phase 1 done: %d zone(s) remain" % len(b.Zones()))

edge = [x for x in b.GetDrawings() if x.GetLayer() == pcbnew.Edge_Cuts]
e = edge[0]
st, en = e.GetStart(), e.GetEnd()
X0 = pcbnew.ToMM(min(st.x, en.x)); Y0 = pcbnew.ToMM(min(st.y, en.y))
W0 = pcbnew.ToMM(abs(en.x - st.x)); H0 = pcbnew.ToMM(abs(en.y - st.y))
print("before: %.2f x %.2f = %.2f cm2, %d footprints"
      % (W0, H0, W0 * H0 / 100, len(b.GetFootprints())))


def cy_box(fp):
    pos = fp.GetPosition()
    px, py = pcbnew.ToMM(pos.x), pcbnew.ToMM(pos.y)
    for lay in ((pcbnew.B_CrtYd, pcbnew.F_CrtYd) if fp.IsFlipped()
                else (pcbnew.F_CrtYd, pcbnew.B_CrtYd)):
        try:
            c = fp.GetCourtyard(lay)
        except Exception:
            continue
        if c and c.OutlineCount():
            box = c.BBox()
            if box.GetWidth() > 0:
                return (pcbnew.ToMM(box.GetLeft()) - px, pcbnew.ToMM(box.GetTop()) - py,
                        pcbnew.ToMM(box.GetWidth()), pcbnew.ToMM(box.GetHeight()))
    box = fp.GetBoundingBox(False, False)
    return (pcbnew.ToMM(box.GetLeft()) - px, pcbnew.ToMM(box.GetTop()) - py,
            pcbnew.ToMM(box.GetWidth()), pcbnew.ToMM(box.GetHeight()))


# ---- measure what the retired set occupies, before deleting it ----
ret_area = 0.0
present = {str(f.GetReference()) for f in b.GetFootprints()}
missing = RETIRE - present
if missing:
    print("REFUSED: retire set names parts that are not on the board: %s" % ", ".join(sorted(missing)))
    sys.exit(2)
for fp in b.GetFootprints():
    if str(fp.GetReference()) in RETIRE:
        c = cy_box(fp)
        ret_area += c[2] * c[3]
print("retire set: %d parts, %.1f mm2 courtyard (%.1f%% of board)"
      % (len(RETIRE), ret_area, 100 * ret_area / (W0 * H0)))

# ---- delete. Two pcbnew traps avoided here: ----
#   (1) FindFootprintByReference() returns a stale SWIG proxy that has no `thisown`, so
#       Remove() raises AttributeError on it. The objects yielded by GetFootprints() are
#       live, so collect THOSE into a list and remove from that.
#   (2) Remove() while iterating GetFootprints() invalidates the list. So the iteration
#       completes and the list is materialised before anything is removed.
doomed = [f for f in b.GetFootprints() if str(f.GetReference()) in RETIRE]
assert len(doomed) == len(RETIRE), "expected %d to remove, found %d" % (len(RETIRE), len(doomed))
for fp in doomed:
    b.Remove(fp)
del doomed
b.BuildConnectivity()
print("after delete: %d footprints" % len(b.GetFootprints()))

# TRAP (measured 2026-11-30, reproduced): mutating footprints corrupts the BOARD's own SWIG
# bindings, not just the handles you captured. After Remove(), b.GetDrawings() raises
#   TypeError: 'SwigPyObject' object is not iterable
# and b.Remove() on a later zone crashed the interpreter in an earlier session. The working
# structure is three phases with a SAVE/RELOAD between each:
#     phase 1  drop zones      -> save -> reload
#     phase 2  retire RF parts -> save -> reload
#     phase 3  re-pack         -> save
# A placement-only board must not carry zone fills at all (ADR-120 R3): a stale GND fill keeps
# its old coordinates and shorts to every pad that moves underneath it.
_TMP = "/tmp/_phase2_adr149.kicad_pcb"
b.Save(_TMP)
del b
b = pcbnew.LoadBoard(_TMP)
print("reloaded after phase 2: %d footprints, %d drawings"
      % (len(b.GetFootprints()), len(list(b.GetDrawings()))))

# ---- re-pack the survivors into a smaller outline ----
keep = list(b.GetFootprints())
W = float(os.environ.get("W_TARGET", "62"))
H = float(os.environ.get("H_TARGET", "46"))

# TRAP (measured 2026-11-30): the `edge` list built BEFORE Remove() holds SWIG proxies that
# have gone stale -- reading .x on them raises
#   AttributeError: 'SwigPyObject' object has no attribute 'x'
# The footprint objects yielded by GetFootprints() survive, but DRAWING objects captured
# earlier do not. Fix: re-fetch the Edge.Cuts drawing from the board AFTER the removals,
# instead of reusing the pre-delete handles.
del edge
b.BuildConnectivity()
edge2 = [x for x in b.GetDrawings() if x.GetLayer() == pcbnew.Edge_Cuts]
if not edge2:
    print("REFUSED: no Edge.Cuts drawing survived the part removal")
    sys.exit(2)
for s in edge2:
    if s.GetShape() == pcbnew.SHAPE_T_RECT:
        s0 = s.GetStart()
        s.SetEnd(pcbnew.VECTOR2I(s0.x + int(pcbnew.FromMM(W)),
                                 s0.y + int(pcbnew.FromMM(H))))
s0, e0 = edge2[0].GetStart(), edge2[0].GetEnd()
W = pcbnew.ToMM(abs(e0.x - s0.x)); H = pcbnew.ToMM(abs(e0.y - s0.y))
print("target outline: %.2f x %.2f = %.2f cm2" % (W, H, W * H / 100))

nx, ny = int(W / RES) + 8, int(H / RES) + 8
occ = {s: [[False] * nx for _ in range(ny)] for s in ("front", "back")}


def block(side, box):
    g = occ[side]
    i0 = max(0, int((box[0] - GAP) / RES)); i1 = min(nx, int((box[0] + box[2] + GAP) / RES) + 2)
    j0 = max(0, int((box[1] - GAP) / RES)); j1 = min(ny, int((box[1] + box[3] + GAP) / RES) + 2)
    for j in range(j0, j1):
        row = g[j]
        for i in range(i0, i1):
            row[i] = True


def free_at(side, x, y, w, h):
    g = occ[side]
    i0 = max(0, int((x - GAP) / RES)); i1 = min(nx, int((x + w + GAP) / RES) + 2)
    j0 = max(0, int((y - GAP) / RES)); j1 = min(ny, int((y + h + GAP) / RES) + 2)
    for j in range(j0, j1):
        row = g[j]
        for i in range(i0, i1):
            if row[i]:
                return False
    return True


def board_overlaps(ref, side):
    """The board is the authority; the grid is only a hint."""
    fp = b.FindFootprintByReference(ref)
    if fp is None:
        return []
    c = cy_box(fp)
    p = fp.GetPosition()
    mine = (pcbnew.ToMM(p.x) + c[0], pcbnew.ToMM(p.y) + c[1], c[2], c[3])
    hits = []
    for o in b.GetFootprints():
        orf = str(o.GetReference())
        if orf == ref:
            continue
        if ("back" if o.IsFlipped() else "front") != side:
            continue
        oc = cy_box(o)
        op = o.GetPosition()
        t = (pcbnew.ToMM(op.x) + oc[0], pcbnew.ToMM(op.y) + oc[1], oc[2], oc[3])
        if (mine[0] < t[0] + t[2] - 0.01 and t[0] < mine[0] + mine[2] - 0.01
                and mine[1] < t[1] + t[3] - 0.01 and t[1] < mine[1] + mine[3] - 0.01):
            hits.append(orf)
    return hits


def commit(fp, side):
    c = cy_box(fp)
    p = fp.GetPosition()
    block(side, (pcbnew.ToMM(p.x) + c[0], pcbnew.ToMM(p.y) + c[1], c[2], c[3]))


def place(fp, ref):
    tht = any(p.GetAttribute() == pcbnew.PAD_ATTRIB_PTH for p in fp.Pads())
    sides = ("front",) if tht else ("front", "back")
    for side in sides:
        for rot in (0.0, 90.0, 180.0, 270.0):
            flipped = False
            if side == "back":
                fp.Flip(fp.GetPosition(), False)
                flipped = True
            fp.SetOrientationDegrees(rot)
            c = cy_box(fp)
            w, h = c[2], c[3]
            y = EDGE
            while y + h <= H - EDGE:
                x = EDGE
                while x + w <= W - EDGE:
                    if free_at(side, x, y, w, h):
                        fp.SetPosition(pcbnew.VECTOR2I(
                            int(pcbnew.FromMM(x + X0 - c[0])),
                            int(pcbnew.FromMM(y + Y0 - c[1]))))
                        if not board_overlaps(ref, side):
                            commit(fp, side)
                            return True, side, rot
                    x += 0.5
                y += 0.5
            if flipped:
                fp.SetOrientationDegrees(0.0)
                fp.Flip(fp.GetPosition(), False)
    return False, None, None


keep.sort(key=lambda f: -max(cy_box(f)[2], cy_box(f)[3]))
fail = []
sides_used = Counter()
for fp in keep:
    ref = str(fp.GetReference())
    ok, side, rot = place(fp, ref)
    if ok:
        sides_used[side] += 1
    else:
        fail.append(ref)
print("placed %d of %d  (front %d / back %d)"
      % (len(keep) - len(fail), len(keep), sides_used["front"], sides_used["back"]))
if fail:
    print("FAILED: %s" % ", ".join(fail))

os.makedirs(OUT_DIR, exist_ok=True)
OUT = os.path.join(OUT_DIR, "base_station_adr149_%gx%g.kicad_pcb" % (W, H))
b.BuildConnectivity()
b.Save(OUT)

v = pcbnew.LoadBoard(OUT)
rpt = "/tmp/base_adr149_%g.rpt" % W
subprocess.run(["kicad-cli", "pcb", "drc", "--output", rpt, "--severity-all", OUT],
               capture_output=True, text=True)
c = Counter(re.findall(r"^\[([a-z_]+)\]", open(rpt).read(), re.M))
print("\nsaved %d footprints to %s" % (len(v.GetFootprints()), OUT))
print("DRC (the authority):")
for k in ("courtyards_overlap", "clearance", "shorting_items", "holes_co_located",
          "drill_out_of_range", "unconnected_items"):
    print("  %-24s %d" % (k, c.get(k, 0)))
hard = sum(c.get(k, 0) for k in ("courtyards_overlap", "clearance", "shorting_items"))
print("\nhard placement defects: %d" % hard)
sys.exit(0 if hard == 0 else 1)
