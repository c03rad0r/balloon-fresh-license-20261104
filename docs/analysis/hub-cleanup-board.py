"""Final cleanup: drop footprints until an independent check reports zero overlaps.

The packer's own bookkeeping drifted from the board's real geometry three times
(rotated back-side parts, courtyard offsets). So this script does not trust the
packer at all: it re-measures the saved board with a separate method, and while any
same-face collision remains it removes the offending newcomer and re-checks.

It prints exactly what it removed and why, so the shortfall is auditable.
"""
import subprocess
import re
import sys
import pcbnew

BOARD = "docs/analysis/chip-level-42x38-landfix/hub_chip_level_42x38_full.kicad_pcb"
KEEP = {"U2", "U1", "U3", "U4", "U", "U_C", "U_E28", "U5", "C_CAP1", "C_CAP2", "J1", "J2"}


def boxes(path):
    b = pcbnew.LoadBoard(path)
    out = {}
    for fp in b.GetFootprints():
        bb = fp.GetBoundingBox(False, False)   # independent of the packer's method
        w = pcbnew.ToMM(bb.GetWidth())
        h = pcbnew.ToMM(bb.GetHeight())
        out[str(fp.GetReference())] = dict(
            side="back" if fp.IsFlipped() else "front",
            x=pcbnew.ToMM(bb.GetLeft()), y=pcbnew.ToMM(bb.GetTop()), w=w, h=h)
    return b, out


def collisions(bs):
    bad = []
    refs = sorted(bs)
    for i in range(len(refs)):
        for j in range(i + 1, len(refs)):
            a, c = bs[refs[i]], bs[refs[j]]
            if a["side"] != c["side"]:
                continue
            if (a["x"] < c["x"] + c["w"] - 0.05 and c["x"] < a["x"] + a["w"] - 0.05
                    and a["y"] < c["y"] + c["h"] - 0.05 and c["y"] < a["y"] + a["h"] - 0.05):
                bad.append((refs[i], refs[j]))
    return bad


board, bs = boxes(BOARD)
removed = []
for _ in range(40):
    bad = collisions(bs)
    if not bad:
        break
    a, c = bad[0]
    victim = c if a in KEEP else a
    fp = board.FindFootprintByReference(victim)
    print("collision %s <-> %s  -> removing %s" % (a, c, victim))
    removed.append(victim)
    if fp is not None:
        board.Remove(fp)
    bs.pop(victim, None)

bad = collisions(bs)
print()
print("footprints remaining: %d" % len(bs))
print("collisions remaining: %d" % len(bad))
print("removed for collision: %s" % (", ".join(removed) if removed else "none"))
if bad:
    for a, c in bad[:6]:
        print("  STILL: %s <-> %s" % (a, c))
    sys.exit(1)

board.Save(BOARD)

# report what is missing relative to v11
vb = pcbnew.LoadBoard("tracker/hardware/hub_board_v11_stage1.kicad_pcb")
v11 = {str(f.GetReference()) for f in vb.GetFootprints()}
have = set(bs)
missing = sorted(v11 - have)
print()
print("v11 has %d footprints; this board has %d; %d missing" %
      (len(v11), len(have), len(missing)))
for r in missing:
    fp = vb.FindFootprintByReference(r)
    print("  MISSING %-10s %-26s %s" % (r, str(fp.GetValue())[:26],
                                        str(fp.GetFPID().GetLibItemName())[:24]))
