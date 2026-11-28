import os, sys, hashlib
import pcbnew

BOARD = sys.argv[1] if len(sys.argv) > 1 else None
if not BOARD or not os.path.exists(BOARD):
    raise SystemExit("usage: verify_board.py <board.kicad_pcb>")

raw = open(BOARD, "rb").read()
print("file   : %s" % BOARD)
print("sha256 : %s" % hashlib.sha256(raw).hexdigest())
print("bytes  : %d" % len(raw))

b = pcbnew.LoadBoard(BOARD)
bb = b.GetBoardEdgesBoundingBox()
W = pcbnew.ToMM(bb.GetWidth())
H = pcbnew.ToMM(bb.GetHeight())
print("outline: %.2f x %.2f mm = %.2f cm2" % (W, H, W * H / 100))
print("parts  : %d" % len(b.GetFootprints()))
print()

print("footprints:")
for fp in b.GetFootprints():
    f = fp.GetBoundingBox(False, False)
    lib = str(fp.GetFPID().GetLibItemName()) or str(fp.GetValue())
    print("  %-9s %-24s %5.2f x %5.2f  %s"
          % (fp.GetReference(), lib[:24],
             pcbnew.ToMM(f.GetWidth()), pcbnew.ToMM(f.GetHeight()),
             "BACK" if fp.IsFlipped() else "front"))
print()

# the critical check: which supercap footprint did it use?
print("SUPERCAP CHECK (the defect that matters)")
found = False
for fp in b.GetFootprints():
    lib = str(fp.GetFPID().GetLibItemName())
    if "CAP" in lib.upper() or "CAP" in str(fp.GetReference()).upper():
        pads = list(fp.Pads())
        import math
        if len(pads) >= 2:
            a, c = pads[0].GetPosition(), pads[-1].GetPosition()
            pitch = math.hypot(pcbnew.ToMM(c.x - a.x), pcbnew.ToMM(c.y - a.y))
        else:
            pitch = float("nan")
        found = True
        ok = abs(pitch - 3.2) < 0.6 or abs(pitch - 3.5) < 0.6
        print("  %-9s %-28s pitch %.2f mm -> %s"
              % (fp.GetReference(), lib,
                 pitch, "matches D8 part" if ok else "MISMATCH (needs 3.2-3.5)"))
if not found:
    print("  no supercap footprint found")

# real overlap test across DIFFERENT references
print()
fps = [fp for fp in b.GetFootprints()]
def boxes(flip):
    out = []
    for fp in fps:
        if fp.IsFlipped() != flip:
            continue
        f = fp.GetBoundingBox(False, False)
        out.append((fp.GetReference(), f.GetLeft(), f.GetTop(),
                    f.GetRight(), f.GetBottom()))
    return out

for flip, lbl in ((False, "front"), (True, "back")):
    bx = boxes(flip)
    n = 0
    for i in range(len(bx)):
        for j in range(i + 1, len(bx)):
            a, b2 = bx[i], bx[j]
            if a[1] < b2[3] and b2[1] < a[3] and a[2] < b2[4] and b2[2] < a[4]:
                n += 1
                print("  OVERLAP %s: %s x %s" % (lbl, a[0], b2[0]))
    print("%s face: %d parts, %d overlapping pairs" % (lbl, len(bx), n))
