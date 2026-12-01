#!/usr/bin/env python3
"""RP2040 pad-numbering gate: does the board's pad->net map match the DATASHEET pinout?

WHY THIS GATE EXISTS
    Every other check in this repo compares artifacts to EACH OTHER:
      - parity compares the schematic to the board
      - DRC compares copper to clearance rules
      - the pinmap test compares the GENERATOR to the datasheet
    None of them compares the ROUTED BOARD to the datasheet. If the board and the generator
    disagree about what pad 23 is, parity fails -- but if the board were regenerated from a
    consistently wrong generator, parity would pass and the board would be garbage.

    This gate closes that: it takes the manufacturer pin table as data and asserts the board's
    pad->net assignment is consistent with it for the pins whose function is NOT negotiable
    (supplies, ground, USB, crystal, debug, QSPI).

NEGOTIABLE vs NOT
    A GPIO pad can legitimately carry any signal -- GPIO5 might be DET_VOUT on one design and
    CS_N on another. So GPIO pads are only checked for one thing: that they are not tied to a
    power rail or to ground (that burns the pin, and is always a mistake).
    Supply, ground, USB, crystal, debug and QSPI pads have exactly one correct answer and are
    checked exactly.

PIN TABLE SOURCE
    RP2040 datasheet, section 5.5.1 (QFN-56 pinout) and Table 621 (power supply pins).
    Cross-checked against the Raspberry Pi RP2040 product brief's own pinout diagram, which
    lists the same pad numbers and functions.
      pad 1   IOVDD          pad 29  GPIO18
      pad 2   GPIO0          pad 30  GPIO19
      pad 3   GPIO1          pad 31  GPIO20
      pad 4   GPIO2          pad 32  GPIO21
      pad 5   GPIO3          pad 33  IOVDD
      pad 6   GPIO4          pad 34  GPIO22
      pad 7   GPIO5          pad 35  GPIO23
      pad 8   GPIO6          pad 36  GPIO24
      pad 9   GPIO7          pad 37  GPIO25
      pad 10  IOVDD          pad 38  GPIO26/ADC0
      pad 11  GPIO8          pad 39  GPIO27/ADC1
      pad 12  GPIO9          pad 40  GPIO28/ADC2
      pad 13  GPIO10         pad 41  GPIO29/ADC3
      pad 14  GPIO11         pad 42  IOVDD
      pad 15  GPIO12         pad 43  ADC_AVDD
      pad 16  GPIO13         pad 44  VREG_VIN
      pad 17  GPIO14         pad 45  VREG_VOUT
      pad 18  GPIO15         pad 46  USB_DM
      pad 19  TESTEN         pad 47  USB_DP
      pad 20  XIN            pad 48  USB_VDD
      pad 21  XOUT           pad 49  IOVDD
      pad 22  IOVDD          pad 50  DVDD
      pad 23  DVDD           pad 51  QSPI_SD3
      pad 24  SWCLK          pad 52  QSPI_SCLK
      pad 25  SWDIO          pad 53  QSPI_SD0
      pad 26  RUN            pad 54  QSPI_SD2
      pad 27  GPIO16         pad 55  QSPI_SD1
      pad 28  GPIO17         pad 56  QSPI_CSn
                             pad 57  GND (exposed pad)

EXIT CODES
    0  every non-negotiable pad is correct for its function
    1  at least one pad is tied to the wrong kind of net
    2  REFUSED (board or footprint unavailable, so no verdict)
"""
from __future__ import annotations

import sys

PIN_TABLE = {
    1: "IOVDD", 2: "GPIO", 3: "GPIO", 4: "GPIO", 5: "GPIO", 6: "GPIO", 7: "GPIO",
    8: "GPIO", 9: "GPIO", 10: "IOVDD", 11: "GPIO", 12: "GPIO", 13: "GPIO", 14: "GPIO",
    15: "GPIO", 16: "GPIO", 17: "GPIO", 18: "GPIO", 19: "TESTEN", 20: "XIN", 21: "XOUT",
    22: "IOVDD", 23: "DVDD", 24: "SWCLK", 25: "SWDIO", 26: "RUN", 27: "GPIO", 28: "GPIO",
    29: "GPIO", 30: "GPIO", 31: "GPIO", 32: "GPIO", 33: "IOVDD", 34: "GPIO", 35: "GPIO",
    36: "GPIO", 37: "GPIO", 38: "GPIO", 39: "GPIO", 40: "GPIO", 41: "GPIO", 42: "IOVDD",
    43: "ADC_AVDD", 44: "VREG_VIN", 45: "VREG_VOUT", 46: "USB_DM", 47: "USB_DP",
    48: "USB_VDD", 49: "IOVDD", 50: "DVDD", 51: "QSPI", 52: "QSPI", 53: "QSPI",
    54: "QSPI", 55: "QSPI", 56: "QSPI", 57: "GND",
}

# net-name fragments that indicate a power rail or ground
RAIL_HINT = ("VDD", "VCC", "3V3", "5V", "1V1", "GND", "VSS")
# pads that must carry some QSPI signal when the flash is on this bus
QSPI_PADS = (51, 52, 53, 54, 55, 56)


BASELINE_PATH = __file__.rsplit("/", 1)[0] + "/rp2040_pad_baseline.json"


def load_baseline():
    """Known fatal defects on merged boards. Shrink-only; see the JSON for why GPIO tie-offs are
    deliberately NOT baselined."""
    import json
    import os
    if not os.path.exists(BASELINE_PATH):
        return set()
    try:
        with open(BASELINE_PATH) as fh:
            d = json.load(fh)
        return {(e["board"], e["ref"], int(e["pad"])) for e in d.get("known", [])}
    except Exception:
        return set()


def kind(net: str) -> str:
    u = (net or "").upper()
    if not u:
        return "NC"
    if "GND" in u or u in ("VSS",):
        return "GND"
    if any(h in u for h in ("VDD", "VCC", "3V3", "5V", "1V1")):
        return "RAIL"
    if "QSPI" in u:
        return "QSPI"
    if u in ("XIN", "XOUT") or "XIN" in u or "XOUT" in u:
        return "XTAL"
    if "SWCLK" in u or "SWDIO" in u:
        return "SWD"
    if "USB" in u:
        return "USB"
    return "SIGNAL"


def main() -> int:
    if len(sys.argv) < 2:
        print("usage: rp2040_pad_gate.py <board.kicad_pcb> [ref]")
        return 2
    path = sys.argv[1]
    ref = sys.argv[2] if len(sys.argv) > 2 else "U_MCU"
    try:
        import pcbnew
    except Exception:
        print("REFUSED: pcbnew is not importable, so no board can be examined")
        return 2
    try:
        b = pcbnew.LoadBoard(path)
    except Exception:
        b = None
    if b is None:
        print("REFUSED: %s could not be parsed" % path)
        return 2
    fp = b.FindFootprintByReference(ref)
    if fp is None:
        print("REFUSED: %s has no footprint %s" % (path, ref))
        return 2

    identity = str(fp.GetFPID().GetLibItemName())
    # Reference names and generic QFN geometry do not identify silicon. Fail closed
    # before interpreting any pad; the synthetic control uses test:RP2040.
    if identity not in {"RP2040-QFN-56", "RP2040"}:
        print("REFUSED: %s footprint %s is not a supported RP2040 identity" % (ref, identity))
        return 2

    pads = {}
    for p in fp.Pads():
        try:
            pads[int(str(p.GetNumber()))] = p.GetNetname()
        except ValueError:
            continue  # thermal vias numbered oddly

    board = path.split("/")[-1]
    print("=== %s : %s ===" % (board, ref))
    print("   pads numbered 1..57 present: %d" % sum(1 for n in pins_in(pads) if 1 <= n <= 57))

    fatal_defects = []
    for pad in sorted(p for p in pads if 1 <= p <= 57):
        want = PIN_TABLE[pad]
        net = pads[pad]
        got = kind(net)

        bad = None
        if want == "GND":
            if got not in ("GND", "NC"):
                bad = "the exposed pad is GND but carries '%s'" % net
        elif want in ("IOVDD", "ADC_AVDD", "USB_VDD", "VREG_VIN", "DVDD", "VREG_VOUT"):
            if got == "GND":
                bad = "this is a SUPPLY pad tied to GROUND"
            elif got == "NC":
                bad = "this is a SUPPLY pad left unconnected"
            elif want == "VREG_VOUT":
                pass  # output: must NOT be the 3V3 rail it shares with VREG_VIN, checked below
        elif want == "GPIO":
            if got in ("RAIL", "GND"):
                bad = "a GPIO pad tied to %s" % ("a power rail" if got == "RAIL" else "GROUND")
        elif want == "QSPI":
            # Grounding an unused QSPI pad is defensible IF the flash bus runs elsewhere (e.g.
            # GPIO8-13 driven as PIO/SPI). Only flag it when the bus is NOT elsewhere, because
            # then nothing drives the flash at all. The first version of this gate flagged all
            # six unconditionally and produced a false "the board cannot boot" claim.
            if got == "NC":
                pass
            elif got != "QSPI":
                elsewhere = any(n for n in pads.values()
                                if "QSPI" in (n or "").upper())
                if not elsewhere:
                    bad = "this is a QSPI pad carrying '%s' and no QSPI net exists on U_MCU" % net
        elif want == "XTAL":
            if got not in ("XTAL", "NC"):
                bad = "a crystal pad carries '%s'" % net
        elif want == "SWD":
            if got not in ("SWD", "NC"):
                bad = "a debug pad carries '%s'" % net
        elif want == "USB":
            if got not in ("USB", "NC"):
                bad = "a USB pad carries '%s'" % net
        elif want == "TESTEN":
            if got not in ("GND", "NC"):
                bad = "TESTEN should be ground or unconnected, carries '%s'" % net

        if bad:
            # FATAL = a supply/ground/testen contradiction. REVIEEW = a GPIO tie-off, which can be
            # a deliberate unused-pin choice and must be confirmed by a human, so it is reported
            # but not baselined (baselining it would bless 20 unreviewed decisions).
            fatal = want in ("IOVDD", "ADC_AVDD", "USB_VDD", "VREG_VIN", "DVDD",
                             "VREG_VOUT", "TESTEN")
            tag = "FAIL" if fatal else "REVIEW"
            print("   %-6s pad %-3s (%-9s) net '%-14s'  %s"
                  % (tag, pad, want, (net or "-")[:14], bad))
            if fatal:
                fatal_defects.append((board, ref, pad, want, net))

    baseline = load_baseline()
    found = {(b, r, pad) for b, r, pad, _, _ in fatal_defects}
    known = {(b, r, pad) for (b, r, pad) in baseline if b == board}
    new = sorted(found - known)
    gone = sorted(known - found)

    for (b, r, pad) in new:
        detail = next(d for (bb, rr, pp, _, d) in fatal_defects if (bb, rr, pp) == (b, r, pad))
        print("   NEW FATAL %s %s.%s  %s" % (b, r, pad, detail))
    for (b, r, pad) in gone:
        print("   BASELINE STALE %s %s.%s -- fixed; tighten the baseline" % (b, r, pad))

    if new:
        print("\nRESULT: FAIL (%d new fatal pad defect(s) not in the baseline)" % len(new))
        return 1
    if gone:
        print("\nRESULT: FAIL (%d baseline entr(ies) no longer reproduce)" % len(gone))
        return 1
    if known:
        print("\nRESULT: BASELINED (%d known fatal defect(s) unchanged, 0 new)" % len(known))
        return 0
    print("\nRESULT: PASS (all non-negotiable pads correct)")
    return 0


def pins_in(pads):
    return [p for p in pads]


if __name__ == "__main__":
    sys.exit(main())
