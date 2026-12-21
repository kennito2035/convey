# CONVEY Rev 53 Bench Bring-Up Plan

> **Hold all human connections:** Nothing below has run on physical hardware yet. Run Steps 0 to 10 strictly on isolated, disconnected bench fixtures until independent electrical safety review and commissioning pass. Default firmware profile: `CONVEY-ACQ-3.0.0-M8` (4 kSPS, gain 12, `MISC1 = 0x20`, active lead-off disabled).

Run every step in order; later steps assume earlier ones passed. Board coordinates `(x, y)` match [`hardware/kicad/CONVEY.kicad_pcb`](../kicad/CONVEY.kicad_pcb). Five unfitted footprints (`C71`-`C74`, `R66`) exist specifically for bench tuning.

---

## Step 0: Isolation Barrier and Mechanical Safety (Unpowered)

Measure with a >=10 MOhm DMM before applying power or connecting any adaptor.

| Check | Expected | Fail Action |
|---|---|---|
| `GND_HOST` <-> `AVSS` | **> 10 MOhm (open)** | **STOP.** Barrier shorted; do not power. |
| `GND_HOST` <-> `DGND` | **> 10 MOhm (open)** | **STOP.** |
| `V3V3_HOST` <-> `DVDD_3V3` | **> 10 MOhm (open)** | **STOP.** |
| `AVSS` <-> `DGND` | **< 1 Ohm** | Star bond `NB1` missing/open. |
| `J1.1` <-> `V3V3_HOST` (across `JP3`) | **Open** | `JP3` bridged; open unless host lacks its own 3.3 V. |
| `JP2` (`BIASOUT`-`BIASIN`) | Shunt **removed** | Normal acquisition never uses `BIASIN`. |
| `H1`-`H4` mounting hardware | **Nylon only** (at least `H3`/`H4`) | Metal hardware bridging host/patient holes leaves ~1 mm creepage. |

---

## Step 0b: Input Protection Chain (`J5`, `D6`, `U11`)

First check **unpowered** (DMM diode/continuity), then power with a **5.0 V bench supply limited to 300 mA** (idle estimate 80-150 mA). Keep source at 5.0 V (`U2` minimum input is 4.5 V after `D6` drop). Never hot-plug a 12 V adaptor (`U11` abs-max 21 V, no TVS on `V_IN_D`).

| Check | Expected | Fail Action |
|---|---|---|
| Physical non-mating on `J5` | Genuine JST `ZHR-2` plug cannot seat on `J5` (JST PH 2.0 mm) | Do not proceed if a patient plug can mate with power. |
| `J5` polarity (`5V` pin 1 upper toward `H1`, `GND` pin 2 lower) | Confirmed on power cable | Reversed lead leaves board dark (`D6` blocks). |
| `J5.1` <-> `V_IN` | < 1 Ohm | Check `J5` solder joint. |
| `D6` diode test: red on `V_IN` (pin 2 `A`), black on `V_IN_D` (pin 1 `K`) | **0.2-0.4 V** forward; **OL** reversed | `D6` reversed or dead (cathode band must face `U11`). |
| `V_IN_D` <-> `V_IN_F` (unpowered) / `V_IN_F` <-> `GND_HOST` | Open / Not shorted | Check `U11` pins 4/5 or rail short before power. |
| Sweep `0 -> 5 V` rising | `V_IN_F` / red `D7` turns on at `V_IN_D` ~**4.17 V** | Check `R60`-`R62` and `R63` (open `R63` shuts `U11` off). |
| Sweep `5 -> 6.5 V` rising -> falling | Cut-off at `V_IN_D` **5.58-5.83 V**; returns below **~5.25 V** | **STOP** if no cut-off by 6.0 V; check `R62`. |
| Short `V_IN_F` to `GND_HOST` ~1 s (**0.8 A supply limit for this row only**, then restore 300 mA) | Supply stays CV (< 0.8 A); `U11` limits at <=**0.46 A** (fold-back or 95 ms thermal pulsing) | Supply hits 0.8 A CC: check `R63` (2 kOhm) for short. |

---

## Step 0c: Isolated DC-DC (`U2`) Start-Up and Light-Load Regulation

**Scope ground rule:** Never clip one scope ground to `GND_HOST` and another to `AVSS` at the same time (shorts the barrier through the scope).

| # | Action | Expected | Fail / Tuning Action |
|---|---|---|---|
| 1 | Scope `V_IN_F` at `C66.1` `(110.35, 58.45)` during power-up | Rises cleanly and stays up (one brief current-limited ramp into 32 uF + 54 uF is PASS) | Repeating 95 ms collapse/restart: switch off and log waveform. |
| 2 | Hold `nPWDN` low (`J1.9` to `J1.2`); measure `V_ISO_IN` across `C48` `(109.9/112.9, 70.5)` (DMM + 20 MHz BW scope) | ~**12 V**, steady ~60 kHz ripple (<=75 mV_pp spec at >=10% load) | Above **14 V** or 12-28 kHz burst packets: go to #3. |
| 3 | Only if #2 failed: fit `R66` = **2.4 kOhm 1206 >=0.25 W** at `(111.4, 72.95)` (5 mA / 60 mW dummy load), repeat #2 | ~12 V, steady ripple | Log both readings if still high/bursting. |
| 4 | Re-measure `V_ISO_IN` after Step 1 with ADS1299 active | ~12 V, steady ripple | Log readings. (`C48`/`C64`/`C65` rated 25 V; `U3`/`U4` 36 V.) |

---

## Step 1: Power Rails, Sequencing, and Isolator Ramp

Hold `nPWDN` and `nRESET` low at power-up, release `nPWDN`, wait **>=4 s** (`ads::POWERUP_WAIT_MS`, allowing `VCAP1` 100 uF to charge through ~9.8 kOhm past 1.1 V, plus `t_POR = 128.0 ms`), then pulse `nRESET` (>=0.98 us) and wait >=8.8 us before SPI commands.

| Measurement | Expected | Pass Criterion |
|---|---|---|
| `AVDD_5V` / `DVDD_3V3` / `AVDD1_5V` | 5.02 V / 3.29 V / = `AVDD_5V` | 4.75-5.25 V / 1.8-3.6 V / within 50 mV of `AVDD_5V` |
| `V(VCAP1)` rise after `nPWDN` release | Order of ~1 s | **Must exceed 1.1 V before `nRESET` pulse**; update firmware wait to >=1.5x measured time |
| `VCAP2`, `VCAP3`, `VCAP4` DC (`C16`, `C17`, `C19`) | Intermediate DC voltages | Record values; near 0 V or `AVDD` indicates fault |
| `U3`/`U4` load-step stability (`START`/`RDATAC` toggle) | AC-coupled, clean | No sustained oscillation (if ringing, test removing `C69`/`C70` 10 nF feed-forward) |
| `ISO676x-Q1` ramp (`nPWDN_ISO`, `nRESET_ISO`) | Scope during `DVDD_3V3` 1.05-2.25 V ramp (`SLLSFK2C` Table 8-2 note 2) | Clean LOW once `DVDD_3V3 > 2.25 V`, before `U10` enables `Y1` at 2.79 V |

---

## Steps 2 & 2b: ADS1299 Identity and `C15` Piezoelectric Check

1. **Step 2 (SPI ID):** Send `SDATAC`, then `RREG 0x00`. **PASS:** `(ID & 0x1F) == 0x1E` (mask bits 7:5 `REV_ID`). `0x1D`/`0x1C` = 6/4-ch die; `0x00`/`0xFF` = dead SPI.
2. **Step 2b (`C15` microphonics confirmation):** Internal ref on (`CONFIG3 = 0xE0`), gain 12, 4 kSPS, inputs shorted (`CHnSET = 0x51`).
   - Record 30 s still (baseline matching Step 4).
   - Tap PCB firmly ~10 times near `C15` (pad 1 `+` = `VCAP1`) and flex gently: **PASS** = no time-locked spikes or baseline steps.
   - Mount on an **isolated mechanical vibration fixture** (no human mounting) for 30 s: **PASS** = zero motion-correlated artifact. If failing with polymer tantalum `C15` fitted, inspect `C16`/`C17`/`C19` and cable microphonics.

---

## Steps 3 to 6: Reference, Clock, Noise Floor, Test Signal, and Monitors

| Step | Register / Setup | Measurement | Pass Criterion |
|---|---|---|---|
| **3 (Ref & Clock)** | `WREG CONFIG3 0xE0`, wait 150 ms | `VREFP` across `C13` (cold & after 30 min warm) | **4.455-4.545 V** (+/-1% around 4.5 V); log drift (~35 ppm/C) |
| **3 (Clock)** | Scope `U1.37` (short ground spring), `U5.2`, `U1.52`, `nDRDY` | `CLK_2M048` = 2.048 MHz +/-100 ppm; `V_OH >= 0.8*DVDD` (>=2.64 V), `V_OL <= 0.2*DVDD` (<=0.66 V), no overshoot past `DVDD + 0.1 V` / `-0.1 V`; `U5.2` (`Q_F`) = **32.000 kHz** (not `U5.7` 512 kHz); `U1.52` = 0 V; `nDRDY` = **4000 +/- 1 Hz** | All pass. If `U1.37` rings, fit `C74` at `(133.4, 73.3)` (2.2-22 pF C0G, smallest first) and re-check levels. |
| **4 (Noise floor)** | `CONFIG1=0x92`, `CONFIG2=0xC0`, `CONFIG3=0xE0`, `CHnSET=0x51`, >=10 s (`s` cmd) | Input-referred RMS per channel (datasheet 0.65 uV_RMS / 14.5 codes, 4.53 uV_PP) | **<=1.0 uV_RMS** (1.0-2.0 investigate; >2.0 FAIL). Repeat with IMU SPI streaming active and log any noise rise. |
| **5 (Test signal)** | `CONFIG2=0xD0`, `CHnSET=0x55` (`t` cmd) | Square wave: `+/-1.875 mV` = **+/-41,943 codes**, **0.977 Hz** (`f_CLK/2^21`; time against stopwatch, not sample count) | Amplitude +/-20% (33,554-50,332), freq +/-2%, channel spread <5% (`CAL_AMP=1` `0xD4` doubles to +/-83,886). |
| **6 (Supply/Temp)** | **Gain 1** (`CHnSET=0x03` supply, `0x04` temp) | Ch 1,2,5-8: `(AVDD+AVSS)/2` (~2.512 V / 4,683,080); Ch 3,4: `DVDD/4` (~0.824 V / 1,535,255); Temp: `145.3 mV` @ 25 C (`T = (V_uV - 145300)/490 + 25`) | Supply within **+/-2%** of Step 1 DMM; temp within **+/-5 C** of ambient. |

---

## Steps 7, 8, and 8B: Fixture Lead-Off, Full Path, and Bias Loop Tuning

- **Step 7 (Optional fixture lead-off check; disabled in default M8):** On an isolated dummy-load fixture only, set `LOFF=0x04` (24 nA DC; never 6/24 uA), `CONFIG4=0x02`, `LOFF_SENSP=0xFF` (`LOFF_SENSN=0xFF` for B8 only, `0x00` for M8), `CHnSET=0x50`. Confirm open leads set bits, connected loads clear bits, and lifting one lead flags only that channel. Note `BIAS_STAT` is valid only at power-up while `PD_BIAS = 0`.
- **Step 8 (Full path on isolated fixture; human use on hold):** Set `CONFIG3=0xEC`, `MISC1=0x20` (M8; `0x00` for B8), `BIAS_SENSP=0xFF`, `BIAS_SENSN=0x00` (M8 P-only hypothesis; `0xFF` for B8), `CHnSET=0x50`.
  - Verify DC offset < +/-150 mV (host rejects > +/-225 mV), mains 50/60 Hz drops visibly when toggling `PD_BIAS`, calibrated stimulus amplitude/polarity match gain 12, and `BIASOUT` (`R17`/`C20`) shows **zero oscillation** on step disturbance.
  - **Mandatory bias fault cutoff check:** Lift one fixture lead to pin a channel >=99% FS for 250 ms; firmware must switch `PD_BIAS = 0` and latch the lock in NVS.
  - Probe `TP4` `(117.8, 84.2)` to `AVSS` and record `BIASREF`.
  - **`C72`/`C73` (`SRB1`/`SRB2`):** Run baseline M8 with `C72` `(105.0, 91.7)` unfitted, then run a controlled comparison with `C72 = 470 pF C0G 0402` and log the decision.
- **Step 8B (Bias-loop tuning `C71`):** Measure real electrode + harness impedance (10-100 Hz) and lead capacitance first. As built (`R17 = 1 MOhm || C20 = 1 nF`), pole = **159.2 Hz**. If `BIASOUT` rings on real harness loads, add `C71` at `(118.3, 86.5)` (1.0 / 2.2 / 3.3 nF C0G -> 79.6 / 49.7 / 37.0 Hz; smallest value that stops ringing wins). Keep `C71` empty if stable and mains rejection/settling pass.

---

## Steps 9 and 10: IMU Synchronization and Acquisition Freeze

| Step 9 Check | Expected / Pass Criterion |
|---|---|
| `nCS_IMU` idle (host pin input) | **3.3 V** via `R65` (10 kOhm) |
| `WHO_AM_I` / `U8.9` `CLKIN` | `0x47` / **32.000 kHz** on scope after `R52`/`C51` |
| `RTC_MODE` (Bank 0 `0x4D` bit 2) & `PIN9_FUNCTION` (Bank 1 `0x7B` bits 2:1) | `1` and `10` (CLKIN) |
| **FIFO timestamp interval @ 1 kHz ODR** | `TMST_RES = 0`: toggles **976/977 us** (**937/938 means CLKIN failed and IMU fell back to internal RC**). `TMST_RES = 1` (preferred): **exact 32 counts/sample**. |
| 10-min drift & serial `k` command | Ratio constant <100 ppm; `k` prints `# IMURANGE gyro_dps=500 accel_g=4` and **`# IMUCLK locked`** |

**Step 10 (Freeze):** Once Steps 0-9 pass, confirm `VERSION` reports `CONVEY-ACQ-3.0.0-M8` (or `B8`), log full register dumps and `C71`-`C74`/`R66` final fit state, photograph the fixture, and freeze all `major`-class parameters in [`08_acquisition_contract.md`](08_acquisition_contract.md).

---

## Required Bench Instruments

- DMM with >=10 MOhm input impedance; oscilloscope (>=10 MHz, 20 MHz BW limit); current-limited 5 V bench supply (300 mA normal, 0.8 A for Step 0b short test).
- Battery-powered host (ESP32-S3) for Step 8 onward; isolated calibrated signal fixture; genuine JST `ZHR-2` plug (Step 0b check); nylon mounting hardware for `H1`-`H4`.
- Tuning kit: 0402 C0G caps (1, 2.2, 3.3 nF for `C71`; 470 pF for `C72`/`C73`; 2.2, 4.7, 10, 22 pF for `C74`) and 2.4 kOhm 1206 >=0.25 W resistor (`R66`).
