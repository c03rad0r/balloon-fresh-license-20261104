# ADR-137 — No RF on the hub: antennas connect at the radio module, never on our PCB

> Numbered **137** on 2026-10-25. Verified free with `scripts/adr_next_number.py --number 137`.

**Status:** Accepted (operator decision, 2026-10-25); **enforced since 2026-12-02** — see §7
**Supersedes:** ADR-004 §Yagi-on-wing (already V2), ADR-034/040 RF provisioning remnants,
and the `ANT*` copper on `hub_board_v10.kicad_pcb`
**Relates:** ADR-136 (hub interface/routing sequence), ADR-129 D5 (old `RF_FEED` repurposed)

---

## 1. The decision, in the operator's words

> *"I would like to avoid doing RF engineering with AI because it's bound to go wrong. The
> LR2021 and SX1280 boards that we solder onto our circuit board handle all the RF & matching
> stuff. I want to connect antennas straight to the pin of those correctly built boards or
> straight to their UFL ports so that we don't need to do any RF design here on our circuit
> board."*

**Rule: the hub carries NO RF design.** For current assembly readiness the stricter
2026-12-02 requirement in §7.5 applies: purchased NiceRF F33 LR2021 and SX1280
assemblies with populated module-native coax ports and standard 50 Ω cables.
The historical pin/integrated-antenna alternatives below do not waive that requirement.
No controlled-impedance traces, no matching networks, no
baluns, no antenna feed runs on our PCB. The radio module owns all of it. An antenna (or a U.FL
pigtail) attaches **at the module**:
1. directly to the module's own antenna pin/castellation, or
2. to the module's own U.FL connector, or
3. to a module that already integrates an antenna.

Anything that would put RF on our copper is rejected by this ADR.

## 2. Why — and what the risk actually was

### 2.1 The risk is NOT "the radio nets need 50 Ω"

The 12 blocked nets are `SPI1_*`, `E28_*`, `SPI2_SCK`, `F33_RESET_N`, `F33_IRQ`. **None are RF.**
Impedance control is irrelevant to them; they are ordinary digital signals at a few MHz.

**Measured** — the nets actually occupying U1's blocked escape columns (x 11–16, y 47–56):

```
/F33_BUSY   F.Cu
/GNSS_PPS   F.Cu, B.Cu
/GNSS_RX    F.Cu, B.Cu
/GNSS_TX    F.Cu, B.Cu
/USB_DN     F.Cu
/USB_DP     F.Cu, B.Cu
```

Every one is digital (GNSS UART, USB, a radio-busy line). **Not one is an RF net.**

### 2.2 But there IS real RF on the board today, and that is the actual risk

**Measured** on `hub_board_v10.kicad_pcb`:

| net | length | note |
|---|---|---|
| `/ANT1_433_TX` | **98.7 mm** | from `ANT1` U.FL at (12.5, 69.1) to `U2.9` at (45.5, 30.6) |
| `/ANT4_GNSS_L1` | 12.6 mm | 1.575 GHz |
| `/ANT3_2G4_RX` | 10.6 mm | 2.4 GHz |
| **total** | **121.9 mm / 90 segments** | hand-routed on a mixed-signal board |

That 98.7 mm 433 MHz run crosses a 72×80 mm board packed with a switching converter, an ESP32
and USB. It is the single most likely place for this design to fail for reasons nobody will be
able to diagnose from a flight log. **This ADR deletes exactly that risk** — not by tuning it, but
by not having it.

## 2.3 Why "avoid doing RF engineering" is the correct engineering position here

### 2.3.1 THE DATASHEET SETTLES IT — the bare LR2021 genuinely cannot be connected without RF work

From `docs/LR2021_LR2022_LR2012_Datasheet_Rev2.1.pdf` (converted with `pdftotext`, lines as cited):

> **line 1615-1621:** "The amplified signal is available on pin **RFO_HF** … available on pins
> **RFO_LF1 and RFO_LF2**. These two pins must be **connected together at PCB level** to provide a
> single ended configuration. … **off-chip impedance matching and harmonic filtering are carried out
> using external components** to optimize the performance of the amplifiers."

> **line 1792-1800:** the reference design shows an **"Antenna match"** block and a **"PA matching &
> filtering"** block between the LR2021 and the antenna.

> **line 2950-2952:** "All RF impedances matched using multi-band 868-915MHz **reference design** for
> LF and dedicated 2.4GHz **reference design**." / "Transmit mode output power defined in **50 Ω load**."

So a **bare** LR2021 requires, on our PCB: a PA matching network, harmonic filtering, an antenna
match, and (for the LF path) two pins tied together at PCB level. That is precisely the RF design
the operator is refusing — and refusing it is correct, because **none of it is verifiable by any
gate in this repo** (DRC checks clearance, not impedance, not return path, not radiation).

By contrast `docs/F33-MODULE-PLAN.md` line 12 states the module's whole point:

> "**Simpler PCB:** fewer components, fewer traces, **less impedance matching**"

and lines 58-59 give the module's own antenna interface:

> pin 9 = `ANT` — "Sub-GHz antenna (433/868/915 MHz), **50 Ohm**"
> pin 10 = `ANT-2G4` — "2.4 GHz antenna, **50 Ohm**"

**These are the module's pins, not ours.** Connecting here is the correct boundary: the vendor
already did the matching, and we attach at their port.

### 2.3.2 The general argument

- RF layout is not verifiable by the gates this repo has. A 98.7 mm feed can pass every gate and
  still be wrong.
- The modules are already characterised, matched and (usually) certified by their vendor. Their
  antenna port is the one place where RF is known-good.
- The operator has stated he does not want AI-authored RF design. That is a **sound** boundary:
  the failure mode of subtly-wrong RF is silent and expensive. Recording it as a rule prevents a
  future session from "helpfully" adding a matching network.

## 3. What this changes on the hub

### 3.1 Delete

- `ANT1..ANT4` U.FL connectors — **if** their module offers its own antenna port or U.FL. Verified
  per module before deletion; a module whose only antenna access is a castellated pin still gets
  the pigtail soldered at the module, not routed across the board.
- The `ANT*` nets and their 121.9 mm of copper.
- `ANT_C_2G4` (0 pads routed, 0 tracks — already vestigial).

### 3.2 Keep

- Anything the **module** needs at its own pin: DC supply, ground, and (if the module exposes them)
  control lines. These are not RF.

### 3.3 Do NOT do

- Do not add a matching network, balun, or controlled-impedance trace "to be safe".
- Do not route an antenna feed across the board even if DRC is happy.
- Do not infer that a module's antenna pin is 50 Ω and design for it — the vendor did that.

## 4. Effects on the routing problem (ADR-136), stated honestly

The operator asked how this bears on the blocked radio link. Measured answer:

| expectation | measured |
|---|---|
| RF nets are what block U1's escape | **false** — the blockers are GNSS/USB/F33, all digital |
| deleting RF frees the corridor | **mostly false** — only **2 of 90** RF segments are inside the blocked corridor box |
| deleting RF reduces board congestion | **true but modest** — 121.9 mm of copper and up to 4 connectors leave the board |

**So: this ADR does not, by itself, unblock the 12 radio nets.** It removes a real RF risk and
some congestion, and it is the right decision on its own merits. But the placement problem in
ADR-136 §4/§5 stands, and options A (move `U_E28`) and B (re-assign U1 pins) are still the fix.

**This matters:** adopting this ADR should not create the expectation that routing suddenly works.
It does not. Two separate problems were being conflated because both involve "antennas".

## 5. Consequences

- The hub no longer needs RF-aware layout review — one whole class of review disappears.
- Board area and congestion improve slightly (measured above), which *helps* options A/B.
- The physical build gets simpler: antennas attach at the module, where the vendor's own reference
  design applies.
- If a module later proves to have no usable on-module antenna access, the answer is a **different
  module** or a vendor pigtail — not a trace on our board.

## 5.1 THIS DECISION IS A PREREQUISITE FOR ADR-136 OPTIONS A AND B (measured 2026-10-25)

The two decisions turned out to be coupled, and the coupling was not obvious. Executing ADR-136
option A (move `U_E28` up 2.4 mm) was REFUSED by the destination-clearance check:

```
U_E28 at (53.00, 69.00) -> y 66.60  (up 2.4 mm)
destination pad box: x 48.1..57.9  y 58.0..75.2
foreign-net items inside the destination: 2
    ('/ANT1_433_TX', 'F.Cu', 39.9, 59.4)
    ('/ANT1_433_TX', 'F.Cu', 56.4, 56.2)
REFUSING: the destination is not clear.
```

**The item blocking the placement move is `/ANT1_433_TX` — the very RF net this ADR deletes.**
So the order of work is forced:

1. **ADR-137 first:** delete `ANT1..ANT4` and the `ANT*` copper.
2. **Then** ADR-136 option A becomes executable (re-run `move_u_e28_up.py`).
3. Then option B, which is separately blocked (§5.2).

### 5.2 Option B is blocked for a different reason — measured, not assumed

Option B (re-assign the radio nets to U1's top/right pads) was checked before any pin work:

- **U1 does have 9 free GPIOs** on its top/right/bottom-right edges: pads `35, 30, 29, 28, 27, 26,
  15, 16` — all unconnected in the current netlist, so reassignment is electrically available.
- **But the space to the right of U1 is NOT free.** Measured occupancy of the corridor
  x 29.5-33 / y 33-58: F.Cu carries `/I2C_SCL` and `/I2C_SDA`; B.Cu carries `/USB_DN` and
  `/U3_CS_N`; and `J_PROG` pads sit in x 30-33 / y 51-56.

So simply moving the nets to the right-hand pads relocates them into another saturated corridor.
**Option B therefore requires moving or re-routing `/I2C_SCL`, `/I2C_SDA`, `/USB_DN` or `J_PROG`
as well** — it is not a pin-only change. This is recorded so the next attempt does not start by
assuming the pads were the whole problem.

**Neither option is a routing task. Both are placement changes, and ADR-137 gates the first one.**

## 6. For future sessions

- **Rule:** no `ANT*` net, no matching network, no RF trace on any of our boards. Antenna at the
  module.
- Verify the modules' antenna access from their datasheets before deleting `ANT1..ANT4`; record
  which access each module has (pin / U.FL / integrated).
- Reproduce the measurements above:
  ```bash
  /usr/bin/python3 -c "import pcbnew,math;b=pcbnew.LoadBoard('tracker/hardware/hub_board_v10.kicad_pcb');\
  print([(t.GetNetname(),round(math.dist((t.GetStart().x,t.GetStart().y),(t.GetEnd().x,t.GetEnd().y))/1e6,1)) \
  for t in b.GetTracks() if t.GetNetname().startswith('/ANT')][:5])"
  ```
- A stale note: ADR-046 §2.4 and ADR-004 still describe an `RF_FEED` on the wing tab. ADR-134
  removed it from the wing and ADR-129 D5 repurposed the hub pad as `CUT_SENSE_W<n>`. This ADR
  closes the last of that thread.

---

## 7. ENFORCEMENT (added 2026-12-02)

ADR-090 is the record that decides *how* this rule is enforced, and it landed first. This
section does not restate it: it records the one gap ADR-090 leaves open, and states the scope
limit that both records share.

### 7.1 The gap ADR-090 leaves

`tracker/hardware/check_adr137_no_board_rf.py` (ADR-090) refuses an antenna connector on our
laminate and an RF net that connects nothing. It does not decide what `rf_handoff.py` does, and
`rf_handoff.py` still contradicted this ADR in three ways on 2026-12-02:

- its docstring permitted a carrier connector outright — *"What the PCB may still contain is the
  CONNECTOR"* — the loophole §1's narrow reading left open;
- its radio check **printed** `<- NOT WIRED` for a radio with zero netted pads while leaving the
  exit status at 0, so a message that could not change the verdict accompanied a PASS;
- it examined tracks only, never **copper zones**, on RF-named nets.

Measured on the then-reference board: `J_433_RX` and `J_2450_TX` (Amphenol 132134-10) each alone
on an antenna-named net with zero segments, `U_RADIO` at 0/18 pads netted, and the gate reporting
**PASS**. ADR-090 removes the jacks from that board; it does not correct the validator's verdict
logic, which is what this change does.

### 7.2 What the validator now checks

`rf_handoff.py` is the second, independent validator of this ADR. It fails on:

- a board-mounted coaxial connector (`SMA`, `U.FL`, `IPEX`, `MMCX`, `COAX`), classified by
  connector library or `J*`/`P*` reference **and** a coax hint in the footprint name, so
  `Diode_SMD:D_SMA` is not a false positive (a test pins this);
- any track, via **or copper zone** on an RF-named net;
- a radio footprint with **zero** netted pads.

It must **refuse** (exit 2), not pass, when a board cannot be read.

**Carrier-policy PASS is not assembly readiness.** The gate deliberately does not require RF
copper — requiring it would contradict this ADR — and it cannot verify that a purchased assembly
exists, that its connector is populated, or that the cable terminates in an antenna. A fixture
that assigns arbitrary net names to a radio footprint proves the checker runs; it is not evidence
that a module works.

### 7.3 Enforcement scope, stated honestly

Both validators run on **changed and new** board artifacts (CI: against the merge base; hook:
against staged bytes). Historical boards are **not** re-certified by either one's silence: 250+
artifacts predate both gates, and a green run on an untouched file says nothing about whether it
complies. Every historical board remains **non-orderable** until audited, and no release gate may
be made green by substituting an empty carrier for a real one.

The regression fixtures build from `base_station_withradio_62x46.kicad_pcb`, not from the
post-ADR-090 `base_station_routed_final.kicad_pcb`: the latter no longer carries the jacks, so it
cannot exercise the boarded-coax control, and building from it would fail on a missing jack
rather than on a verdict.

### 7.4 Reproduce

```bash
# this ADR's validator on one board
/usr/bin/python3 tracker/hardware/rf_handoff.py <board>.kicad_pcb     # 0 pass, 1 fail, 2 refuse

# the regression suite (nine real-board controls, RED and GREEN)
/usr/bin/python3 -m pytest tests/test_adr137_rf_enforcement.py -q
```

The suite includes positive controls: an RF copper zone must fail, a real `Diode_SMD:D_SMA` must
**not** fail, and per-board verdicts must stay independent.

### 7.5 Assembly evidence gate (2026-12-02)

The current required assembly is **NiceRF LoRa2021F33-2G4 (LR2021) plus SX1280**,
with all RF/matching on purchased assemblies, fitted native coax ports and standard
50 Ω cables. Carrier connections are power/digital only. ANT pad documentation,
chip capabilities and family marketing are not connector-population evidence.
The [evidence audit](../analysis/radio-assembly-evidence.md) leaves exact ordering
variants/ports/cables **BLOCKED**, including an EBYTE SX1280/SX1281 documentation conflict.

`rf_handoff.py --readiness BOARD` checks carrier policy **and** reads
`BOARD-without-.kicad_pcb.radio-assembly.json`. Exit 1 means blocked; unreadable
board remains exit 2. Default mode still serves changed-board policy CI and emits
`ASSEMBLY READINESS: NOT CHECKED`; it is never a release certificate.
`fab_grade.sh` now invokes readiness on the final filled board and propagates its
failure even after clean DRC. Evidence must be reviewed against that final artifact;
no automatic hash refresh/copy from a pre-routing input is allowed.

Schema v1 (positive examples are synthetic tests, not approved hardware):

- Root: `schema_version: 1`, `board_sha256` of exact board bytes, `radios` list.
- Exactly one role `f33_lr2021` with manufacturer `NiceRF`, model
  `LoRa2021F33-2G4`, chip `LR2021`; one `sx1280` with chip `SX1280`.
- Each: nonempty `manufacturer`, `model`, exact `ordering_code`, distinct
  `carrier_ref` (real module footprint or digital interface header),
  `assembly_type: purchased_module`, `all_rf_on_module: true`.
- Each `evidence` object requires `ordering`, `bands`, `power`, `spi`, `mounting`,
  `rf_boundary`. Each claim record has `status: verified`, `manufacturer_url`
  (HTTPS), `locator` (page/table/section), `reviewer`, `value` (exact variant claim).
- `ports`: F33 requires `sub_ghz` and `2g4`; SX1280 requires `2g4`.
  Each port has `name`, `connector` (explicit enum in `COAX_MATES`),
  `populated: true`, `impedance_ohm: 50`, and an `evidence` claim record.
- Each port's `cable` has exact `ordering_code`, `impedance_ohm: 50`, `module_end`,
  `antenna_end`, `antenna_port`, and `mating_verified` claim record. Both ends must
  match the explicit standard/polarity mating map; unknown miniature series block.
- No prose waiver, including `.adr137-allow`, authorizes assembly readiness.

**What this does NOT prove:** completeness of structured review records is not
truth of their contents. An HTTPS URL is not automatically manufacturer authority;
reviewers must verify source ownership, exact SKU/population, ratings and mechanical
fit before marking verified. Interfaces must be radio/module footprints or connector
headers with at least six distinct assigned nets (power/ground/four SPI); this rejects
passive and ground-only placeholders. Board hash plus interface presence is not full
pin-map/routing proof. RF qualification, acquisition/physical inspection, thermal
endurance, antenna tests, EMC/legal and flight gates remain separate. The result
says `ASSEMBLY EVIDENCE: COMPLETE (not RF qualification)`, never “flight ready”.
No claim is made that every historical release script now uses this contract.

Run both levels:

```bash
/usr/bin/python3 -m pytest tests/test_radio_assembly_readiness.py tests/test_adr137_rf_enforcement.py -q
/usr/bin/python3 tracker/hardware/rf_handoff.py --readiness <final-board>.kicad_pcb
```
