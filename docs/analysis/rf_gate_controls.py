"""Build real-board controls for the carrier-policy gate, not module readiness.

The ``wire`` control assigns arbitrary digital nets to module pads. It proves only
that the carrier-policy checker can pass; it is NOT a functional pinout, routing,
or purchased-module evidence. All input/output paths must be supplied explicitly.

PCBNEW TRAP: remove footprints and edit pads in separate processes, with a saved
board between them, to avoid stale SWIG footprint proxies.
"""
import argparse
from pathlib import Path

import pcbnew

# Same defect source as the regression suite: PR #657 stripped the jacks from
# base_station_routed_final, so the controls must build from a board that still has them.
BASE = Path(__file__).resolve().parent / "base-station-adr149/base_station_withradio_62x46.kicad_pcb"


def strip_jacks(b):
    for ref in ("J_433_RX", "J_2450_TX"):
        f = b.FindFootprintByReference(ref)
        if f is not None:
            b.Remove(f)


def wire_radio(b):
    """Synthetic net assignment ONLY; not functional module evidence."""
    fp = b.FindFootprintByReference("U_RADIO")
    if fp is None:
        raise ValueError("U_RADIO absent")
    names = ["SPI_SCK", "SPI_MOSI", "SPI_MISO", "SPI_CS", "VCC_3V3", "GND"]
    existing = {it.GetNetname(): it for it in b.GetNetInfo().NetsByNetcode().values()}
    codes = {}
    for name in names:
        net = existing.get(name)
        if net is None:
            net = pcbnew.NETINFO_ITEM(b, name)
            b.Add(net)
        codes[name] = net.GetNetCode()
    pads = sorted(fp.Pads(), key=lambda p: int(str(p.GetNumber())))
    for i, pad in enumerate(pads):
        pad.SetNetCode(codes[names[i % len(names)]])
    print("synthetic carrier-policy-only net assignment; NOT functional module evidence")


def restore_one_jack(b):
    base = pcbnew.LoadBoard(str(BASE))
    src = base.FindFootprintByReference("J_433_RX")
    if src is None:
        raise ValueError("J_433_RX not in base")
    b.Add(src.Duplicate())


def add_rf_zone(b):
    net = pcbnew.NETINFO_ITEM(b, "RF_CONTROL_ZONE")
    b.Add(net)
    zone = pcbnew.ZONE(b)
    zone.SetLayer(pcbnew.F_Cu)
    zone.SetNetCode(net.GetNetCode())
    outline = zone.Outline()
    outline.NewOutline()
    for x, y in ((110, 110), (112, 110), (112, 112), (110, 112)):
        outline.Append(pcbnew.FromMM(x), pcbnew.FromMM(y))
    b.Add(zone)


def add_sma_diode(b):
    # Use the actual diode footprint, not an SMA connector renamed as a diode.
    diode = pcbnew.FootprintLoad("/usr/share/kicad/footprints/Diode_SMD.pretty", "D_SMA")
    if diode is None:
        raise ValueError("KiCad D_SMA diode footprint unavailable")
    diode.SetFPID(pcbnew.LIB_ID("Diode_SMD", "D_SMA"))
    diode.SetReference("D_CONTROL")
    diode.SetValue("SS14")
    b.Add(diode)


def main():
    actions = {"strip": strip_jacks, "wire": wire_radio, "jack": restore_one_jack,
               "zone": add_rf_zone, "diode": add_sma_diode}
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=actions)
    parser.add_argument("source", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    if not args.source.is_file():
        parser.error("source board does not exist")
    board = pcbnew.LoadBoard(str(args.source))
    if board is None:
        parser.error("source board did not load")
    actions[args.action](board)
    board.Save(str(args.output))
    print("saved %s" % args.output)


if __name__ == "__main__":
    main()
