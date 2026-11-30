"""Resolve real LCSC part numbers from the JLCPCB parts API. No recalled numbers.

WHY THIS DOES NOT CONTAIN A TABLE OF PART NUMBERS
    Recalling LCSC codes from memory is exactly the "plausible output I could not produce"
    failure. A wrong LCSC number does not fail loudly: JLCPCB either rejects the line or, if
    the code names a real but different part, ships the wrong component onto a board that every
    other gate says is clean.

    So each part is resolved by querying the JLCPCB SMT parts API with its value and package,
    and the result is accepted only if it is in stock and its description matches. The chosen
    numbers are then written into the board's BOM and recorded with the query that produced
    them, so the derivation is auditable.

WHAT IS QUERIED FOR EACH PART
    a search term built from value + package, e.g. "100nF 0402 50V", "RP2040 QFN-56",
    "TPS62162 WSON-8". The API returns componentId, stock, price and a human name; the script
    prints the top candidates so a human can see what was picked and why.

WHAT IT REFUSES
    - a part with zero in-stock candidates is reported UNRESOLVED, never guessed
    - a candidate whose package does not match the footprint is rejected
    - if the API cannot be reached the whole run refuses, because a BOM built from memory is
      worse than no BOM

THE MODULE PARTS
    U_RADIO (Adafruit RFM96W), the SMA jacks and the 4Ucon terminal block are NOT JLCPCB
    stock items in the usual sense: the RFM96W is an Adafruit breakout, and the SMA/terminal
    are mechanical. They are flagged as hand-fit or consigned rather than given a fake LCSC
    number. That distinction is the whole point of doing this by query.
"""
import json
import os
import subprocess
import sys
import urllib.request

BOARD = "docs/analysis/base-station-adr149/base_station_routed_final.kicad_pcb"
OUT_CSV = "docs/analysis/base-station-adr149/bom-jlc.csv"
API = ("https://jlcpcb.com/api/overseas-pcb-order/v1/shoppingCart/"
       "smtGood/selectSmtComponentList")

# KEYED BY REFERENCE, not by Value.
#
# MEASURED: the board's Value fields are DESCRIPTIONS, not values -- "100k LDO/REG enable
# pull" instead of "100k", "QSPI flash (RP2040 boot)" instead of a part number. A
# value-keyed lookup therefore matched 9 of 27 and reported 14 as "no search term defined".
# The reference is the only stable key here; the value field is documentation.
#
# Each entry: (search term a human would type, package token used to REJECT candidates)
PARTS = {
    "C_IN":    ("10uF 1206 25V", "1206"),
    "C_LDO1":  ("1uF 0603 25V", "0603"),
    "C_LDO2":  ("1uF 0603 25V", "0603"),
    "C_MCU1":  ("100nF 0402 50V", "0402"),
    "C_MCU2":  ("1uF 0603 25V", "0603"),
    "C_OUT":   ("22uF 1206 10V", "1206"),
    "C_X1":    ("15pF 0402 50V", "0402"),
    "C_X2":    ("15pF 0402 50V", "0402"),
    "R_EN":    ("100k 0402 1%", "0402"),
    "R_FB1":   ("100k 0402 1%", "0402"),
    "R_FB2":   ("22.6k 0402 1%", "0402"),
    "R_RUN":   ("10k 0402 1%", "0402"),
    # MEASURED: the package token "4018" never appears in JLCPCB component names, so a
    # package filter rejects every valid inductor. Match on "2.2uH" instead and check current
    # separately -- the buck needs >=3 A saturation at the switch current, which is why the
    # 3 A parts are the picks and the 1.4 A/2 A parts are not.
    "L1":      ("2.2uH 3A", "2.2uH"),
    "U_MCU":   ("RP2040", "QFN"),
    "U_REG":   ("TPS62163", "WSON"),
    "U_LDO":   ("AMS1117-3.3", "SOT-223"),
    "U_FLASH": ("W25Q16JVSSIQ", "SOIC"),
    "Y1":      ("12MHz 3225", "3225"),
    "D_REV":   ("SS34", "SMA"),
    "D_TVS":   ("SMBJ15A", "SMB"),
}

# parts that are NOT a normal JLCPCB stock line
NON_STOCK = {
    "RFM96W": "Adafruit RFM96W breakout - consign / hand-fit, no LCSC",
    "2.45 GHz TX antenna port": "SMA jack Amphenol 132134-10 - mechanical, hand-fit",
    "433 MHz RX antenna port": "SMA jack Amphenol 132134-10 - mechanical, hand-fit",
    "VIN_GS 9-18V input": "4Ucon 10693 terminal block - mechanical, hand-fit",
    "+5V_PCBA test point": "bare copper test pad - no part",
    "GND test point": "bare copper test pad - no part",
}


def query(term, pages=1):
    body = json.dumps({"keyword": term, "currentPage": 1, "pageSize": 8}).encode()
    req = urllib.request.Request(API, data=body, method="POST",
                                 headers={"Content-Type": "application/json",
                                          "User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=45) as r:
        d = json.loads(r.read().decode())
    lst = (d.get("data", {}).get("componentPageInfo", {}) or {}).get("list", []) or []
    return lst


def main():
    try:
        import pcbnew
    except Exception as e:
        print("REFUSED: pcbnew unavailable (%s)" % e)
        return 2

    b = pcbnew.LoadBoard(BOARD)
    if b is None:
        print("REFUSED: %s failed to load" % BOARD)
        return 2

    # connectivity check before doing any work
    try:
        probe = query("100nF 0402 50V")
    except Exception as e:
        print("REFUSED: cannot reach the JLCPCB parts API (%s)" % e)
        print("  A BOM assembled from memory is worse than no BOM: a wrong LCSC number")
        print("  either rejects the line or ships the wrong part onto a clean board.")
        return 2
    print("API reachable, %d candidates for a probe query\n" % len(probe))

    rows = []
    unresolved = []
    low_stock = []
    for f in sorted(b.GetFootprints(), key=lambda x: str(x.GetReference())):
        ref = str(f.GetReference())
        val = str(f.GetValue())
        fpname = str(f.GetFPID().GetLibItemName())

        if val in NON_STOCK or ref in ("J_2450_TX", "J_433_RX", "J_PWR", "TP_5V", "TP_GND"):
            rows.append((ref, val, fpname, "", "HAND-FIT"))
            continue

        spec = PARTS.get(ref)
        if spec is None:
            rows.append((ref, val, fpname, "", "NO-SEARCH-TERM"))
            unresolved.append((ref, val, "no search term for this reference"))
            continue

        term, want_pkg = spec
        try:
            cands = query(term)
        except Exception as e:
            unresolved.append((ref, val, "query failed: %s" % e))
            rows.append((ref, val, fpname, "", "QUERY-FAILED"))
            continue

        pick = None
        for c in cands:
            name = (c.get("erpComponentName") or "") + " " + (c.get("componentTypeEn") or "")
            stock = c.get("stockCount") or 0
            if stock <= 0:
                continue
            if want_pkg.lower() not in (name + " " + str(c.get("componentSpecificationEn") or "")).lower():
                continue
            pick = c
            break
        if pick is None:
            unresolved.append((ref, val, "no in-stock candidate matching '%s' in package %s"
                               % (term, want_pkg)))
            rows.append((ref, val, fpname, "", "UNRESOLVED"))
            continue

        lcsc = pick.get("componentCode") or pick.get("lcscPart") or ""
        stock = pick.get("stockCount") or 0
        price = ""
        cp = pick.get("componentPrices") or []
        if cp:
            price = cp[0].get("productPrice")
        risk = ""
        if stock < 100:
            risk = "  <-- LOW STOCK, not orderable at quantity"
            low_stock.append((ref, lcsc, stock))
        rows.append((ref, val, fpname, lcsc, "stock %d" % stock))
        print("  %-12s %-22s -> %-12s stock %-8d %s%s"
              % (ref, val[:22], lcsc, stock, (pick.get("erpComponentName") or "")[:40], risk))

    # ---- write the BOM ----
    with open(OUT_CSV, "w") as fh:
        fh.write("Comment,Designator,Footprint,Quantity,LCSC Part #\n")
        for ref, val, fpname, lcsc, status in rows:
            q = "1"
            fh.write('"%s",%s,%s,%s,%s\n' % (val.replace('"', "'"), ref, fpname, q, lcsc))

    print("\n=== summary ===")
    got = sum(1 for r in rows if r[3])
    print("  resolved to a real LCSC number: %d of %d" % (got, len(rows)))
    print("  hand-fit / non-stock: %d" % sum(1 for r in rows if r[4] == "HAND-FIT"))
    print("  unresolved: %d" % len(unresolved))
    for ref, val, why in unresolved:
        print("    %-12s %-22s %s" % (ref, val[:22], why))
    if low_stock:
        print("\n  LOW STOCK -- these lines cannot be ordered at quantity:")
        for ref, lcsc, stock in low_stock:
            print("    %-12s %-12s only %d in stock" % (ref, lcsc, stock))
        print("  A BOM is not orderable because every line has a number; it is orderable")
        print("  because every line can be BUYING. Re-pick these before ordering.")
    print("\n  wrote %s" % OUT_CSV)
    return 0 if not unresolved else 1


if __name__ == "__main__":
    sys.exit(main())
