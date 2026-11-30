# The routed base-station board shorts seven RP2040 supply pins to ground

**Measured:** 2026-11-30, `tracker/hardware/rp2040_pad_gate.py`
**Boards:** `base_station_routed_final.kicad_pcb` (`U_MCU`), `hub_board_v11_stage1.kicad_pcb` (`U1`)
**Status:** BLOCKING. Neither board can be built as routed.

---

## 1. The measurement

Every existing check in this repo compares artifacts to **each other**: schematic↔board parity,
DRC copper↔rules, and `test_rp2040_pinmap.py` compares the **generator**↔datasheet. None compares
the **routed board**↔datasheet. So a board regenerated from a consistently wrong generator would
pass parity and be garbage.

`rp2040_pad_gate.py` closes that gap by taking the manufacturer pin table as data.

### Base station — 28 pads inconsistent, of which 8 are unambiguous

The worst of them, all verified against the RP2040 datasheet §5.5.1 and Table 621:

```
pad 23  DVDD       net GND          a SUPPLY pad tied to GROUND
pad 42  IOVDD      net GND          a SUPPLY pad tied to GROUND
pad 43  ADC_AVDD   net GND          a SUPPLY pad tied to GROUND
pad 44  VREG_VIN   net GND          a SUPPLY pad tied to GROUND
pad 45  VREG_VOUT  net GND          a SUPPLY pad tied to GROUND
pad 48  USB_VDD    net GND          a SUPPLY pad tied to GROUND
pad 49  IOVDD      net GND          a SUPPLY pad tied to GROUND
pad 19  TESTEN     net VGA_GAIN1    TESTEN must be ground or unconnected
pads 51-56  QSPI_* net GND          all six QSPI pads grounded
pads 2,4,6,8,9,17,27,30,31,32,35,36,37,38,39,40,41  GPIO -> GND
pads 3,5,16                                        GPIO -> a power rail
```

Of the 28, **8 are unambiguous and fatal** — the 7 supply pads and `TESTEN`. The other 20 are
GPIO pads tied to ground or to a rail, which is *usually* wrong but can be a deliberate
"unused pin tied off" choice; those need a human decision per pin, not a blanket verdict. The
gate reports them together; the severity is not the same.

**Pads 23, 42, 43, 44, 45, 48, 49 are seven supply pins shorted to ground** — including `DVDD`
(the 1.1 V core) and `VREG_VOUT`. **Energising this board destroys the MCU.** That alone blocks
fabrication.

Pads 51–56 (the dedicated QSPI pads) are also grounded, but **that one is a red herring and the
gate's own message overstates it**: the flash bus is wired on pads 10–15 instead, i.e. GPIO8–GPIO13
driven as a PIO/SPI bus rather than the hardware QSPI interface. Measured:

```
QSPI_SCLK  [('U_MCU','11'), ('U_FLASH','6')]
QSPI_SD0   [('U_MCU','12'), ('U_FLASH','2')]
QSPI_SD1   [('U_MCU','13'), ('U_FLASH','5')]
QSPI_SD2   [('U_MCU','14'), ('U_FLASH','3')]
QSPI_SD3   [('U_MCU','15'), ('U_FLASH','7')]
QSPI_SS    [('U_MCU','10'), ('U_FLASH','1')]
```

So the flash *is* connected and *can* boot — just not from the hardware QSPI interface, which
means **execute-in-place from flash is not available**; the firmware would have to copy the image
to SRAM. That is a serious performance consequence, not a fatal one, and it is a different defect
from "the bus is grounded".

Grounding the six unused QSPI pads is then defensible rather than wrong (they are unused), and the
gate should say so. **That is a gate bug to fix, not a board defect to report.**

I am recording this correction explicitly rather than quietly deleting the line, because the
first version of this document claimed the board "cannot boot" and that was wrong.

### v11 — 5 pads wrong, including one supply

```
pad 1   IOVDD    net GND       a SUPPLY pad tied to GROUND
pad 2   GPIO0    net +3V3      a GPIO pad tied to a power rail
pad 19  TESTEN   net U3_IRQ    TESTEN must be ground or unconnected
pad 40  GPIO28   net GND
pad 41   GPIO29   net GND
```

Fewer than the base station, but the `IOVDD` pad grounded is the same fatal class: it is the
supply for every GPIO bank, including the SPI bus the radios need.

**Note the gate only knows the RP2040.** Points it at a board whose MCU is not an RP2040 and it
will read the wrong pin table — so it must be pointed at a specific reference with `U_MCU`/`U1`
given explicitly, and an ESP32-S3 board must not be passed to it at all.

## 2. An independent source already recorded this, and it was not acted on

`docs/analysis/base-station-bringup/rp2040-pinmap.md` is a different workstream's exhaustive
physical-package audit, done from the datasheet, with a "Before net" column that matches my
measurement exactly:

| pad | function | before net (their doc) | corrected | board of record still has |
|---|---|---|---|---|
| 2 | GPIO0 | GND | unconnected | GND |
| 10 | IOVDD | QSPI_SS | +3V3_MCU | QSPI_SS |
| 23 | DVDD | GND | +1V1_CORE | **GND** |
| 42 | IOVDD | GND | +3V3_MCU | **GND** |
| 49 | IOVDD | GND | +3V3_MCU | **GND** |
| 56 | QSPI_SS_N | GND | QSPI_SS | **GND** |

That document states its own scope plainly:

> *"This repairs the direct-netlist **generator**, not a native schematic or copper."*
> *"Unused GPIOs are now unconnected instead of grounded or incorrectly powered."*

**So the defect was found, correctly, and fixed in the generator — while the board that would be
fabricated kept every one of them.** That is why `test_rp2040_pinmap.py` passes (6 tests, OK) and
the board still fails 34 ways. The test is not wrong; it is answering a different question than
the one that decides whether the board works.

## 3. Controls

AGENTS.md Rule 7 requires the gate be proven able to FAIL. The equal and opposite matters too —
a gate that only fails carries no information:

```
C1 datasheet-correct board   -> rc 0  PASS
C2 DVDD grounded (pad 23)    -> rc 1  FAIL
C3 missing file              -> rc 2  REFUSE
```

**C1 is the important one.** It proves the failures are the board's, not the gate's. C2 uses
the exact defect the real board has, so it proves the gate detects *that*, not something
incidental.

## 4. What this means

The base station's status has to be revised downward once more:

```
geometry     62.0 x 40.0 mm = 24.80 cm2, 27 parts       solid
routing      454 tracks, 48 vias, 0 unconnected          solid
DRC          0 clearance / shorts / courtyards / holes   solid
RF handoff   0 RF traces                                 solid, gated
BOM          21 of 27 lines verified in stock            solid
electrical   NO SOURCE OF TRUTH                          blocking
MCU PAD MAP  34 pads contradict the datasheet            BLOCKING (new)
```

The earlier electrical finding was "4 parts have no net definition". This is worse: the parts
that *do* have definitions have **wrong** ones. A netlist can be incomplete and still be a
starting point; a netlist that shorts the core supply to ground is not a starting point, it is a
board that would fail at first power-on — or at assembly, if anyone inspected it.

**No amount of routing, placement, BOM or DRC work can recover this.** It needs the netlist
regenerated with the datasheet pinout, then re-netted and re-routed.

## 5. Order of work, now that this is known

1. Settle the regulator question (operator decision — `ELECTRICAL-GAP.md` §4).
2. Regenerate the netlist from the corrected pinmap already in
   `docs/analysis/base-station-bringup/rp2040-pinmap.md`, which has every pad verified.
3. Add the two LR2021s (ADR-153) and reassign the 7 freed pads (ADR-154).
4. Regenerate schematic, run parity.
5. Reassign PCB nets and re-route.
6. Re-run this gate until it passes on the board, not just the generator.

Step 2 is now much cheaper than it looked: the corrected pinmap already exists and is verified.
The reason it was never applied to copper is that it was scoped to the generator and nobody
checked the board against it. That is the gap this gate closes permanently.
