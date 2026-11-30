"""Phase 2: retire the ADR-149 RF chain. Own process. See run_phases.py for why.

ADR-149 D2/D3 (accepted 2026-11-11) replaced the analogue receive chain with a purchased
SX1276-class SPI module. The 18 parts below are that retired chain. Removing them is
COMPLIANCE work, not a design decision -- the decision was already made and simply never
reached geometry.

Note the RF constraint the operator restated 2026-11-30: no RF lanes are routed on the flight
or base boards at all; every RF function is a module on an SMA. This phase is what makes the
base board consistent with that.
"""
import sys

import pcbnew

src, dst = sys.argv[1], sys.argv[2]

RETIRE = {
    # AD8318 log detector and its decoupling
    "U_DET", "C_DET1", "C_DET2", "FB_DET",
    # ADL5240 variable-gain amplifier and its decoupling
    "U_VGA", "C_VGA1", "C_VGA2", "FB_VGA",
    # SAW band-pass filters
    "FLT_433_A", "FLT_433_B",
    # bias tees and the masthead coax feed that carried DC-over-coax
    "TEE1", "TEE2", "J_LNA_FEED",
    # LNA load switch, its current-set resistor, and the DC-injection network
    "Q_LNA_SW", "R_LNA_ILIM", "C_LNA1", "C_LNA2",
    # directional coupler tap
    "C_TAP",
}

b = pcbnew.LoadBoard(src)
present = {str(f.GetReference()) for f in b.GetFootprints()}
missing = RETIRE - present
if missing:
    print("REFUSED: retire set names parts not on the board: %s" % ", ".join(sorted(missing)))
    sys.exit(2)

doomed = [f for f in b.GetFootprints() if str(f.GetReference()) in RETIRE]
print("before: %d footprints, retiring %d" % (len(list(b.GetFootprints())), len(doomed)))
assert len(doomed) == len(RETIRE), "expected %d, matched %d" % (len(RETIRE), len(doomed))
for fp in doomed:
    b.Remove(fp)
del doomed
print("after: %d footprints" % len(list(b.GetFootprints())))
b.Save(dst)
print("saved %s" % dst)
