# CONVEY Hardware-to-Software Acquisition Contract

> **Rev 53 M8 default:** `CONVEY-ACQ-3.0.0-M8` (8 referential inputs on `J2` odd pins vs shared `J4.1 SRB1`, separate `J3.1 BIAS`, 4 kSPS, gain 12, 1 kHz IMU polled every 4th DRDY edge, active lead-off disabled). Separate fixture build: `CONVEY-ACQ-3.0.0-B8` (`-DCONVEY_BIPOLAR_FIXTURE`). Keep all human connections on hold until independent electrical safety review.

---

## 1. Sample Rate, Gain, and Noise Floor

**Chosen rate:** `f_DR = 4000 SPS` (`CONFIG1 = 0x92`, `f_CLK = 2.048 MHz`, `f_MOD = 1.024 MHz`, Nyquist 2000 Hz, ADS1299 sinc3 -3 dB corner **1048 Hz**). Lower rates fail the 20-500 Hz sEMG passband because of the sinc3 roll-off (1 kSPS is -3 dB at 262 Hz; 2 kSPS is -3 dB at 524 Hz).

Full-scale range `= +/-VREF / gain` (`VREF = 4.5 V`), `LSB = (2 * VREF / gain) / 2^24`:

| Gain | `CHnSET[6:4]` | Full Scale | Span | LSB (nV) | Input Noise @ 4 kSPS (typ) |
|---|---|---|---|---|---|
| 1 | `000` | +/-4.500 V | 9.000 V | 536.44 | 4.33 uV_RMS |
| 2 | `001` | +/-2.250 V | 4.500 V | 268.22 | 2.28 uV_RMS |
| 4 | `010` | +/-1.125 V | 2.250 V | 134.11 | 1.24 uV_RMS |
| 6 | `011` | +/-750.0 mV | 1.500 V | 89.41 | 0.93 uV_RMS |
| 8 | `100` | +/-562.5 mV | 1.125 V | 67.06 | 0.79 uV_RMS |
| **12 (sEMG default)** | **`101`** | **+/-375.0 mV** | **750.0 mV** | **44.70** | **0.65 uV_RMS** |
| 24 (EEG preset) | `110` | +/-187.5 mV | 375.0 mV | 22.35 | 0.56 uV_RMS |

**Estimated 20-500 Hz noise floor (gain 12, zero-Z source):**
- Band-limited ADC noise (white-noise assumption): `0.65 * sqrt(480 / 1048) = 0.440 uV_RMS`.
- Series resistors (`2 x 5.11 kOhm`, 300 K, 500 Hz): `0.291 uV_RMS`.
- **Total estimated floor:** `sqrt(0.440^2 + 0.291^2) = 0.528 uV_RMS` (yields 25.5 / 39.5 / 59.5 dB SNR for provisional 10 / 50 / 500 uV facial sEMG amplitudes; verify real amplitudes at bring-up).

---

## 2. DC Headroom, Frame Format, and Status Checks

- **DC-coupling headroom gate (host-enforced):** Because the front end is DC-coupled, electrode half-cell offset consumes full-scale headroom (+/-375 mV at gain 12). Host software must reject windows whose DC level exceeds **+/-60% of full scale** (`|code| > 5,033,165`).
- **Raw ADS1299 SPI frame (27 bytes):** 3-byte status (`1100` + `LOFF_STATP[7:0]` + `LOFF_STATN[7:0]` + `GPIOD[4:1]`, which reads `0000`) followed by 8 x 3-byte signed big-endian 24-bit channels. Powered-down channels still occupy 3 bytes (output 0).
- **USB binary wire packet (46 bytes, `'b'` mode):** `0xA5 0x5A` sync + `seq16` (accepted DRDY edge index) + `ads[27]` + `imu[14]` (populated every 4th accepted DRDY edge at 1 kHz ODR; zeros otherwise) + `CRC-8/MAXIM`.
- **Timing:** `t_DR = 250.0 us`. Sample instants are governed by the ADS1299 2.048 MHz clock, not host read latency. SPI read of 216 bits takes 108 us at 2 MHz (43.2% duty, reference firmware) or 54 us at 4 MHz (21.6% duty; max `SCLK` 20 MHz).
- **Mandatory host integrity checks:**
  - `seq16` gap -> dropped frame; reject any window spanning the gap.
  - `CONFIG3.BIAS_STAT` (at power-up) or suspected shared `SRB1` fault -> reject across all channels.
  - `LOFF_STATP/N` -> **inactive in default M8** (`LOFF = 0x00`, `LOFF_SENSP/N = 0x00`); zero status bits do NOT prove electrode contact or `SRB1` integrity. Microamp lead-off currents (6 uA / 24 uA) are forbidden by firmware guard.

---

## 3. Transport Bandwidth

| Link | Capacity | Raw 27 B (108 kB/s) / Wire 46 B (184 kB/s) | Verdict |
|---|---|---|---|
| Native USB CDC (FS) | 12 Mbit/s raw | 864 kbit/s (7.2%) / **1.47 Mbit/s (12.3%)** | **Required** for 4 kSPS binary streaming |
| UART 921600 8N1 | ~92.2 kB/s | 184.0 kB/s | Insufficient for 4 kSPS binary or CSV |
| BLE 5.0 (2M PHY) | ~0.2-1.4 Mbit/s sustained | 1.47 Mbit/s | **Not viable** for raw 4 kSPS streaming |
| Wi-Fi (ESP32-S3) | High | Trivial | Viable with power/latency cost |

Raw wearable streaming over BLE does not close at 4 kSPS; use wired USB during collection or on-device feature extraction/classification later.

---

## 4. Acquisition Versioning and Corpus Compatibility

Format: `CONVEY-ACQ-<major>.<minor>.<patch>-<profile>` (stamped in every recording header via `VERSION`). Never pool recordings across differing **major** versions or across `M8` and `B8`.

| Change | Impact | Version Bump |
|---|---|---|
| Harness geometry, electrode sites/material/gel, IED, AC/DC coupling, BIAS/SRB site, input RC network, power domain (battery vs mains adaptor) | **Corpus invalid** (not recoverable) | **Major** |
| PGA gain, sample rate (if new sinc BW >= old), lead-off thresholds, IMU range/ODR (+/-500 dps = 65.5 LSB/dps, +/-4 g = 8192 LSB/g, 1 kHz ODR) | Recoverable by rescaling/resampling (if unclipped) | **Minor** |
| Host MCU, OS, recording UI, non-signal firmware refactor | No signal-chain effect | **Patch** |

---

## 5. Channel-to-Anatomy Map

- **Active default (`CONVEY-MAP-2.0-M8`, `CONVEY-ACQ-3.0.0-M8`):** 8 unilateral (right) + midline referential sites on `J2` odd pins `1, 3, 5, 7, 9, 11, 13, 15` against shared `J4.1 SRB1` + separate driven `J3.1 BIAS` (10 contacts total; leave `J2` even pins unpopulated). Registers: `MISC1 = 0x20`, `BIAS_SENSP = 0xFF`, `BIAS_SENSN = 0x00` (bench hypothesis), `LOFF = 0x00`.
- **Fixture comparator (`CONVEY-MAP-1.0`, `CONVEY-ACQ-3.0.0-B8`):** 8 local P-N bipolar pairs on `J2` pins 1-16 + `J3.1 BIAS` (`MISC1 = 0x00`, `BIAS_SENSP/N = 0xFF/0xFF`, `J4` disconnected). One ADS1299 yields 8 simultaneous differences; never treat P/N pins as 16 independent sites.

| Ch | Site Landmark | Side | B8 Fixture IED | Speech / AlterEgo Role |
|---|---|---|---|---|
| 1 | Masseter | R | 20 mm | Jaw closure, stop consonants, speech gating |
| 2 | Zygomaticus major | R | 20 mm | Lip-corner retraction (/i e/, /s sh/) |
| 3 | Levator anguli oris | R | 15 mm | Lip-corner elevation (AlterEgo) |
| 4 | Depressor anguli oris | R | 15 mm | Lip-corner depression (open vowels, labials) |
| 5 | Mentalis | Midline | 20 mm | Bilabials, labiodentals (AlterEgo rank 1) |
| 6 | Anterior belly of digastric | Midline | 20 mm | Jaw opening, tongue depression (AlterEgo rank 4) |
| 7 | Inner laryngeal | R | 20 mm | Subvocal / laryngeal cues (AlterEgo rank 2) |
| 8 | Outer laryngeal / hyoid | R | 20 mm | Subvocal / hyoid cues (AlterEgo rank 3) |

---

## 6. Full Signal Filter Chain

| Stage | Element | Corner / Spec (Zero-Z Source) |
|---|---|---|
| 1 | Electrode-skin interface | Unmodelled; series impedance lowers stage 4 (10 / 20 / 50 kOhm per pad -> ~1.07 kHz / 640 Hz / 290 Hz) |
| 2 | `D1`-`D5` TVS shunt capacitance | <=0.95 pF (negligible in band) |
| 3 | Common-mode RC (5.11 kOhm, 470 pF to `AVSS`) | 66.3 kHz (`tau = 2.40 us`) |
| 4 | Differential RC (10.22 kOhm, 4.7 nF + 235 pF) | **3.16 kHz** (`tau = 50.4 us`; -0.11 dB and 9.0 deg phase at 500 Hz) |
| 5 | ADS1299 PGA (gain 12) | 55 kHz |
| 6 | Delta-sigma modulator | 2nd-order noise shaping, `f_MOD = 1.024 MHz` |
| 7 | On-chip sinc3 decimation filter | **-3 dB at 1048 Hz** (combined chain -3 dB ~978 Hz) |
| 8 | Host software bandpass | Chosen by downstream ML pipeline |

---

## 7. Compute Envelope and Mandatory Split-MISO Rule

- **Deployment tiers:** Tier 1 (local RTX-class laptop GPU for training/eval), Tier 2 (SBC such as Pi 5 / Jetson for untethered inference), Tier 3 (MCU such as ESP32-S3 / Teensy 4.1 / STM32H7 for compact int8 classification only).
- **Windowing RAM:** 200 ms at 4 kSPS = 800 samples; 8 ch x 800 x 4 B = 25.0 kB (50.0 kB double-buffered = 9.8% of ESP32-S3 512 kB SRAM). Sample rate does not bind MCU RAM.
- **Latency target:** <=300 ms end-to-end (<=50 ms acquisition, <=200 ms inference, <=50 ms output).
- **Scale boundary:** Tier 3 flash (~6 MB usable) fits compact int8 classifiers (~2 MB), never multi-billion-parameter LLMs (3B 4-bit = 1.5 GB = 250x over budget). Keep generative language stages on Tier 1/2.
- **Binding host hardware rule (Split MISO):** `U7` (`ISO6762FQDWRQ1`) has no tri-state output enable and drives `SPI_MISO` continuously. Sharing MISO with `U8` (`ICM-42688-P`) causes push-pull bus contention. `J1` therefore provides **`SPI_MISO` (`J1.5`, ADC)** and **`SPI_MISO_IMU` (`J1.14`, IMU)** separately while sharing `SPI_SCLK` and `SPI_MOSI`. The host must use two SPI peripherals, an external 2:1 MISO mux, or software SPI for the IMU (never bit-bang the 4 kSPS ADC).
