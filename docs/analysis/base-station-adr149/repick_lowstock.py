"""Re-pick the low-stock lines: prefer JLCPCB's own stock, reject anything under MIN_STOCK.

WHY THIS IS A SEPARATE PASS
    The first resolution produced 20 correct LCSC numbers, but three of them cannot be
    ordered:
        D_TVS    C86366    1 in stock
        U_FLASH  C131025   17 in stock
        U_REG    C97534    10 in stock
    A BOM is not orderable because every line HAS a number. It is orderable because every
    line can be BOUGHT. With 1 unit of stock, JLCPCB's assembly service refuses the line or
    places it on backorder for weeks.

    JLCPCB distinguishes "basic" (stocked by JLCPCB, no extended-part fee), "preferred
    extended" (stocked, a fee applies) and "expand" (ordered in). The first pass accepted any
    in-stock candidate; this pass requires stock >= MIN_STOCK and prefers JLCPCB's own.

WHAT IT DOES NOT DO
    It will not invent a substitute. If no candidate clears MIN_STOCK it says so and leaves
    the line unresolved, because silently swapping a TVS diode or a buck regulator for a
    different part changes the electrical design, and no gate on this project would catch it.
"""
import json
import sys
import urllib.request

API = ("https://jlcpcb.com/api/overseas-pcb-order/v1/shoppingCart/"
       "smtGood/selectSmtComponentList")
MIN_STOCK = 500

# reference -> (search terms to try in order, package token)
RETRY = {
    "D_TVS":  (["SMBJ15A", "SMBJ 15V SMB", "TVS 15V SMB"], "SMB"),
    "U_FLASH": (["W25Q16 SOIC-8", "W25Q32 SOIC-8", "W25Q64 SOIC-8"], "SOIC"),
    "U_REG":  (["TPS62162", "TPS62163", "TPS62160"], "WSON"),
}


def query(term, size=20):
    body = json.dumps({"keyword": term, "currentPage": 1, "pageSize": size}).encode()
    req = urllib.request.Request(API, data=body, method="POST",
                                 headers={"Content-Type": "application/json",
                                          "User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=45) as r:
        d = json.loads(r.read().decode())
    return (d.get("data", {}).get("componentPageInfo", {}) or {}).get("list", []) or []


def main():
    picks = {}
    failed = []
    for ref, (terms, pkg) in RETRY.items():
        print("=" * 74)
        print("%s  (need >= %d in stock, package %s)" % (ref, MIN_STOCK, pkg))
        found = None
        for term in terms:
            try:
                cands = query(term)
            except Exception as e:
                print("   %-28s query failed: %s" % (term, e))
                continue
            # rank: JLCPCB's own stock first, then by stock descending
            good = []
            for c in cands:
                name = " ".join(str(c.get(k) or "") for k in
                                ("erpComponentName", "componentTypeEn",
                                 "componentSpecificationEn", "describe"))
                stock = c.get("stockCount") or 0
                lib = (c.get("componentLibraryType") or "").lower()
                if pkg.lower() not in name.lower():
                    continue
                if stock < MIN_STOCK:
                    continue
                rank = 0 if lib in ("base", "preferred") else 1
                good.append((rank, -stock, c, name, lib))
            good.sort(key=lambda t: (t[0], t[1]))
            print("   %-28s %d candidate(s) with >= %d in stock" % (term, len(good), MIN_STOCK))
            for rank, negs, c, name, lib in good[:4]:
                print("       %-12s stock %-8d %-10s %s"
                      % (c.get("componentCode"), c.get("stockCount"), lib, name[:44]))
            if good:
                found = good[0][2]
                break
        if found:
            picks[ref] = (found.get("componentCode"), found.get("stockCount"),
                          found.get("componentLibraryType"))
            print("   PICK %s  stock %s  (%s)"
                  % (picks[ref][0], picks[ref][1], picks[ref][2]))
        else:
            failed.append(ref)
            print("   UNRESOLVED -- no candidate clears %d in stock" % MIN_STOCK)

    print("\n=== outcome ===")
    for ref, (code, stock, lib) in picks.items():
        print("  %-10s %-12s stock %-8s %s" % (ref, code, stock, lib))
    for ref in failed:
        print("  %-10s UNRESOLVED -- needs a design decision, not a substitution" % ref)
    return 0 if not failed else 1


if __name__ == "__main__":
    sys.exit(main())
