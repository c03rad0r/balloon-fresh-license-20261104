# ADR 006: Supercapacitor-Stromversorgung (Solar + Supercaps)

## Status
Akzeptiert

> Superseded in part by ADR-036 (`docs/adr/036-energy-policy-burst-storage-daylight-only-tx.md`): the storage bank is now sized to one transmission burst, not to the mission, and TX is daylight-only.
> **Superseded in part by ADR-050 (`docs/adr/050-mppt-charge-path.md`, Proposed) — the direct-connection element only** (`Solarzellen → Schottky-Diode → Supercapacitor-Bank` gains a charge-path converter between the array and the bank). The storage, solar-wing-count and LDO decisions below are RETAINED unchanged.
> **Stale load list (ADR-037, 2026-10-07):** the power-architecture chain below names the
> SKY66112 FEM, which ADR-037 omits from v9. The chain is stale for v9 and needs a re-draw
> (tracked as a follow-up in ADR-037); it is not corrected inline here.

## Kontext
Der Ballon hat keinen Zugriff zu Batterien die bei -60C in der Stratosphaere funktionieren. Die Energie muss ueber Solarzellen gewonnen und in Supercapacitors gepuffert werden.

## Entscheidung
**Solarzellen → Schottky-Diode → Supercapacitor-Bank → LDO → Elektronik**

### Power-Architektur

```
4 Wings, je 3 Solarzellen in Serie:
  Wing 1: [0.5V]─[0.5V]─[0.5V] = 1.5V, 400mA
  Wing 2: [0.5V]─[0.5V]─[0.5V] = 1.5V, 400mA
  Wing 3: [0.5V]─[0.5V]─[0.5V] = 1.5V, 400mA
  Wing 4: [0.5V]─[0.5V]─[0.5V] = 1.5V, 400mA

Alle 4 Wings in SERIES geschaltet:
= 6.0V, 400mA (2.4W peak in direktem Sonnenlicht!)

      │
[BAT54 Schottky Diode] ← Ruckstrom-Schutz
      │
[2x AVX SCC 3.3F 2.7V in Serie] = 1.65F @ 5.4V
[+ 2x 10kOhm Balancing-Widerstaende]
      │
[TPS7A02 3.3V LDO] ← IQ: 25 nA (!)
      │
[ESP32-C3 + LR2021 + SKY66112 + BMP280]
```

## Komponenten

### Solarzellen
- **Flug**: 12x 52x19mm (0.5V, 400mA) - bereits vorhanden (100er Pack)
- **Prototyp**: 78x39mm (0.54W, 0.5V) - bereits vorhanden (50er Pack)
- 3 Zellen pro Wing in Serie = 1.5V pro Wing
- 4 Wings in Serie = 6.0V Gesamt

### Supercapacitors

- **AVX SCC Serie**: 2x 3.3F, 2.7V in Serie
- Effektiv: 1.65F @ 5.4V
- Gewicht: 2x 1.5g = 3.0g
- Balancing: 2x 10kOhm Parallel-Widerstaende (verhindern Ueberladung eines Caps)

**Teilenummer und Land Pattern (AMENDED 2026-11-28 — siehe unten).**
- **MPN: `SCCR20B335SRB`** (KYOCERA AVX SCC, radial lead, 3.3 F / 2.7 V).
  Dekodiert aus dem Durchmesser-Code: `R` = Ø8 mm; `20` = 20 mm Gehäuselänge;
  `335` = 3.3 F. Distributor bestätigt: `THT; 3.3F; 2.7VDC; Ø8x20mm; Pitch: 3.5mm`.
- **Land Pattern: `CP_Radial_D8.0mm_P3.50mm`** — 8.592 × 8.592 mm Courtyard,
  0.738 cm² pro Zelle.
- **Der Zylinder STEHT.** Die 20 mm Gehäuselänge ist Höhe über der Platine, keine
  Grundfläche. Die Grundfläche ist der Ø8-Kreis plus Courtyard.
- **Nicht `CP_Radial_D10.0mm_P5.00mm`.** Dieses Footprint steht auf
  `hub_board_v11_stage1` (gemessen: 5.000 mm Rastermaß, 1.00 mm Bohrung) und passt
  nicht zu diesem Bauteil — es ist für einen 10 mm Becher mit 5 mm Raster, und es
  gibt **kein** 3.3 F-Bauteil im 10 mm Becher (die `SCCS`-Reihe beginnt bei 5 F).

**Warum diese Ergänzung:** dieser ADR nannte eine Kapazität, aber keine Teilenummer.
Ohne Teilenummer war das Land Pattern frei interpretierbar, und v11 hat es falsch
interpretiert. Ein Wert ist keine Bestellnummer. Die Messung und die Folgen stehen
in `docs/analysis/hub-supercap-settled.md`.

### LDO Regler
- **TPS7A02 3.3V**: Ultra-Low IQ (25 nA!)
- Effizienz bei Deep Sleep: Quasi kein Eigenverbrauch
- Ausgang: 3.3V @ bis 300mA (reicht fuer TX-Bursts)

### Schottky Diode
- **BAT54**: Verhindert Entladung der Supercaps zurueck in Solarzellen bei Nacht/Bewoelkung
- Forward Voltage: ~0.3V @ 100mA
- Gewicht: vernachlaessigbar

## Warum Supercaps statt Batterie

| Aspekt | Supercap | LiPo Batterie |
|--------|----------|---------------|
| Temperaturbereich | **-40C bis +70C** | -20C bis +60C (schlecht bei -60C!) |
| Ladezyklen | **>500.000** | ~300-500 |
| Gewicht | 3.0g (2x 3.3F) | ~3g (100mAh) |
| Selbstentladung | Hoch (kritisches Design) | Niedrig |
| Lebensdauer | **Jahrzehnte** | 2-3 Jahre |
| Schnellladung | **Sekunden** | Stunden |

## 3D-Solar-Vorteil
Durch die 4 Wings in 4 verschiedenen Raumwinkeln:
- Fast immer mindestens 1-2 Wings in direktem Sonnenlicht
- Auch bei tiefem Sonnenstand (Morgen/Abend/Polargebiete)
- Selbst bei Rotation des Ballons werden verschiedene Wings beschienen
- Peak Power: 2.4W (mehr als 10x des Durchschnittsbedarfs)

## Spannungsueberwachung
- ADC an GPIO0 misst Supercap-Spannung ueber Spannungsteiler (2x 1MOhm)
- Firmware bricht TX ab wenn Spannung unter 3.0V faellt (Brownout-Schutz)
- Spannung wird im Telemetrie-Paket mitgesendet
