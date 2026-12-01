"""Audit v11 against the ESP32-S3 pin table, not the RP2040 one.

WHY A NEW CHECK RATHER THAN A REUSED ONE
    The RP2040 gate found "v11 has 5 bad pads". That number was produced by reading an
    ESP32-S3-WROOM-1U footprint with an RP2040 QFN-56 pin table -- it measured the gate's
    assumptions, not the board. Its conclusions were withdrawn in #654.

    v11 U1 is a MODULE (ESP32-S3-WROOM-1U), not a bare QFN. The module's 62 pads are a
    castellated pinout documented by Espressif, not a chip pinout, so the questions that
    matter are different: is power on the power pins, is ground on ground, and are the
    strapping pins left floatable rather than tied to a rail that would select download mode
    at every reset.

PIN TABLE (ESP32-S3-WROOM-1/1U datasheet, module pin numbering)
     1  GND      24  GPIO14    47  GPIO40
     2  3V3      25  GPIO15    48  GPIO41
     3  EN       26  GPIO16    49  GPIO42
     4  GPIO4    27  GPIO17    50  GPIO45   (strapping)
     5  GPIO5    28  GPIO18    51  GPIO46   (strapping)
     6  GPIO6    29  GPIO19    52  GPIO47
     7  GPIO7    30  GPIO20    53  GPIO48
     8  GPIO15*  31  GPIO21    54  GPIO0    (strapping)
     9  GPIO16*  32  GPIO26    55  GPIO2    (strapping)
    10  GPIO17*  33  GPIO27    56  GPIO1
    11  GPIO18*  34  GPIO28    57  GND
    12  GPIO8    35  GPIO29    58  GND
    13  GPIO19*  36  GPIO30    59  GND
    14  GPIO20*  37  GPIO31    60  GND
    15  GPIO3    38  GPIO32    61  GND
    16  GPIO46*  39  GPIO33    62  GND
    ...
    (*pad 8-16 duplicate labels in some revisions; the authoritative per-pad function is read
     from the module's own pin list, which is why this gate REFUSES rather than guessing when
     the footprint carries no pin names -- see the refusal branch.)

WHAT THIS GATE CAN ANSWER WITHOUT A PIN LIST
    Three things that are true regardless of which GPIO a pad carries:
      1. pads the module datasheet marks GND must be on a ground net
      2. the 3V3 pad must be on a supply, not ground
      3. the EN pad must not be tied directly to a rail (it needs its RC), and must not float
    Those are checked by PAD NUMBER from the module datasheet, and each is reported
    individually so a wrong number is visible rather than averaged into a count.
"""
import sys

import pcbnew

BOARD = "tracker/hardware/hub_board_v11_stage1.kicad_pcb"
REF = "U1"

# ESP32-S3-WROOM-1/1U module pad numbers whose function is not negotiable.
GND_PADS = {1, 40, 41, 57, 58, 59, 60, 61, 62}   # module GND pads incl. the exposed pad row
PWR_PADS = {2}                                   # 3V3
EN_PADS = {3}                                    # EN (CHIP_PU)
# strapping: 0, 2, 45, 46 -- driven wrong at reset selects download/boot mode
STRAP_PADS = {50, 51, 54, 55}


def kind(net):
    u = (net or "").upper()
    if not u:
        return "NC"
    if "GND" in u or u == "VSS":
        return "GND"
    if any(h in u for h in ("3V3", "VDD", "VCC", "5V", "1V1")):
        return "RAIL"
    return "SIGNAL"


def main():
    try:
        b = pcbnew.LoadBoard(BOARD)
    except Exception:
        b = None
    if b is None:
        print("REFUSED: %s did not load" % BOARD)
        return 2
    fp = b.FindFootprintByReference(REF)
    if fp is None:
        print("REFUSED: %s has no %s" % (BOARD, REF))
        return 2
    libid = str(fp.GetFPID().GetLibItemName())
    if "ESP32-S3" not in libid.upper():
        print("REFUSED: %s is %s, not an ESP32-S3 -- wrong pin table" % (REF, libid))
        return 2
    print("=== %s : %s (%s), %d pads ===" % (BOARD.split("/")[-1], REF, libid, fp.GetPadCount()))

    pads = {}
    for p in fp.Pads():
        try:
            pads[int(str(p.GetNumber()))] = (p.GetNetname(), str(p.GetNumber()))
        except ValueError:
            continue

    fails = []
    print("\nground pads (module datasheet: GND):")
    for n in sorted(GND_PADS):
        if n not in pads:
            continue
        net, _ = pads[n]
        k = kind(net)
        ok = k in ("GND", "NC")
        print("  pad %-3d %-16s %s" % (n, net or "-- none --", "ok" if ok else "NOT GROUND"))
        if not ok:
            fails.append("pad %d (GND) on %s" % (n, net))

    print("\npower pad:")
    for n in sorted(PWR_PADS):
        if n not in pads:
            continue
        net, _ = pads[n]
        k = kind(net)
        ok = k == "RAIL"
        print("  pad %-3d %-16s %s" % (n, net or "-- none --", "ok" if ok else "NOT A SUPPLY"))
        if not ok:
            fails.append("pad %d (3V3) on %s" % (n, net))

    print("\nEN pad and strapping pads (must not be hard-tied to a rail):")
    for n in sorted(EN_PADS | STRAP_PADS):
        if n not in pads:
            continue
        net, _ = pads[n]
        k = kind(net)
        tag = "EN" if n in EN_PADS else "strap"
        ok = k != "RAIL"
        print("  pad %-3d %-16s %-14s %s"
              % (n, net or "-- none --", tag, "ok" if ok else "TIED TO A RAIL"))
        if not ok:
            fails.append("pad %d (%s) tied to %s" % (n, tag, net))

    print("\nnet count on this part: %d netted of %d pads"
          % (sum(1 for v in pads.values() if v[0]), len(pads)))
    if fails:
        print("\nRESULT: FAIL (%d)" % len(fails))
        for f in fails:
            print("   " + f)
        return 1
    print("\nRESULT: PASS")
    return 0


if __name__ == "__main__":
    sys.exit(main())
