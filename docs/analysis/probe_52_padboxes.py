"""Print EFFECTIVE pad bounding boxes (rotation included) for a disputed DRC pair."""
import pcbnew

P = "docs/analysis/chip-level-42x52-landfix/hub_chip_level_42x52_full.kicad_pcb"
b = pcbnew.LoadBoard(P)
mm = pcbnew.ToMM
refs = {str(f.GetReference()): f for f in b.GetFootprints()}

PAIRS = [("J2", "2"), ("J_W4", "1"), ("J2", "1"), ("J_W1", "2"),
         ("U3", "2"), ("J_W3", "2")]

for ref, num in PAIRS:
    f = refs[ref]
    for p in f.Pads():
        if str(p.GetNumber()) != num:
            continue
        bb = p.GetBoundingBox()
        pos = p.GetPosition()
        sz = p.GetSize()
        cu = [b.GetLayerName(l) for l in p.GetLayerSet().Seq()
              if b.GetLayerName(l).endswith(".Cu")]
        print("%-6s pad %-2s cu=%-9s centre (%7.2f,%7.2f) size %.2f x %.2f  "
              "orient %5.1f  bbox x %7.2f..%7.2f y %7.2f..%7.2f"
              % (ref, num, ",".join(cu),
                 mm(pos.x), mm(pos.y), mm(sz.x), mm(sz.y),
                 p.GetOrientationDegrees(),
                 mm(bb.GetLeft()), mm(bb.GetRight()),
                 mm(bb.GetTop()), mm(bb.GetBottom())))
