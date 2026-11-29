#!/usr/bin/python3
"""extract_chip_level_lib.py -- make the placement board's footprints retrievable.

FINDING: the chip-level placement board embeds 5 footprints whose library nickname
is `chip_level`, but NO such library exists in the repo. Two more reference
`custom` and `(none)`. The parts live only inside the .kicad_pcb. Consequences:

  * DRC reports 7 `lib_footprint_issues` -- "configuration does not include the
    footprint library". That is not a settings nit: there IS no library to include.
  * None of those parts can be checked against a library, so the footprint<->part
    gate is blind for them -- the same blind spot as the supercap pitch defect.
  * Regenerating the board from a netlist would lose them.

This script extracts each embedded footprint as a real .kicad_mod and re-points the
board's LIB_IDs at a nickname that resolves inside the repo.

It works by TEXT extraction from the board S-expression rather than pcbnew's
FootprintSave, because this pcbnew build (9.0.9, distro python) exposes no IO_MGR
and FootprintSave() returns None from its plugin lookup -- both measured here. A
text extract keeps every pad exactly as drawn and does not depend on the API.

Run: /usr/bin/python3 docs/analysis/extract_chip_level_lib.py [--apply]
"""
import os
import re
import sys

BOARD = "docs/analysis/chip-level-42x38-landfix/hub_chip_level_42x38_landfixed.kicad_pcb"
OUT_LIB = "tracker/hardware/footprints/chip_level.pretty"
LIB_NICK = "chip_level"

# items that already have a real home in the repo -- re-point, never duplicate
ALREADY_HOMED = {
    "LoRa2021F33_2G4": "f33",
    "CP_Radial_D8.0mm_P3.20mm_SCC": "scc",
}
HOME_DIR = {
    "f33": "tracker/hardware/footprints/f33",
    "scc": "tracker/hardware/footprints/scc",
}


def sexp_blocks(text, head):
    """Yield (start, end) of each balanced (head ...) block in text."""
    pat = re.compile(r"\(" + re.escape(head) + r'[\s"]')
    i = 0
    while True:
        m = pat.search(text, i)
        if not m:
            return
        start = m.start()
        depth = 0
        j = start
        in_str = False
        while j < len(text):
            ch = text[j]
            if ch == '"' and text[j - 1] != "\\":
                in_str = not in_str
            if not in_str:
                if ch == "(":
                    depth += 1
                elif ch == ")":
                    depth -= 1
                    if depth == 0:
                        yield (start, j + 1)
                        i = j + 1
                        break
            j += 1
        else:
            return


def lib_id_of(block):
    m = re.search(r'\(footprint "([^"]+)"', block)
    if not m:
        return None, None
    full = m.group(1)
    if ":" in full:
        nick, item = full.split(":", 1)
        return nick, item
    return "", full


def main():
    apply = "--apply" in sys.argv
    text = open(BOARD, encoding="utf-8").read()

    found = {}
    for s, e in sexp_blocks(text, "footprint"):
        block = text[s:e]
        nick, item = lib_id_of(block)
        if item:
            found.setdefault((nick, item), []).append(block)

    print("embedded footprints on the board:")
    for (nick, item), blocks in sorted(found.items()):
        homed = item in ALREADY_HOMED
        print("  %-30s nick=%-12s x%d %s"
              % (item, nick or "(none)", len(blocks),
                 "-> %s (already in repo)" % ALREADY_HOMED[item] if homed else ""))

    if apply:
        os.makedirs(OUT_LIB, exist_ok=True)

    wrote, repointed = [], []
    for (nick, item), blocks in sorted(found.items()):
        if item in ALREADY_HOMED:
            want = ALREADY_HOMED[item]
            if nick != want:
                repointed.append((nick, want, item))
            continue
        body = blocks[0]
        # strip the library nickname so the file is a bare .kicad_mod
        body = re.sub(r'\(footprint "([^":]*):([^"]+)"',
                      r'(footprint "\2"', body, count=1)
        path = os.path.join(OUT_LIB, item + ".kicad_mod")
        if apply:
            with open(path, "w", encoding="utf-8") as fh:
                fh.write(body + "\n")
        wrote.append(item)

    print()
    print("write %d footprints to %s: %s" % (len(wrote), OUT_LIB, wrote))
    print("re-point %d nickname(s): %s"
          % (len(repointed), ["%s -> %s (%s)" % r for r in repointed]))

    if not apply:
        print("\nDRY RUN. Re-run with --apply to write.")
        return 0

    new = text
    for old_nick, want, item in repointed:
        # two shapes: "nick:item" and a bare "item" with no library at all
        if old_nick:
            new = new.replace('(footprint "%s:%s"' % (old_nick, item),
                              '(footprint "%s:%s"' % (want, item))
        else:
            new = new.replace('(footprint "%s"' % item,
                              '(footprint "%s:%s"' % (want, item))
    if new != text:
        with open(BOARD, "w", encoding="utf-8") as fh:
            fh.write(new)
        print("\nboard LIB_IDs rewritten")

    print("\nverification:")
    ok = True
    chk = open(BOARD, encoding="utf-8").read()
    for s, e in sexp_blocks(chk, "footprint"):
        nick, item = lib_id_of(chk[s:e])
        if item in ALREADY_HOMED:
            home = HOME_DIR[ALREADY_HOMED[item]]
            exists = os.path.exists(os.path.join(home, item + ".kicad_mod"))
        elif nick == LIB_NICK:
            exists = os.path.exists(os.path.join(OUT_LIB, item + ".kicad_mod"))
        else:
            exists = False
        ok = ok and exists
        print("  %-30s %-12s %s" % (item, nick or "(none)",
                                    "resolves" if exists else "NO LIBRARY"))
    print("\nRESULT: %s" % ("PASS" if ok else "FAIL"))
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
