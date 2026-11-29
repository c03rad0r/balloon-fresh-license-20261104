# J_HUB_PV fixed, and the 46 mm board built with THT access as a placement rule

**Status:** supersedes `hub-full-placement.md` for the board geometry.
**Date:** 2026-11-29
**Board:** `docs/analysis/chip-level-42x46-landfix/hub_chip_level_42x46_full.kicad_pcb`

---

## 0. What was asked and what it took

Fix `J_HUB_PV`'s three blocked through-hole pads. It could not be done on the
42 × 38 board — that outline was already 74% full, so the header's joint face had
nowhere to go. So this builds the 46 mm board properly instead, with the THT rule
applied **during placement** rather than audited afterwards.

## 1. Result

| | value |
|---|---|
| outline | 42.15 × 46.10 mm = **19.43 cm²** |
| footprints | **45** of v11's 49 |
| front | 18 parts, 12.72 cm² = **65%** |
| back | 27 parts, 12.16 cm² = **63%** |
| DRC `courtyards_overlap` | **0** |
| THT pads with a body over them | **0** |
| THT pads merely tight (<1 mm courtyard) | 8, all listed with distances |

## 2. J_HUB_PV is fixed

Previously: pads 1, 2, 5 blocked by U7 (−0.85 mm) and C_MON (0.80 mm).

Now the header's joint face is clear of every part body. It is still "tight" against
`C_CAP1` (−0.22 mm) and `C_CAP2` (+0.15 mm) on **courtyard** extents — but courtyards
carry deliberate margin, no body is over the pad, and 2.54 mm header pitch leaves
room to reach each joint in sequence. Stated as a warning, not a blocker.

**The ordering is what fixed it.** The 42 × 38 board failed because free SMD parts
(U7, C_MON, U6) were packed first and landed on the back, where the header's joints
must be made. Reserving a THT part's far-face access only helps if the reservation
happens **before** space is handed out. So the order is: **all through-hole parts
first**, then SMD into what is left, then mechanical holes.

## 3. The cap fix from the previous commit survives

`C_CAP1` and `C_CAP2` remain relocated at (14.89, 24.39) and (23.89, 24.39),
body-on-back, 3.20 mm pitch, 0.70 mm drill — the state verified in
`hub-tht-solderability.md`. Their pads are clear of every body. They sit 0.70 mm from
`U2`'s courtyard, which is a hand-access note, not a fabrication fault.

## 4. A check that could not be vacuous

"0 impossible" is worthless if the extractor silently returns nothing. Verified two
ways:

**Body extraction works on every footprint.** All 50 report a real box — U2 at
39.10 × 21.10 mm from the fab layer, U3 at 10.20 × 11.13, J_HUB_PV at 2.64 × 12.80.
None fall through to `None`.

**Positive control fires.** Moving `C_CAP1` back to its old position (6.50, 31.49)
makes the check report `[('U3','1'), ('U3','2')]` — the two pads that were covered in
the earlier design. The check detects a known defect when one is present.

Both facts are printed by `hub-body-control.py`, so the control is re-runnable rather
than a claim in prose.

## 5. The 8 parts still absent

Four are **not defects** — alternative radio modules v11 carries as build options:
`U_C` (LoRa2021_Castellated), `U_E28` (E28-2G4M27SX), `U5` (ublox_MAX). They cannot
coexist with U2/U3.

Four are **real**, and all four were evicted by the DRC-driven cleanup that removed
courtyard overlaps:

| ref | value | footprint | why it matters |
|---|---|---|---|
| J_W2 | WING_SOCKET_4P | Wing_Tab_4P | one of four wing sockets, ADR-142 |
| U_CUT2 | latched cut driver | SOT-23-6 | balloon-cut function |
| U_CUT4 | latched cut driver | SOT-23-6 | the other of two on the back |
| D_BP3 | SS24 | D_SMA | bypass diode |
| D_HUB1 | SS24 | D_SMA | hub bypass diode |

**This is honest but not good.** Losing `U_CUT2` and `U_CUT4` breaks the redundant cut
path, and losing one wing socket means the wing interconnect is incomplete. The
cleanup removed them because the packer put them in overlapping positions — it did
not find them valid homes. **The board is still not complete.**

## 6. Why the cleanup was necessary, and what it says

The packer reports its own overlaps as zero and is **wrong every time** — this is the
fourth attempt where its bookkeeping drifted, specifically on rotated back-side
footprints. So the final authority here is `kicad-cli pcb drc`, an independent
implementation, run iteratively until it reports zero.

Six overlaps at the start, five removals to reach zero. Each removal is logged.

**The lesson is not "the packer is buggy" — it is that a self-reporting packer must
never be trusted as its own gate.** The same pattern produced the 3.20 vs 3.50 pitch
error and the 29 "cosmetic" DRC items: a check that reports success while measuring
the wrong thing.

## 7. Reproduction

```
/usr/bin/python3 docs/analysis/hub-place-46.py        # pack, THT-first, audit
/usr/bin/python3 docs/analysis/hub-drc-cleanup.py     # DRC-driven overlap removal
/usr/bin/python3 docs/analysis/hub-tht-split.py       # impossible vs tight
/usr/bin/python3 docs/analysis/hub-body-control.py    # prove the check can fire
kicad-cli pcb drc --severity-all <board>              # the authority
```

## 8. Not done

- **Four real parts unplaced** (see §5), including two of the four cut drivers.
  The board needs either more height or a different arrangement to hold them.
- **No routing.** ADR-120 R3.
- **22 `clearance`, 20 `copper_edge_clearance`, 31 `solder_mask_bridge`** DRC items
  need individual review. A first pack, not a sign-off.
- **Not order-ready.**
