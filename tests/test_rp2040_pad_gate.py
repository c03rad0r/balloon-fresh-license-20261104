"""Controls for rp2040_pad_gate.py: prove it can PASS a correct board and FAIL a wrong one.

AGENTS.md Rule 7, both directions. The gate found 34 failures on the board of record; before
that number is reported, it must be shown that the gate does not simply fail everything.

  C1 a minimal board with the datasheet pinout applied  -> must PASS (rc 0)
  C2 the SAME board with DVDD grounded (pad 23)         -> must FAIL (rc 1)
  C3 a missing file                                     -> must REFUSE (rc 2)

C2 is the important one: it is the exact defect the real board has, so this proves the gate
detects THAT defect rather than something incidental.
"""
import os
import subprocess
import sys

GATE = "tracker/hardware/rp2040_pad_gate.py"
PY = sys.executable
OUT = "/tmp/rpctl"

# pad -> net name, for a CORRECT board
GOOD = {
    1: "3V3", 2: "GPIO0_SIG", 3: "GPIO1_SIG", 4: "GPIO2_SIG", 5: "GPIO3_SIG",
    6: "GPIO4_SIG", 7: "GPIO5_SIG", 8: "GPIO6_SIG", 9: "GPIO7_SIG", 10: "3V3",
    11: "GPIO8_SIG", 12: "GPIO9_SIG", 13: "GPIO10_SIG", 14: "GPIO11_SIG", 15: "GPIO12_SIG",
    16: "GPIO13_SIG", 17: "GPIO14_SIG", 18: "GPIO15_SIG", 19: "GND", 20: "XIN", 21: "XOUT",
    22: "3V3", 23: "1V1_CORE", 24: "SWCLK", 25: "SWDIO", 26: "RUN", 27: "GPIO16_SIG",
    28: "GPIO17_SIG", 29: "GPIO18_SIG", 30: "GPIO19_SIG", 31: "GPIO20_SIG", 32: "GPIO21_SIG",
    33: "3V3", 34: "GPIO22_SIG", 35: "GPIO23_SIG", 36: "GPIO24_SIG", 37: "GPIO25_SIG",
    38: "GPIO26_SIG", 39: "GPIO27_SIG", 40: "GPIO28_SIG", 41: "GPIO29_SIG", 42: "3V3",
    43: "3V3", 44: "3V3", 45: "1V1_CORE", 46: "USB_DM", 47: "USB_DP", 48: "3V3",
    49: "3V3", 50: "1V1_CORE", 51: "QSPI_SD3", 52: "QSPI_SCLK", 53: "QSPI_SD0",
    54: "QSPI_SD2", 55: "QSPI_SD1", 56: "QSPI_SS", 57: "GND",
}


def build(pinmap, path):
    nets = sorted({v for v in pinmap.values()})
    idx = {n: i + 1 for i, n in enumerate(nets)}
    L = ['(kicad_pcb (version 20241229) (generator "rpctl")',
         '  (general (thickness 1.6)) (paper "A4")',
         '  (layers (0 "F.Cu" signal) (31 "B.Cu" signal))',
         '  (net 0 "")']
    for n, i in idx.items():
        L.append('  (net %d "%s")' % (i, n))
    L.append('  (footprint "test:RP2040" (layer "F.Cu") (at 100 100)')
    L.append('    (property "Reference" "U_MCU")')
    L.append('    (property "Value" "RP2040")')
    for pad in sorted(pinmap):
        net = pinmap[pad]
        L.append('    (pad "%d" smd circle (at 0 0) (size 0.5 0.5)'
                 ' (layers "F.Cu") (net %d "%s"))' % (pad, idx[net], net))
    L.append('  )')
    L.append(')')
    open(path, "w").write("\n".join(L))


def run(board):
    p = subprocess.run([PY, GATE, board], capture_output=True, text=True)
    tail = p.stdout.strip().splitlines()
    return p.returncode, (tail[-1] if tail else "")


os.makedirs(OUT, exist_ok=True)
results = []

c1 = os.path.join(OUT, "c1_correct.kicad_pcb")
build(GOOD, c1)
rc, last = run(c1)
results.append(("C1 datasheet-correct board -> PASS", rc, 0, last))

# C2: the real defect -- DVDD (pad 23) grounded
BAD = dict(GOOD)
BAD[23] = "GND"
c2 = os.path.join(OUT, "c2_dvdd_grounded.kicad_pcb")
build(BAD, c2)
rc, last = run(c2)
results.append(("C2 DVDD grounded -> FAIL", rc, 1, last))

rc, last = run(os.path.join(OUT, "nope.kicad_pcb"))
results.append(("C3 missing file -> REFUSE", rc, 2, last))


def report():
    print("%-38s %-4s %-5s %s" % ("control", "rc", "want", "verdict"))
    print("-" * 80)
    ok = True
    for name, rc, want, last in results:
        good = (rc == want)
        ok = ok and good
        print("%-38s %-4d %-5d %s" % (name, rc, want, "OK" if good else "*** WRONG ***"))
        print("      %s" % last)
    print()
    print("CONTROLS: %s" % ("ALL CORRECT" if ok else "BROKEN -- do not trust this gate"))
    return ok


def test_rp2040_pad_gate_controls():
    """pytest entry point. Rebuilt from scratch so the test does not depend on import-time
    side effects, and skipped where pcbnew is absent (the `test` job deliberately has no KiCad;
    these controls run for real in pcb-pipeline)."""
    import pytest
    try:
        import pcbnew  # noqa: F401
    except Exception:
        pytest.skip("pcbnew not available in this job; controls run for real in pcb-pipeline")

    os.makedirs(OUT, exist_ok=True)
    build(GOOD, c1)
    build(BAD, c2)

    results.clear()
    for board, name, want in (
        (c1, "C1 datasheet-correct board -> PASS", 0),
        (c2, "C2 DVDD grounded -> FAIL", 1),
        (os.path.join(OUT, "nope.kicad_pcb"), "C3 missing file -> REFUSE", 2),
    ):
        rc, last = run(board)
        results.append((name, rc, want, last))
    assert report() is True


if __name__ == "__main__":
    sys.exit(0 if report() else 1)
