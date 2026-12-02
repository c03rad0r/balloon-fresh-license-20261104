"""Apply ADR-137 to the routed base station: delete the two carrier-mounted SMA jacks.

ADR-137 (accepted 2026-10-25): the board carries NO RF design. The antenna attaches at the radio
MODULE. Our laminate carries power and digital control only.

MEASURED BEFORE (2026-12-01, docs/analysis/base-station-adr149/base_station_routed_final.kicad_pcb):

    J_433_RX    SMA_Amphenol_132134-10_Vertical   nets RF_433_ANT + GND
    J_2450_TX   SMA_Amphenol_132134-10_Vertical   nets RF_2450_TX + GND

    Both RF nets joined nothing but the jack pad itself (1 pad, 0 tracks): an antenna would plug
    into a connector we soldered, on a net that reaches no radio.

TWO TRAPS THIS SCRIPT EXISTS TO AVOID, BOTH HIT ON THE FIRST ATTEMPT
---------------------------------------------------------------------
1. GND IS SHARED. The jacks also sit on GND, and deleting "every track whose net is in the
   removed set" removed 138 GND segments -- gutting the ground network to delete a connector.
   Rule: remove copper only for nets that are EXCLUSIVE to the removed parts. A shared net is a
   plane, not the part's property.

2. MUTATING WHILE ITERATING CORRUPTS THE BOARD. `for f in b.GetFootprints(): b.Remove(f)` raised
   `AttributeError: 'SwigPyObject' object has no attribute 'GetReference'` on the NEXT call --
   the same defect class recorded in this repo for zone removal. Rule: collect the handles
   first, remove them, then SAVE AND RELOAD before touching the board again.

WHAT REPLACES THE JACKS
    Nothing on our board. The RFM96W breakout (U_RADIO) carries its own antenna port; the pigtail
    attaches there. A module with no port of its own means a different module or a vendor pigtail,
    never a trace on our laminate (ADR-137 s5).
"""
import re
import subprocess
import sys
from collections import Counter

import pcbnew

HERE = "docs/analysis/base-station-adr149"
SRC = "%s/base_station_routed_final.kicad_pcb" % HERE
TMP = "%s/_adr137_stage1.kicad_pcb" % HERE

CONNECTOR_NAMES = ("SMA_Amphenol", "SMA_Edge", "U.FL", "UFL_", "MMCX", "IPEX")
# Nets that belong to the WHOLE board and must never be deleted when a part using them goes.
PROTECTED_NETS = {"GND", "+3V3", "+5V", "+3V3A", "VBUS", "VCC"}


def load(path):
    b = pcbnew.LoadBoard(path)
    if b is None:
        print("REFUSED: cannot load %s" % path)
        sys.exit(2)
    return b


b = load(SRC)
box = b.GetBoardEdgesBoundingBox()
W, H = box.GetWidth() / 1e6, box.GetHeight() / 1e6
print("before: %.2f x %.2f = %.2f cm2, %d footprints, %d tracks"
      % (W, H, W * H / 100, len(list(b.GetFootprints())), len(b.GetTracks())))

# ---- 1. identify connectors, collecting PLAIN DATA not board handles -------------------
doomed = []
for f in b.GetFootprints():
    nm = str(f.GetFPID().GetLibItemName())
    if any(c in nm for c in CONNECTOR_NAMES):
        nets = sorted({p.GetNetname() for p in f.Pads() if p.GetNetname()})
        doomed.append((str(f.GetReference()), nm, nets))

if not doomed:
    print("nothing to do: no antenna connector on this board")
    sys.exit(0)

refs = {r for r, _, _ in doomed}
all_nets = set()
for ref, nm, nets in doomed:
    print("  %-10s %-34s nets: %s" % (ref, nm, ", ".join(nets)))
    all_nets.update(nets)

# ---- 2. which of those nets are EXCLUSIVE to the doomed parts? ------------------------
users = {n: 0 for n in all_nets}
for f in b.GetFootprints():
    if str(f.GetReference()) in refs:
        continue
    for p in f.Pads():
        n = p.GetNetname()
        if n in users:
            users[n] += 1

exclusive = {n for n, cnt in users.items() if cnt == 0 and n not in PROTECTED_NETS}
shared = {n for n in all_nets if n not in exclusive}
print("\nexclusive nets (safe to strip): %s" % (", ".join(sorted(exclusive)) or "(none)"))
print("SHARED nets preserved:          %s" % (", ".join(sorted(shared)) or "(none)"))
if shared & {"GND"}:
    print("  note: GND is shared -- its copper stays. Deleting it would gut the ground network.")

# ---- 3. strip copper on exclusive nets only --------------------------------------------
removed = 0
for t in list(b.GetTracks()):
    if t.GetNetname() in exclusive:
        b.Remove(t)
        removed += 1
print("\nremoved %d track object(s) on exclusive nets" % removed)

# ---- 4. remove the footprints: collect handles, remove, then SAVE AND RELOAD ----------
handles = [f for f in b.GetFootprints() if str(f.GetReference()) in refs]
print("removing %d footprint(s): %s" % (len(handles), ", ".join(sorted(refs))))
for f in handles:
    b.Remove(f)
del handles
b.BuildConnectivity()
b.Save(TMP)
del b
print("stage 1 saved; reloading (mutation corrupts the live board object)")

# ---- 5. reload and save as the deliverable ---------------------------------------------
b = load(TMP)
b.BuildConnectivity()
b.Save(SRC)
del b
import os
os.remove(TMP)

# ---- 6. verify ------------------------------------------------------------------------
v = load(SRC)
vb = v.GetBoardEdgesBoundingBox()
vw, vh = vb.GetWidth() / 1e6, vb.GetHeight() / 1e6
left = [f for f in v.GetFootprints()
        if any(c in str(f.GetFPID().GetLibItemName()) for c in CONNECTOR_NAMES)]
rf_tracks = [t.GetNetname() for t in v.GetTracks()
             if t.GetNetname() and (t.GetNetname().startswith("RF_") or "ANT" in t.GetNetname())]

print("\nafter:  %.2f x %.2f = %.2f cm2, %d footprints, %d tracks"
      % (vw, vh, vw * vh / 100, len(list(v.GetFootprints())), len(v.GetTracks())))
print("  antenna connectors remaining: %d" % len(left))
print("  RF-named tracks remaining:    %d %s"
      % (len(rf_tracks), sorted(set(rf_tracks)) if rf_tracks else ""))

rpt = "%s/.adr137_drc.rpt" % HERE
subprocess.run(["kicad-cli", "pcb", "drc", "--output", rpt, "--severity-all", SRC],
               capture_output=True, text=True)
c = Counter(re.findall(r"^\[([a-z_]+)\]", open(rpt).read(), re.M))
unc = c.get("unconnected_items", 0)
elec = sum(x for k, x in c.items()
           if k in ("clearance", "shorting_items", "track_dangling", "via_dangling",
                    "copper_edge_clearance", "starved_thermal"))
print("  DRC: unconnected=%d electrical=%d" % (unc, elec))
for k in ("unconnected_items", "clearance", "shorting_items", "courtyards_overlap",
          "track_dangling", "via_dangling"):
    print("    %-22s %d" % (k, c.get(k, 0)))

ok = len(left) == 0 and len(rf_tracks) == 0 and elec == 0
print("\n%s" % ("ADR-137 APPLIED: no connector on our laminate, no RF copper, 0 electrical defects"
                if ok else "INCOMPLETE: see counts above"))
sys.exit(0 if ok else 1)
