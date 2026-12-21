# CONVEY Isolation, Power, and Protection Part Selection

> **Design authority:** All pinouts and electrical limits below are read directly from the manufacturer datasheets indexed in [`DATASHEETS.md`](DATASHEETS.md) and match [`hardware/kicad/CONVEY.net`](../kicad/CONVEY.net).

---

## Summary of Critical Parts

| Block | Designators | Selected Part | Key Spec / Role |
|---|---|---|---|
| Digital isolators | `U6`, `U7` | `ISO6761FQDWRQ1` + `ISO6762FQDWRQ1` | 9F/3R (covers 7F/3R), 5 kV_RMS, 2 MOPP @ 250 V_RMS, >8 mm DW-16, fail-safe low (`F`) |
| Electrode ESD | `D1`-`D5` | `TPD4E1B06-DRL` (x5, 20 ch for 19 lines) | 0.95 pF max, 0.5 nA max @ 2.5 V, +/-12 kV contact / +/-15 kV air |
| Isolated LDOs | `U3`, `U4` | `TPS7A4901-DGN` (x2) | 3-36 V in, 150 mA, 15.4 uV_RMS noise, 72 dB PSRR @ 120 Hz |
| Isolated DC-DC | `U2` | XP Power `IMB0105S12` (SIP-7) | 5 V -> 12 V (1 W, 84 mA), 4 kVAC reinforced, 2 MOPP @ 300 V_RMS |
| Input protection | `D6`, `U11` | `B5819W` (SOD-123) + `TPS259631DDAR` | Reverse polarity + eFuse (0.46 A limit, 4.17 V UVLO, 5.73 V OVLO) |
| CLKIN edge filter | `R52`, `C51` | 1 kOhm + 22 pF C0G at `U8.9` | Slows isolator <=3.2 ns edge to ~48 ns for IMU `tRiseRTC >= 5 ns` |

---

## 1. Digital Isolators (`U6`, `U7`: `ISO6761FQDWRQ1` + `ISO6762FQDWRQ1`)

- **Barrier channel budget:** 7 forward (`SPI_SCLK`, `SPI_MOSI`, `nCS`, `nRESET`, `nPWDN`, `START`, `CLKSEL`) + 3 reverse (`SPI_DOUT`, `nDRDY`, `CLK_32K`). Combining `ISO6761-Q1` (5F/1R) and `ISO6762-Q1` (4F/2R) gives 9F/3R with 2 spare forward inputs tied to `GND_HOST`.
- **Update (2026-12-21):** Replaced out-of-stock `ISO7761FDWR` / `ISO7762FDWR` with pin-for-pin drop-in AEC-Q100 `ISO6761FQDWRQ1` / `ISO6762FQDWRQ1` (TI `SLLSFK2C` Rev C; identical DW-16 body, pinout, and land pattern).
- **Verified ratings (`SLLSFK2C` Rev C, 3.3 V):** 5,000 V_RMS UL 1577, reinforced per VDE 0884-17, 2 MOPP at 250 V_RMS (CSA IEC 60601-1), >8 mm creepage/clearance (never substitute narrow DBQ-16 3 kV / 3.7 mm packages). Timing: `t_PD` 11 ns typ / 18 ns max (0.058% of 31.25 us 32 kHz period), PWD 7 ns max (0.022% duty shift), skew 6 ns max.
- **Why `F` suffix is mandatory:** Outputs default **LOW** on supply loss (`t_DO <= 0.3 us`), satisfying ADS1299 section 11.1 in silicon alongside `R44`-`R49` (10 kOhm isolated-side pull-downs). Scope the 1.05-2.25 V ramp window at bring-up Step 1 (`SLLSFK2C` Table 8-2 note 2).

---

## 2. Electrode TVS Arrays (`D1`-`D5`: `TPD4E1B06-DRL`)

- **Why this part (TI `SLVSBQ8E` Rev E):** Characterized directly at CONVEY's mid-rail common mode (`V_BIAS = 2.5 V`): capacitance <=0.95 pF (0.20% of the 470 pF common-mode cap, so TVS mismatch cannot degrade CMRR) and leakage <=0.5 nA (2.6 uV across 5.11 kOhm).
- **Protection margin:** `V_RWM = +/-5.5 V`, `V_BR >= 7 V`, `V_CLAMP = 10.9 V` typ at 1 A (8/20 us). Residual overdrive across 5.11 kOhm is `(10.9 - 5.0) / 5.11 k = 1.15 mA` (8.7x below ADS1299's 10 mA abs-max).
- **Package pinout trap:** Order **`DRL` (`SOT-563`)** only (`IO1=1, GND=2, IO2=3, IO3=4, NC=5, IO4=6`). The `DCK` (`SC70-6`) package has a completely different pinout (`GND=3`).

---

## 3. Isolated LDOs (`U3`, `U4`: `TPS7A4901-DGN`)

- **Why this part (TI `SBVS121E` Rev E):** 3-36 V input, 150 mA, 260 mV dropout @ 100 mA (600 mV max @ 150 mA), 15.4 uV_RMS noise at `V_REF` (21.15 uV_RMS at 5 V with `C_NR/SS = C_FF = 10 nF`), 72 dB PSRR @ 120 Hz.
- **Feedback dividers (`V_FB = 1.185 V`, 11.85 uA > 5 uA floor):** `U3` (`R53`/`R54` = 324k 1% / 100k 0.1%) -> **5.024 V**; `U4` (`R55`/`R56` = 178k 1% / 100k 1%) -> **3.294 V**.
- **Critical pin & capacitor rules:**
  - **Pin 7 (`DNC`) must stay unconnected** (never ground it; pin 3 `NC` is distinct). Pin 9 (PowerPAD) connects to `AVSS` with thermal vias.
  - `C52`/`C53` = 10 nF on `NR/SS` (`t_SS = 14 ms`); `C69`/`C70` = 10 nF feed-forward across `R53`/`R55` (confirm stability at bring-up Step 1).
  - `C64`/`C65` = 22 uF / 25 V X5R 0805 so effective capacitance stays >2.2 uF under 12 V DC bias (~3.0 uF worst-case at 12.6 V).

---

## 4. Isolated DC-DC Converter (`U2`: XP Power `IMB0105S12`)

- **Why 12 V output:** `TPS7A4901` needs `>=1.0 V` headroom above dropout (`V_ISO_IN >= 5.0 + 0.6 + 1.0 = 6.6 V`), ruling out 5 V-to-5 V modules. `IMB0105S12` (1 W, 5 V in [4.5-5.5 V], 12 V / 84 mA out, unregulated) delivers 4,000 VAC reinforced isolation (2 MOPP @ 300 V_RMS, 20 pF typ isolation capacitance, <=2 uA patient leakage, SIP-7 pins 1, 2, 6, 7 only).
- **Load budget on `V_ISO_IN` (~24-32 mA = 28-38% of 84 mA rating):** ADS1299 `AVDD` 7.14 mA + `DVDD` 1.00 mA + `Y1` <=10 mA + `U6`/`U7` side 2 ~5-10 mA + `D8` LED ~1-2 mA + dividers/logic <2 mA.
- **Light-load trap:** Specified from 10% load (8.4 mA) up -> worst-case `12 V +/- 14.5%` = **10.3-13.7 V**. Below 10% load (when `U1` is in power-down), output voltage is unspecified and 12-28 kHz burst mode can occur. All `V_ISO_IN` caps are rated 25 V (`C48` + `C64` + `C65` = 54 uF <= 220 uF max load), and unfitted `R66` (2.4 kOhm 1206, 5 mA / 60 mW) is ready if Step 0c shows >14 V or bursting.
- **EMC posture:** Research harness, no EMC claim (`C66` is 22 uF 0805 rather than the 47 uF / surge-EFT filter in XP's EMC note).
- **Rejected candidates:** Murata `MEV1S0509SC` (3 kV basic), RECOM `REM1-0512S` (pin-compatible 2 MOPP, out of distributor stock Dec 2026).

---

## 5. Isolator-to-IMU Clock Edge Filter (`R52`, `C51`)

- **Mismatch:** `ISO6762FQDWRQ1` drives `CLK_32K_H` with `t_r / t_f <= 3.2 ns` (`SLLSFK2C` section 6.18), violating `ICM-42688-P`'s minimum RTC clock rise time **`tRiseRTC >= 5 ns`** (`DS-000347` v1.6 section 3.7, window 5-500 ns).
- **Fix:** **`R52` (1 kOhm) + `C51` (22 pF C0G)** placed at `U8.9` (`C51` 1.1 mm from pin 9). Time constant `tau = 22 ns` -> 10-90% rise time **~48 ns** (~10x margin from both 5 ns and 500 ns limits; 0.3% duty error on 15.625 us half-period).
