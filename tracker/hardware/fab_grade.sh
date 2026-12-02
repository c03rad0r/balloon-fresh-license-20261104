#!/usr/bin/env bash
# ============================================================================
# fab_grade.sh -- THE v9 HUB FAB-GRADE CHAIN, as one reproducible command.
#
# This exists because the campaign kept losing findings to hand-run commands, and
# because THREE of its defects were the same class: an artifact and its DERIVED
# state drifting apart (a stale DRC report, a stale gerber ZIP, and a stale ZONE
# FILL). Every step below exists to stop that drift.
#
# ORDER MATTERS. Each stage invalidates the next stage's inputs, so a refill MUST
# come after all copper edits, and DRC MUST come after the refill.
#
#   route (strict, no narrowing)
#     -> stitch GND pads to the plane (SAFE: rejects a via that would short)
#       -> REFILL ZONES          (stale fill reads as 0.0000 mm clearance)
#         -> DRC against the FROZEN ruleset
#
# USAGE:
#   tracker/hardware/fab_grade.sh <board.kicad_pcb> [outdir]
#
# Env: KRT=/path/to/KiCadRoutingTools  (default ~/tools/KiCadRoutingTools)
# ============================================================================
set -uo pipefail

HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
BOARD="${1:?usage: fab_grade.sh <board.kicad_pcb> [outdir]}"
OUT="${2:-$HERE/output/fabgrade}"
KRT="${KRT:-$HOME/tools/KiCadRoutingTools}"
if [ ! -d "$KRT/py_router" ]; then KRT="$HOME/repos/KiCadRoutingTools"; fi
# Some hosts keep the router outside $HOME (this machine: /data/repos/KiCadRoutingTools). Search
# before giving up -- but do NOT silently accept a path that does not exist.
if [ ! -d "$KRT/py_router" ]; then
    for c in /data/repos/KiCadRoutingTools /opt/KiCadRoutingTools /srv/KiCadRoutingTools; do
        [ -d "$c/py_router" ] && { KRT="$c"; break; }
    done
fi

# FAIL LOUDLY if the router is not where we think it is. The previous version assigned the fallback
# path without checking it existed, then fell through to a bare `python3` -- so a MISSING ROUTER
# surfaced as "ROUTE FAILED", which reads like a routing problem and is not. Same defect class as commit
# 80723f90 ("a path that does not exist; publish now REFUSES instead of silently no-oping"), which
# fixed this for the builder but not for this script.
if [ ! -d "$KRT/py_router" ]; then
    echo "PREFLIGHT FAIL: no KiCadRoutingTools found." >&2
    echo "  looked in: \$KRT($KRT), \$HOME/tools, \$HOME/repos, /data/repos, /opt, /srv" >&2
    echo "  expected a 'py_router/' directory. Set KRT=/path/to/KiCadRoutingTools." >&2
    echo "  NOT falling through to a bare python3: that turns a missing tool into a fake routing" >&2
    echo "  failure. Install or point KRT at the router, then re-run." >&2
    exit 2
fi

# Pick an interpreter that actually CAN run the router. KRT venvs vary: on this host the .venv has a
# working numpy/scipy but NO pcbnew, while the system python3 has pcbnew. Verify by importing, and
# check the system one first because the router needs pcbnew to read a board at all.
PY=""
for cand in "$KRT/.venv/bin/python" python3; do
    command -v "$cand" >/dev/null 2>&1 || [ -x "$cand" ] || continue
    if "$cand" -c "import pcbnew" >/dev/null 2>&1; then PY="$cand"; break; fi
done
if [ -z "$PY" ]; then
    echo "PREFLIGHT FAIL: no interpreter with pcbnew could be found." >&2
    echo "  tried: $KRT/.venv/bin/python, python3. The router cannot read a board without pcbnew." >&2
    exit 2
fi
echo "    KRT   : $KRT"
echo "    PY    : $PY"

# The FROZEN ruleset, and the project the board must be graded against.
RULES="$HERE/jlcpcb-s1-frozen.kicad_dru"
PROJ="$HERE/hub_board_v9.kicad_pro"

mkdir -p "$OUT"
STEM="$(basename "$BOARD" .kicad_pcb)"

echo "=== fab_grade chain: $STEM"
echo "    KRT   : $KRT"
echo "    rules : $RULES"
echo

# --- 0. preflight -----------------------------------------------------------
for f in "$RULES" "$PROJ"; do
  [ -f "$f" ] || { echo "MISSING: $f"; exit 1; }
done
command -v kicad-cli >/dev/null || { echo "MISSING: kicad-cli"; exit 1; }
echo "[0] preflight ok"

# --- 1. route: STRICT fab floor, escalation OFF -----------------------------
# --escalation off  =>  "sizes and clearances are exact; a net that cannot
# complete at them FAILS AND IS REPORTED; nothing is narrowed or shrunk."
# This is the whole point: a board that 'passes' at 0.0889 mm is a lie.
echo "[1] routing at the FROZEN floor (0.20 track / 0.20 clr / 0.60 via / 0.30 drill), escalation off"
"$PY" "$KRT/py_router/route.py" "$BOARD" "$OUT/${STEM}_strict.kicad_pcb" \
    --track-width 0.2 --clearance 0.2 --via-size 0.6 --via-drill 0.3 \
    --escalation off --json-out "$OUT/${STEM}_strict_route.json" 2>&1 \
  | grep -E 'Single-ended|Multi-point|escalat' || true
ROUTED="$OUT/${STEM}_strict.kicad_pcb"
[ -f "$ROUTED" ] || { echo "ROUTE FAILED to produce $ROUTED"; exit 1; }

# --- 2. stitch GND pads to the plane (v2: safe, rejects shorts) -------------
echo "[2] stitching GND pads (safe mode)"
python3 "$HERE/stitch_gnd_planes.py" "$ROUTED" "$OUT/${STEM}_stitched.kicad_pcb" \
  | sed 's/^/    /'
STITCHED="$OUT/${STEM}_stitched.kicad_pcb"

# --- 3. REFILL ZONES -- without this, DRC reads a stale fill ----------------
# Measured: 504 'clearance ... actual 0.0000 mm' violations were ALL stale fill.
echo "[3] refilling zones (REQUIRED after any copper edit)"
python3 "$HERE/refill_zones.py" "$STITCHED" "$OUT/${STEM}_filled.kicad_pcb" | sed 's/^/    /'
FILLED="$OUT/${STEM}_filled.kicad_pcb"

# --- 4. grade against the FROZEN ruleset -----------------------------------
# Copy the FROZEN project so the router's own relaxed .kicad_pro cannot be used
# to grade itself.
echo "[4] DRC against the FROZEN rules"
cp "$PROJ" "${FILLED%.kicad_pcb}.kicad_pro"
cp "$RULES" "${FILLED%.kicad_pcb}.kicad_dru"
kicad-cli pcb drc --format json --severity-all \
    --output "$OUT/${STEM}_drc.json" "$FILLED" 2>&1 | tail -2

python3 - "$OUT/${STEM}_drc.json" <<'PY'
import json, sys
from collections import Counter
d = json.load(open(sys.argv[1]))
v = d.get("violations", []); u = d.get("unconnected_items", [])
sev = Counter(x.get("severity") for x in v)
typ = Counter(x.get("type") for x in v)
print()
print(f"  unconnected : {len(u)}")
print(f"  violations  : {len(v)}   {dict(sev)}")
for t, n in typ.most_common():
    print(f"      {t:26} {n}")
print()
bad = bool(v) or bool(u)
print("  VERDICT:", "NOT ORDERABLE" if bad else "CLEAN")
# EXIT NON-ZERO ON A BAD VERDICT. Measured defect, 2026-10-17: the script printed "NOT ORDERABLE"
# and exited 0, because the verdict was only PRINTED and the script returned the status of its last
# command. That is the failure mode the standing rule names -- "a gate that can't run must not look
# green" -- inverted: the gate ran, found the design not orderable, and reported SUCCESS. Any CI job,
# pre-commit hook or wrapper keying on the exit code would have read this as a pass. The exit code is
# the only machine-readable part of a gate's result, so it must carry the verdict.
sys.exit(1 if bad else 0)
PY
RC=$?
# DRC cleanliness is necessary, never sufficient for an assembled radio system.
# Evidence must bind to the FINAL filled board, not the pre-routing input.
"$PY" "$HERE/rf_handoff.py" --readiness "$FILLED"
RF_RC=$?
if [ "$RF_RC" -ne 0 ]; then RC="$RF_RC"; fi
echo
echo "chain artifacts in $OUT"
if [ "$RC" -ne 0 ]; then
    echo
    echo "fab_grade: FAILED -- the board is NOT ORDERABLE (see the verdict above)."
    echo "           Exit code is non-zero so a wrapper cannot mistake this for a pass."
fi
exit "$RC"
