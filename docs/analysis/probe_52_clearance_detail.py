"""Print every clearance violation verbatim: pad numbers, refs, x/y, and overlap."""
import json
import re

import pcbnew

P = "docs/analysis/chip-level-42x52-landfix/hub_chip_level_42x52_full.kicad_pcb"
d = json.load(open("/tmp/d52.json"))
b = pcbnew.LoadBoard(P)
mm = pcbnew.ToMM
refs = {str(f.GetReference()): f for f in b.GetFootprints()}


def padpos(ref, num, layer="F.Cu"):
    f = refs.get(ref)
    if f is None:
        return None
    hits = [p for p in f.Pads() if str(p.GetNumber()) == str(num)]
    out = []
    for p in hits:
        cu = [b.GetLayerName(l) for l in p.GetLayerSet().Seq() if b.GetLayerName(l).endswith(".Cu")]
        if layer in cu:
            out.append((mm(p.GetPosition().x), mm(p.GetPosition().y),
                        mm(p.GetSize().x), mm(p.GetSize().y)))
    return out


pat = re.compile(r"Pad (\S+) \[.*?\] of (\S+) on (\S+)")
print("%-7s %-4s %8s %8s   %-7s %-4s %8s %8s   %s" %
      ("ref", "pad", "x", "y", "ref", "pad", "x", "y", "actual"))
for v in d.get("violations") or []:
    if v.get("type") != "clearance":
        continue
    items = v.get("items", [])
    if len(items) < 2:
        continue
    m1, m2 = pat.search(items[0]["description"]), pat.search(items[1]["description"])
    if not (m1 and m2):
        continue
    actual = re.search(r"actual ([\d.]+) mm", v.get("description", ""))
    p1 = padpos(m1.group(2), m1.group(1), m1.group(3))
    p2 = padpos(m2.group(2), m2.group(1), m2.group(3))
    s1 = "%8.2f %8.2f" % (p1[0][0], p1[0][1]) if p1 else "     ?      ?"
    s2 = "%8.2f %8.2f" % (p2[0][0], p2[0][1]) if p2 else "     ?      ?"
    print("%-7s %-4s %s   %-7s %-4s %s   %s mm" %
          (m1.group(2), m1.group(1), s1, m2.group(2), m2.group(1), s2,
           actual.group(1) if actual else "?"))
