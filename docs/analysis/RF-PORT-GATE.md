# The RF port connectivity gate

**Added:** 2026-11-30
**Files:** `tracker/hardware/rf_port_gate.py`, `tracker/hardware/rf_port_baseline.json`,
`tests/test_rf_port_gate.py`
**Wired into:** CI (`ci-host-tests.yml`, `pcb-pipeline`, blocking) and
`scripts/git-hooks/pre-commit-board-gates.py`

---

## 1. The defect that made this necessary

On 2026-11-30, two boards were measured clean by every gate in this repository while carrying
radios whose antenna pins had no net at all.

### The flight hub — the board that has already been ordered

`hub_board_v11_stage1.kicad_pcb` carries three LR2021-class modules plus `U_E28`. ADR-034
records which pads are the antenna ports: *"(pin 9 `ANT` sub-GHz, pin 10 `ANT-2G4`)"*.

```
U2   LoRa2021F33_2G4        pin 9 NO NET    pin 10 NO NET
U_C  LoRa2021_Castellated   pin 9 NO NET    pin 10 NO NET
U3   LoRa2021_Castellated   pin 9 NO NET    pin 10 NO NET

"any RF net reaching more than one pad: NONE"
```

The SPI buses are wired (22–25 tracks), the control lines are wired, and the RF ports are not.
**A radio with its ANT pin floating transmits into nothing and receives nothing.**

### The base station

```
J_433_RX    net RF_433_ANT     1 member, 0 tracks
J_2450_TX   net RF_2450_TX     1 member, 0 tracks
U_RADIO     RFM96W             18 pads, 0 netted
```

Both SMA jacks sit on nets whose only member is the jack pad itself.

## 2. Why no existing gate caught it

Every one of those boards reports `unconnected_items: 0`, and they are right. **A pad with no
net is not an unconnected item.** DRC models copper; the absence of copper is not an error to
it. The board-level question "does this radio lead anywhere?" was never asked by any tool.

`rf_handoff.py` (added earlier) checks the *opposite* direction — that no RF copper is laid out,
and that connectors can be physically mated. That is a different question. It passes these
boards, correctly.

**So this is a third class of defect alongside the two already recorded here:** THT solder
access was invisible because `courtyards_overlap` is per-face; RF ports were invisible because
netlist checks count nets, not reachability.

## 3. The rule

For a radio whose RF port pins are **documented**, at least one of those pins must carry a net,
that net must join at least two pads, and it must carry at least one track.

**Not "all pins."** A single-band use of a dual-band module legitimately nets only one port.
Requiring all pins failed a correctly-wired test board — control C1 caught it — which is the
failure mode that produces a gate that looks strict and carries no information.

For a radio whose RF pins are **not documented in this repo**, the gate prints
`RF pin UNKNOWN -- NOT CHECKED` and does not pretend. Today that applies to:

- `E28-2G4M27SX` — ADR-118 records 16 pads and the extra `RX_EN`/`TX_EN` control pins, but never
  says which pad is RF
- `RFM96W_Breakout_Adafruit` — no pinout recorded anywhere in this repo

**Guessing an RF pin from layout position is how the wrong pad gets netted**, so the gate
declines rather than guesses. This is a documentation gap to close from the module datasheets.

## 4. Controls — all three verdicts proven

AGENTS.md Rule 7 says a gate must be proven able to FAIL before its PASS is trusted. The equal
and opposite matters as much: a gate that only fails is useless too.

```
C1 wired radio      -> rc 0  PASS        (must pass: a correct board)
C2 unwired radio    -> rc 1  FAIL        (must fail: the actual defect)
C3 missing file     -> rc 2  REFUSED     (must refuse: no verdict possible)
```

Run with `python3 tests/test_rf_port_gate.py`; rc 0 means all three agreed with expectation.
C1 is the important one — it proves the gate is not simply always-red.

Two bugs were found by these controls while building the gate, which is the point of having
them:

1. **Requiring every RF pin netted failed a correct board.** The rule was wrong, not the board.
2. **`RF_PINS` held ints while pad numbers are strings**, so `n in pads` was always False and
   the gate silently checked nothing while printing PASS. A gate that cannot fail and a gate
   that checks nothing look identical from the outside.

## 5. The baseline, and why it can only shrink

Five defects are real, on merged boards, and cannot be fixed without a re-spin. Blocking on them
turns the CI lane permanently red on day one, and a red lane everyone scrolls past is worse than
no gate. So they are recorded in `rf_port_baseline.json` — and the gate fails in **both**
directions:

```
defect found that is not in the baseline   -> FAIL   (something new broke)
baseline entry that no longer reproduces   -> FAIL   (the baseline is stale; tighten it)
```

The second rule is what stops a baseline from becoming a permanent waiver. It is
**scoped per board**, because CI invokes the gate once per board — comparing the whole baseline
every time made every other board's entries look stale and failed for a false reason. That bug
was found and fixed the same day, and is the reason the CI step invokes the gate per board.

Baseline contents (5 entries, all measured):

| board | defect |
|---|---|
| `hub_board_v11_stage1` | `U2:no-rf-port` — pins 9/10 carry no net |
| `hub_board_v11_stage1` | `U3:no-rf-port` |
| `hub_board_v11_stage1` | `U_C:no-rf-port` |
| `base_station_routed_final` | `RF_433_ANT:single-member` |
| `base_station_routed_final` | `RF_2450_TX:single-member` |

## 6. What this does not do

It does **not** prove an RF path works. It proves an antenna pin is connected to something with
copper behind it. Matching, filtering, impedance and link budget are all outside its scope —
deliberately, because RF is handed off to purchased modules and never laid out on these boards.

It also cannot see a radio whose RF pin number is undocumented, and says so loudly rather than
returning PASS for that part.

## 7. Consequences for the programme

- **v11 cannot be made to work by rework alone** unless the ANT pads can be reached; they are
  castellated module pads with no net, so a wire can be hand-soldered to the module's own pad.
  That is a bench bodge, not a product.
- **The base station is unaffected in geometry** — its RF section has to be netted for the first
  time anyway, which is exactly when ADR-153's two-LR2021 change is nearly free.
- **Every future board** gets this check automatically from the moment it is committed with a
  radio on it.
