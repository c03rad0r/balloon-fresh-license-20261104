"""RF handoff gate: no laid-out RF copper, and RF connectors actually mountable.

THE CONSTRAINT THIS ENFORCES
    "Avoid routing any RF lanes. All RF work is handed off to dedicated hardware."

    An RF lane is any copper on a net that carries a radio signal: antenna feeds, matching
    networks, PA/LNA outputs, filter interconnects. Those belong inside a purchased module.
    What the PCB may still contain is the CONNECTOR, and only if its body actually sits on
    the board and reaches an edge.

WHY THIS IS A GATE AND NOT A NOTE
    The same failure mode has now appeared four times on this project: a check that reported
    success while measuring the wrong thing (courtyard overlaps that ignored pads and drills,
    a drill violation that was a self-inflicted config artifact, a part "failing" against
    ghosts of a previous layout, a maze router whose obstacle set omitted pads). Every one was
    caught by an independent implementation, never by the author's assurance.

    So: exit codes, no skipping, and a RED control mode that can prove it fails.

WHAT IT CHECKS
    1. RF-net copper        every net whose name looks RF must have ZERO track segments.
    2. RF connector body    must be fully on the board (no overhang) and within REACH mm of
                            an edge, because a jack that does not reach the enclosure wall
                            cannot be mated.
    3. Radio honesty        every footprint that looks like a radio module is reported with
                            its pad count and its netted count. An unconnected radio is
                            printed rather than silently accepted -- an unfinished board
                            must not present as a finished one.

EXIT CODES
    0  PASS
    1  FAIL  (RF copper present, or a connector unmountable)
    2  REFUSED (a board could not be read, so no verdict is possible)
"""
import os
import re
import sys

RF_HINTS = ("RF", "ANT", "433", "2450", "2G4", "UFL", "COAX", "GNSS_RF")
# a net that merely contains a substring like "ANT" as part of another word must not trip
# the gate, so the match is on whole tokens.
RF_TOKEN = re.compile(r"(^|[^A-Z0-9])(RF|ANT|ANTENNA|433|2450|2G4|UFL|COAX)([^A-Z0-9]|$)")
RADIO_HINTS = ("LORA", "LR2021", "F33", "E28", "SX12", "RFM", "MAX", "GNSS", "ESP32-S3-WROOM")
REACH = 2.0          # mm: connector body must be within this of an edge


def token_rf(name):
    up = (name or "").upper()
    if not up:
        return False
    return bool(RF_TOKEN.search(up))


def main(argv):
    if len(argv) < 2:
        print(__doc__)
        return 64
    control = os.environ.get("RF_GATE_CONTROL") == "1"
    rc = 0
    for path in argv[1:]:
        try:
            import pcbnew
        except Exception as e:
            print("REFUSED: pcbnew unavailable (%s); this gate needs KiCad's python" % e)
            return 2
        b = pcbnew.LoadBoard(path)
        if b is None:
            print("REFUSED: %s could not be loaded" % path)
            return 2

        edge = [x for x in b.GetDrawings() if x.GetLayer() == pcbnew.Edge_Cuts]
        if not edge:
            print("REFUSED: %s has no board outline" % path)
            return 2
        bb = b.GetBoardEdgesBoundingBox()
        X0, Y0 = pcbnew.ToMM(bb.GetLeft()), pcbnew.ToMM(bb.GetTop())
        W, H = pcbnew.ToMM(bb.GetWidth()), pcbnew.ToMM(bb.GetHeight())

        nets = {}
        for i in range(b.GetNetCount()):
            it = b.GetNetInfo().GetNetItem(i)
            if it:
                nets[it.GetNetCode()] = it.GetNetname()

        print("=" * 72)
        print("RF handoff audit: %s" % path)
        print("  board %.2f x %.2f mm, %d footprints, %d tracks"
              % (W, H, len(b.GetFootprints()), len(b.GetTracks())))

        # ---- 1. RF copper ----
        offenders = []
        rf_nets = [(c, n) for c, n in nets.items() if token_rf(n)]
        for c, n in rf_nets:
            segs = [t for t in b.GetTracks() if t.GetNetCode() == c]
            pads = sorted({f.GetReference() for f in b.GetFootprints()
                           for p in f.Pads() if p.GetNetCode() == c})
            if segs:
                offenders.append((n, len(segs), pads))
            print("  net %-18s segments %3d  pads %s" % (n, len(segs), pads[:4]))
        if control:
            # RED CONTROL: pretend one RF net carries copper, so the gate must fail.
            if rf_nets:
                offenders.append((rf_nets[0][1], 1, ["<control>"]))
            else:
                offenders.append(("<no rf net; control>", 1, ["<control>"]))
        if offenders:
            for n, k, pads in offenders:
                print("  FAIL RF COPPER: net %s has %d segment(s), pads %s" % (n, k, pads))
            rc = 1

        # ---- 2. RF connectors mountable ----
        conn_checked = 0
        for f in b.GetFootprints():
            pads = list(f.Pads())
            if not pads:
                continue
            on_rf = any(token_rf(nets.get(p.GetNetCode(), "")) for p in pads)
            is_coax = "SMA" in str(f.GetFPID().GetLibItemName()).upper() or \
                      "COAX" in str(f.GetFPID().GetLibItemName()).upper()
            if not (on_rf or is_coax):
                continue
            conn_checked += 1
            fb = f.GetBoundingBox(False, False)
            L = pcbnew.ToMM(fb.GetLeft()) - X0
            R = pcbnew.ToMM(fb.GetRight()) - X0
            T = pcbnew.ToMM(fb.GetTop()) - Y0
            B = pcbnew.ToMM(fb.GetBottom()) - Y0
            overhang = min(L, T, W - R, H - B)
            if overhang < -0.01:
                print("  FAIL CONNECTOR OFF BOARD: %s overhangs by %.2f mm"
                      % (f.GetReference(), -overhang))
                rc = 1
            elif overhang > REACH:
                print("  FAIL CONNECTOR UNREACHABLE: %s is %.2f mm from the nearest edge"
                      % (f.GetReference(), overhang))
                rc = 1
            else:
                print("  ok   connector %-10s on board, %.2f mm from edge"
                      % (f.GetReference(), overhang))
        print("  RF connectors checked: %d" % conn_checked)

        # ---- 3. radio honesty ----
        radios = 0
        for f in b.GetFootprints():
            tag = (str(f.GetFPID().GetLibItemName()) + " " + str(f.GetValue())).upper()
            if not any(h in tag for h in RADIO_HINTS):
                continue
            radios += 1
            pads = list(f.Pads())
            netted = sum(1 for p in pads if p.GetNetCode() > 0)
            flag = "" if netted else "   <- NOT WIRED"
            print("  radio %-10s %-26s pads %3d netted %3d%s"
                  % (f.GetReference(), str(f.GetFPID().GetLibItemName())[:26],
                     len(pads), netted, flag))
        print("  radio modules found: %d" % radios)
        print("  RESULT: %s" % ("FAIL" if rc else "PASS"))
    return rc


if __name__ == "__main__":
    sys.exit(main(sys.argv))
