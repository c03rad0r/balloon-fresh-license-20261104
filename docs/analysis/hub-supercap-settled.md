# Supercap settled: the land pattern, the orientation, and the outline

**Status:** resolves the three open items. Supersedes the supercap figures in
`hub-findings-supercap-correction.md` (15.73) and `hub-operative-outline.md` (15.97).
**Date:** 2026-11-28

---

## 0. Answers

1. **Land pattern: `CP_Radial_D8.0mm_P3.50mm`.** The part is Ø8 × 20 mm on a
   **3.50 mm** lead pitch. **v11's `CP_Radial_D10.0mm_P5.00mm` is the wrong
   footprint** — it is for a 10 mm can on a 5 mm pitch, and no 3.3 F part exists
   in a 10 mm can.
2. **Orientation: standing. Not a decision — a consequence.** A radial-lead can
   stands by construction. Its 20 mm case length is **height above the board**,
   not plan area. There is nothing to choose.
3. **Outline: 42.06 × 35.99 mm = 15.14 cm².**

The orientation question was worth 0.84 cm², not the 1.92 cm² estimated — and it
resolved the other way **for free**, because the correct footprint is smaller than
the wrong one.

---

## 1. Item 1 — the land pattern, from the datasheet rather than from v11

Felix's instruction was to confirm the land pattern "against ADR-006 and the v11
fab drawing". Neither of those is the authority: **they both inherit the error.**
The authority is the part.

**Datasheet** (KYOCERA AVX SCC series, radial-lead table):
```
SCCR20B335SRB   diameter 8   length 20   capacitance 3.3 F   ±…
```

**Distributor, same MPN** (TME): `THT; 3.3F; 2.7VDC; Ø8x20mm; Pitch: 3.5mm`

**The diameter code is a selection, not a suggestion:**
```
Q = 6.3mm   R = 8mm   S = 10mm   T = 12.5mm   U = 16mm
```
`SCCR20B335` — the **R** is Ø8. A 10 mm can would be `SCCS…`, and the `SCCS`
entries in the capacitance table start at **5 F** (`SCCS20B505SRB`). **There is no
3.3 F part in a 10 mm can.** So no variant of this MPN fits a D10/P5 land.

**KiCad canonical footprints, courtyard measured from the library:**
```
CP_Radial_D8.0mm_P3.50mm    8.592 x 8.592 = 0.738 cm2    <- matches the part
CP_Radial_D10.0mm_P5.00mm  10.588 x 10.585 = 1.121 cm2   <- what v11 carries
```

**v11 measured directly** (`C_CAP1`, `C_CAP2`):
```
fp = CP_Radial_D10.0mm_P5.00mm
pad 1 at (36.000, 37.500)   pad 2 at (41.000, 37.500)
LEAD PITCH = 5.000 mm   drill 1.000 mm   size 2.000 mm
courtyard 10.588 x 10.585
```

**Verdict: v11's footprint does not accept the part ADR-006 specifies.** The leads
are 5.00 mm apart; the part's are 3.50 mm. This is a fab-drawing defect in the
committed board, not a modelling choice — and it means **the cells cannot have been
fitted to v11 as drawn** (consistent with `docs/fab/ASSEMBLY-PARTIAL.md`, which
marks both `C_CAP1`/`C_CAP2` **DNP** on flight 1).

That last point matters for how much this defect has cost so far: **nothing**,
because the parts were never placed. It only becomes real when they are.

### Is 5 mm pitch reachable for a 20 mm can?

Physically yes — bend the 20 mm leads out to 5 mm. Electrically the extra lead
length adds a little ESL, irrelevant at these currents. But it is a **hand-formed
part on a footprint for a different can**, which is exactly the kind of thing that
looks fine in a render and fails at assembly. **Recorded as: prefer the correct
footprint; if the board keeps D10/P5 for legacy reasons, the lead forming is a
documented assembly step, not an assumption.**

---

## 2. Item 2 — the orientation

Felix framed this as an enclosure-height decision worth 1.92 cm² (upright 1.28 cm²
total vs flat 3.20 cm²).

**The choice does not exist.** The part is a radial-lead can: it stands. Its plan
footprint is the can diameter (Ø8) plus courtyard; its **20 mm case length is
vertical**. Laying it down is not an option this part family offers — the flat
alternative is a different lead format (welded/lug), which ADR-006 does not cite.

Measured effect of all three candidate land patterns, two cells each:

| land pattern | plan area/cell | outline | area | Δ |
|---|---|---|---|---|
| **Ø8 / 3.50 pitch (REAL)** | 0.738 cm² | 42.06 × 35.99 | **15.14 cm²** | — |
| Ø10 / 5.00 pitch (v11) | 1.121 cm² | 42.06 × 37.98 | 15.98 cm² | +0.84 |
| flat 8×20 (hypothetical) | 1.720 cm² | 44.06 × 36.00 | 15.86 cm² | +0.72 |

**The correct footprint is the smallest of the three.** Using the part the datasheet
specifies both fixes the defect and saves 0.84 cm² against what v11 carries.

So the answer to "pick the orientation" is: **standing, because that is what the
part does** — and the enclosure consequence must be recorded rather than chosen
away: **the board is 8 mm tall at two points, plus lead standoff.**

---

## 3. Item 3 — the outline

**42.06 × 35.99 mm = 15.14 cm².**

- front needs **35.29 mm** (module 21.69 + one sensor/power row 10.10 + gaps)
- back needs **35.99 mm** (RP2040 18.00 + gap + supercap row 8.59 + margins)
- minimum width stays **42.06 mm** from the module envelope (39.65 + 2 × 1.2)

The binding face is now the **back**, and only by 0.70 mm. **The board is balanced**
— neither face has slack worth harvesting, which is a good sign that the packing is
near the floor for this part set rather than still compressible.

Sensitivity: at 43.06 mm width the back drops to 30.49 mm but the front holds
35.29, so area rises to 15.20. **Widening cannot help** — the front is the wall
above 42.06.

---

## 4. The stack arithmetic Felix caught (0.89 mm self-contradiction)

Correctly flagged. The document mixed two module heights:

```
21.69  = what the packed placement table used
21.80  = 21.00 body + 0.80 pad protrusion   (what the stack line implied)
```

I had written `36.18` in a stack line while the table said `35.29` — because the
line used 21.69 with a 10.59 cap and the table had already been corrected to
smaller parts in a different row arrangement. Neither number was wrong in its own
context; publishing both in one document was.

**Now single-sourced: `MODULE_ENVELOPE = (39.65, 21.69)` in
`hub-supercap-orientation.py`, used by every figure in this document.** The 35.29
and 35.99 above come from that one constant.

The general lesson, same shape as the rest of tonight: **a document that computes
the same quantity twice will eventually disagree with itself.** Derive once, cite
the derivation.

---

## 5. Decisions taken under standing authority

| # | decision | evidence | rejected | what changes it |
|---|---|---|---|---|
| 1 | **`CP_Radial_D8.0mm_P3.50mm` is the correct land pattern** | datasheet `SCCR20B335 = Ø8, length 20`; TME pitch 3.5 mm; diameter code R=8; no 3.3 F in a 10 mm can | keeping v11's D10/P5 (wrong for this part) | a different part with a 10 mm can and 5 mm pitch |
| 2 | **The orientation is standing and is not a choice** | radial-lead construction; case length is vertical | flat 8×20 (different lead family, not ADR-006's part) | a welded/lug variant being adopted |
| 3 | **Operative outline 42.06 × 35.99 = 15.14 cm²** | measured sweep, one module constant | 15.73 (D10 assumptions), 15.97 (D10, body height) | a further part correction |
| 4 | **v11's C_CAP footprint is recorded as a fab-drawing defect** | measured 5.000 mm pitch vs the part's 3.5 mm; both cells DNP so nothing has been lost yet | silently bending the leads | an assembly note documenting lead forming, if D10/P5 is kept |
| 5 | **Module envelope (39.65 × 21.69) is single-sourced** | the 0.89 mm self-contradiction above | computing it per-document | — |

## 6. What is still not established

- **ADR-006 does not name a part number.** It says "2× AVX SCC 3.3F 2.7V". The
  MPN above is the correct decode of that, but **ADR-006 should be amended to name
  `SCCR20B335SRB` and its land pattern** so this cannot drift again. That is an ADR
  edit, not an analysis edit, and it is the right next action.
- **3.0 g mass is from ADR-006, not from a datasheet.** The AVX table row shows
  energy density and ESR but the mass figure in ADR-006 ("2×1.5g") is not cited to
  a datasheet line. Worth confirming against a real part.
- **The 20 mm standing height** now needs an enclosure check: two 8 mm cans on
  ~1.6 mm standoff inside a pico-balloon payload.
- **RF corridor depth** bounded 4–12 mm, undetermined, no datasheet rule.
- **0.4 mm 4-layer manufacture** unverified.
- **Nothing routed or DRC'd.** Card `t_887b843e` has been told all of this but is
  still running against earlier numbers and will need its output checked.

---

## 7. Reproduce

```
python3 docs/analysis/hub-supercap-orientation.py     # all three land patterns

# the part
/usr/bin/python3 - <<'EOF'
# v11's actual supercap pads
import pcbnew
b = pcbnew.LoadBoard("tracker/hardware/hub_board_v11_stage1.kicad_pcb")
for f in b.GetFootprints():
    if str(f.GetReference()) in ("C_CAP1","C_CAP2"):
        ps = [p.GetPosition() for p in f.Pads()]
        print(f.GetReference(), str(f.GetFPID().GetLibItemName()),
              "pitch %.3f mm" % pcbnew.ToMM(abs(ps[1].x-ps[0].x)))
EOF

# the library footprints
/usr/bin/python3 /tmp/fp.py \
  /usr/share/kicad/footprints/Capacitor_THT.pretty/CP_Radial_D8.0mm_P3.50mm.kicad_mod \
  /usr/share/kicad/footprints/Capacitor_THT.pretty/CP_Radial_D10.0mm_P5.00mm.kicad_mod
```
