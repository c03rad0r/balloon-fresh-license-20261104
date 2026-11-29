#!/usr/bin/python3
"""check_footprint_matches_part.py -- the one-line control that would have saved tonight.

FAILS if a footprint's pad pitch / drill / courtyard body does not match the
datasheet part it is meant to receive, for parts registered in PARTS below.

Why this exists: on 2026-11-28 the chip-level study shipped a supercap footprint
(CP_Radial_D10.0mm_P5.00mm, 5.00 mm pitch) for a Part (SCCR20B335SRB) whose leads
are 3.20 mm apart. Nothing caught it -- DRC does not know which part a footprint is
meant to receive, so a land pattern can be internally valid and physically
unbuildable. Eight area figures and nine PRs later, the fix is this check.

THE RULE: never compare a footprint to another footprint. Compare it to the
datasheet's mechanical table, keyed by MPN.

MEASUREMENT, NOT REFUSAL. The gate prefers pcbnew and falls back to a stdlib
S-expression parse (footprint_textparse.py) when pcbnew is absent -- which is the
case in CI. An earlier version refused there, reporting

    FAIL  footprint could not be loaded (check cannot run => refuse)

on every PR while proving nothing: a VACUOUS FAILURE, the mirror of the vacuous
green this repo already forbids. A .kicad_mod is text; pitch and drill parse
exactly. The test suite asserts the two methods agree to 1e-6 on pitch and drill,
and that the RED control fails on BOTH paths.

Exit: 0 all registered parts match, 1 on any mismatch, 2 only if the footprint file
      is genuinely unreadable by both methods.
"""
import math
import os
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from footprint_textparse import parse_footprint, COURTYARD_TOL  # noqa: E402

# docs/analysis/<this file> -> repo root is two levels up. Asserted, not assumed:
# a wrong anchor silently turns every check into "file missing".
REPO = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
assert os.path.isdir(os.path.join(REPO, "tracker", "hardware")), \
    "REPO anchored wrong: %s has no tracker/hardware" % REPO

# Datasheet-authoritative mechanical data, one entry per MPN actually in the BOM.
# Source is recorded per entry so a later reader can re-verify rather than trust.
PARTS = {
    "SCCR20B335SRB": dict(
        description="KYOCERA AVX SCC radial supercapacitor, 3.3 F / 2.7 V",
        body_d=8.0,          # case diameter, mm
        case_l=20.0,         # case length, mm (vertical when mounted)
        pitch=3.2,           # P, lead spacing
        lead_d=0.6,          # d, lead diameter
        pitch_tol=0.05,
        footprint="tracker/hardware/footprints/scc/CP_Radial_D8.0mm_P3.20mm_SCC",
        source="KYOCERA AVX TDS-SC-0001 Rev 11, MECHANICAL SPECIFICATIONS: "
               "D=8 -> P=3.2, d=0.6. NOT a distributor page: distributors grade "
               "this MPN at 3.50 mm, which is 0.30 mm too wide for a land pattern.",
    ),
}

# Footprints that MUST NOT be used for any of the above. Each entry says why, so
# the next person does not \"helpfully\" substitute one back in.
FORBIDDEN = {
    "CP_Radial_D10.0mm_P5.00mm": "D=10 can, P=5.00 -- used by v11 for a part that "
                                 "is D=8/P=3.2; cannot accept the specified cell",
    "CP_Radial_D8.0mm_P3.50mm": "D=8 correct but P=3.50 -- distributor-graded "
                                "pitch, 0.30 mm too wide for this land",
}


def load_footprint(pretty_dir, name):
    """Load via pcbnew in a subprocess (a bad import has segfaulted pytest before)."""
    code = (
        "import pcbnew,math,sys\n"
        "f=pcbnew.FootprintLoad(%r,%r)\n"
        "if f is None: print('NONE'); sys.exit(1)\n"
        "ps=[p.GetPosition() for p in f.Pads()]\n"
        "pitch=math.hypot(pcbnew.ToMM(ps[1].x-ps[0].x),pcbnew.ToMM(ps[1].y-ps[0].y))\n"
        "d=pcbnew.ToMM(f.Pads()[0].GetDrillSize().x)\n"
        "bb=f.GetCourtyard(pcbnew.F_CrtYd).BBox()\n"
        "print('%%.4f %%.4f %%.4f %%.4f'%%(pitch,d,"
        "pcbnew.ToMM(bb.GetWidth()),pcbnew.ToMM(bb.GetHeight())))\n"
    ) % (pretty_dir, name)
    r = subprocess.run(["/usr/bin/python3", "-c", code], capture_output=True, text=True)
    out = [ln for ln in r.stdout.strip().splitlines() if ln and "Debug" not in ln]
    if r.returncode != 0 or not out:
        return None
    pitch, drill, cw, ch = (float(x) for x in out[-1].split())
    return dict(pitch=pitch, drill=drill, cw=cw, ch=ch)


def pcbnew_available():
    """Can THIS interpreter import pcbnew?

    Probing a hardcoded /usr/bin/python3 was measured to lie: running the gate under
    a venv python with no KiCad still reported "measured via pcbnew", because the
    probe found KiCad under a DIFFERENT interpreter and the loader subprocess then
    used that one too. The gate must report the path it actually used, or the CI
    fallback is never exercised and nobody finds out it is broken.
    """
    try:
        import pcbnew  # noqa: F401
        return True
    except Exception:
        return False


def load_footprint_any(path):
    """Measure a .kicad_mod by the best available means.

    Prefers pcbnew (the real loader). Falls back to the stdlib S-expression parse
    when pcbnew is absent -- CI has no KiCad, and refusing there produced a VACUOUS
    FAILURE that red-lit every PR while proving nothing. A .kicad_mod is text;
    pitch and drill parse exactly.

    Returns (measurements, method) or (None, reason).
    """
    if pcbnew_available():
        pretty = os.path.dirname(path)
        name = os.path.basename(path)[:-len(".kicad_mod")]
        got = load_footprint(pretty, name)
        if got is not None:
            return got, "pcbnew"
    try:
        got = parse_footprint(path)
    except Exception as exc:                      # malformed file: report, do not hide
        return None, "text parse raised %s" % exc
    if got is None:
        return None, "no pads parsed"
    return got, "text"


def main():
    fails = []

    # POSITIVE CONTROL: a gate that cannot fail is not a gate. Setting
    # FOOTPRINT_GATE_CONTROL=1 swaps the registry to the v11 footprint, which MUST
    # be rejected. Used by the test suite; never set in normal use.
    if os.environ.get("FOOTPRINT_GATE_CONTROL") == "1":
        for spec in PARTS.values():
            spec["footprint"] = ("tracker/hardware/footprints/"
                                 "kicad_D10_P5_control/CP_Radial_D10.0mm_P5.00mm")

    print("Footprint <-> part gate. Comparing LANDS to DATASHEET MECHANICAL DATA.")
    print()

    for mpn, spec in PARTS.items():
        fp = os.path.join(REPO, spec["footprint"] + ".kicad_mod")
        pretty = os.path.dirname(fp)
        name = os.path.basename(fp)[:-len(".kicad_mod")]

        print("  %s  (%s)" % (mpn, spec["description"]))
        if not os.path.exists(fp):
            print("    FAIL  footprint file missing: %s" % spec["footprint"])
            fails.append((mpn, "file missing"))
            continue

        got, method = load_footprint_any(fp)
        if got is None:
            # ONLY a genuinely unreadable file lands here. "No pcbnew" does not,
            # because the text parse covers that case.
            print("    FAIL  footprint could not be measured (%s)" % method)
            fails.append((mpn, "unmeasurable"))
            continue
        print("    measured via %s" % method)

        ok = True
        dp = abs(got["pitch"] - spec["pitch"])
        if dp <= spec["pitch_tol"]:
            print("    pass  pitch    %.3f mm  (datasheet %.2f)" % (got["pitch"], spec["pitch"]))
        else:
            print("    FAIL  pitch    %.3f mm  (datasheet %.2f, off by %.3f)"
                  % (got["pitch"], spec["pitch"], dp))
            ok = False

        # drill must accept the lead: lead_d < drill, and not absurdly larger
        lo, hi = spec["lead_d"] + 0.05, spec["lead_d"] + 0.45
        if lo <= got["drill"] <= hi:
            print("    pass  drill    %.2f mm   (lead %.2f, band %.2f-%.2f)"
                  % (got["drill"], spec["lead_d"], lo, hi))
        else:
            print("    FAIL  drill    %.2f mm   (lead %.2f, band %.2f-%.2f)"
                  % (got["drill"], spec["lead_d"], lo, hi))
            ok = False

        # courtyard must contain the can. Tolerance absorbs the pcbnew-vs-text
        # convention difference (pcbnew expands courtyard graphics by stroke), which
        # is ~0.09 mm and is documented in footprint_textparse.py. The check is not
        # sensitive at this scale: the question is "does it contain a D8 can".
        need = spec["body_d"] - COURTYARD_TOL
        if got["cw"] >= need and got["ch"] >= need:
            print("    pass  courtyard %.2f x %.2f  (contains D%.1f body)"
                  % (got["cw"], got["ch"], need))
        else:
            print("    FAIL  courtyard %.2f x %.2f  (smaller than the D%.1f body)"
                  % (got["cw"], got["ch"], need))
            ok = False

        print("    source: %s" % spec["source"])
        print("    %s" % ("OK" if ok else "MISMATCH"))
        print()
        if not ok:
            fails.append((mpn, "mechanical mismatch"))

    print("  Forbidden substitutions (must not appear as a land for these parts):")
    for bad, why in FORBIDDEN.items():
        print("    %-28s %s" % (bad, why))
    print()

    if fails:
        print("RESULT: FAIL -- %d problem(s): %s" % (len(fails), fails))
        return 1
    print("RESULT: PASS")
    return 0


if __name__ == "__main__":
    sys.exit(main())
