# ADR-156 — The combined board is ONE ESP32-S3; D2/D3 of ADR-150 are rewritten

- **Status:** accepted (consequence of ADR-155, operator instruction *"We want to use esp32-s3 not
  rp2040"*)
- **Date:** 2026-12-02
- **Supersedes:** **ADR-150 D2** (two MCUs, RP2040 + ESP32-S3) and **D3** (interlock isolation
  between two processors). ADR-150's D1 (one board), D4 (shared power), D5 (antenna keep-out) and
  D6 (nothing qualified) stand unchanged.
- **Relates:** ADR-155 (ESP32-S3 is the fleet MCU; RP2040 retired), ADR-149 (control board),
  ADR-153 (two LR2021s), ADR-151 (pump rail), ADR-137 (no RF on the carrier)

---

## 1. The contradiction this resolves

ADR-150 D2 chose **two MCUs** — an RP2040 for USB/host and an ESP32-S3 for pressure/inflation — and
D3 built the safety argument on that split: *"No path exists by which the RP2040, the radio, or the
USB host can command actuation."*

ADR-155 retired the RP2040 from new designs. On 2026-12-02 this repo therefore required a combined
board to carry an MCU that the fleet standard forbids. The board cannot be laid out until one of
the two records gives way, and ADR-155 is the later decision and an explicit operator instruction.

**A superseded MCU choice is not a layout constraint; it is a design that no longer exists.**

## 2. Decision

**D1' — One MCU: ESP32-S3-WROOM-1U.** The combined board carries a single ESP32-S3. There is no
RP2040, no inter-MCU link, and no second debug interface.

**D2' — The safety property is preserved by topology, not by processor count.** ADR-150 D3's
guarantee was never "two processors"; it was **"the actuation command path does not exist outside
the pressure code"**. That must now be enforced inside one device:

- actuation GPIOs are driven only by the pressure/inflation task, which is the only writer;
- the radio/telemetry path is a **producer of telemetry and a consumer of commands that do not
  include actuation** — no actuation net is reachable from any radio, USB or host command handler;
- the interlock (over-pressure, sensor-fault, watchdog) gates the driver in hardware as well as in
  software, so a hung task cannot leave the pump energised.

**D3' — What is lost, stated plainly.** Two processors meant a firmware fault on the radio side
could not energise a pump. One processor means a single firmware image could, if the actuation
guard is written badly. That is a **real** reduction in defence in depth, accepted because the
operator retired the second MCU and because the hardware interlock is the stronger of the two
barriers. It is recorded as a risk, not dismissed.

## 3. What this costs, and what it saves

**Saves:** one MCU footprint (7 × 7 mm QFN plus support), one crystal, one debug header, one USB
interface, one firmware tree, one flashing procedure, one BOM line.

**Costs:** the RP2040's USB/host stack must be ported to the ESP32-S3 (it has native USB), and the
pressure firmware must expose whatever the host side needs. This is **firmware work on tested
code**, which is exactly the cost ADR-150 D2 rejected. It is now unavoidable, because the
alternative is a board carrying a part the fleet has retired.

**Unchanged from ADR-150:** the measured area budget (52 footprints, 2970 mm² body, ~70 × 70 mm at
60 % packing) is unaffected by the MCU count in any material way — the pressure side is 81 % of the
area. The pin budget improves: the ESP32-S3 exposes far more usable GPIO than the RP2040's 7 freed
pads, so ADR-154's one-pin shortfall and its shared `RESET_N` workaround disappear.

## 4. Consequence for the board count

The three boards in the standing goal are now:

| board | state after this ADR |
|---|---|
| **combined base station + inflator** | one ESP32-S3, two LR2021s (ADR-153), SX1280 ranging, purchased radio assemblies (ADR-137/149). **Not laid out.** |
| **power management** | merged here if the combined outline absorbs it; ADR-150 D4 already makes power shared |
| **pre-stretch** | separate — ADR-088 gates it on differential-pressure qualification that has not happened |

The pre-stretch board does not merge: its blocker is a **qualification** (ADR-088), not area, and
merging an unqualified function into the board that also inflates would put an unvalidated
mechanism next to a safety-critical actuator.

## 5. What is still blocked

- **Radio assemblies unselected.** No exact LR2021/SX1280 purchasable variant with a populated
  coax port has been verified. The board cannot be placed until the module bodies and cable
  access are known.
- **Regulator undecided.** Fixed TPS62163 (netlist generator) vs adjustable TPS62162 + divider
  (routed board carries R_FB1/R_FB2). Neither is derivable from the other.
- **Nothing qualified.** No combined board exists, nothing fabricated, nothing powered, no pump run.

## 6. For future sessions

**Rule:** the combined board is one ESP32-S3. ADR-150 D2/D3 are superseded; its D1/D4/D5/D6 stand.

**Do not** re-derive a two-MCU design from ADR-150 — it describes a board that the fleet MCU
decision has retired.

**Reproduce the contradiction that forced this ADR:**
```bash
grep -n "RP2040" docs/adr/150-inflator-and-radio-on-one-board.md   # D2/D3, 8 hits
grep -n "RP2040 is retired" docs/adr/155-esp32-s3-is-the-fleet-mcu.md
```
