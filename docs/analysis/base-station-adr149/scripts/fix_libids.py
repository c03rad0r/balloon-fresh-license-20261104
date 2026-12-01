"""Set library nicknames on the swapped-in footprints.

WHY
    pcbnew.FootprintLoad() returns a footprint whose FPID has a name but no library
    NICKNAME. The board then carries parts whose identity is "HOPERF_RFM9XW_SMD" while
    every other part is "balloon_flight:HOPERF_RFM9XW_SMD", and the pad-audit gate
    correctly refuses the commit: the netlist names a library and the board does not.

    This is not pedantry. The nickname is how a board says WHERE a footprint came from;
    without it, re-annotating or updating the board from the schematic cannot resolve the
    part, and a fab house reading the assembly data sees an unowned footprint.
"""
import sys

import pcbnew

IN_BOARD = "docs/analysis/base-station-adr149/base_station_mh_connected.kicad_pcb"
OUT_BOARD = "docs/analysis/base-station-adr149/base_station_mh_holes.kicad_pcb"

NICKNAMES = {
    "HOPERF_RFM9XW_SMD": "balloon_flight",
    "MountingHole_3.2mm_M3": "MountingHole",
}


def main():
    b = pcbnew.LoadBoard(IN_BOARD)
    if b is None:
        print("REFUSED: %s did not load" % IN_BOARD)
        return 2

    fixed = 0
    for fp in b.GetFootprints():
        name = str(fp.GetFPID().GetLibItemName())
        nick = str(fp.GetFPID().GetLibNickname())
        if nick:
            continue
        new_nick = NICKNAMES.get(name)
        if new_nick is None:
            print("  %-12s %-28s NO NICKNAME and none known -- needs a decision"
                  % (fp.GetReference(), name))
            continue
        fpid = pcbnew.LIB_ID(new_nick, name)
        fp.SetFPID(fpid)
        got = fp.GetFPID()
        print("  %-12s %s:%s" % (fp.GetReference(), got.GetLibNickname(), got.GetLibItemName()))
        fixed += 1

    # assert, from the objects, that no footprint is left without a nickname
    missing = [str(f.GetReference()) for f in b.GetFootprints()
               if not str(f.GetFPID().GetLibNickname())]
    print("\nfixed %d footprint ID(s); still missing a nickname: %s"
          % (fixed, missing or "none"))
    if missing:
        print("REFUSED: unresolved footprint identity -- the pad-audit gate would (rightly)"
              " refuse this board.")
        return 1

    b.Save(OUT_BOARD)
    print("saved %s" % OUT_BOARD)
    return 0


if __name__ == "__main__":
    sys.exit(main())
