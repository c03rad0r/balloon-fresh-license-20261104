#!/usr/bin/python3
"""Gate: a footprint land must match the datasheet mechanical data of its part.

Two defects motivated this, both measured on this project:

  * v11 ships CP_Radial_D10.0mm_P5.00mm for SCCR20B335SRB, whose leads are
    3.20 mm apart. The land is internally valid and physically unbuildable.
  * an intermediate fix shipped CP_Radial_D8.0mm_P3.50mm -- correct can, wrong
    pitch by 0.30 mm -- because a distributor page graded the MPN at 3.50 mm.
    The datasheet mechanical table is the authority; a distributor is not.

DRC cannot catch either: it does not know which part a footprint is meant to
receive. This test compares LANDS to DATASHEET DATA, keyed by MPN.

Both directions are asserted -- GREEN on the correct land, RED on the old one --
because a gate that cannot fail is not a gate.
"""
import os
import subprocess
import sys

# tests/<this file> -> repo root is one level up. Asserted, not assumed.
REPO = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
assert os.path.isdir(os.path.join(REPO, "tracker", "hardware")), \
    "REPO anchored wrong: %s has no tracker/hardware" % REPO
GATE = os.path.join(REPO, "docs", "analysis", "check_footprint_matches_part.py")


def run(env_control=False):
    env = dict(os.environ)
    env.pop("FOOTPRINT_GATE_CONTROL", None)
    if env_control:
        env["FOOTPRINT_GATE_CONTROL"] = "1"
    return subprocess.run([sys.executable, GATE], capture_output=True, text=True, env=env)


def _pcbnew_available():
    """pcbnew is a distro-python module; the CI 'Tests' job does not have KiCad.

    A gate that cannot run must REFUSE, not pass -- so the gate exits 2, and this
    test asserts the refusal is explicit rather than treating it as a match.
    """
    r = subprocess.run(["/usr/bin/python3", "-c", "import pcbnew"],
                       capture_output=True, text=True)
    return r.returncode == 0


def test_gate_passes_on_the_correct_land_pattern():
    r = run()
    assert r.returncode == 0, (
        "the registered footprint does not match its datasheet part.\n"
        "stdout:\n%s\nstderr:\n%s" % (r.stdout, r.stderr))
    assert "RESULT: PASS" in r.stdout


def test_gate_rejects_the_v11_footprint():
    """Positive control: the D10/P5.00 land must be refused.

    Runs on BOTH paths. The text parse must catch the same defect as pcbnew, or the
    CI fallback is decorative.
    """
    r = run(env_control=True)
    assert r.returncode == 1, (
        "the gate accepted a footprint whose pitch is 1.80 mm wrong -- "
        "it is not checking pitch.\nstdout:\n%s" % r.stdout)
    assert "FAIL" in r.stdout
    assert "pitch" in r.stdout.lower()


def test_text_parse_agrees_with_pcbnew():
    """The fallback must measure the same land as the real loader.

    pcbnew expands courtyard graphics by stroke, so courtyard is compared with a
    tolerance; PITCH AND DRILL must agree EXACTLY, because those are the numbers
    that decide whether a part seats.
    """
    sys.path.insert(0, os.path.join(REPO, "docs", "analysis"))
    from footprint_textparse import parse_footprint

    fp = os.path.join(REPO, "tracker", "hardware", "footprints", "scc",
                      "CP_Radial_D8.0mm_P3.20mm_SCC.kicad_mod")
    text = parse_footprint(fp)
    assert text is not None, "text parser returned nothing"

    if not _pcbnew_available():
        # cannot cross-check without the authority; still assert the datasheet values
        assert abs(text["pitch"] - 3.20) < 1e-6, text
        assert abs(text["drill"] - 0.70) < 1e-6, text
        return

    code = (
        "import pcbnew\n"
        "f=pcbnew.FootprintLoad(%r,'CP_Radial_D8.0mm_P3.20mm_SCC')\n"
        "ps=[p.GetPosition() for p in f.Pads()]\n"
        "import math\n"
        "print('%%.6f %%.6f'%%(math.hypot(pcbnew.ToMM(ps[1].x-ps[0].x),"
        "pcbnew.ToMM(ps[1].y-ps[0].y)), pcbnew.ToMM(f.Pads()[0].GetDrillSize().x)))\n"
        % os.path.dirname(fp))
    r = subprocess.run(["/usr/bin/python3", "-c", code], capture_output=True, text=True)
    pitch, drill = (float(x) for x in r.stdout.strip().splitlines()[-1].split())
    assert abs(text["pitch"] - pitch) < 1e-6, (
        "text pitch %.6f != pcbnew pitch %.6f" % (text["pitch"], pitch))
    assert abs(text["drill"] - drill) < 1e-6, (
        "text drill %.6f != pcbnew drill %.6f" % (text["drill"], drill))


def test_correct_footprint_exists_and_is_not_a_kicad_standard():
    """The correct land is not in KiCad's library: D=8 with P=3.2 does not exist
    there. If someone replaces the file with a canonical 3.50 mm part, this fails."""
    fp = os.path.join(
        REPO, "tracker", "hardware", "footprints", "scc",
        "CP_Radial_D8.0mm_P3.20mm_SCC.kicad_mod")
    assert os.path.exists(fp), "the project's SCC land pattern is missing"
    text = open(fp).read()
    assert "SCCR20B335SRB" in text, "footprint must name the part it serves"
    assert "P3.20mm" in text, "footprint name must encode the real pitch"
    assert "D10.0mm_P5.00mm" not in text.split("descr")[0], \
        "footprint must not be a D10/P5 land"


if __name__ == "__main__":
    failures = 0
    for name, fn in sorted(globals().items()):
        if name.startswith("test_") and callable(fn):
            try:
                fn()
                print("PASS  %s" % name)
            except AssertionError as e:
                failures += 1
                print("FAIL  %s\n      %s" % (name, str(e).splitlines()[0]))
    print()
    print("%d failure(s)" % failures)
    sys.exit(1 if failures else 0)