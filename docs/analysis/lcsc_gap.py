"""Measure the LCSC/MPN gap: which parts on which boards have no orderable identifier.

JLCPCB assembly needs an LCSC part number per BOM line. Without it a board cannot be
assembled at any price. This script answers, per board, exactly which references are missing
and what the part is, so the gap is a task list rather than a sentence.

Sources consulted, in order:
  1. the board's own footprint, for the MPN field if the library carries one
  2. the board's `(property "LCSC" ...)` / `(property "MPN" ...)` if present
  3. the tracked BOM files under docs/fab/
Nothing is invented: an absent MPN is reported as absent.
"""
import glob
import os
import re
import sys

import pcbnew

BOARDS = [
    "tracker/hardware/base_station/base_station_v1_placed_v2.kicad_pcb",
    "docs/analysis/base-station-adr149/base_station_routed_final.kicad_pcb",
    "docs/analysis/chip-level-42x52-landfix/hub_chip_level_42x52_full.kicad_pcb",
    "docs/analysis/chip-level-42x46-landfix/hub_chip_level_42x46_full.kicad_pcb",
]

# BOM files that might already carry LCSC numbers, keyed loosely by board name
BOM_GLOBS = [
    "docs/fab/**/*BOM*.md",
    "docs/fab/**/*bom*.csv",
    "docs/**/BOM*.md",
]

PROP_KEYS = ("LCSC", "lcsc", "MPN", "mpn", "Mouser", "Digikey", "Part Number", "PART_NUMBER")


def bom_index():
    """Map reference -> any LCSC-looking token found in a tracked BOM file."""
    idx = {}
    files = set()
    for g in BOM_GLOBS:
        for p in glob.glob(g, recursive=True):
            files.add(p)
    for p in sorted(files):
        try:
            txt = open(p, errors="ignore").read()
        except OSError:
            continue
        # rows like: | U1 | RP2040 | C2040 | ...   or  U1,RP2040,C2040
        for line in txt.splitlines():
            m = re.search(r"\b(C\d{4,7})\b", line)
            if not m:
                continue
            refs = re.findall(r"\b([A-Z]{1,3}_?[A-Z0-9]{0,6}\d{0,3})\b", line.split("|")[1] if line.count("|") >= 2 else line)
            for r in refs:
                idx.setdefault(r, (m.group(1), p))
    return idx, sorted(files)


bom, bom_files = bom_index()
print("BOM files scanned: %d" % len(bom_files))
for f in bom_files[:8]:
    print("   %s" % f)
print("LCSC tokens indexed by reference: %d" % len(bom))


def props(fp):
    out = {}
    for k in PROP_KEYS:
        try:
            v = fp.GetProperty(k) if hasattr(fp, "GetProperty") else ""
        except Exception:
            v = ""
        if v:
            out[k] = v
    return out


total_missing = 0
for path in BOARDS:
    if not os.path.isfile(path):
        print("\n=== %s : ABSENT (skipped) ===" % path)
        continue
    b = pcbnew.LoadBoard(path)
    fps = sorted(list(b.GetFootprints()), key=lambda f: f.GetReference())
    missing, have = [], []
    for f in fps:
        ref = str(f.GetReference())
        pr = props(f)
        lcsc = pr.get("LCSC") or pr.get("lcsc")
        mpn = pr.get("MPN") or pr.get("mpn")
        if lcsc:
            have.append((ref, lcsc, str(f.GetFPID().GetLibItemName())))
        elif ref in bom:
            have.append((ref, bom[ref][0], str(f.GetFPID().GetLibItemName())))
        else:
            missing.append((ref, str(f.GetFPID().GetLibItemName()),
                            mpn or "", sorted(pr.keys())))
    total_missing += len(missing)
    print("\n=== %s ===" % path.split("/")[-1])
    print("   footprints %d   with an LCSC number: %d   WITHOUT: %d"
          % (len(fps), len(have), len(missing)))
    if missing:
        print("   %-12s %-42s %s" % ("ref", "footprint", "mpn/props"))
        for ref, fpname, mpn, keys in missing[:40]:
            print("   %-12s %-42s %s" % (ref, fpname[:42], mpn or (",".join(keys) or "-")))

print("\nTOTAL references with no LCSC number across all boards: %d" % total_missing)
sys.exit(0 if total_missing == 0 else 1)
