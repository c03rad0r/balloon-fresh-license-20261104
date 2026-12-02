"""Carrier-policy gate; --readiness also requires a board-bound assembly evidence contract.

Neither mode qualifies assembled RF performance. See ADR-137 section 7.5.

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
import hashlib
import json
import os
from pathlib import Path
import re
import sys
from urllib.parse import urlparse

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


def evidence_verified(item):
    """Check review-record completeness, NOT the truth of a vendor claim."""
    if not isinstance(item, dict) or item.get("status") != "verified":
        return False
    if not all(isinstance(item.get(k), str) and item[k].strip()
               for k in ("manufacturer_url", "locator", "reviewer", "value")):
        return False
    url = urlparse(item["manufacturer_url"])
    return url.scheme == "https" and bool(url.hostname)


# Deliberately explicit: IPEX without a series is not a mating specification.
# Exact SX1280 assemblies this project may claim. EMPTY ON PURPOSE: no vendor assembly has been
# verified for this board yet, so every SX1280 contract currently blocks. Add an entry ONLY with a
# manufacturer page and ordering code in the same commit, and remove whatever unblocked it.
SX1280_APPROVED = ()

COAX_MATES = {
    "SMA female standard": "SMA male standard",
    "SMA male standard": "SMA female standard",
    "RP-SMA female": "RP-SMA male",
    "RP-SMA male": "RP-SMA female",
    "U.FL receptacle": "U.FL plug",
    "U.FL plug": "U.FL receptacle",
    "MMCX jack": "MMCX plug",
    "MMCX plug": "MMCX jack",
}


def assembly_blockers(data, board_path):
    """Board-bound evidence contract. No waiver and no assertion of RF performance."""
    # `True == 1` and `1.0 == 1` in Python, so `!= 1` accepts schema_version: true and 1.0.
    # Require the exact type AND value. Measured by independent review of PR #673.
    if (not isinstance(data, dict)
            or type(data.get("schema_version")) is not int
            or data.get("schema_version") != 1):
        return ["missing/invalid assembly contract (schema_version must be the integer 1)"]
    problems = []
    if data.get("board_sha256") != hashlib.sha256(Path(board_path).read_bytes()).hexdigest():
        problems.append("assembly evidence does not bind to these board bytes")
    radios = data.get("radios")
    if not isinstance(radios, list) or not radios:
        return problems + ["required F33 LR2021 and SX1280 assemblies absent"]
    roles = []
    refs = []
    for r in radios:
        if not isinstance(r, dict):
            problems.append("invalid radio record")
            continue
        role = r.get("role")
        roles.append(role)
        refs.append(r.get("carrier_ref"))
        prefix = str(role) + ": "
        if (role == "f33_lr2021" and (r.get("chip") != "LR2021"
                or r.get("model") != "LoRa2021F33-2G4" or r.get("manufacturer") != "NiceRF")):
            problems.append(prefix + "exact NiceRF F33 required")
        if role == "sx1280" and r.get("chip") != "SX1280":
            problems.append(prefix + "SX1280 required, not SX1281")
        if role == "sx1280":
            # The EBYTE E28 family is ambiguous: its manual cover says SX1280 while the v1.2
            # introduction says SX1281 (recorded in docs/analysis/radio-assembly-evidence.md).
            # A contract naming that family therefore cannot demonstrate WHICH silicon is
            # fitted, so it cannot satisfy "exact purchased assembly". No waiver exists.
            blob = " ".join(str(r.get(k, "")) for k in ("manufacturer", "model",
                                                       "ordering_code")).upper()
            if "E28" in blob:
                problems.append(prefix + "E28 family is SX1280/SX1281 ambiguous; "
                                         "name the exact approved SX1280 assembly")
            elif not any(tok in blob for tok in SX1280_APPROVED):
                problems.append(prefix + "SX1280 assembly is not an approved part "
                                         "(manufacturer/model/ordering code unverified)")
        for field in ("manufacturer", "model", "ordering_code", "carrier_ref"):
            if not isinstance(r.get(field), str) or not r[field].strip():
                problems.append(prefix + field + " absent")
        if r.get("assembly_type") != "purchased_module" or r.get("all_rf_on_module") is not True:
            problems.append(prefix + "all RF must reside on a purchased assembly")
        ev = r.get("evidence")
        for field in ("ordering", "bands", "power", "spi", "mounting", "rf_boundary"):
            if not isinstance(ev, dict) or not evidence_verified(ev.get(field)):
                problems.append(prefix + field + " evidence unverified")
        ports = r.get("ports")
        required = {"sub_ghz", "2g4"} if role == "f33_lr2021" else {"2g4"}
        if not isinstance(ports, list):
            ports = []
        names = [p.get("name") for p in ports if isinstance(p, dict)]
        if set(n for n in names if isinstance(n, str)) != required or len(names) != len(required):
            problems.append(prefix + "required module ports absent/duplicated")
        for p in ports:
            if not isinstance(p, dict):
                problems.append(prefix + "invalid port")
                continue
            connector = p.get("connector")
            if (not isinstance(connector, str) or connector not in COAX_MATES
                    or p.get("populated") is not True or p.get("impedance_ohm") != 50
                    or not evidence_verified(p.get("evidence"))):
                problems.append(prefix + "populated native 50-ohm coax port unverified")
            cable = p.get("cable")
            if not isinstance(cable, dict):
                problems.append(prefix + "cable absent")
                continue
            antenna = cable.get("antenna_port")
            if (not isinstance(cable.get("ordering_code"), str) or not cable["ordering_code"].strip()
                    or cable.get("impedance_ohm") != 50
                    or not isinstance(connector, str) or connector not in COAX_MATES
                    or cable.get("module_end") != COAX_MATES.get(connector)
                    or not isinstance(antenna, str) or antenna not in COAX_MATES
                    or cable.get("antenna_end") != COAX_MATES.get(antenna)
                    or not evidence_verified(cable.get("mating_verified"))):
                problems.append(prefix + "50-ohm cable SKU/end mating unverified")
    if sorted(str(role) for role in roles) != ["f33_lr2021", "sx1280"]:
        problems.append("exactly one F33 LR2021 and one SX1280 role required")
    if len(set(str(ref) for ref in refs)) != len(refs):
        problems.append("radio roles must use distinct carrier interfaces")
    return problems


# A radio MODULE is identified by its library ITEM NAME, never by its Value field. The Value is
# a free-text label an operator can type ("F33" on a resistor), so matching it is a one-word
# bypass of the entire readiness gate. Measured by independent review of PR #673 (2026-12-02):
# a Device:R_0603 with Value "F33" and six nets satisfied the old check.
RADIO_ITEM_TOKENS = ("LORA2021F33", "LR2021", "SX1280", "E28-2G4", "RFM9")

# An interface HEADER is a connector family whose item name says pin header / socket, not merely
# any footprint whose library nickname starts with CONNECTOR (which includes audio jacks, DC
# barrels and card cages).
HEADER_ITEM_PREFIXES = ("PINHEADER", "PINHEADER", "PIN_SOCKET", "CONN_01X", "CONN_02X",
                        "IDC", "FFC_", "JST_")


def carrier_interface_valid(footprint):
    """Reject absent, passive or ground-only placeholders (not pin-map proof).

    Identity comes from the library ITEM NAME. Value text is ignored on purpose: see the
    constant comment above for the measured bypass that made this necessary.
    """
    if footprint is None:
        return False
    ident = footprint.GetFPID()
    item = str(ident.GetLibItemName()).upper()
    if not item:
        return False
    is_radio = any(tok in item for tok in RADIO_ITEM_TOKENS)
    is_header = any(item.startswith(pref) for pref in HEADER_ITEM_PREFIXES)
    nets = {p.GetNetCode() for p in footprint.Pads() if p.GetNetCode() > 0}
    # Power, ground and the four SPI signals require at least six distinct nets.
    return (is_header or is_radio) and len(nets) >= 6


def main(argv):
    readiness = len(argv) > 1 and argv[1] == "--readiness"
    if readiness:
        argv = [argv[0], *argv[2:]]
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
        # In readiness mode the carrier verdict is printed AFTER the assembly evidence, and it is
        # labelled CARRIER RESULT. Printing a bare "RESULT: PASS" before the assembly block meant a
        # BLOCKED run still contained the string "RESULT: PASS", so any consumer grepping for that
        # token false-passed readiness. Measured by independent review of PR #673 (2026-12-02).
        carrier_rc = board_rc      # snapshot the carrier-policy verdict BEFORE assembly adds to it
        if not readiness:
            print("  RESULT: %s" % ("FAIL" if board_rc else "PASS"))
        if readiness:
            evidence_path = Path(path).with_suffix(".radio-assembly.json")
            try:
                data = json.loads(evidence_path.read_text())
                blockers = assembly_blockers(data, path)
            except (OSError, ValueError) as exc:
                data = None
                blockers = ["assembly evidence unreadable: %s" % exc]
            # The carrier may use digital headers instead of module footprints.
            # Require both declared interfaces to exist and be netted; no waiver.
            if isinstance(data, dict) and isinstance(data.get("radios"), list):
                for r in data["radios"]:
                    if not isinstance(r, dict):
                        continue
                    ref = r.get("carrier_ref")
                    f = b.FindFootprintByReference(ref) if isinstance(ref, str) else None
                    if not carrier_interface_valid(f):
                        blockers.append("absent/unwired carrier interface: %s" % ref)
            if allow:
                blockers.append("historical .adr137-allow waiver cannot authorize readiness")
            if board_rc:
                blockers.append("carrier-policy failed")
            for blocker in blockers:
                print("  BLOCK ASSEMBLY: " + blocker)
            print("  ASSEMBLY EVIDENCE: %s" % ("BLOCKED" if blockers else "COMPLETE (not RF qualification)"))
            board_rc = max(board_rc, bool(blockers))
            # Printed last and distinctly: this is the CARRIER-policy verdict only. Readiness is
            # the ASSEMBLY EVIDENCE line above; a bare RESULT: PASS here would be the false-pass
            # the review found.
            # The label must not CONTAIN the bare token "RESULT: PASS" -- a consumer grepping
            # for that substring would still false-pass, so "CARRIER RESULT:" was not enough.
            print("  CARRIER POLICY: %s (not assembly readiness)"
                  % ("FAIL" if carrier_rc else "PASS"))
        else:
            print("  ASSEMBLY READINESS: NOT CHECKED (use --readiness)")
        rc = max(rc, board_rc)
    return rc


if __name__ == "__main__":
    sys.exit(main(sys.argv))
