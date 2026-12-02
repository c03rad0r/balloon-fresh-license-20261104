# ADR-090 — Enforce ADR-137: no antenna connector and no RF copper on our laminate

**Status:** Accepted 2026-12-01 (operator directive: *"I think you already have an ADR for this, why
isn't it being enforced? Please make sure you have an ADR that gets enforced if its not already in
place"*)
**Relates:** ADR-137 (the decision this enforces), ADR-034 (module RF pin map), ADR-149 (base
station), ADR-120 R3 (placement-only boards carry no fills)
**Amends:** ADR-137 — adds the enforcement mechanism ADR-137 lacked

---

## 1. The problem this record exists for

ADR-137 was accepted on **2026-10-25**. It states, in the operator's own words, that the board
carries no RF design and that antennas attach at the radio module.

**Nine days later** the routed base station carried two SMA jacks soldered to our laminate:

```
J_433_RX    SMA_Amphenol_132134-10_Vertical   net RF_433_ANT   1 pad, 0 tracks
J_2450_TX   SMA_Amphenol_132134-10_Vertical   net RF_2450_TX   1 pad, 0 tracks
```

Both nets connect **nothing else**. They are orphan stubs: an antenna pigtail would plug into a
connector we soldered, on a net that reaches no radio. Worse, an earlier session **grew the board
21.08 → 24.95 cm²** to fit those jacks properly on the edge — mechanical effort spent on parts
ADR-137 says should not exist.

**Nothing failed. Nothing refused.** `kicad-cli pcb drc` reported `unconnected_items: 0`, because
**a pad with no net is not an unconnected item**. An accepted ADR with no gate is a preference.

## 2. Why the existing RF gate did not catch it — it points the opposite way

`tracker/hardware/rf_port_gate.py` requires that every radio's RF port carry a net joining at least
two pads and at least one track. Its own test asserts, as control C1:

> *"a synthetic board where the radio's RF pad IS netted to a jack → must PASS (rc 0)"*

**That is the topology ADR-137 rejects.** Under `rf_port_gate`:

| board | ADR-137 verdict | rf_port_gate verdict |
|---|---|---|
| radio antenna pad left alone, pigtail at the module | **correct** | **FAIL** (single-member RF net) |
| RF routed across our laminate to an SMA jack | **violates ADR-137** | **PASS** |

The two gates contradict each other directly. ADR-137 is the operator's decision and the newer
authority, so it wins. `rf_port_gate` is **not** deleted — it answers a different and still valid
question ("is this radio's antenna pin wired to *anything*"), which is what caught the drei LR2021
sites with both antenna pads unnetted.

## 3. The rule, stated precisely

A board **REFUSES** if either holds:

1. **It carries an antenna connector on our laminate.** Identified by footprint library item name,
   not by reference designator (references are arbitrary):
   `SMA*`, `U.FL*`, `UFL*`, `MMCX*`, `IPEX*`, `IPX*`, `SSMB*`, `SSMA*`, `BNC*`, `N_TYPE*`.

2. **It carries an orphan RF net** — a net whose name begins `RF_` or `ANT`, with **one pad member
   and zero tracks**. This is the shape both base-station jacks had, and it is invisible to DRC.

**Two escapes, both requiring a written reason:**

- `# <REF> <reason ≥ 20 chars>` in a companion `<board>.adr137-allow` file. Free text under 20
  characters is refused; the reason must name a module that has no antenna access of its own.
- An explicit **non-connector allow-list** for name collisions: `D_SMA`, `SMA_DIODE`, `SOD_SMA` are
  SMA *diode packages*, not connectors. Each entry must name the part. Never widen this list
  without naming one.

## 4. Why name-based classification, not geometry

A connector is a mechanical decision, not a geometric one: an SMA jack and a 2-pin diode can have
the same pad count, and a u.FL is 3.0 × 2.6 mm. The footprint library already encodes the answer.
Classifying by name **fails loudly** when a new connector type appears (a REFUSE, not a silent
pass), and the allow-list is the one place a new shape is admitted — the same discipline as
AGENTS.md Rule 28's allow-listed repository root.

## 5. Enforcement — the part ADR-137 did not have

```
tracker/hardware/check_adr137_no_board_rf.py     the gate
tests/test_adr137_no_board_rf.py                6 tests, 5 controls
scripts/git-hooks/pre-commit-board-gates.py     wired in (refuses a commit)
.github/workflows/ci-host-tests.yml             wired in (a hook bypass cannot hide it)
```

**Exit codes:** `0` PASS · `1` FAIL (violation) · `2` REFUSED (board unreadable — fails closed).
Refusal is deliberately **not** collapsed into violation: a caller that treats `1 == red` as "found
defects" would misreport an unreadable board as a bad one.

**The five controls (Rule 7 — a gate must be proven able to PASS *and* to FAIL):**

| control | board | required |
|---|---|---|
| C1 | no connector, no RF net | **PASS** — the anti-stub control |
| C2 | SMA jack on an RF net | **FAIL** |
| C3 | same jack, reason recorded in `.adr137-allow` | **PASS** |
| C4 | `D_SMA` diode package | **PASS** — the name-collision trap |
| C5 | missing board file | **REFUSE** (rc 2) |

C1 matters most: without it the gate could be an always-refuse stub that looks rigorous and
carries no information. C4 matters most in practice: a gate that refuses a `D_SMA` would be
switched off by the first person it annoyed.

**Measured result on the routed base station, first run:** FAIL, rc 1, four violations (two
connectors, two orphan nets). The gate catches the exact defect that went unnoticed for nine days.

## 6. What this does NOT fix

- **The two jacks are still on the board.** This record makes them a blocking, visible failure; it
  does not remove them. Removal is a netlist change plus a re-route, and it returns area.
- **The `RFM96W` question is open.** It is an Adafruit *breakout* that carries its own connector —
  the right *kind* of part — but a pigtail from its connector to a second SMA on our laminate is a
  pass-through, not a module-native connection. Deleting our two jacks leaves the module's own
  connector as the attachment point, which satisfies ADR-137.
- **`rf_port_gate` remains, with a contradictory premise.** Any board that satisfies ADR-137 will
  show as an RF-port defect to it. Its baseline (`rf_port_baseline.json`) is the mechanism keeping
  the two gates from fighting on the three LR2021 sites; that baseline must not be used to launder
  an ADR-137 violation. Recorded here so the conflict is a **known defect with a named winner**,
  not a silent ambiguity.

## 7. For future sessions

**Rule:** a board may not carry an antenna connector unless `<board>.adr137-allow` names it with a
reason. The antenna attaches at the radio module, always.

**Reproduce:**
```
/usr/bin/python3 tracker/hardware/check_adr137_no_board_rf.py <board.kicad_pcb>
PYTHONPATH=/usr/lib/python3/dist-packages /usr/bin/python3 -m pytest tests/test_adr137_no_board_rf.py -q
```

**What would change the answer:** a module proven to have no on-module antenna access at all. The
response is then a **different module** or a vendor pigtail — never a trace on our board.
