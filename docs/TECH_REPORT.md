# CONVEY - Technical Report

**An open, patient-isolated, 8-channel biosignal acquisition board (EEG / sEMG / ECG)**

Hardware Rev 53 | KiCad 10 | Report state: 22 December 2026

> **Status:** Complete, verified design; **not yet fabricated or measured**. Every figure below is a datasheet rating, design value, or calculation. Run initial bench validation on **isolated disconnected fixtures only** until independent electrical safety review passes. Not a medical device.

---

## 1. Overview and motivation

CONVEY is a 64 x 64 mm, 4-layer biosignal front end built around the TI **ADS1299** (8 simultaneous 24-bit channels). It provides:

- An **8.000 mm copper-free isolation barrier** across all four layers, straddled only by `U2` (XP Power IMB0105S12, 4 kVAC, 2 x MOPP at 300 Vrms) and `U6`/`U7` (TI ISO6761FQDWRQ1 / ISO6762FQDWRQ1, 5 kVrms, 2 MOPP at 250 Vrms). Component-rated only, not certified.
- A **clock-locked 6-axis IMU** (`ICM-42688-P`) driven at 32.000 kHz from the ADC's own 2.048 MHz oscillator (/64), eliminating stream-alignment drift.
- An **MCU-agnostic 15-pin SPI header** (`J1`) with reference ESP32-S3 host firmware (`CONVEY-ACQ-3.0.0-M8` default / `B8` bipolar fixture build).

In the Philippines, an 8-channel OpenBCI Cyton costs PHP 78,200 (USD 1,249) and Cyton + Daisy costs PHP 156,500 (USD 2,499) before shipping and import duties (shop.openbci.com, 23 August 2026). CONVEY targets the same ADS1299 acquisition chain at a fraction of the cost using standard 4-layer fabrication and stock parts.

| Feature | CONVEY (design values) | OpenBCI Cyton (published) |
|---|---|---|
| Front end | TI ADS1299, 8 channels, 24-bit | TI ADS1299, 8 channels, 24-bit |
| Sample rate to host | 250 SPS to 4 kSPS wired SPI | 250 Hz default over BLE radio |
| Isolation | 8.000 mm copper-free barrier (2 MOPP at 250 Vrms by component ratings; not certified) + 5 V power bank | Battery + wireless link |
| Power input | 5 V power bank on JST PH `J5` -> reverse diode `D6` -> TPS259631 eFuse (UVLO 4.17 V, OVLO 5.73 V, 0.46 A) | 3 to 6 V DC battery |
| Electrode protection | Inline `TPD4E1B06` TVS on all 19 lines -> 5.11 kOhm 0.1 % + C0G RC | Not specified on spec page |
| Motion sensor | `ICM-42688-P` 6-axis, clock-locked to ADC oscillator (32.000 kHz) | LIS3DH 3-axis accel, 25 Hz |
| Host / storage | 15-pin SPI header (host provides MCU, logging, radio) | On-board PIC32 + BLE + microSD |
| Status | DRC/ERC/Gerber-verified; not yet fabricated | Shipping product |

---

## 2. System architecture

![Block diagram](../hardware/images/block_diagram.png)

<details>
<summary>Block diagram source (Mermaid)</summary>

```mermaid
flowchart LR
  subgraph P["PATIENT DOMAIN (isolated)"]
    E["Electrodes: J2 16 inputs, J3 BIAS, J4 SRB1/SRB2"] --> T["TVS TPD4E1B06 x5, in line on all 19 lines"]
    T --> R["5.11 kOhm 0.1 % + 4.7 nF / 470 pF C0G"]
    R --> A["ADS1299: 8-ch 24-bit, gain 1-24, internal 4.5 V reference"]
    A --> B["Active bias drive 1 MOhm || 1 nF to BIAS electrode"]
    Y["SX3M2.048M 2.048 MHz crystal oscillator"] --> A
    Y --> D["SN74HC4040 divide by 64 = 32.000 kHz"]
    L["TPS7A49 x2: 5.0 V AVDD / 3.3 V DVDD, ultralow noise"] --> A
    S["TPS3808 supervisor gates the oscillator until DVDD is good"] --> Y
  end
  subgraph BAR["8 mm BARRIER: no copper on any of the 4 layers"]
    I1["ISO6761F-Q1: 5 channels to the patient side, 1 to the host"]
    I2["ISO6762F-Q1: 4 channels to the patient side (2 used), 2 to the host"]
    X["IMB0105S12: 5 V to 12 V isolated DC/DC, 4 kVAC"]
  end
  subgraph H["HOST DOMAIN"]
    J["J1 15-pin header: SPI, DRDY, RESET, PWDN, START, CLKSEL, IMU CS/INT/MISO, GND; pin 1 only via JP3 (open)"]
    M["ICM-42688-P IMU, CLKIN 32.000 kHz"]
    V["J5 5 V in (JST PH): reverse diode, TPS2596 eFuse OVLO/UVLO/ILIM, TLV702 3.3 V"]
  end
  A <--> I1 <--> J
  A <--> I2 <--> J
  D --> I2 --> M --> J
  V --> X --> L
  V --> M
```

</details>

*Figure 1: System block diagram (`hardware/images/block_diagram.png`). Only isolated power (`IMB0105S12`) and isolated signals (`ISO676xF-Q1`) cross the 8.000 mm barrier.*

![Angled render](../hardware/images/board_iso.png)

---

## 3. Analog signal chain

- **Per-channel front end (x8 differential + BIAS, SRB1, SRB2):** Connector -> inline **TPD4E1B06DRLR** ESD TVS (`+/-12 kV` contact, `<= 0.95 pF`, `<= 0.5 nA` leakage at 2.5 V) -> **5.11 kOhm 0.1 %** thin-film series resistor -> **4.7 nF C0G** differential + **470 pF C0G** common-mode capacitors -> ADS1299. Corners (zero-impedance source): ~3.2 kHz differential, ~66 kHz common-mode. Class-1 C0G capacitors and a **Panasonic POSCAP 100 uF / 6.3 V** polymer tantalum on `VCAP1` (`C15`) avoid piezoelectric motion noise.
- **Sample rate:** **4000 SPS** default for sEMG (`CONFIG1 = 0x92`, -3 dB sinc corner at **1048 Hz**). At 1 kSPS the ADS1299 sinc filter is already -3 dB at 262 Hz, cutting off the 20 to 500 Hz sEMG band.
- **Resolution & noise (VREF = 4.5 V):**

| Gain | Full scale | LSB | Bare ADC noise @ 4 kSPS (datasheet) |
|---|---|---|---|
| 1 | +/-4.5 V | 536.4 nV | 4.33 uV_RMS |
| 6 | +/-750 mV | 89.4 nV | 0.93 uV_RMS |
| **12 (sEMG default)** | **+/-375 mV** | **44.70 nV** | **0.65 uV_RMS** (~0.53 uV_RMS est. 20 to 500 Hz incl. resistors) |
| 24 (EEG preset) | +/-187.5 mV | 22.35 nV | 0.56 uV_RMS |

- **Bias drive & SRB routing:** Active bias loop uses **1 MOhm || 1 nF C0G** (`R17`/`C20`, ~159 Hz pole) with unfitted `C71` (1 to 3.3 nF) for bench tuning if BIASOUT rings. `R18` (5.11 kOhm) is in series with the bias lead; firmware cuts off `PD_BIAS` if any channel rails for 250 ms. Default Rev 53 M8 (`MISC1 = 0x20`) and EEG both use `SRB1` (`J4.1` via `R19`); `C72`/`C73` (470 pF C0G) ship unfitted for controlled bench characterization.

![Electrode input schematic block](../hardware/images/sch/sch_01_electrode_input.png)

![Example montages](../hardware/images/electrode_placement.png)

*Figure 2: Example facial sEMG, ECG, and 10-20 EEG montages mapped onto the same 8-channel connector.*

---

## 4. Isolation, power, and clocking

### Isolation barrier (`y = 60 to 68 mm`)
- **Zero copper** (tracks, vias, pads, pours, holes) crosses the 8.000 mm band on any of the 4 layers.
- **Straddling parts:** `U2` (`IMB0105S12`, 8.652 mm pad gap), `U6` (`ISO6761FQDWRQ1`, 8.000 mm pad gap), `U7` (`ISO6762FQDWRQ1`, 8.000 mm pad gap). Both isolators use the **F** fail-safe-low suffix and DW-16 wide body (`SLLSFK2C`).
- **Mechanical & connector safety:** Unplated 3.2 mm mounting holes `H1` to `H4` (4.0 mm copper keepout) require **non-conductive nylon hardware** (M3 open-bench or PA66 nylon M2.5 enclosure screws). Power input `J5` is JST PH (2.0 mm) to prevent mating with JST ZH (1.5 mm) electrode plugs (`J3`/`J4`). `J1.1` stays disconnected while `JP3` is open.

![Barrier on all layers](../hardware/images/barrier_all_layers.png)
![Barrier 3D zoom](../hardware/images/zoom_barrier.png)

### Power chain
`J5` (5 V USB power bank) -> `D6` (B5819W reverse diode) -> `U11` (**TPS259631** eFuse: UVLO 4.17 V, OVLO 5.73 V, ILIM 0.46 A, dV/dt 4.2 mV/us) -> `V_IN_F`:

1. **Host side:** `U9` (`TLV70233`) supplies 3.3 V (`V3V3_HOST`) to `U6`/`U7` host sides and `U8` IMU.
2. **Isolated side:** `U2` (`IMB0105S12`, unregulated 5 V -> ~12 V; unfitted 2.4 kOhm `R66` dummy-load footprint for light-load Step 0c) -> two **TPS7A4901** ultralow-noise LDOs with 22 uF 25 V Murata input caps (`C64`/`C65`, ~3.8 uF effective at 12.4 V) and 10 nF feed-forward caps (`C69`/`C70`): **5.02 V AVDD** (`U3`) and **3.29 V DVDD** (`U4`).
3. **Indicators:** Red `D7` (host power good) and Blue `D8` (isolated 3.3 V alive).

### Shared clock & IMU lock
- **Master oscillator:** `Y1` (`SX3M2.048M20F30TNN`, 2.048 MHz CMOS, +/-20 ppm) is gated off by supervisor `U10` (`TPS3808G30`, 2.79 V threshold, 1.25 ms delay) until `DVDD_3V3` settles, with `R64` (100 kOhm) holding `CLK_2M048` low. `R50` (330 Ohm) limits contention current (~10 mA) and `C74` (unfitted) allows bench edge tuning.
- **IMU sync:** `U5` (`SN74HC4040`, pin 2 `Q_F`) divides 2.048 MHz by 64 to **32.000 kHz**, crosses `U7` channel E, passes through mandatory `R52`/`C51` (1 kOhm / 22 pF, ~48 ns rise against the IMU's 5 ns minimum), and clocks `ICM-42688-P` `CLKIN` in RTC mode (`TMST_RES = 1` gives exact 32 counts/ms).
- **Separate MISO:** `U7` has push-pull outputs with no tri-state enable, so ADC `SPI_MISO` (`J1.5`) and IMU `SPI_MISO_IMU` (`J1.14`) stay separate.

---

## 5. PCB layout and automated verification

- **Stackup:** 64 x 64 mm, 4 layers (F.Cu signal / In1 AVSS + GND_HOST / In2 DGND + V3V3_HOST / B.Cu signal), zero tracks on inner planes, 0.127 mm min track/clearance, 174 tented vias, 231 PTH + 4 NPTH holes, black solder mask, ENIG.
- **Verification gates** (re-runnable from `hardware/kicad/`):

| Check | Result | Proves |
|---|---|---|
| `verify_board.py --gate` | **107 passed, 0 failed** | Strict KiCad DRC + schematic parity (`0` errors, `0` unconnected, `73` accepted silk warnings), ERC (`0` violations), 156 components / 159 footprints, BOM/CPL parity, 4 single-piece planes, 8.000 mm barrier & 4.0 mm hole keepouts by `pcbnew` geometry |
| `verify_gerber_barrier.py` | **BARRIER ON THE PLOTS: CLEAN** | Independent Gerber X2 + Excellon parse across all 4 copper layers, 231 PTH + 4 NPTH drills, and zip-to-folder match |
| `check_tvs_inline.py CONVEY.kicad_pcb` | **PASS (19 of 19 lines)** | Every patient line reaches its TVS pad before its series resistor; all 5 TVS ground vias within 1.0 mm |

![Top 3D render](../hardware/images/board_top.png)
![In1 ground plane](../hardware/images/layer_In1_Cu.png)

---

## 6. Manufacturing, open items, and reference firmware

- **Manufacturing files (`hardware/fab/`):** `CONVEY_gerbers.zip` (14 files), `CONVEY_bom_jlcpcb.csv` (51 lines / 144 designators, 137 SMT placed by JLCPCB), `CONVEY_cpl_jlcpcb_top.csv` (137 rows), and 7 hand-solder THT parts (`J1` to `J5`, `JP2`, `U2` bought separately). Six DNP tuning footprints (`C45`, `C71` to `C74`, `R66`) have closed solder paste and are absent from BOM/CPL. See [README_ORDERING.md](../hardware/fab/README_ORDERING.md).
- **Historical cost reference (`docs/jlc_quote.png`, 23 Aug 2026):** USD 339.75 before shipping for 5 PCBs + 2 assembled boards of an earlier package (~USD 190/board incl. hand-soldered parts). Current Rev 53 quotes differ; verify live at checkout.

![Historical JLCPCB quote](jlc_quote.png)

- **Reference firmware (`firmware/convey_host_esp32s3/`):** Arduino-ESP32 sketch for ESP32-S3 (`CONVEY-ACQ-3.0.0-M8` default / `CONVEY-ACQ-3.0.0-B8` fixture build). Handles safe start, IMU I2C lockout, 4 s `VCAP1` wait, ADS1299 ID verification, guarded register writes (refuses `CLK_EN` and uA lead-off), 250 ms rail bias cutoff (flash-latched), DRDY watchdog, 32 kHz IMU lock check (`# IMUCLK locked`), and 46-byte CRC-8 binary streaming over native USB CDC. Passed **27/27 host simulator scenarios per profile**; not yet run on physical hardware. See [firmware/README.md](../firmware/README.md).
- **Open bench items:** Confirm edge rails, physical `ZHR-2`-on-`J5` non-mating, and nylon hardware before ordering; measure `IMB0105S12` light load (`R66`), `ISO676x-Q1` power-up ramp, shorted noise floor, `VCAP1` charge time, LDO stability, clock edge (`C74`), `SRB1` cap (`C72`), and bias-loop stability (`C71`) during [bring-up Steps 0 to 10](../hardware/docs/10_bringup_plan.md).

---

## Appendix A - J1 host header pinout (1x15, 2.54 mm)

| Pin | Net | Host dir | Pin | Net | Host dir |
|---|---|---|---|---|---|
| 1 | `J1_3V3` (open while `JP3` open; never drive from host) | - | 9 | `nPWDN` | out |
| 2 | `GND_HOST` | - | 10 | `START` | out |
| 3 | `SPI_SCLK` | out | 11 | `CLKSEL_H` (drive LOW) | out |
| 4 | `SPI_MOSI` | out | 12 | `nCS_IMU` | out |
| 5 | `SPI_MISO` (ADS1299) | in | 13 | `IMU_INT1` | in |
| 6 | `nCS` (ADS1299) | out | 14 | `SPI_MISO_IMU` | in |
| 7 | `nDRDY` (falling edge) | in | 15 | `GND_HOST` | - |
| 8 | `nRESET` | out | | | |

---

## Appendix B - Schematic overview

Full vector schematic: [hardware/docs/CONVEY_schematic.pdf](../hardware/docs/CONVEY_schematic.pdf) (single 711.2 x 482.6 mm sheet, 11 wired functional blocks across 4 rows; per-block crops in `hardware/images/sch/`).

![ADS1299 core schematic block](../hardware/images/sch/sch_02_ads1299_core.png)
