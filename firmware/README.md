> **Safety hold (Rev 53 M8):** Compiles and passes **27/27 host simulator scenarios per profile**, but **has not run on physical hardware yet**. Use on **isolated bench fixtures only** until independent electrical safety review passes. See [acquisition contract](../hardware/docs/08_acquisition_contract.md).

# CONVEY Reference Host Firmware (ESP32-S3)

CONVEY has no onboard MCU. This Arduino-ESP32 (core 3.3.x) reference sketch drives the board over `J1` (1x15 header) using an **ESP32-S3**, which can re-attach SPI MISO at runtime for CONVEY's split ADC and IMU MISO lines.

## Build profiles & commands

| Profile | Build flag | Version string | Configuration |
|---|---|---|---|
| **M8 (default)** | *(none)* | `CONVEY-ACQ-3.0.0-M8` | 8 positive inputs (`J2` odd pins) vs shared `SRB1` (`J4.1`), separate `BIAS` (`J3.1`), `MISC1 = 0x20`, `BIAS_SENSP/N = 0xFF/0x00`, active lead-off disabled, 4 kSPS, gain 12, 1 kHz IMU |
| **B8 (bipolar fixture)** | `-DCONVEY_BIPOLAR_FIXTURE` | `CONVEY-ACQ-3.0.0-B8` | 8 bipolar P/N pairs, `MISC1 = 0x00`, `BIAS_SENSP/N = 0xFF/0xFF` |

**Compile and upload (native USB CDC required for 4 kSPS binary):**

```bash
arduino-cli compile --fqbn esp32:esp32:esp32s3:CDCOnBoot=cdc --warnings all firmware/convey_host_esp32s3
arduino-cli upload  --fqbn esp32:esp32:esp32s3:CDCOnBoot=cdc -p COM5 firmware/convey_host_esp32s3
```

- **Native USB (`CDCOnBoot=cdc`)**: required for 4 kSPS binary (184 kB/s). UART0 at 921,600 baud (92 kB/s) maxes out at 1 kSPS binary or 250 SPS CSV and drops half the frames at 4 kSPS.
- **2026-12-17 verified builds:** M8 326,681 bytes, B8 326,669 bytes, **27/27 simulator scenarios passed** per profile (no hardware test yet).

## Wiring (`J1` -> Waveshare ESP32-S3-Zero / ESP32-S3-DevKitC-1)

Power the board's host side from **`J5` (5 V)**, not the ESP32. **Leave `J1` pin 1 disconnected** (`JP3` stays open). Keep leads under 15 cm (2 MHz SPI). All 12 signal lines (`GPIO 2` to `GPIO 13`) sit on the 18-pin side headers of the Waveshare ESP32-S3-Zero (avoiding underside solder pad `GPIO 14`) and also match ESP32-S3-DevKitC-1 headers.

| J1 | Net | ESP32-S3 GPIO | | J1 | Net | ESP32-S3 GPIO |
|---|---|---|---|---|---|---|
| 1 | `J1_3V3` (**leave OPEN**) | none | | 9 | `nPWDN` | 7 |
| 2 | `GND_HOST` | GND | | 10 | `START` | 6 |
| 3 | `SPI_SCLK` | 12 | | 11 | `CLKSEL_H` (drive LOW) | 5 |
| 4 | `SPI_MOSI` | 11 | | 12 | `nCS_IMU` | 4 |
| 5 | `SPI_MISO` (ADS1299) | 13 | | 13 | `IMU_INT1` | 3 |
| 6 | `nCS` (ADS1299) | 10 | | 14 | `SPI_MISO_IMU` | 2 |
| 7 | `nDRDY` (falling ISR) | 9 | | 15 | `GND_HOST` | GND |
| 8 | `nRESET` | 8 | | | | |

## Startup sequence

1. **Safe start:** Drive all `J1` outputs LOW; wait for `nCS_IMU` (pulled up by board `R65`) to read HIGH before driving any signal.
2. **IMU first:** Reset `ICM-42688-P`, disable I2C (`INTF_CONFIG0 |= 0x03`, verified by readback), check `WHO_AM_I == 0x47`. Failure halts before ADS1299 power-up.
3. **ADS1299 power-up:** Release `nPWDN`/`nRESET`, wait **4 s** (`ads::POWERUP_WAIT_MS` for `VCAP1 > 1.1 V`), send 10 us reset pulse, wait 1 ms, send `SDATAC`.
4. **ID & bias check:** Verify `(ID & 0x1F) == 0x1E`; read `BIAS_STAT` once before enabling bias amp.
5. **Configure & lock IMU:** Write `CONFIG3 0xEC`, `CONFIG1 0x92` (4 kSPS), `CONFIG2 0xC0`, `CHnSET 0x50` (gain 12), `BIAS_SENS`, `LOFF`, `MISC1`. Enable IMU RTC/CLKIN (`TMST_RES = 1`, +/-500 dps, +/-4 g, 1 kHz ODR) and confirm 32,000 counts/s (+/-2 %) over 100 ms.
6. **Stream:** Issue `START` + `RDATAC`. DRDY ISR buffers 27-byte ADC frames into a 64-deep ring; IMU is polled every 4th accepted DRDY edge. Output is CSV or 46-byte CRC-8/MAXIM binary (`A5 5A, seq16, ads[27], imu[14], crc8`).

## Safety interlocks

| Interlock | Behavior |
|---|---|
| Clock contention guard | Refuses any `CONFIG1` write with `CLK_EN` (bit 5) set; reads back after write; keeps `CLKSEL_H` LOW |
| Lead-off current guard | Refuses 6 uA and 24 uA settings; allows 6 nA / 24 nA only |
| Bias rail cutoff | Any channel >= 99 % FS for 250 ms shuts off `PD_BIAS = 0` and latches the lock in flash (survives reboot; clear only with `a`) |
| Frame & DRDY watchdogs | 8 bad status headers in a row or 8 missed DRDY periods triggers `FAULT` |
| Fault shutdown | Stops streaming, clears `PD_BIAS`, powers down ADS1299, returns `J1` to safe LOW state until host reset |
| IMU clock monitor | Checks 32 kHz counter once per second; two bad seconds prints `WARN imu_clkin_lost` (ADC stream continues) |

## Serial commands (921,600 baud or USB CDC)

`n` normal sEMG (gain 12, 4 kSPS) | `e` EEG preset (gain 24, 250 SPS, SRB1) | `s` shorted-input noise test | `t` internal test signal | `c` CSV output | `b` binary output | `r` register dump | `i` IMU read | `k` IMU range + clock lock (`# IMURANGE gyro_dps=500 accel_g=4`, `# IMUCLK locked|lost|unlocked|no_imu`) | `v` version | `a` clear bias cutoff latch | `h` help.

Do not record unless `k` answers `# IMUCLK locked`.

## Source files

| File | Role |
|---|---|
| `convey_host_esp32s3.ino` | Startup state machine, ring buffer, serial commands, CSV/binary framing |
| `pins.h` / `fault.h` | `J1` pin map, safe-state helpers, fault enum |
| `ads1299.h/.cpp` | Register map, guarded writes, bias cutoff, 27-byte frame read |
| `icm42688.h/.cpp` | Reset, I2C lockout, CLKIN/RTC lock verification, sample read |
| `frame.h` | 46-byte binary struct, CRC-8/MAXIM, uV scaling |

Algorithm flowchart: [docs/FLOWCHART.md](docs/FLOWCHART.md). License: MIT ([LICENSE-MIT](../LICENSE-MIT)).
