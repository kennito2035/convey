# CONVEY Footprint Assignment (All 156 Components)

> **Assembly route:** JLCPCB PCBA places **137 top-side SMD parts**; **7 through-hole parts** are hand-soldered. Board: **64 x 64 mm, 4 layers, 1.6 mm, ENIG, black solder mask**. Exact LCSC sourcing notes live in [`SOURCING_NOTES.md`](../fab/SOURCING_NOTES.md) and [`README_ORDERING.md`](../fab/README_ORDERING.md).

---

## 1. Assembly Split and Area Budget

| Category | Count | Designators | Assembly |
|---|---|---|---|
| Top-side SMD | **137** | All fitted passives, ICs (`U1`, `U3`-`U11`), `Y1`, `D1`-`D8`, `FB1`, `NB1` | JLCPCB PCBA |
| Through-hole (THT) | **7** | `U2` (SIP-7 DC-DC), `J1`-`J5` (headers), `JP2` (2-pin header) | Hand-soldered |
| Unfitted (DNP, no paste) | **6** | `C45`, `C71`-`C74`, `R66` | Unpopulated |
| Board features (no part) | **6** | `H1`-`H4` (unplated M3 holes), `JP3` (open solder jumper), `TP4` (test pad) | Bare PCB |
| **Total in `CONVEY.net`** | **156** | *(Plus 3 board-only fiducials `FID1`-`FID3`, 51 BOM lines / 144 fitted parts)* | |

- **Why 0402 is the passive default:** Total board area is 4,096 mm^2; subtracting the 8 x 64 mm copper-free barrier leaves 3,584 mm^2. Actual part courtyards consume ~1,525 mm^2 (**43% fill**). Using 0805 on the 79 small passives would add ~380 mm^2 and crowd differential routing and mounting keepouts.
- **Why THT connectors + `U2`:** `U2` (`IMB0105S12`) is SIP-7 THT only, and through-hole barrels on `J1`-`J5` resist wearable cable pull far better than SMD tabs.

---

## 2. Complete Footprint Table

### Capacitors (74 total: 69 fitted, 5 DNP)

| Refs | Qty | Value / Dielectric | Footprint | Key Note |
|---|---|---|---|---|
| `C1`-`C3`, `C8`, `C10`, `C14`, `C18`, `C49`, `C55`, `C57`-`C61`, `C68` | 15 | 100 nF X7R >=25 V | `C_0402_1005Metric` | Decoupling on <=5 V rails |
| `C4`, `C5`, `C7`, `C12`, `C16`, `C17`, `C19`, `C47` | 8 | 1 uF X5R 16 V | `C_0402_1005Metric` | Supply pins & `VCAP2`-`VCAP4` (ADS1299 section 6 requires no C0G here) |
| `C6`, `C9`, `C11`, `C13`, `C46`, `C50` | 6 | 10 uF X5R 25 V | `C_0805_2012Metric` | Bulk <=5 V rails (0805 avoids severe 0603 DC-bias loss) |
| `C64`, `C65`, `C66` | 3 | 22 uF X5R 25 V | `C_0805_2012Metric` | `U3`/`U4` inputs (`V_ISO_IN`, keeps >=3.0 uF @ 12.6 V) and `U2` input (`V_IN_F`) |
| `C48` | 1 | 10 uF X7R 25 V | `C_1206_3216Metric` (ext.) | `U2` output (`V_ISO_IN` unregulated 10.3-13.7 V; >=25 V required) |
| `C15` | 1 | 100 uF 6.3 V polymer tantalum (`6TPE100MAZB`) | `C_1210_3225Metric` (ext.) | Non-ferroelectric `VCAP1` (B-case fits 1210; **polarized: pad 1 `+` = `VCAP1`**) |
| `C20` | 1 | 1 nF C0G/NP0 50 V | `C_0603_1608Metric` | Bias-loop feedback (`R17` || `C20`, 159 Hz) |
| `C21`-`C28` | 8 | 4.7 nF C0G/NP0 50 V | `C_0603_1608Metric` (ext.) | Differential AFE filter (C0G mandatory) |
| `C29`-`C44` | 16 | 470 pF C0G/NP0 50 V | `C_0402_1005Metric` | Common-mode AFE filter (C0G mandatory) |
| `C51`, `C54` | 2 | 22 pF / 100 pF C0G 50 V | `C_0402_1005Metric` | Timing: CLKIN edge filter (`C51`) and `U10` reset delay (`C54`) |
| `C52`, `C53`, `C56`, `C63`, `C67`, `C69`, `C70` | 7 | 10 nF X7R 50 V | `C_0402_1005Metric` | LDO NR/SS & feed-forward, `Y1` bypass, `U8` VDDIO, `U11` dV/dt |
| `C62` | 1 | 2.2 uF X7R 10 V | `C_0603_1608Metric` | `U8.VDD` bypass per TDK `DS-000347` Table 11 (~1.9 uF @ 3.3 V) |
| `C45`, `C71`-`C74` *(DNP)* | 5 | 100n / 1n / 470p x2 / 10p | `C_0402_1005Metric` | Bench tuning footprints (unfitted, no paste) |

### Resistors and Zero-Ohm Links (50 total: 49 fitted, 1 DNP)

| Refs | Qty | Value / Tolerance | Footprint | Key Note |
|---|---|---|---|---|
| `R1`-`R16`, `R18`-`R20` | 19 | 5.11 kOhm 0.1% 25 ppm | `R_0805_2012Metric` (ext.) | ESD-path series resistors (0805 for pulse energy, 0.1% for CMRR) |
| `R53`-`R56` | 4 | 324k (1%), 100k (0.1%), 178k (1%), 100k (1%) | `R_0402_1005Metric` | `U3`/`U4` LDO dividers (**<=1% mandatory** for `U10` G30 boot margin) |
| `R60`-`R62` | 3 | 51k / 5.6k / 15k 0.1% | `R_0402_1005Metric` (ext.) | `U11` UVLO/OVLO divider (0.1% keeps OVLO window tight) |
| `R17`, `R21`-`R25`, `R44`-`R52`, `R57`, `R63`-`R65` | 19 | 1M, 10k x13, 100k x2, 330, 1k, 2k (1%) | `R_0402_1005Metric` | Bias R, pull-downs/ups, clock damping, CLKIN RC, `U11` ILM |
| `R58`, `R59` | 2 | 1.5 kOhm / 330 Ohm 1% | `R_0603_1608Metric` | POWER (`D7`) and STATUS (`D8`) LED resistors |
| `R66` *(DNP)* | 1 | 2.4 kOhm >=0.25 W | `R_1206_3216Metric` | Optional `V_ISO_IN` dummy load (60 mW @ 12 V; unfitted, no paste) |
| `FB1`, `NB1` | 2 | 0 Ohm | `R_0805_2012Metric` | `AVDD1` link/optional bead (`FB1`) and `AVSS`-`DGND` star bond (`NB1`) |

### Semiconductors, Oscillator, and Mechanics (32 total)

| Refs | Qty | Part | Footprint | Critical Check |
|---|---|---|---|---|
| `U1` | 1 | `ADS1299IPAG` | `TQFP-64_10x10mm_P0.5mm` | Stock |
| `U2` | 1 | `IMB0105S12` | `CONVEY:IMB0105S12_SIP7` | THT SIP-7 (pins 1, 2, 6, 7 only; 8.65 mm copper gap across barrier) |
| `U3`, `U4` | 2 | `TPS7A4901-DGN` | `CONVEY:TPS7A4901_HVSSOP-8-1EP_3x3mm_P0.65mm_ThermalVias` | Pin 9 (`EP`) tied to `AVSS`; paste reduced off vias |
| `U5` | 1 | `SN74HC4040PWR` | `TSSOP-16_4.4x5mm_P0.65mm` | **Order `PW` (TSSOP-16) only**; SOIC `D` does not fit |
| `U6`, `U7` | 2 | `ISO6761FQDWRQ1` / `ISO6762FQDWRQ1` | `CONVEY:SOIC-16W_7.5x10.3mm_P1.27mm_8mmCreepage` | Custom **8.000 mm** pad-to-pad gap (stock is 7.25 mm); **DW-16 only** |
| `U8` | 1 | `ICM-42688-P` | `CONVEY:ICM-42688-P_LGA-14_3x2.5mm_P0.5mm` | Project LGA-14 |
| `U9`, `U10` | 2 | `TLV70233`, `TPS3808G30` | `SOT-23-5`, `SOT-23-6` | Stock |
| `U11` | 1 | `TPS259631DDAR` | `CONVEY:Texas_HTSOP-8-1EP_..._ThermalVias` | Solid zone connection on thermal vias |
| `D1`-`D5` | 5 | `TPD4E1B06DRLR` | `SOT-563` | **`DRL` only** (check pin 1 rotation in PCBA preview) |
| `D6` | 1 | `B5819W` (40 V / 1 A) | `D_SOD-123` | **Pin 1 = `K` (cathode band faces `U11`)** |
| `D7`, `D8` | 2 | Red / Blue LED | `LED_0603_1608Metric` | Pad 1 = cathode |
| `Y1` | 1 | `SX3M2.048M20F30TNN` | `CONVEY:ASEM1-2.048MHZ_3.2x2.5mm` | 4-pad 3.2 x 2.5 mm (`1=EN, 2=GND, 3=OUT, 4=VDD`) |
| `J1`, `J2` | 2 | 1x15 vertical / 2x08 right-angle | `PinHeader_1x15_P2.54mm_Vertical`, `PinHeader_2x08_P2.54mm_Horizontal` | `J2` 2x08 puts P/N pairs opposite; M8 uses odd pins `1..15` |
| `J3`, `J4`, `J5` | 3 | JST ZH (x2) / JST PH (x1) | `CONVEY:JST_ZH_B2B-ZR_1x02_P1.50mm_Vertical`, `JST_PH_B2B-PH-K_1x02_P2.00mm_Vertical` | `J3`/`J4` use 3.4 mm tail `B2B-ZR-3.4(LF)(SN)`; `J5` PH prevents patient-plug mating |
| `JP2`, `JP3`, `TP4`, `H1`-`H4` | 7 | 1x02 header, open SJ, 1.5 mm pad, 3.2 mm NPTH x4 | Stock KiCad | `H1`-`H4` unplated with 4.0 mm copper keepout; use nylon screws |

---

## 3. Cosmetic 3D Models and Cost Notes

- **3D models (`CONVEY.3dshapes/`):** Custom/vendor STEP files for `U2`, `U8`, `Y1`, and `J3`/`J4` (plus stock MSOP-8 for `U3`/`U4` and KiCad stock for all other parts; `TP4` has none). Cosmetic only; never used to derive land patterns.
- **JLCPCB Extended-part fees:** Only precision/safety parts (`R1`-`R16`/`R18`-`R20` 0.1% 0805, `R60`-`R62` 0.1% 0402, `C21`-`C28` 4.7 nF C0G, `C48` 10 uF 25 V 1206, `C15` polymer tantalum, and `U6`/`U7`) incur Extended/Global fees. **Do not downgrade 0.1% resistors or C0G/tantalum caps** to cut fees; all are load-bearing for CMRR, ESD, and vibration noise.
