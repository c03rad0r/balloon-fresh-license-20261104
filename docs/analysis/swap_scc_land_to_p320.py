#!/usr/bin/python3
"""swap_scc_land_to_p320.py -- put the datasheet P3.20 land on the #596 board.

Resolves the live conflict: the repo now carries TWO supercap land answers.

  tracker/hardware/footprints/scc/CP_Radial_D8.0mm_P3.20mm_SCC  -- pitch 3.200, drill 0.700
  .../CP_Radial_D8.0mm_P3.50mm                                 -- pitch 3.500, drill 0.800

The authority is the manufacturer mechanical table (AVX TDS-SC-0001 Rev 11):
D=8 -> P=3.2 mm, lead d=0.6 mm. #596 chose P3.50 as "the nearest canonical KiCad
part"; that argument expired when the correct land was built, so the 3.50 land is
superseded.

This script replaces only the two C_CAP footprints. It does NOT route, move
anything else, or touch the outline.

pcbnew traps this had to avoid (both measured in #596):
  * Footprint.Flip() SEGFAULTS before the footprint is added to a board.
  * SetLayer(B_Cu) is NOT a flip: it leaves F.Courtyard/F.Silkscreen/F.Fab on the
    front, which produced a phantom courtyard collision with U3.

Run: /usr/bin/python3 docs/analysis/swap_scc_land_to_p320.py [--apply]
"""
import math
import os
import sys

import pcbnew

BOARD = "docs/analysis/chip-level-42x38-landfix/hub_chip_level_42x38_landfixed.kicad_pcb"
PRETTY = "tracker/hardware/footprints/scc"
NAME = "CP_Radial_D8.0mm_P3.20mm_SCC"
TARGET_REFS = ("C_CAP1", "C_CAP2")


def pad_pitch(fp):
    ps = [p.GetPosition() for p in fp.Pads()]
    if len(ps) < 2:
        return 0.0
    return math.hypot(pcbnew.ToMM(ps[1].x - ps[0].x), pcbnew.ToMM(ps[1].y - ps[0].y))


def main():
    apply = "--apply" in sys.argv
    board = pcbnew.LoadBoard(BOARD)
    if board is None:
        raise SystemExit("REFUSED: cannot load %s" % BOARD)

    print("board: %s  (%d footprints)" % (BOARD, len(list(board.GetFootprints()))))
    print()

    for ref in TARGET_REFS:
        old = next((f for f in board.GetFootprints() if str(f.GetReference()) == ref), None)
        if old is None:
            print("  %s: NOT FOUND -- refusing to guess" % ref)
            raise SystemExit(1)

        cur_pitch = pad_pitch(old)
        cur_fp = str(old.GetFPID().GetLibItemName())
        print("  %s: %s  pitch %.3f" % (ref, cur_fp, cur_pitch))

        # net map by pad number, so connectivity survives the swap
        netmap = {str(p.GetNumber()): p.GetNetCode() for p in old.Pads()}
        pos = old.GetPosition()
        orient = old.GetOrientation()
        flipped = old.IsFlipped()
        value = str(old.GetValue())

        if not apply:
            print("        would replace with %s (pitch 3.200), nets %s"
                  % (NAME, netmap))
            continue

        # capture for verification, then remove
        board.Remove(old)

        new = pcbnew.FootprintLoad(PRETTY, NAME)
        if new is None:
            raise SystemExit("REFUSED: cannot load %s/%s" % (PRETTY, NAME))

        new.SetPosition(pos)
        new.SetOrientation(orient)
        new.SetReference(ref)
        new.SetValue(value)
        # add BEFORE Flip -- Flip() segfaults on a footprint with no board
        board.Add(new)
        if flipped:
            new.Flip(new.GetPosition(), False)

        for p in new.Pads():
            n = str(p.GetNumber())
            if n in netmap:
                p.SetNetCode(netmap[n])

        print("        -> %s  pitch %.3f  flipped=%s  nets %s"
              % (str(new.GetFPID().GetLibItemName()), pad_pitch(new),
                 new.IsFlipped(),
                 {str(p.GetNumber()): p.GetNetname() for p in new.Pads()}))

    if not apply:
        print("\nDRY RUN. Re-run with --apply to write.")
        return 0

    board.Save(BOARD)
    print("\nSAVED %s" % BOARD)

    # re-verify from the saved file, not from memory
    chk = pcbnew.LoadBoard(BOARD)
    print("\nverification, re-loaded from disk:")
    ok = True
    for ref in TARGET_REFS:
        f = next((x for x in chk.GetFootprints() if str(x.GetReference()) == ref), None)
        p = pad_pitch(f) if f else 0
        good = abs(p - 3.2) <= 0.05
        ok = ok and good
        print("  %-8s %-34s pitch %.3f  %s"
              % (ref, str(f.GetFPID().GetLibItemName()), p, "OK" if good else "WRONG"))
    print("\nRESULT: %s" % ("PASS" if ok else "FAIL"))
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
