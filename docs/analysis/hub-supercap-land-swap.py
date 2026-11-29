"""Replace the supercap land pattern, preserving position/rotation/side.

pcbnew 9.0.9 hazards measured while building this (all silent, exit 139):
  * FOOTPRINT.Flip() faults if called BEFORE the footprint is added to a board
    - it must be added first, then flipped
  * board.Save() faulted in one probe; pcbnew.SaveBoard(path, board) is used
  * a footprint "flipped" only by SetLayer(B_Cu) leaves its F.CrtYd/F.SilkS
    graphics on the front layers, so DRC reports a front-face courtyard
    collision with whatever sits on the other side. The graphics must be
    mirrored to the B.* layers, which is what Flip() does.

Usage: swap_supercap_land.py <in.kicad_pcb> <out.kicad_pcb> <libdir> [refs]
"""
import os
import sys
import math
import pcbnew

IN, OUT, LIBDIR = sys.argv[1], sys.argv[2], sys.argv[3]
TARGETS = sys.argv[4].split(",") if len(sys.argv) > 4 else ["C_CAP1", "C_CAP2"]
NEW_NAME = "CP_Radial_D8.0mm_P3.50mm"

mod = os.path.join(LIBDIR, NEW_NAME + ".kicad_mod")
if not os.path.exists(mod):
    sysp = "/usr/share/kicad/footprints/Capacitor_THT.pretty/" + NEW_NAME + ".kicad_mod"
    if not os.path.exists(sysp):
        raise SystemExit("footprint not found: %s" % mod)
    mod, LIBDIR = sysp, os.path.dirname(sysp)

print("footprint : %s" % mod)
b = pcbnew.LoadBoard(IN)
print("loaded    : %s (%d footprints)" % (os.path.basename(IN), len(b.GetFootprints())))
io = pcbnew.PCB_IO_KICAD_SEXPR()

rows = []
for ref in TARGETS:
    old = b.FindFootprintByReference(ref)
    if old is None:
        print("  %s not found" % ref)
        continue
    old_lib = str(old.GetFPID().GetLibItemName())
    val = str(old.GetValue())
    pos = old.GetPosition()
    ori = old.GetOrientation()
    was_flipped = bool(old.IsFlipped())
    op = list(old.Pads())
    old_pitch = None
    if len(op) >= 2:
        a, c = op[0].GetPosition(), op[-1].GetPosition()
        old_pitch = math.hypot(pcbnew.ToMM(c.x - a.x), pcbnew.ToMM(c.y - a.y))

    newfp = io.FootprintLoad(LIBDIR, NEW_NAME)
    # ADD FIRST - Flip() faults on an unattached footprint
    b.Add(newfp)
    newfp.SetReference(ref)
    newfp.SetValue(val)
    newfp.SetPosition(pos)
    newfp.SetOrientation(ori)
    if was_flipped:
        newfp.Flip(newfp.GetPosition(), False)
    b.Remove(old)

    np_ = list(newfp.Pads())
    new_pitch = None
    if len(np_) >= 2:
        a, c = np_[0].GetPosition(), np_[-1].GetPosition()
        new_pitch = math.hypot(pcbnew.ToMM(c.x - a.x), pcbnew.ToMM(c.y - a.y))
    crt = sorted({g.GetLayerName() for g in newfp.GraphicalItems()
                  if "CrtYd" in g.GetLayerName()})
    rows.append((ref, old_lib, old_pitch, new_pitch,
                 pcbnew.ToMM(np_[0].GetSize().x),
                 pcbnew.ToMM(np_[0].GetDrillSize().x),
                 was_flipped, bool(newfp.IsFlipped()), ",".join(crt) or "-"))

pcbnew.SaveBoard(OUT, b)
print("wrote     : %s" % OUT)
print()
print("REPLACEMENTS")
for r in rows:
    print("  %-8s %-28s pitch %5s -> pitch %.2f  pad %.2f  drill %.2f  %s->%s  crtyd %s"
          % (r[0], r[1][:28], ("%.2f" % r[2]) if r[2] else "?", r[3] or -1,
             r[4], r[5], "BACK" if r[6] else "front",
             "BACK" if r[7] else "front", r[8]))
