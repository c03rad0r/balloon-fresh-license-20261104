"""Repair the J_PWR 3D model reference with a VERIFIED filename.

Measured 2026-11-30: the board asked for TerminalBlock_4Ucon, which is not in kicad-packages3d.
A first attempt substituted a guessed Phoenix MKDS path, which also did not exist -- a
substitution is not a repair unless the file is checked. This script:
  1. rewrites the reference to a file that IS present on this host,
  2. then RE-READS every model reference on the board and reports any that still miss.
"""
import os
import re
import sys

BOARD = "docs/analysis/base-station-adr149/out/base_station_adr149_62x28.kicad_pcb"
ROOT = "/usr/share/kicad/3dmodels"
VAR = "${KICAD9_3DMODEL_DIR}/"

BAD = VAR + ("TerminalBlock_Phoenix.3dshapes/"
             "TerminalBlock_Phoenix_MKDS-1,5-2_1x02_P3.50mm_Vertical.step")
GOOD = VAR + ("Connector_Phoenix_MC.3dshapes/"
              "PhoenixContact_MCV_1,5_2-G-3.5_1x02_P3.50mm_Vertical.step")

s = open(BOARD).read()
if GOOD in s:
    print("already repaired")
elif BAD in s:
    s = s.replace(BAD, GOOD)
    open(BOARD, "w").write(s)
    print("J_PWR model reference rewritten to a verified filename")
else:
    print("REFUSED: neither the bad nor the good reference is present -- inspect the board")
    sys.exit(2)

# ---- verify EVERY reference, not just the one we touched ----
refs = re.findall(r'\(model "([^"]+)"', open(BOARD).read())
miss = []
for m in refs:
    path = m.replace(VAR, ROOT + "/")
    if not os.path.isfile(path):
        miss.append(m)
print("model references: %d   resolving: %d   missing: %d"
      % (len(refs), len(refs) - len(miss), len(miss)))
for m in miss:
    print("  MISS %s" % m)
sys.exit(0 if not miss else 1)
