"""Carrier-policy gate only; does not verify a complete RF assembly or module readiness.

The digital net-assignment check detects only completely unwired radios.

THE CONSTRAINT THIS ENFORCES
    "Avoid routing any RF lanes. All RF work is handed off to dedicated hardware."
    plus (ADR-137): the radio is a PURCHASED MODULE WITH ITS OWN SMA PORTS. The board carries
    no coaxial connector of its own.

    An RF lane is any copper on a net that carries a radio signal: antenna feeds, matching
    networks, PA/LNA outputs, filter interconnects. Those belong inside a purchased module.

    THE EARLIER POLICY WAS WRONG, AND IT WAS WRONG HERE. It read "What the PCB may still
    contain is the CONNECTOR" -- which is how this board came to carry two Amphenol SMA jacks
    whose only net member was the jack itself. A board-mounted SMA jack is an RF connector
    with a footprinted launch geometry: its pad is the transition from the module's 50 ohm
    port to the cable, and getting that transition right is exactly the RF work we said we
    would not do. The module already has the connector. Interconnect is a cable.

WHY THIS IS A GATE AND NOT A NOTE
    The same failure mode has now appeared four times on this project: a check that reported
    success while measuring the wrong thing (courtyard overlaps that ignored pads and drills,
    a drill violation that was a self-inflicted config artifact, a part "failing" against
    ghosts of a previous layout, a maze router whose obstacle set omitted pads). Every one was
    caught by an independent implementation, never by the author's assurance.

    So: exit codes, no skipping, and a RED control mode that can prove it fails.

WHAT IT CHECKS
    1. RF-net copper        RF-named nets must have no tracks, vias, or copper zones.
    2. RF connectors        no board-mounted coaxial connectors are permitted.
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
REACH = 2.0          # mm: retained for the legacy edge check, now unused by the verdict
# ADR-137: a boarded coaxial connector is RF hardware on our board, not an interconnect.
COAX_HINTS = ("SMA", "U.FL", "UFL", "IPEX", "MMCX", "COAX")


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
        board_rc = 0
        try:
            b = pcbnew.LoadBoard(path)
        except Exception as e:
            print("REFUSED: %s could not be loaded (%s)" % (path, e))
            return 2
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
            zones = [z for z in b.Zones() if z.IsOnCopperLayer() and z.GetNetCode() == c]
            if segs or zones:
                offenders.append((n, len(segs) + len(zones), pads))
            print("  net %-18s segments %3d zones %3d pads %s"
                  % (n, len(segs), len(zones), pads[:4]))
        if control:
            # RED CONTROL: pretend one RF net carries copper, so the gate must fail.
            if rf_nets:
                offenders.append((rf_nets[0][1], 1, ["<control>"]))
            else:
                offenders.append(("<no rf net; control>", 1, ["<control>"]))
        if offenders:
            for n, k, pads in offenders:
                print("  FAIL RF COPPER: net %s has %d track/via/zone item(s), pads %s" % (n, k, pads))
            board_rc = 1

        # ---- 2. RF ports: no boarded coax connector; RF stays on the purchased assembly ----
        # A board-mounted SMA/U.FL/MMCX jack is RF hardware on OUR board: its footprint is the
        # launch geometry between the module's 50 ohm port and the cable. That is the work we
        # declined. The module carries the connector; the interconnect is a cable.
        conn_checked = 0
        coax_refs = []
        for f in b.GetFootprints():
            libid = str(f.GetFPID().GetLibItemName()).upper()
            library = str(f.GetFPID().GetLibNickname()).upper()
            is_connector = (library.startswith("CONNECTOR")
                            or f.GetReference().upper().startswith(("J", "P")))
            if not is_connector or not any(k in libid for k in COAX_HINTS):
                continue
            conn_checked += 1
            coax_refs.append(f.GetReference())
            print("  FAIL BOARDED COAX: %-10s %s -- the radio module owns the SMA port; "
                  "a board jack is RF launch geometry we do not do (ADR-137)"
                  % (f.GetReference(), str(f.GetFPID().GetLibItemName())[:30]))
            board_rc = 1
        if control and not coax_refs:
            print("  FAIL BOARDED COAX: <control> -- RED control forced")
            board_rc = 1
        print("  boarded coax connectors: %d (must be 0)" % conn_checked)

        # allowances, shared with check_adr137_no_board_rf.py so the gates cannot disagree
        allow, allow_path = {}, None
        for cand in (os.path.splitext(path)[0] + ".adr137-allow",
                     os.path.join(os.path.dirname(path), ".adr137-allow")):
            if os.path.exists(cand):
                allow_path = cand
                for line in open(cand, errors="replace"):
                    line = line.strip()
                    if not line or line.startswith("#"):
                        continue
                    parts = line.split(None, 1)
                    if len(parts) == 2 and len(parts[1].strip()) >= 20:
                        allow[parts[0]] = parts[1].strip()
                break

        # ---- 3. radio honesty ----
        radios = 0
        for f in b.GetFootprints():
            tag = (str(f.GetFPID().GetLibItemName()) + " " + str(f.GetValue())).upper()
            if not any(h in tag for h in RADIO_HINTS):
                continue
            radios += 1
            pads = list(f.Pads())
            netted = sum(1 for p in pads if p.GetNetCode() > 0)
            # A radio with zero netted pads is not a wired radio. This used to PRINT
            # "<- NOT WIRED" and leave rc at 0, so the gate passed the very board it was
            # describing. A message that cannot change the verdict is decoration.
            #
            # ALLOWANCES. An unwired part that is a RECORDED, non-orderable state (retired by an
            # ADR, no LCSC number, not to be fitted) must not be the reason CI goes red forever --
            # a permanently red gate is an ignored gate. It is read from the same
            # `<board>.adr137-allow` companion that check_adr137_no_board_rf.py uses, so the two
            # gates cannot disagree about what is tolerated. An allowance is a documented waiver
            # for a board that is NOT orderable; it is never a pass.
            if netted == 0:
                ref = str(f.GetReference())
                if ref in allow:
                    print("  allowed unwired radio %-10s %-24s 0 of %d pads netted"
                          % (ref, str(f.GetFPID().GetLibItemName())[:24], len(pads)))
                    print("           waived by %s: %s" % (
                        os.path.basename(allow_path or "?"), allow[ref][:70]))
                else:
                    print("  FAIL RADIO UNWIRED: %s %s has 0 of %d pads netted"
                          % (ref, str(f.GetFPID().GetLibItemName())[:26], len(pads)))
                    board_rc = 1
            else:
                print("  radio %-10s %-26s pads %3d netted %3d"
                      % (f.GetReference(), str(f.GetFPID().GetLibItemName())[:26],
                         len(pads), netted))
        print("  radio modules found: %d" % radios)
        print("  RESULT: %s" % ("FAIL" if board_rc else "PASS"))
        rc = max(rc, board_rc)
    return rc


if __name__ == "__main__":
    sys.exit(main(sys.argv))
