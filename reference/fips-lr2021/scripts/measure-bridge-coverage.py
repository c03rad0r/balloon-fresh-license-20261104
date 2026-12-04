#!/usr/bin/env python3
"""Measure diff (added/modified-line) coverage for PR679 bridge-core consumer.

Reproducible calculation of the >=80%-on-added-code gate for patch
0002-bridge-core-consumer.patch against the pinned FIPS fork
(c03rad0r/fips @ 8155e5ffd4baada469ada15eeaa0a3d5bac83c6f).

Method (no builds, no test runs — pure post-processing of EXISTING
cargo-llvm-cov artifacts):

  1. Export line-level LCOV from the surviving fips.profdata once per
     coverage-instrumented object (release/deps executables), using the
     llvm-cov bundled with the active rust toolchain.
  2. Merge per-object LCOV by SUMMING DA hit counts per (file, line).
     Line coverage only cares about hit>0, so summing is safe even when
     two objects embed the same source.
  3. Parse unified diff 0002 hunk-by-hunk; record the NEW-file line
     number of every '+' line (added lines, and the new side of every
     modified line).
  4. Executable changed lines = changed lines that carry a DA record
     in the merged LCOV (i.e. llvm considers them instrumentable).
     Non-executable changed lines (docs, signatures that compile away,
     braces llvm attributes to neighbours) leave the denominator.
  5. Scope, explicitly, so nothing is obscured:
       runtime  = crates/fips-lr2021/src/bridge.rs (modified)
                + crates/bridge-core/src/lib.rs (vendored, added)
       tests    = crates/fips-lr2021/tests/bridge_consumer_adapter.rs
                  (reported separately; test code is not production
                  coverage)
       manifests= Cargo.lock / Cargo.toml / crate Cargo.tomls
                  (not executable; listed for completeness only)
     The headline gate number uses the RUNTIME scope only. Whole-file
     and whole-crate numbers are printed for context but are NOT the
     denominator.

Usage:
  python3 scripts/measure-bridge-coverage.py \
      --cov-dir  <dir with fips.profdata + release/deps> \
      --patch    <path to 0002-bridge-core-consumer.patch> \
      [--out-dir <dir for raw lcov + json>] \
      [--llvm-bin <dir with llvm-cov/llvm-profdata>]

Output: human-readable report on stdout + machine-readable JSON at
<out-dir>/added-coverage.json + raw per-object lcov at <out-dir>/*.lcov.
Exit code 0 always (this is a measurement, not a gate binary).
"""

import argparse
import json
import os
import re
import shutil
import subprocess
import sys
import glob

RUNTIME_FILES = {
    "crates/fips-lr2021/src/bridge.rs": "modified",
    "crates/bridge-core/src/lib.rs": "vendored-added",
}
TEST_FILES = {
    "crates/fips-lr2021/tests/bridge_consumer_adapter.rs": "added",
}
MANIFEST_FILES = (
    "Cargo.lock", "Cargo.toml",
    "crates/fips-lr2021/Cargo.toml", "crates/bridge-core/Cargo.toml",
)


def find_llvm_bin(explicit):
    """First dir containing llvm-cov among: explicit, rustc sysroot, rustup toolchains."""
    cands = []
    if explicit:
        cands.append(explicit)
    try:
        out = subprocess.run(["rustc", "--print", "sysroot"],
                             capture_output=True, text=True, check=True)
        cands.append(out.stdout.strip() + "/lib/rustlib/x86_64-unknown-linux-gnu/bin")
    except Exception:
        pass
    cands += sorted(glob.glob(os.path.expanduser(
        "~/.rustup/toolchains/*/lib/rustlib/x86_64-unknown-linux-gnu/bin")))
    for c in cands:
        if os.path.exists(os.path.join(c, "llvm-cov")):
            return c
    sys.exit("measure-bridge-coverage: no llvm-cov found in: %r" % (cands,))


def discover_objects(cov_dir):
    """Coverage-instrumented executables under <cov_dir>/release/deps."""
    deps = os.path.join(cov_dir, "release", "deps")
    objs = []
    for p in sorted(glob.glob(os.path.join(deps, "*"))):
        b = os.path.basename(p)
        if "." in b:            # skip *.d, hashed-with-ext artifacts
            continue
        if not os.path.isfile(p) or not os.access(p, os.X_OK):
            continue
        if os.path.splitext(b)[0].split("-")[0] not in (
                "fips_lr2021", "fips_lr2021d", "fips_lr2021ctl",
                "bridge_core", "bridge_consumer_adapter"):
            continue
        objs.append(p)
    return objs


def export_lcov(llvm_bin, obj, profdata, out_lcov):
    cmd = [os.path.join(llvm_bin, "llvm-cov"), "export", "-format=lcov",
           "-instr-profile=" + profdata, obj]
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode != 0:
        return False, r.stderr.strip().splitlines()[:1]
    with open(out_lcov, "w") as f:
        f.write(r.stdout)
    return True, None


def parse_lcov(path):
    """-> {abs_source_path: {line_no: summed_hits}, {abs_source_path: file_totals}}"""
    files = {}
    cur = {}
    total_lines = total_hit = 0
    with open(path) as f:
        for line in f:
            line = line.strip()
            if line.startswith("SF:"):
                cur = files.setdefault(line[3:], {})
            elif line.startswith("DA:"):
                lineno, hits = line[3:].split(",")[:2]
                n = int(lineno)
                cur[n] = cur.get(n, 0) + int(hits)
            elif line.startswith("LF:"):
                total_lines += int(line[3:])
            elif line.startswith("LH:"):
                total_hit += int(line[3:])
    return files, {"lf": total_lines, "lh": total_hit}


def merge_lcovs(paths):
    merged = {}
    totals = []
    for p in paths:
        files, tot = parse_lcov(p)
        totals.append((os.path.basename(p), tot))
        for sf, lines in files.items():
            dst = merged.setdefault(sf, {})
            for n, hits in lines.items():
                dst[n] = dst.get(n, 0) + hits
    return merged, totals


def parse_patch_added_lines(patch_path):
    """-> {patch_rel_path: sorted [new-file line numbers of '+' lines]}"""
    result = {}
    cur_file, new_pos, collecting = None, None, False
    with open(patch_path) as f:
        for raw in f:
            line = raw.rstrip("\n")
            if line.startswith("diff --git "):
                cur_file, collecting = None, False
            elif line.startswith("+++ b/"):
                cur_file = line[6:]
                result.setdefault(cur_file, [])
            elif line.startswith("@@"):
                m = re.search(r"\+(\d+)(?:,(\d+))?\s*@@", line)
                if m is None:  # malformed hunk header: stop collecting this file
                    collecting = False
                    continue
                new_pos = int(m.group(1))
                collecting = True
            elif collecting and cur_file is not None:
                if line.startswith("+"):
                    result[cur_file].append(new_pos)
                    new_pos += 1
                elif line.startswith("-"):
                    pass
                elif line.startswith("\\"):
                    pass
                else:  # context line
                    new_pos += 1
    return {k: sorted(v) for k, v in result.items()}


def map_sf(merged_files, rel):
    """Absolute lcov SF path for a patch-relative path (suffix match)."""
    hits = [sf for sf in merged_files if sf.endswith(rel)]
    return hits[0] if len(hits) == 1 else (hits[0] if hits else None)


def scope_stats(merged, sf, changed):
    if sf is None:
        return None
    da = merged.get(sf, {})
    executable = [n for n in changed if n in da]
    covered = [n for n in executable if da[n] > 0]
    uncovered = [n for n in executable if da[n] == 0]
    return {
        "lcov_source": sf,
        "changed_lines": len(changed),
        "executable_changed": len(executable),
        "covered": len(covered),
        "uncovered_lines": uncovered,
        "pct": (100.0 * len(covered) / len(executable)) if executable else None,
        "whole_file_da": len(da),
        "whole_file_covered": sum(1 for v in da.values() if v > 0),
    }


def main():
    here = os.path.dirname(os.path.abspath(__file__))
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--cov-dir", required=True,
                    help="dir containing fips.profdata and release/deps")
    ap.add_argument("--patch", default=os.path.normpath(os.path.join(
        here, "..", "fips", "patches", "0002-bridge-core-consumer.patch")))
    ap.add_argument("--out-dir", default=None)
    ap.add_argument("--llvm-bin", default=None)
    a = ap.parse_args()

    profdata = os.path.join(a.cov_dir, "fips.profdata")
    if not os.path.exists(profdata):
        sys.exit("measure-bridge-coverage: missing %s" % profdata)
    out_dir = a.out_dir or os.path.join(a.cov_dir, "added-coverage-out")
    os.makedirs(out_dir, exist_ok=True)
    llvm_bin = find_llvm_bin(a.llvm_bin)

    objs = discover_objects(a.cov_dir)
    if not objs:
        sys.exit("measure-bridge-coverage: no objects in %s/release/deps" % a.cov_dir)

    print("llvm-cov:  %s" % llvm_bin)
    print("profdata:  %s (%d bytes)" % (profdata, os.path.getsize(profdata)))
    print("patch:     %s" % a.patch)
    print("objects:   %d" % len(objs))

    lcov_paths = []
    for obj in objs:
        name = os.path.basename(obj)
        out_lcov = os.path.join(out_dir, name + ".lcov")
        ok, err = export_lcov(llvm_bin, obj, profdata, out_lcov)
        print("  export %-40s %s" % (name, "ok" if ok else "FAILED: %s" % err))
        if ok:
            lcov_paths.append(out_lcov)
        else:
            os.path.exists(out_lcov) and os.remove(out_lcov)
    if not lcov_paths:
        sys.exit("measure-bridge-coverage: every export failed")

    merged, totals = merge_lcovs(lcov_paths)
    added = parse_patch_added_lines(a.patch)

    result = {"patch": a.patch, "profdata": profdata,
              "objects": [os.path.basename(o) for o in objs],
              "llvm_bin": llvm_bin,
              "per_object_lf_lh": dict(totals),
              "scopes": {}}

    print("\n== scopes ==")
    for scope, entries in (("runtime", RUNTIME_FILES), ("tests", TEST_FILES)):
        agg_exec = agg_cov = 0
        result["scopes"][scope] = {}
        for rel, kind in entries.items():
            changed = added.get(rel, [])
            sf = map_sf(merged, rel)
            st = scope_stats(merged, sf, changed)
            st["change_kind"] = kind
            result["scopes"][scope][rel] = st
            if st is None or sf is None:
                print("  %-46s NOT IN PROFILE (no lcov record)" % rel)
                continue
            agg_exec += st["executable_changed"]
            agg_cov += st["covered"]
            print("  %-46s changed=%d exec=%d cov=%d uncov=%s" % (
                rel, st["changed_lines"], st["executable_changed"],
                st["covered"], st["uncovered_lines"]))
        pct = (100.0 * agg_cov / agg_exec) if agg_exec else None
        result["scopes"][scope]["_aggregate"] = {
            "executable_changed": agg_exec, "covered": agg_cov, "pct": pct}
        print("  %-46s exec=%d cov=%d => %s" % (
            "AGGREGATE (%s)" % scope, agg_exec, agg_cov,
            "n/a" if pct is None else "%.2f%%" % pct))

    manifests = [p for p in added if p in MANIFEST_FILES]
    result["manifest_only_files"] = manifests
    print("\nmanifest-only changed files (not executable, excluded): %s"
          % ", ".join(manifests))

    agg = result["scopes"]["runtime"]["_aggregate"]
    print("\n== HEADLINE (gate >= 80%%) ==")
    print("executable changed RUNTIME lines covered: %d / %d = %s"
          % (agg["covered"], agg["executable_changed"],
             "n/a" if agg["pct"] is None else "%.2f%%" % agg["pct"]))
    gate = agg["pct"] is not None and agg["pct"] >= 80.0
    result["gate_pass"] = gate
    print("gate: %s" % ("PASS" if gate else "BELOW 80%"))

    with open(os.path.join(out_dir, "added-coverage.json"), "w") as f:
        json.dump(result, f, indent=1, sort_keys=True)
    print("\nraw lcov + json written to: %s" % out_dir)


if __name__ == "__main__":
    main()
