"""Two-phase radio swap + four corner holes, one process per phase.

WHY SEPARATE PROCESSES
    pcbnew 9.0.9 cannot remove tracks and then, in the SAME process, reload the saved board and
    remove a footprint. Measured twice here: rc 139 (segfault) on the first try, and
    "destructor found" + a NoneType board on the second when the reload followed a same-process
    Save/removal. The recorded rule on this project is that three pcbnew mutation classes must
    never share a session; this extends it: a SAVE does not clean the session either.

    So each mutation runs in its own python process against the file on disk.

USAGE
    /usr/bin/python3 swap_radio.py phase1
    /usr/bin/python3 swap_radio.py phase2
    /usr/bin/python3 swap_radio.py phase3
"""
import os
import sys

import pcbnew

BASE = "docs/analysis/base-station-adr149/base_station_routed_final.kicad_pcb"
P1 = "/tmp/bs_phase1.kicad_pcb"
OUT = "docs/analysis/base-station-adr149/base_station_mh.kicad_pcb"
NEW_FP = ("tracker/hardware/schematics/flight_board/balloon_flight.pretty",
          "HOPERF_RFM9XW_SMD")

HOLE_INSET = 3.5
HOLE_COURTYARD = 6.0
CLEAR_MIN = 1.0


def rect(fp):
    r = fp.GetBoundingBox(False, False)
    return (pcbnew.ToMM(r.GetX()), pcbnew.ToMM(r.GetY()),
            pcbnew.ToMM(r.GetX() + r.GetWidth()), pcbnew.ToMM(r.GetY() + r.GetHeight()))


def gap(a, b):
    dx = max(a[0] - b[2], b[0] - a[2], 0.0)
    dy = max(a[1] - b[3], b[1] - a[3], 0.0)
    return (dx * dx + dy * dy) ** 0.5


def phase1():
    b = pcbnew.LoadBoard(BASE)
    if b is None:
        print("REFUSED: board did not load")
        return 2
    bb = b.GetBoardEdgesBoundingBox()
    print("board %.2f x %.2f mm, %d footprints, %d track objects"
          % (pcbnew.ToMM(bb.GetWidth()), pcbnew.ToMM(bb.GetHeight()),
             len(b.GetFootprints()), len(b.GetTracks())))
    n = 0
    for t in list(b.GetTracks()):
        b.Remove(t)
        n += 1
    print("removed %d track/via objects (the footprint swap invalidates the routing)" % n)
    b.Save(P1)
    print("saved %s (%d bytes)" % (P1, os.path.getsize(P1)))
    return 0


def phase2():
    b = pcbnew.LoadBoard(P1)
    if b is None:
        print("REFUSED: %s did not load" % P1)
        return 2
    old = b.FindFootprintByReference("U_RADIO")
    if old is None:
        print("REFUSED: U_RADIO absent in phase1 output")
        return 2
    orc = rect(old)
    print("old U_RADIO %.2f x %.2f mm" % (orc[2] - orc[0], orc[3] - orc[1]))

    b.Remove(old)
    nfp = pcbnew.FootprintLoad(*NEW_FP)
    if nfp is None:
        print("REFUSED: %s failed to load" % NEW_FP[1])
        return 2
    nfp.SetReference("U_RADIO")
    nfp.SetValue("RFM96W bare module (SX1276)")
    nfp.SetPosition(pcbnew.VECTOR2I(pcbnew.FromMM(orc[0] + 10.0), pcbnew.FromMM(orc[1] + 9.0)))
    b.Add(nfp)

    # --- nudge the two edge-sitting parts inward so the top corners clear ---
    # U_FLASH at y -0.28 straddles the top edge; U_MCU at x 51.72..60.01 sits on the right edge.
    # Both need to come inside the 4 mm corner band. Copper is already gone, so this costs
    # nothing that the swap did not already cost.
    bb0 = b.GetBoardEdgesBoundingBox()
    bx0 = pcbnew.ToMM(bb0.GetX())
    by0 = pcbnew.ToMM(bb0.GetY())
    bx1 = bx0 + pcbnew.ToMM(bb0.GetWidth())
    by1 = by0 + pcbnew.ToMM(bb0.GetHeight())

    fixed_holes = [(bx0 + HOLE_INSET, by0 + HOLE_INSET),
                   (bx1 - HOLE_INSET, by0 + HOLE_INSET),
                   (bx0 + HOLE_INSET, by1 - HOLE_INSET),
                   (bx1 - HOLE_INSET, by1 - HOLE_INSET)]

    def free_site(fp, want_x, want_y, clear=1.0):
        """Nearest site to (want_x, want_y) where fp's bbox clears every OTHER footprint.

        Hand-picking a coordinate is how U_MCU landed on J_PWR and shorted IOVDD to GND on
        three pads. The target is a PREFERENCE, not a position: search outward from it until
        the placement is legal, and refuse if nothing within 12 mm works.
        """
        me = str(fp.GetReference())
        w = rect(fp)
        fw, fh = w[2] - w[0], w[3] - w[1]
        others = [(r, bb) for r, bb in
                  ((str(f.GetReference()), rect(f)) for f in b.GetFootprints())
                  if r != me]
        # THE HOLE SITES ARE THE CONSTRAINT, not an afterthought. Treating them as a check
        # performed after placement let two successive "legal" placements land on them.
        hb_half = HOLE_COURTYARD / 2.0
        for hx, hy in fixed_holes:
            others.append(("MH@%.1f,%.1f" % (hx, hy),
                           (hx - hb_half, hy - hb_half, hx + hb_half, hy + hb_half)))
        best = None
        step = 0.5
        for ring in range(0, 61):
            for dy in [i * step for i in range(-ring, ring + 1)]:
                for dx in [i * step for i in range(-ring, ring + 1)]:
                    if ring and abs(dx) != ring * step and abs(dy) != ring * step:
                        continue
                    cx, cy = want_x + dx, want_y + dy
                    cand = (cx - fw / 2, cy - fh / 2, cx + fw / 2, cy + fh / 2)
                    if (cand[0] < bx0 + 1 or cand[1] < by0 + 1
                            or cand[2] > bx1 - 1 or cand[3] > by1 - 1):
                        continue
                    if all(gap(cand, ob) >= clear for _, ob in others):
                        d = (dx * dx + dy * dy) ** 0.5
                        if best is None or d < best[0]:
                            best = (d, cx, cy)
            if best is not None:
                break
        return None if best is None else (best[1], best[2], best[0])

    for ref, want_x, want_y in (
            ("U_FLASH", bx0 + 12.0, by0 + 12.0),
            ("U_MCU", bx1 - 14.0, by0 + 12.0)):
        f = b.FindFootprintByReference(ref)
        if f is None:
            print("WARN: %s absent" % ref)
            continue
        cx0, cy0 = pcbnew.ToMM(f.GetPosition().x), pcbnew.ToMM(f.GetPosition().y)
        if want_x is None:
            want_x, want_y = cx0, by0 + 11.0
        site = free_site(f, want_x, want_y)
        if site is None:
            print("REJECTED: no legal site for %s anywhere on the board" % ref)
            return 1
        f.SetPosition(pcbnew.VECTOR2I(pcbnew.FromMM(site[0]), pcbnew.FromMM(site[1])))
        r = rect(f)
        print("moved %-8s to (%.2f, %.2f) [%.1f mm from target]  bbox x %.2f..%.2f y %.2f..%.2f"
              % (ref, site[0], site[1], site[2], r[0], r[2], r[1], r[3]))

    b.BuildConnectivity()
    nrc = rect(nfp)
    print("new U_RADIO %.2f x %.2f mm at (%.2f, %.2f)"
          % (nrc[2] - nrc[0], nrc[3] - nrc[1], nrc[0], nrc[1]))

    bb = b.GetBoardEdgesBoundingBox()
    x0, y0 = pcbnew.ToMM(bb.GetX()), pcbnew.ToMM(bb.GetY())
    W, H = pcbnew.ToMM(bb.GetWidth()), pcbnew.ToMM(bb.GetHeight())
    half = HOLE_COURTYARD / 2.0
    allb = [(str(f.GetReference()), rect(f)) for f in b.GetFootprints()]
    corners = {
        "MH1_TL": (x0 + HOLE_INSET, y0 + HOLE_INSET),
        "MH2_TR": (x0 + W - HOLE_INSET, y0 + HOLE_INSET),
        "MH3_BL": (x0 + HOLE_INSET, y0 + H - HOLE_INSET),
        "MH4_BR": (x0 + W - HOLE_INSET, y0 + H - HOLE_INSET),
    }
    print("\ncorner hole audit at %.1f mm inset, %.1f mm courtyard:"
          % (HOLE_INSET, HOLE_COURTYARD))
    bad = 0
    for name, (hx, hy) in sorted(corners.items()):
        hb = (hx - half, hy - half, hx + half, hy + half)
        d, who = 1e9, "-"
        for ref, ob in allb:
            g = gap(hb, ob)
            if g < d:
                d, who = g, ref
        ok = d >= CLEAR_MIN
        bad += 0 if ok else 1
        print("  %-8s (%.2f, %.2f)  nearest %-12s %5.2f mm  %s"
              % (name, hx, hy, who, d, "OK" if ok else "BLOCKED"))
    if bad:
        print("\nREJECTED: %d hole(s) blocked -- nothing written." % bad)
        return 1

    # Add the holes as real NPTH footprints. An audited coordinate is not a hole: without the
    # footprint the fab has nothing to drill, and the assembly has nothing to screw through.
    hole_fp = pcbnew.FootprintLoad("/usr/share/kicad/footprints/MountingHole.pretty",
                                   "MountingHole_3.2mm_M3")
    if hole_fp is None:
        print("REFUSED: MountingHole_3.2mm_M3 not found; audited holes without a footprint")
        print("         are not holes -- the fab has nothing to drill.")
        return 2
    else:
        for i, (name, (hx, hy)) in enumerate(sorted(corners.items()), 1):
            h = hole_fp.Duplicate()
            h.SetReference("MH%d" % i)
            h.SetValue("MountingHole 3.2mm M3")
            h.SetPosition(pcbnew.VECTOR2I(pcbnew.FromMM(hx), pcbnew.FromMM(hy)))
            b.Add(h)
        print("placed %d NPTH mounting holes" % len(corners))

    b.Save(OUT)
    print("\nsaved %s (%d bytes)" % (OUT, os.path.getsize(OUT)))
    return 0


def phase3():
    b = pcbnew.LoadBoard(OUT)
    if b is None:
        print("REFUSED: %s did not load" % OUT)
        return 2
    print("footprints %d, tracks %d" % (len(b.GetFootprints()), len(b.GetTracks())))
    r = b.FindFootprintByReference("U_RADIO")
    print("U_RADIO: %s" % (r.GetFPID().GetLibItemName() if r else "MISSING"))
    return 0


if __name__ == "__main__":
    which = sys.argv[1] if len(sys.argv) > 1 else "phase1"
    sys.exit({"phase1": phase1, "phase2": phase2, "phase3": phase3}.get(which, phase1)())
