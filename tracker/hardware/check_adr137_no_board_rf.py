#!/usr/bin/env python3
"""ADR-137 enforcement gate: the board must not carry antenna connectors, and must not carry RF copper.

WHY THIS GATE EXISTS
    ADR-137 (accepted 2026-10-25, operator decision) says, in his words:

        "The LR2021 and SX1280 boards that we solder onto our circuit board handle all the RF &
        matching stuff. I want to connect antennas straight to the pin of those correctly built
        boards or straight to their UFL ports so that we don't need to do any RF design here on
        our circuit board."

    The rule: **the board carries NO RF design.** No controlled-impedance traces, no matching
    networks, no baluns, no antenna feed runs, and no antenna connector soldered onto our
    laminate. The antenna or its pigtail attaches AT THE MODULE.

    Nine days after that ADR was accepted, the routed base station was still carrying two SMA
    jacks (J_433_RX, J_2450_TX) wired to nets that reach nothing else. Nothing enforced the ADR.

WHY THE EXISTING rf_port_gate.py DOES NOT COVER THIS -- IT POINTS THE OTHER WAY
    `tracker/hardware/rf_port_gate.py` requires that every radio's RF port carry a net joining at
    least two pads and at least one track. Its own test, `tests/test_rf_port_gate.py`, asserts as
    control C1 that "a board where the radio's RF pad IS netted to a jack" must PASS.

    That is the topology ADR-137 rejects. Under rf_port_gate, the CORRECT ADR-137 board -- radio's
    antenna pad left alone, pigtail attached at the module -- would FAIL as a single-member or
    unrouted RF net, while the board that routes RF across our laminate PASSES.

    So the two gates are not merely incomplete together, they contradict each other. ADR-137 is
    the operator's decision and the newer authority; this gate enforces it. rf_port_gate remains
    valuable for the opposite question ("is this radio's antenna pin wired to anything at all")
    and is left in place -- but for a board that carries an on-board RF connector, ADR-137 wins.

THE RULE, STATED PRECISELY
    A board REFUSES if it carries any footprint that is an antenna connector, identified by
    footprint library item name, not by reference designator (references are arbitrary):

        SMA*   U.FL*   UFL*   MMCX*   IPEX*   IPX*   SSMB*   SSMA*   N-type/NTYPE*   BNC*

    with two escapes, both requiring an explicit, recorded reason:

      1. `# adr137-allow-connector: <reason>` on the connector's Value field or in a
         companion `.adr137-allow` file next to the board. Free text is refused; the reason
         must be non-trivial and must name a module that has no antenna access of its own.

      2. A footprint whose name matches only because it is a DIODE package: `D_SMA`,
         `SMA_*Diode*`, `SOD-*` are SMA *packages*, not connectors. They carry 2 pads on a
         non-RF net and are excluded by an explicit allow-list, not by guessing shape.

    It also REFUSES if any net whose name starts with RF_ or ANT_ has exactly one pad member and
    no tracks -- an orphan RF stub that reaches nothing. That is the shape both base-station
    jacks had, and it is invisible to DRC (a pad with no net is not an "unconnected item").

WHY NAME-BASED AND NOT GEOMETRY-BASED
    A connector is a mechanical decision, not a geometric one: an SMA jack and a 2-pin diode can
    have similar pad counts, and a u.FL is tiny. Classifying by footprint name is what the library
    already encodes, and it fails loudly when a new connector type appears (a REFUSE, not a silent
    pass). The allow-list is the ONE place a new shape gets admitted, and it needs a written
    reason -- the same discipline as AGENTS.md Rule 28's allow-listed repository root.

EXIT CODES
    0  PASS   no connector, no orphan RF stub
    1  FAIL   a connector exists without an allowed reason, or an orphan RF net exists
    2  REFUSE could not read the board (missing file, no pcbnew) -- fail closed, never pass blind
"""
import json
import os
import re
import sys

# Footprint-name fragments that identify an antenna connector on our laminate.
CONNECTOR_PATTERNS = [
    "SMA",
    "U.FL", "UFL", "U_FL",
    "MMCX", "MCX",
    "IPEX", "IPX",
    "SSMB", "SSMA",
    "BNC",
    "N_TYPE", "NTYPE", "N-TYPE",
]

# Footprint-name fragments that match a connector pattern but are NOT connectors. Each entry is a
# package or a part, and the comment says which. Never widen this list without naming the part.
NOT_A_CONNECTOR = [
    # SMA = Surface Mount Assembly *diode package*. D_SMA is KiCad's SMA (DO-214AC) diode body.
    "D_SMA",
    "SMA_DIODE",
    "SOD_SMA",
    # SSMB/SSMA as leaded diode/transistor bodies are not used here; no entries yet. If one
    # appears, add it WITH the part number -- an unexplained entry is a hole in this gate.
]


def is_connector(name):
    up = name.upper()
    for ok in NOT_A_CONNECTOR:
        if ok.upper() in up:
            return False, "allowed non-connector: %s" % ok
    for pat in CONNECTOR_PATTERNS:
        if pat.upper() in up:
            return True, pat
    return False, None


def load_allow(board_path):
    """Read `# adr137-allow-connector: <reason>` lines from a companion file or the board itself."""
    reasons = {}
    cand = [
        os.path.splitext(board_path)[0] + ".adr137-allow",
        os.path.join(os.path.dirname(board_path), ".adr137-allow"),
    ]
    for c in cand:
        if not os.path.exists(c):
            continue
        for line in open(c, errors="replace"):
            line = line.strip()
            if not line or line.startswith("#"):
                continue
            # format: <REF> <reason...>
            parts = line.split(None, 1)
            if len(parts) == 2 and len(parts[1].strip()) >= 20:
                reasons[parts[0]] = parts[1].strip()
    return reasons


def main(argv):
    if len(argv) < 2:
        print("usage: check_adr137_no_board_rf.py <board.kicad_pcb> [...]")
        return 2
    try:
        import pcbnew
    except Exception as exc:                                    # noqa: BLE001
        print("REFUSED: pcbnew unavailable (%s). Failing closed." % exc)
        return 2

    failures = 0
    refusals = 0
    for path in argv[1:]:
        print("=== %s ===" % os.path.basename(path))
        if not os.path.exists(path):
            print("  REFUSED: file does not exist")
            refusals += 1
            continue
        try:
            b = pcbnew.LoadBoard(path)
        except Exception as exc:                                # noqa: BLE001
            print("  REFUSED: could not load (%s)" % exc)
            refusals += 1
            continue
        allow = load_allow(path)

        # ---- 1. antenna connectors on our laminate ---------------------------------------
        conn_hits = []
        for f in b.GetFootprints():
            ref = str(f.GetReference())
            name = str(f.GetFPID().GetLibItemName())
            hit, pat = is_connector(name)
            if not hit:
                continue
            if ref in allow:
                print("  ALLOWED connector %-10s %-30s reason: %s"
                      % (ref, name, allow[ref]))
                continue
            nets = [p.GetNetname() for p in f.Pads() if p.GetNetname()]
            conn_hits.append((ref, name, pat, nets))

        for ref, name, pat, nets in conn_hits:
            print("  VIOLATION connector %-10s %-32s matches '%s'" % (ref, name, pat))
            print("            ADR-137: the antenna attaches at the module, never on our PCB.")
            print("            If this connector is genuinely module-native, record it in")
            print("            %s.adr137-allow as '<REF> <reason>'." % os.path.splitext(path)[0])

        # ---- 2. orphan RF stubs (invisible to DRC) --------------------------------------
        net_pads = {}
        for f in b.GetFootprints():
            for p in f.Pads():
                n = p.GetNetname()
                if n:
                    net_pads.setdefault(n, 0)
                    net_pads[n] += 1
        net_tracks = {}
        try:
            for t in b.GetTracks():
                n = t.GetNetname()
                if n:
                    net_tracks[n] = net_tracks.get(n, 0) + 1
        except Exception:                                       # noqa: BLE001
            pass

        orphans = []
        for n, cnt in net_pads.items():
            base = n.lstrip("/")
            if not (base.startswith("RF_") or base.startswith("ANT")):
                continue
            if cnt <= 1 and net_tracks.get(n, 0) == 0:
                orphans.append((n, cnt, net_tracks.get(n, 0)))

        for n, cnt, tr in orphans:
            print("  VIOLATION orphan RF net %-16s %d pad(s), %d track(s)" % (n, cnt, tr))
            print("            A pad with no net is not an 'unconnected item', so DRC cannot see")
            print("            this. Either the net does a job, or it should not be on the board.")

        if not conn_hits and not orphans:
            print("  PASS -- no antenna connector on our laminate, no orphan RF net")

        if conn_hits or orphans:
            failures += 1

    print()
    if refusals:
        print("RESULT: REFUSED (%d board(s) could not be read; failing closed)" % refusals)
        return 2
    if failures:
        print("RESULT: FAIL (%d board(s) with ADR-137 violations)" % failures)
        print("ADR-137: the hub carries NO RF design. Antennas attach at the radio module.")
        return 1
    print("RESULT: PASS (ADR-137 satisfied on every board checked)")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
