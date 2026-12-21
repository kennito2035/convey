# CONVEY Canonical Netlist Reference (Rev 53)

> **Design authority:** Exported directly from [`hardware/kicad/CONVEY.net`](../kicad/CONVEY.net) (**156 components, 100 connected nets, 29 intentional no-connects, 0 ERC errors**). Every IC pinout was verified against its manufacturer datasheet in [`DATASHEETS.md`](DATASHEETS.md). Checked against the PCB by [`verify_board.py --gate`](../kicad/verify_board.py).

Net classes: `P` power, `A` analog, `D` digital, `PC` patient-contact.

---

## 1. Power and Ground Rails

| Net | Domain | Nominal | Connected Pins |
|---|---|---|---|
| `V_IN` | Host | 5.0 V | `J5.1`, `D6.2` (anode) |
| `V_IN_D` | Host | ~4.65 V | `D6.1` (cathode), `U11.4` (IN), `R60.1`, `C68.1` |
| `V_IN_F` | Host | ~4.65 V | `U11.5` (OUT), `U9.1` (IN), `U9.3` (EN), `U2.1` (+Vin), `C46.1`, `C66.1`, `R58.1` |
| `V3V3_HOST` | Host | 3.30 V | `U9.5` (OUT), `U6.1`, `U7.1`, `U8.5` (VDDIO), `U8.8` (VDD), `JP3.2`, `R65.2`, `C47.1`, `C57.1`, `C58.1`, `C61.1`, `C62.1`, `C63.1` |
| `J1_3V3` | Host | Open | `J1.1`, `JP3.1` (open solder jumper by default) |
| `GND_HOST` | Host | 0 V | `J5.2`, `J1.2`, `J1.15`, `U11.1`, `U11.9` (PAD), `U9.2`, `U2.2` (-Vin), `U6.8`, `U7.8`, `U7.4`, `U7.5`, `U8.2`, `U8.3`, `U8.6`, `U8.7`, `U8.10`, `U8.11`, `D7.1`, `R62.2`, `R63.2`, `C46.2`, `C47.2`, `C51.2`, `C57.2`, `C58.2`, `C61.2`-`C63.2`, `C66.2`-`C68.2` |
| `V_ISO_IN` | Isolated | 12 V (10.3-13.7 V) | `U2.7` (+Vout), `U3.5` (EN), `U3.8` (IN), `U4.5` (EN), `U4.8` (IN), `C48.1`, `C64.1`, `C65.1`, `R66.1` (DNP) |
| `AVDD_5V` | Isolated | 5.024 V | `U3.1` (OUT), `U1.19`, `U1.21`, `U1.22`, `U1.56`, `U1.59`, `FB1.1`, `R53.1`, `C1.1`-`C7.1`, `C69.1` |
| `AVDD1_5V` | Isolated | 5.024 V | `FB1.2` (0 Ohm), `U1.54`, `C8.1`, `C9.1` |
| `DVDD_3V3` | Isolated | 3.294 V | `U4.1` (OUT), `U1.48`, `U1.50`, `U5.16`, `U6.16`, `U7.16`, `U10.3` (MR), `U10.5` (SENSE), `U10.6` (VDD), `Y1.4`, `R51.2`, `R55.1`, `R59.1`, `C10.1`-`C12.1`, `C49.1`, `C50.1`, `C55.1`, `C56.1`, `C59.1`, `C60.1`, `C70.1` |
| `AVSS` | Isolated | 0 V | `U2.6` (-Vout), `U3.4`, `U3.9` (EP), `U4.4`, `U4.9` (EP), `NB1.1`, `U1.20`, `U1.23`, `U1.25` (VREFN), `U1.32`, `U1.53`, `U1.57`, `U1.58`, `D1.2`-`D5.2`, `R54.2`, `R56.2`, `R66.2` (DNP), `C1.2`-`C9.2`, `C11.2`, `C13.2`-`C19.2`, `C29.2`-`C44.2`, `C45.2` (DNP), `C48.2`, `C52.2`, `C53.2`, `C64.2`, `C65.2`, `C72.2` (DNP), `C73.2` (DNP) |
| `DGND` | Isolated | 0 V | `NB1.2`, `U1.31` (RESV1), `U1.33`, `U1.41` (DAISY_IN), `U1.49`, `U1.51`, `U5.8`, `U5.11` (CLR), `U6.9`, `U7.9`, `U10.2`, `Y1.2`, `D8.1`, `R21.2`-`R25.2`, `R44.2`-`R49.2`, `R57.2`, `R64.2`, `C10.2`, `C12.2`, `C49.2`, `C50.2`, `C54.2`-`C56.2`, `C59.2`, `C60.2`, `C74.2` (DNP) |

**Critical power notes:**
- `AVSS` and `DGND` bond at `NB1` only; neither ever touches `GND_HOST`.
- `D6` (`Device:D_Schottky`) puts cathode (`K`) on pin 1 and anode (`A`) on pin 2 (`J5.1 -> D6.2 -> D6.1 -> U11.4`).
- `C11` (10 uF `U4` output cap) returns to `AVSS` right at `U4`'s ground.

---

## 2. ADS1299 Core (`U1`, TQFP-64)

All 64 pins accounted for once:

| Pins | Function | Net | Notes |
|---|---|---|---|
| 16, 15 | `IN1P`, `IN1N` | `IN1P`, `IN1N` | Ch 1 differential inputs |
| 14, 13 | `IN2P`, `IN2N` | `IN2P`, `IN2N` | Ch 2 differential inputs |
| 12, 11 | `IN3P`, `IN3N` | `IN3P`, `IN3N` | Ch 3 differential inputs |
| 10, 9 | `IN4P`, `IN4N` | `IN4P`, `IN4N` | Ch 4 differential inputs |
| 8, 7 | `IN5P`, `IN5N` | `IN5P`, `IN5N` | Ch 5 differential inputs |
| 6, 5 | `IN6P`, `IN6N` | `IN6P`, `IN6N` | Ch 6 differential inputs |
| 4, 3 | `IN7P`, `IN7N` | `IN7P`, `IN7N` | Ch 7 differential inputs |
| 2, 1 | `IN8P`, `IN8N` | `IN8P`, `IN8N` | Ch 8 differential inputs |
| 17, 18 | `SRB1`, `SRB2` | `SRB1`, `SRB2` | Shared reference pins via `R19`/`R20` (5.11 kOhm) |
| 19, 21, 22, 56, 59 | `AVDD` | `AVDD_5V` | Decoupled with `C1`-`C7` |
| 54 | `AVDD1` | `AVDD1_5V` | Charge-pump supply via `FB1` (0 Ohm), `C8`/`C9` |
| 20, 23, 32, 53, 57, 58 | `AVSS`, `AVSS1` | `AVSS` | Analog ground |
| 24, 25 | `VREFP`, `VREFN` | `VREFP`, `AVSS` | Internal 4.5 V ref; `C13` (10 uF) + `C14` (0.1 uF) |
| 28, 30, 55, 26 | `VCAP1`-`VCAP4` | `VCAP1`-`VCAP4` | `C15` (100 uF POSCAP), `C16` (1 uF), `C17`/`C18` (1 uF + 0.1 uF), `C19` (1 uF) |
| 27, 29, 64 | `NC`, `NC`, `RESERVED` | Unconnected | Open per SBAS499C section 6 |
| 31, 41 | `RESV1`, `DAISY_IN` | `DGND` | Direct tie to `DGND` per SBAS499C |
| 33, 49, 51 | `DGND` | `DGND` | Digital ground |
| 48, 50 | `DVDD` | `DVDD_3V3` | Decoupled with `C10`-`C12` |
| 34, 40, 43 | `DIN`, `SCLK`, `DOUT` | `SPI_DIN_ISO`, `SPI_SCLK_ISO`, `SPI_DOUT_ISO` | Pull-downs: `R45`, `R44`, `R57` (10 kOhm) |
| 35, 36, 38, 39 | `nPWDN`, `nRESET`, `START`, `nCS` | `nPWDN_ISO`, `nRESET_ISO`, `START_ISO`, `nCS_ISO` | Pull-downs: `R48`, `R47`, `R49`, `R46` (10 kOhm) |
| 47 | `nDRDY` | `nDRDY_ISO` | To `U6.10` (reverse channel F) |
| 37, 52 | `CLK`, `CLKSEL` | `CLK_2M048`, `CLKSEL` | External 2.048 MHz; `CLKSEL` pulled down via `R21` (10 kOhm) |
| 42, 44, 45, 46 | `GPIO1`-`GPIO4` | `GPIO1`-`GPIO4` | Unused; pulled down via `R22`-`R25` (10 kOhm to `DGND`) |
| 60, 61, 62, 63 | `BIASREF`, `BIASINV`, `BIASIN`, `BIASOUT` | `BIASREF`, `BIASINV`, `BIASIN`, `BIASOUT` | `TP4`/`C45`(DNP) on `BIASREF`; `R17`||`C20`||`C71`(DNP) on OUT-INV; `JP2` on OUT-IN |

---

## 3. Patient Front End, TVS, Bias, and Reference Nets

Each channel `n = 1..8` follows the exact chain:
- **P leg:** `J2.(2n-1)` -> `ELEC_nP` -> TVS pad -> `R(2n-1)` (5.11 kOhm 0.1%) -> `INnP` -> `C(28+2n-1)` (470 pF C0G to `AVSS`) and `C(20+n).1` (4.7 nF C0G to `INnN`) -> `U1.INnP`.
- **N leg:** `J2.(2n)` -> `ELEC_nN` -> TVS pad -> `R(2n)` (5.11 kOhm 0.1%) -> `INnN` -> `C(28+2n)` (470 pF C0G to `AVSS`) and `C(20+n).2` -> `U1.INnN`.
- **M8 note:** Default Rev 53 M8 populates only `J2` odd pins (`1, 3, 5, 7, 9, 11, 13, 15`), `J4.1` (`SRB1`), and `J3.1` (`BIAS`).

| TVS (`TPD4E1B06-DRL`) | Pin 1 (IO1) | Pin 2 (GND) | Pin 3 (IO2) | Pin 4 (IO3) | Pin 5 (NC) | Pin 6 (IO4) |
|---|---|---|---|---|---|---|
| `D1` | `ELEC_1P` | `AVSS` | `ELEC_1N` | `ELEC_2P` | Open | `ELEC_2N` |
| `D2` | `ELEC_3P` | `AVSS` | `ELEC_3N` | `ELEC_4P` | Open | `ELEC_4N` |
| `D3` | `ELEC_5P` | `AVSS` | `ELEC_5N` | `ELEC_6P` | Open | `ELEC_6N` |
| `D4` | `ELEC_7P` | `AVSS` | `ELEC_7N` | `ELEC_8P` | Open | `ELEC_8N` |
| `D5` | `BIAS_ELEC` | `AVSS` | `SRB1_ELEC` | `SRB2_ELEC` | Open | Open |

| Patient Aux Net | Pins | Function |
|---|---|---|
| `BIAS_ELEC` | `J3.1`, `D5.1`, `R18.2` | Driven bias output via `R18` (5.11 kOhm) from `BIASOUT`; `J3.2` open |
| `SRB1_ELEC` / `SRB1` | `J4.1`, `D5.3`, `R19.2` / `R19.1`, `U1.17`, `C72.1` (DNP) | Shared reference 1 (used in M8 and EEG) |
| `SRB2_ELEC` / `SRB2` | `J4.2`, `D5.4`, `R20.2` / `R20.1`, `U1.18`, `C73.1` (DNP) | Shared reference 2 (spare) |

**Derived AFE metrics (calculations, zero-Z source):**
- Johnson noise of `2 x 5.11 kOhm` over 500 Hz = `0.291 uV_RMS`; combined with band-limited ADS1299 noise (`0.440 uV_RMS`) = **`0.528 uV_RMS`** (+20% over ADC alone).
- ESD clamp residual at `V_CLAMP = 10.9 V` typ (1 A): `(10.9 - 5.0) / 5.11 kOhm = 1.15 mA` (8.7x below 10 mA abs-max).
- Filter corners: differential **3.16 kHz** (50.2 dB attenuation at `f_MOD = 1.024 MHz`), common-mode **66.3 kHz** (23.8 dB at `f_MOD`).

---

## 4. Digital Isolators (`U6`, `U7`) and Power/Protection ICs

| Pin | `U6` (`ISO6761FQDWRQ1`, 5F/1R) | `U7` (`ISO6762FQDWRQ1`, 4F/2R) |
|---|---|---|
| 1 (`VCC1`) / 8 (`GND1`) | `V3V3_HOST` / `GND_HOST` (`C58` 0.1 uF) | `V3V3_HOST` / `GND_HOST` (`C57` 0.1 uF) |
| 2 (`INA`) -> 15 (`OUTA`) | `SPI_SCLK` -> `SPI_SCLK_ISO` | `START` -> `START_ISO` |
| 3 (`INB`) -> 14 (`OUTB`) | `SPI_MOSI` -> `SPI_DIN_ISO` | `CLKSEL_H` -> `CLKSEL` |
| 4 (`INC`) -> 13 (`OUTC`) | `nCS` -> `nCS_ISO` | `GND_HOST` -> Open (spare) |
| 5 (`IND`) -> 12 (`OUTD`) | `nRESET` -> `nRESET_ISO` | `GND_HOST` -> Open (spare) |
| 6 / 11 (Ch E) | `nPWDN` (INE) -> `nPWDN_ISO` (OUTE) | `CLK_32K` (11 INE) -> `CLK_32K_H` (6 OUTE) |
| 7 / 10 (Ch F, reverse) | `nDRDY_ISO` (10 INF) -> `nDRDY` (7 OUTF) | `SPI_DOUT_ISO` (10 INF) -> `SPI_MISO` (7 OUTF) |
| 16 (`VCC2`) / 9 (`GND2`) | `DVDD_3V3` / `DGND` (`C60` 0.1 uF) | `DVDD_3V3` / `DGND` (`C59` 0.1 uF) |

| IC | Part | Pin Connections |
|---|---|---|
| `U2` | `IMB0105S12` (SIP-7) | `1(+Vin)=V_IN_F`, `2(-Vin)=GND_HOST`, `6(-Vout)=AVSS`, `7(+Vout)=V_ISO_IN` (pins 3-5 absent) |
| `U3` | `TPS7A4901` (AVDD) | `1(OUT)=AVDD_5V`, `2(FB)=U3_FB` (`R53` 324k/`R54` 100k/`C69` 10n), `3(NC)=Open`, `4(GND)=AVSS`, `5(EN)=V_ISO_IN`, `6(NR/SS)=U3_NRSS` (`C52` 10n), `7(DNC)=Open`, `8(IN)=V_ISO_IN`, `9(EP)=AVSS` |
| `U4` | `TPS7A4901` (DVDD) | `1(OUT)=DVDD_3V3`, `2(FB)=U4_FB` (`R55` 178k/`R56` 100k/`C70` 10n), `3(NC)=Open`, `4(GND)=AVSS`, `5(EN)=V_ISO_IN`, `6(NR/SS)=U4_NRSS` (`C53` 10n), `7(DNC)=Open`, `8(IN)=V_ISO_IN`, `9(EP)=AVSS` |
| `U5` | `SN74HC4040PW` | `2(Q5/Q_F)=CLK_32K`, `8(VSS)=DGND`, `10(CLK)=CLK_2M048`, `11(CLR)=DGND`, `16(VDD)=DVDD_3V3`; all other 11 outputs open |
| `U9` | `TLV70233` | `1(IN)=V_IN_F`, `2(GND)=GND_HOST`, `3(EN)=V_IN_F`, `4(NC)=Open`, `5(OUT)=V3V3_HOST` |
| `U10` | `TPS3808G30` | `1(nRESET)=PWR_GOOD` (`R51` 100k pull-up), `2(GND)=DGND`, `3(nMR)=DVDD_3V3`, `4(CT)=U10_CT` (`C54` 100p), `5(SENSE)=DVDD_3V3`, `6(VDD)=DVDD_3V3` |
| `U11` | `TPS259631DDAR` | `1(GND)=GND_HOST`, `2(dVdt)=U11_DVDT` (`C67` 10n), `3(EN/UVLO)=U11_EN` (`R60` 51k/`R61` 5.6k), `4(IN)=V_IN_D`, `5(OUT)=V_IN_F`, `6(nFLT)=Open`, `7(ILM)=U11_ILM` (`R63` 2k), `8(OVLO)=U11_OVLO` (`R61`/`R62` 15k), `9(PAD)=GND_HOST` |
| `Y1` | `SX3M2.048M20F30TNN` | `1(EN)=PWR_GOOD`, `2(GND)=DGND`, `3(OUT)=CLK_OSC` (`R50` 330 Ohm -> `CLK_2M048`), `4(VDD)=DVDD_3V3` (`C56` 10n) |

---

## 5. Host-Side IMU (`U8`, `ICM-42688-P`) and Header (`J1`)

| `U8` Pin | Name | Net | `J1` Pin | Net |
|---|---|---|---|---|
| 1 | `AP_SDO` | `SPI_MISO_IMU` (dedicated MISO) | 1 | `J1_3V3` (via open `JP3`) |
| 2, 3, 10, 11 | `RESV` | `GND_HOST` | 2, 15 | `GND_HOST` |
| 4 | `INT1` | `IMU_INT1` | 3, 4 | `SPI_SCLK`, `SPI_MOSI` |
| 5, 8 | `VDDIO`, `VDD` | `V3V3_HOST` (`C63` 10n; `C61` 0.1u + `C62` 2.2u) | 5, 6 | `SPI_MISO` (ADC), `nCS` (ADC) |
| 6, 7 | `GND`, `RESV` (mandatory GND) | `GND_HOST` | 7, 8, 9, 10 | `nDRDY`, `nRESET`, `nPWDN`, `START` |
| 9 | `CLKIN` | `IMU_CLKIN` (`CLK_32K_H` via `R52` 1k + `C51` 22p) | 11 | `CLKSEL_H` |
| 12 | `AP_CS` | `nCS_IMU` (`R65` 10k pull-up) | 12, 13 | `nCS_IMU`, `IMU_INT1` |
| 13, 14 | `AP_SCLK`, `AP_SDI` | `SPI_SCLK`, `SPI_MOSI` | 14 | `SPI_MISO_IMU` (IMU) |

---

## 6. Complete Designator & Net Sanity Summary

- **156 schematic components:** `C1`-`C74` (74 caps, 5 DNP: `C45`, `C71`-`C74`), `R1`-`R25` & `R44`-`R66` (48 resistors, 1 DNP: `R66`; `R26`-`R43` do not exist), `FB1`, `NB1` (2 zero-ohm links), `D1`-`D8` (5 TVS + 1 Schottky + 2 LEDs), `U1`-`U11` (11 ICs/modules), `Y1` (1 oscillator), `J1`-`J5` (5 connectors; `J6` does not exist), `JP2`, `JP3` (2 jumpers; `JP1` does not exist), `TP4` (1 test pad), `H1`-`H4` (4 unplated M3 holes). Board-only: `FID1`-`FID3`.
- **100 connected nets:** 12 power/ground rails, 16 `ELEC_*`, 16 `IN*`, 9 bias/SRB/reference/VCAP (`BIAS_ELEC`, `BIASOUT`, `BIASINV`, `BIASIN`, `BIASREF`, `SRB1_ELEC`, `SRB1`, `SRB2_ELEC`, `SRB2`, `VREFP`, `VCAP1`-`VCAP4` = 14 nets), 6 clock/supervisor (`CLK_OSC`, `CLK_2M048`, `CLK_32K`, `CLK_32K_H`, `IMU_CLKIN`, `PWR_GOOD`, `U10_CT`, `CLKSEL`, `CLKSEL_H`), 18 SPI/control/GPIO (`SPI_SCLK`, `SPI_MOSI`, `SPI_MISO`, `SPI_MISO_IMU`, `nCS`, `nDRDY`, `nRESET`, `nPWDN`, `START`, `nCS_IMU`, `IMU_INT1`, `SPI_SCLK_ISO`, `SPI_DIN_ISO`, `SPI_DOUT_ISO`, `nCS_ISO`, `nDRDY_ISO`, `nRESET_ISO`, `nPWDN_ISO`, `START_ISO`, `GPIO1`-`GPIO4`), and 10 local passive nodes (`U3_FB`, `U3_NRSS`, `U4_FB`, `U4_NRSS`, `U11_EN`, `U11_OVLO`, `U11_ILM`, `U11_DVDT`, `Net-(D7-A)`, `Net-(D8-A)`).
- **29 intentional no-connects:** `U1` (27, 29, 64), `U3` (3, 7), `U4` (3, 7), `U5` (1, 3, 4, 5, 6, 7, 9, 12, 13, 14, 15), `U7` (12, 13), `U9` (4), `U11` (6), `D1`-`D4` (5 each), `D5` (5, 6), `J3` (2).
