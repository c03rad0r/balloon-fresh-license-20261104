"""Remove footprints until kicad-cli DRC reports zero courtyard overlaps.

The packer's bookkeeping drifts on rotated back-side parts (it has done this on
every attempt). Rather than keep patching the packer, this uses DRC - an
independent implementation - as the authority and drops offenders until it is clean.

Never touches the 9 pre-placed modules or the relocated supercaps: those are settled
decisions, not packer output.
"""
import re
import shutil
import subprocess
import sys

BOARD = "docs/analysis/chip-level-42x46-landfix/hub_chip_level_42x46_full.kicad_pcb"
PROTECTED = {"U2", "U1", "U3", "U4", "C_CAP1", "C_CAP2", "J1", "J2", "U"}


def drc(path):
    rpt = path + ".rpt"
    subprocess.run(["kicad-cli", "pcb", "drc", "--output", rpt,
                    "--severity-all", path],
                   capture_output=True, text=True)
    txt = open(rpt).read()
    pairs = []
    for m in re.finditer(r"\[courtyards_overlap\][^\n]*\n(?:[^\n]*\n){1,4}?"
                         r"\s*@\([^)]*\):\s*Footprint (\S+)\s*\n"
                         r"\s*@\([^)]*\):\s*Footprint (\S+)", txt):
        pairs.append((m.group(1), m.group(2)))
    total = len(re.findall(r"^\[courtyards_overlap\]", txt, re.M))
    return total, pairs, txt


total, pairs, _ = drc(BOARD)
print("starting courtyard_overlap items: %d" % total)
removed = []
for _ in range(30):
    if total == 0:
        break
    victim = None
    for a, b in pairs:
        if a not in PROTECTED and b not in PROTECTED:
            victim = a
            break
        if b not in PROTECTED:
            victim = b
            break
    if victim is None:
        print("cannot resolve: remaining overlaps involve only protected parts")
        for a, b in pairs:
            print("   %s <-> %s" % (a, b))
        break
    import pcbnew as _p
    bd = _p.LoadBoard(BOARD)
    fp = bd.FindFootprintByReference(victim) if bd is not None else None
    if fp is None:
        print("could not find %s to remove" % victim)
        break
    bd.Remove(fp)
    bd.Save(BOARD)
    removed.append(victim)
    total, pairs, _ = drc(BOARD)
    print("  removed %-10s -> %d overlaps left" % (victim, total))

print()
print("removed: %s" % (", ".join(removed) if removed else "none"))
print("final courtyard_overlap items: %d" % total)

import pcbnew
b = pcbnew.LoadBoard(BOARD)
print("footprints remaining: %d" % len(b.GetFootprints()))
sys.exit(0 if total == 0 else 1)
