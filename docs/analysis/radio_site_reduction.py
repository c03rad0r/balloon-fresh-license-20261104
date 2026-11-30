#!/usr/bin/env python3
"""What does deleting one of the two LR2021 sites actually free, and cost?

The two small radios (U3 = LR2021_BARE, U_C = LR2021_BARE) are ALTENATES: both exist in the
schematic, one is DNP per build. The operator asks: keep ONE small LR2021 + the big F33.

This script separates three things the question conflates:
  1. FOOTPRINT area freed by deleting a site (measured, from a board that carries one).
  2. PARTS that exist only to support that radio (exclusive) -- measured from the pinmap net
     membership, not guessed.
  3. The RF/functional consequence of losing the capability (NOT measured here -- stated as
     an open question, because it is an engineering judgement with an ADR at stake).

Run from the repo root with the distro python (pcbnew).
"""
import sys
from collections import defaultdict

import pcbnew

BOARD = ("docs/analysis/c10-silk-acceptance-20261106/candidate/board.kicad_pcb")
PINMAP = "tracker/hardware/connectivity/v11_pinmap.reg"


def area_of(fp):
    for layer in (pcbnew.F_CrtYd, pcbnew.B_CrtYd):
        c = fp.GetCourtyard(layer)
        if c and c.Area() > 0:
            return c.Area() / 1e14
    bb = fp.GetBoundingBox(False, False)
    return (bb.GetWidth() / 1e6) * (bb.GetHeight() / 1e6) / 100.0


b = pcbnew.LoadBoard(BOARD)
by_ref = {f.GetReference(): f for f in b.GetFootprints()}

print("board: %s" % BOARD.split("/")[-1])
print()

# --- the four radio sites -------------------------------------------------
SITES = {
    "U3":         "LR2021_BARE (small, 21.8x15.6)",
    "U_C":        "LR2021_BARE (small, 21.8x15.6)",
    "U2":         "F33_2G4 (big, 39.69x21.69)",
    "U_LORA1280": "LoRa1280 (bare 433)",
}

print("=== radio sites present on this board ===")
site_area = {}
for ref, desc in SITES.items():
    f = by_ref.get(ref)
    if not f:
        print("  %-11s ABSENT   %s" % (ref, desc))
        continue
    a = area_of(f)
    site_area[ref] = a
    print("  %-11s %6.3f cm2  %2d pads  %s" % (ref, a, len(f.Pads()), desc))

print()

# --- what is exclusive to a radio, from the PINMAP ------------------------
# A part is "exclusive" to a site if EVERY net it touches also touches only that radio.
# Nets are parsed from the pinmap: "<REF>.<pad>  <NET>  # comment"
owner_nets = defaultdict(set)     # ref -> nets
net_refs = defaultdict(set)       # net -> refs
with open(PINMAP) as fh:
    for line in fh:
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        head, _, _rest = line.partition("#")
        parts = head.split()
        if len(parts) < 2:
            continue
        pin, net = parts[0], parts[1]
        ref = pin.split(".")[0]
        if net.startswith("/") or net in ("GND", "+3V3"):
            owner_nets[ref].add(net)
            net_refs[net].add(ref)

print("=== parts whose nets are exclusive to ONE radio site ===")
print("(a part counts as exclusive if every non-rail net it touches also touches that radio)")
RAILS = {"GND", "+3V3", "UNASSIGNED"}
for ref in sorted(site_area):
    exclusive = []
    for other, nets in owner_nets.items():
        if other in SITES or other == ref:
            continue
        sig = {n for n in nets if n not in RAILS}
        if not sig:
            continue
        touches_ref = any(ref in net_refs.get(n, set()) for n in sig)
        touches_other = any(any(o in net_refs.get(n, set()) for o in SITES if o != ref)
                            for n in sig)
        if touches_ref and not touches_other:
            exclusive.append(other)
    tot = sum(area_of(by_ref[r]) for r in exclusive if r in by_ref)
    print("  %-11s exclusive supporting parts: %2d   area %6.3f cm2  %s"
          % (ref, len(exclusive), tot, " ".join(sorted(exclusive)) or "-"))

print()
print("=== measured answer ===")
if "U3" in site_area and "U_C" in site_area:
    print("  deleting ONE small LR2021 site frees its footprint: %.3f cm2" % site_area["U3"])
    print("  (U3 and U_C are the same footprint: %.3f vs %.3f cm2)"
          % (site_area["U3"], site_area["U_C"]))
print("  NOTE: the supporting parts are SHARED (SPI1 bus, GND, +3V3), so deleting a site")
print("        frees its courtyard, not a proportional share of the control network.")
