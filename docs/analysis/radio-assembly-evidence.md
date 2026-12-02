# Radio assembly evidence — blocked, not a buy recommendation

Reviewed 2026-12-02 against master `bbf8d46c57d03fbc2f19380098c7c775a9ab789f`.
No purchase, hardware modification or assembled RF qualification performed.

## Prior work and inventory first

Live GitHub master includes #658/bbf8d46c: `rf_handoff.py` checks RF tracks/vias/zones,
boarded coax and unwired radio footprints; staged hook and changed-board CI exist.
It explicitly does **not** establish assembly readiness. Open historical consolidation
PRs #662 (adr137-enforce), #670 (radio-band-fix), #671 (radio-reduction) are not a
verified assembly selection and were not merged or edited here.

`docs/inventory.md` documents 4 NiceRF **LoRa2021** and 3 E28-2G4M27S
(**SX1281**), not counted in this session. These are not evidence of owning the
required F33/SX1280 pair. Its F33 paragraph asserts two SMA connectors, estimated
40×25 mm dimensions and 2.54 mm pitch; `docs/F33-MODULE-PLAN.md` instead calls it
39×21 mm with approximate 2 mm pitch. Neither assertion establishes the purchased
connector variant. `docs/lr2021-research/local-inventory.md` inventories source
code/datasheets, not physical hardware. Keep these records as leads, not acceptance.

## Manufacturer evidence actually read

### Exact required NiceRF family: LoRa2021F33-2G4 (LR2021)

- [Manufacturer product](https://nicerf.com/lora-module/lora2021f33-2g4.html).
- [Manufacturer Rev 1.3 PDF](https://nicerf.com/pdf/lora2021f33-2g4-2w-high-power-high-speed-multi-band-lr2021-wireless-communication-module-v1.3.pdf), downloaded and read as text; page 8 rendered and inspected.
- **CONFIRMED vendor-stated:** LR2021; 433/470 MHz 2 W, 868/915 MHz 1 W,
  high band 1.9–2.5 GHz 1 W. These are variant-dependent capabilities, not proof
  one purchased unit covers every sub-GHz band. Customizable 150–960 MHz is not
  an off-the-shelf ordering code. Supply 3.0–5.5 V, nominal 5 V; product table
  gives <1200 mA at 433 MHz/5 V/2 W, <800 mA at 868/915 MHz/5 V/1 W,
  <900 mA at 2.4 GHz/5 V/1 W. Size drawing p8: 39.00±0.5 by 21.00±0.5 mm,
  thickness 3.30±0.1 mm. Castellated mounting is shown; carrier land/pad
  compatibility and connector clearance still require a mechanical review.
- **CONFIRMED interface:** p6 pins 12 SCK, 13 NSS, 14 BUSY, 15 MOSI, 16 MISO,
  17 RESET, 18 IRQ (0–3.3 V); p6 pins 9 ANT and 10 ANT-2G4 call for external
  50 Ω antennas. The chip is not being substituted for the assembly.
- **UNKNOWN:** exact band-and-population order suffix, manufacturer-guaranteed
  fitted coax part numbers/series, retention/mating clearance and cable SKU.
  P8 illustrates two connector-like features but does not identify their mating
  series or guarantee every order ships populated. Neither a drawing nor the
  ANT pin table proves the historical claim of two fitted **SMA** ports.
- P7 warns continuous long-duration maximum-power transmission may damage the
  PA; vendor power figures are not our endurance/thermal evidence.

### SX1280 candidate investigated: EBYTE E28-2G4M27SX

[Manufacturer manual endpoint](https://www.cdebyte.com/pdf-down.aspx?id=1671)
was readable through web extraction (direct HTTPS fetch failed TLS). The retrieved
manual cover says **SX1280**, 2.4 GHz, 500 mW, SPI. However the already-vendored
`docs/modules/e28-2g4m27sx/E28-2G4M27SX_UserManual_v1.2.pdf` p3 explicitly says
**SX1281** in its product introduction. **Identity conflict: do not select it as
SX1280 until EBYTE confirms the exact ordering code and silicon revision.**

The local manufacturer manual pp4–5 states 2400–2500 MHz, 2.5–3.6 V (3.3 V
nominal), 3.3 V logic, 580 mA transmit current, 26/26.5/27 dBm min/typ/max,
SPI 0–10 Mbps, SMD 1.27 mm interface, 15×20 mm envelope, antenna interface
“IPEX/PCB”, approximately 50 Ω. These are documented candidate figures, **not
acceptance of the exact required SX1280 assembly**. “IPEX/PCB” is not a unique
connector series or an order-specific populated-port guarantee. No cable selected.
The existing E28-2G4M27S inventory is not silently relabelled as this `SX` variant.

## Cable and mechanical closure requirements

No matching cable basket can honestly be selected before the module ports are
identified. Required per used port: manufacturer module order code, fitted coax
MPN/series, polarity (standard versus reverse SMA), mating plug/jack, 50 Ω cable
assembly ordering code, both cable ends, exact antenna endpoint, frequency/loss
and power rating, retention/strain relief and bend clearance. A U.FL-looking
socket is not enough to distinguish incompatible miniature I-PEX families.
A cable soldered to ANT pads is not the requested populated-port assembly.

**TODO(unverified), owned by hardware selection review:** ask NiceRF to confirm
LoRa2021F33-2G4 band variant and fitted coax MPNs; ask EBYTE to resolve SX1280
versus SX1281 and connector population; obtain manufacturer cable drawings only
then. Felix must count/photograph held modules and labels to reconcile inventory.
No prices, availability or shipping promises are claimed. No alternative F33 or
bare-chip workaround is proposed. Separate radios may support system duplex;
a single chip's half-duplex behavior does not settle that system requirement.

## Readiness disposition

**BLOCKED.** The new `rf_handoff.py --readiness BOARD` requires a board-hash-bound
`.radio-assembly.json` companion and separately applies the unchanged carrier
policy. No production contract is populated with pretend verified facts. Missing
contract is an explicit failure, including an empty carrier. See ADR-137 §7.5
for schema, trust limits and release-path integration.
