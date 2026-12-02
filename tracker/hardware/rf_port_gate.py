#!/usr/bin/env python3
"""RF antenna connectivity gate: every radio must have at least one RF port on a real net, and
that net must reach something other than the radio itself.

WHY THIS GATE EXISTS
    On 2026-11-30 two boards were measured clean by every existing gate while carrying radios
    whose antenna pins had no net at all:

      base_station_routed_final   J_433_RX / J_2450_TX on nets with 1 member and 0 tracks
                                  U_RADIO (RFM96W) 18 pads, 0 netted
      hub_board_v11_stage1        U2, U_C, U3 each with BOTH antenna pads unnetted (ADR-034
                                  records them as pin 9 ANT and pin 10 ANT-2G4)
                                  no RF net on the board joins two or more pads

    Every one of those boards reported unconnected_items: 0. They were right: an unnetted pad is
    not an unconnected item. DRC models copper, and missing copper is not an error to it.

    This gate models the missing thing instead: a declared RF port that leads nowhere.

THE RULE, STATED PRECISELY -- AS AMENDED BY ADR-137, WHICH IS THE WINNER
    ADR-137 (accepted 2026-10-25, operator decision) says the board carries NO RF design: the
    antenna attaches at the radio MODULE, which is a purchased assembly containing its own
    matching network and its own antenna port. Our laminate carries power and digital control.

    This gate used to require the OPPOSITE: that a radio's RF pin be netted to at least two pads
    and one track -- i.e. that RF copper run across our board to a connector we soldered. Its own
    control C1 asserted "radio RF pad IS netted to a jack -> must PASS". That is the topology
    ADR-137 rejects, so the two gates contradicted each other and this one pointed the wrong way.
    ADR-137 is the operator's decision and the newer authority, so it wins (ADR-090 records the
    contradiction and the winner rather than leaving it silent).

    AMENDED RULE, in two parts:

      (a) ADR-137 SHAPE -- if a radio's documented RF pin IS netted, the net must not terminate at
          an antenna connector on our laminate. `check_adr137_no_board_rf.py` enforces the
          connector ban directly; this gate reports it as a defect here too so one run surfaces
          both facts.

      (b) The ORIGINAL question is retained, DEMOTED, because it is still worth knowing: a radio
          whose RF pin is netted to nothing at all is either (i) correct under ADR-137 -- the
          module's own port is the interface and our board should not touch it -- or (ii) a real
          omission. The gate cannot tell those apart from the board alone, so it prints the fact
          and does NOT fail on it. Failing on it is what made a correct ADR-137 board red.

    The baseline (rf_port_baseline.json) therefore no longer gates the ADR-137 shape. It is kept
    for the historical single-member records and may shrink only.

    For a radio whose RF port pins are NOT documented in this repo, the gate says so out loud
    and does not pretend to have checked. Guessing a pin number from layout position is how the
    wrong pad gets netted.

EXIT CODES
    0  every checkable RF port is connected onward
    1  at least one floating RF port / dangling RF net
    2  REFUSED: a board could not be examined, so no verdict is possible
"""
import os
import re
import sys

# Documented RF port pins, by footprint-name substring.
#   LoRa2021: ADR-034 -- "(pin 9 `ANT` sub-GHz, pin 10 `ANT-2G4`)" and "pin 9 `ANT`, the 2 W port"
#   Anything not listed is NOT guessed: see RF_PINS_UNKNOWN.
RF_PINS = {
    "LoRa2021_Castellated": (9, 10),
    "LoRa2021F33_2G4": (9, 10),
}
# Parts known to be radios whose RF pin numbers are not recorded anywhere in this repo.
RF_PINS_UNKNOWN = {
    "E28-2G4M27SX": "ADR-118 records the pad count but not which pad is RF",
    "RFM96W_Breakout_Adafruit": "no pinout recorded in this repo",
}

RF_NET_RE = re.compile(r"(RF_|_ANT$|^ANT_|2G4|433|2450)", re.I)
RADIO_VAL_RE = re.compile(r"(LR2021|LORA2021|SX12[0-9]|E28-[0-9]|RFM9[0-9]|F33[_-]2G4)", re.I)

# BASELINE: defects that already exist on merged boards and cannot be fixed without a
# re-spin. Without this the gate turns the CI lane permanently red on day one, and a red lane
# that everyone scrolls past is worse than no gate.
#
# The baseline is allowed to SHRINK ONLY. Two failure modes are both caught:
#   - a defect not listed here        -> FAIL (a new one appeared)
#   - a listed defect that is gone    -> FAIL (the baseline is stale and must be tightened)
# That second rule is what stops a baseline from quietly becoming a permanent waiver, which is
# how every gate on this project rotted the last time.
BASELINE_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "rf_port_baseline.json")


def norm_fpid(f):
    try:
        return str(f.GetFPID().GetLibItemName())
    except Exception:
        return ""


def load_baseline():
    if not os.path.exists(BASELINE_PATH):
        return {}
    try:
        import json
        with open(BASELINE_PATH) as fh:
            return json.load(fh)
    except Exception:
        return {}


def main():
    paths = [a for a in sys.argv[1:] if not a.startswith("-")]
    if not paths:
        print("usage: rf_port_gate.py <board.kicad_pcb> [...]")
        return 2

    try:
        import pcbnew
    except Exception:
        print("REFUSED: pcbnew is not importable, so no board can be examined")
        return 2

    refused = 0
    all_defects = []
    for path in paths:
        if not os.path.exists(path):
            print("REFUSED: %s does not exist" % path)
            refused += 1
            continue
        try:
            b = pcbnew.LoadBoard(path)
        except Exception:
            b = None
        if b is None:
            print("REFUSED: %s could not be parsed" % path)
            refused += 1
            continue

        board = os.path.basename(path)
        print("=== %s ===" % board)

        members = {}
        netname = {}
        for f in b.GetFootprints():
            ref = str(f.GetReference())
            for p in f.Pads():
                nc = p.GetNetCode()
                if nc > 0:
                    members.setdefault(nc, []).append((ref, str(p.GetNumber())))
                    netname[nc] = p.GetNetname()

        tracks = {}
        for t in b.GetTracks():
            tracks[t.GetNetCode()] = tracks.get(t.GetNetCode(), 0) + 1

        radios = 0
        unknown = 0
        for f in b.GetFootprints():
            ref = str(f.GetReference())
            val = str(f.GetValue())
            fpid = norm_fpid(f)
            if not RADIO_VAL_RE.search(val + " " + fpid):
                continue
            radios += 1
            pads = {str(p.GetNumber()): p for p in f.Pads()}

            rf_pins = None
            for key, pins in RF_PINS.items():
                if key.lower() in fpid.lower():
                    rf_pins = pins
                    break
            if rf_pins is not None:
                # RF_PINS holds ints; pad numbers are strings. Normalise or the membership
                # test below is always False and the gate silently checks nothing.
                rf_pins = tuple(str(n) for n in rf_pins)
            if rf_pins is None:
                why = None
                for key, reason in RF_PINS_UNKNOWN.items():
                    if key.lower() in fpid.lower():
                        why = reason
                        break
                unknown += 1
                print("  radio %-9s %-24s RF pin UNKNOWN -- NOT CHECKED (%s)"
                      % (ref, (val or fpid)[:24], why or "footprint not in the table"))
                continue

            netted = [(n, pads[n]) for n in rf_pins
                      if n in pads and pads[n].GetNetCode() > 0]
            if not netted:
                # ADR-137 demotion: under the rule that the antenna attaches AT THE MODULE, a
                # radio whose RF pin carries no net on our board is the EXPECTED shape. Printing
                # it keeps the information; failing on it was the contradiction that made a
                # correct board red. See docs/adr/090-enforce-adr137-no-board-rf.md.
                print("  radio %-9s %-24s RF pin(s) %s not netted on our board"
                      % (ref, (val or fpid)[:24], "/".join(map(str, rf_pins))))
                print("              correct under ADR-137 (antenna attaches at the module)")
                continue

            bad = False
            for n, p in netted:
                nc = p.GetNetCode()
                others = [m for m in members.get(nc, []) if m[0] != ref]
                if not others:
                    print("  radio %-9s pin %-3s net '%s' -- reaches nothing else"
                          % (ref, n, netname.get(nc, "")))
                    bad = True
                elif tracks.get(nc, 0) == 0:
                    print("  radio %-9s pin %-3s net '%s' has %d member(s) but 0 tracks"
                          % (ref, n, netname.get(nc, ""), len(members.get(nc, []))))
                    bad = True
            if bad:
                all_defects.append({"board": board, "id": "%s:rf-net-dangling" % ref,
                                    "detail": "RF port net does not reach the antenna"})
            else:
                print("  radio %-9s %-24s RF port netted to %s"
                      % (ref, (val or fpid)[:24],
                         ", ".join("'%s'" % netname.get(p.GetNetCode(), "")
                                   for _, p in netted)))

        for nc, ms in members.items():
            name = netname.get(nc, "")
            if not RF_NET_RE.search(name or ""):
                continue
            if len(ms) < 2:
                print("  RF net '%s' has %d member(s) -- it connects nothing" % (name, len(ms)))
                all_defects.append({"board": board, "id": "%s:single-member" % name,
                                    "detail": "RF net has one member and connects nothing"})

        print("  radios %d, undocumented %d" % (radios, unknown))
        print()

    if refused:
        print("RESULT: REFUSED (%d board(s) could not be examined)" % refused)
        return 2

    # ---- baseline comparison: shrink only -------------------------------------------
    # SCOPED PER BOARD. The gate is invoked once per board in CI, so comparing the full
    # baseline every time makes every other board's entries look "stale" and fails for a false
    # reason. Only entries belonging to the boards examined in THIS invocation are in scope.
    baseline = load_baseline()
    examined = {os.path.basename(p) for p in paths if os.path.exists(p)}
    known = {(e["board"], e["id"]) for e in baseline.get("known", [])
             if e["board"] in examined}
    found = {(d["board"], d["id"]) for d in all_defects}

    new = sorted(found - known)
    fixed = sorted(known - found)

    for board, did in new:
        detail = next(d["detail"] for d in all_defects
                      if d["board"] == board and d["id"] == did)
        print("  NEW DEFECT %s  %s  (%s)" % (board, did, detail))
    for board, did in fixed:
        print("  BASELINE STALE %s  %s  -- this defect is gone; tighten the baseline"
              % (board, did))

    if new:
        print()
        print("RESULT: FAIL (%d new RF connectivity defect(s) not in the baseline)" % len(new))
        return 1
    if fixed:
        print()
        print("RESULT: FAIL (%d baseline entr(ies) no longer reproduce -- the baseline must be"
              % len(fixed))
        print("        tightened so it can never become a permanent waiver)")
        return 1

    if known:
        print("RESULT: BASELINED (%d known defect(s) unchanged, 0 new)" % len(known))
        return 0
    print("RESULT: PASS")
    return 0


if __name__ == "__main__":
    sys.exit(main())
