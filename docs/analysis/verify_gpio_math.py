"""Verify the ADR-152 GPIO arithmetic instead of asserting it.

Two claims to check:
  1. six RP2040 pads (29,30,31,32,34,38) become free when the analogue chain is retired
  2. full duplex (2x LR2021) needs 8 marginal GPIOs beyond the shared SPI bus

If (2) > (1) then ADR-152 D1's "shortfall of 2" is right; if not, it is wrong and must be fixed.
"""
import pcbnew

b = pcbnew.LoadBoard(
    "docs/analysis/base-station-adr149/base_station_routed_final.kicad_pcb")

# every U_MCU pad and its net on the CURRENT board
fp = b.FindFootprintByReference("U_MCU")
if fp is None:
    raise SystemExit("U_MCU absent")

used = {}
for p in fp.Pads():
    nc = p.GetNetCode()
    if nc > 0:
        used[str(p.GetNumber())] = p.GetNetname()

print("U_MCU pads on the current board with a net: %d of %d\n"
      % (len(used), fp.GetPadCount()))

RETIRED_SIGNALS = ("VGA_GAIN", "LNA_EN", "LNA_FLT", "DET_VOUT", "REG_PG")
freed = []
for pad, net in sorted(used.items(), key=lambda kv: int(kv[0])):
    mark = ""
    if any(s in net.upper() for s in RETIRED_SIGNALS):
        freed.append(pad)
        mark = "   <-- orphaned by ADR-149"
    print("   pad %-3s %s%s" % (pad, net, mark))

print("\nfreed pads: %d  (%s)" % (len(freed), ", ".join(sorted(freed, key=int))))

# what full duplex needs
need = {
    "shared SPI (SCK/MISO/MOSI)": 3,
    "LR_LF: CS_N BUSY IRQ RESET_N": 4,
    "LR_HF: CS_N BUSY IRQ RESET_N": 4,
}
marginal = sum(v for k, v in need.items() if not k.startswith("shared"))
print("\nfull-duplex GPIO need:")
for k, v in need.items():
    print("   %-32s %d" % (k, v))
print("\n   marginal (excl. shared bus): %d" % marginal)
print("   freed by retirement:         %d" % len(freed))
d = marginal - len(freed)
print("   %s: %d" % ("SHORTFALL" if d > 0 else "SURPLUS", abs(d)))
