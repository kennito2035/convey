# CONVEY reference host firmware - ESP32-S3

> **REFERENCE FIRMWARE, compiles, NOT tested on hardware.** The CONVEY board has not been
> fabricated yet, so this code has never talked to a real ADS1299 or ICM-42688-P on this board. It
> is written from the datasheets and from `hardware/docs/10_bringup_plan.md` so that the first
> power-up follows the same sequence the plan validates. Expect to adjust timings and the IMU
> register details on first contact with hardware; every value is commented with its source.

The CONVEY board has **no MCU**. J1 (1×15, 2.54 mm) exposes SPI + control lines to any host; this
sketch targets an **ESP32-S3** (Arduino-ESP32 core 3.x) because it has a hardware SPI peripheral
whose MISO input can be re-attached at run time, CONVEY provides **separate MISO lines** for the
ADC and the IMU (the ADS1299's DOUT is not tri-stated in RDATAC mode; see
`hardware/docs/08_acquisition_contract.md` §17).

## Wiring - J1 → ESP32-S3 DevKitC-1

| J1 | Net | ESP32-S3 GPIO | | J1 | Net | ESP32-S3 GPIO |
|---|---|---|---|---|---|---|
| 1 | V3V3_HOST | 3V3 | | 9 | nPWDN | 7 |
| 2 | GND_HOST | GND | | 10 | START | 6 |
| 3 | SPI_SCLK | 12 | | 11 | CLKSEL_H | 5 (driven LOW = on-board oscillator) |
| 4 | SPI_MOSI | 11 | | 12 | nCS_IMU | 4 |
| 5 | SPI_MISO (ADS) | 13 | | 13 | IMU_INT1 | 3 |
| 6 | nCS (ADS) | 10 | | 14 | SPI_MISO_IMU | 14 |
| 7 | nDRDY | 9 (falling-edge interrupt) | | 15 | GND_HOST | GND |
| 8 | nRESET | 8 | | | | |

The board's host side is powered from **J5 (5 V)**, not from the ESP32; only 3.3 V logic and
ground are shared through J1. Keep J1 leads short (< 15 cm), 2 MHz SPI.

## What the sketch does

1. **Power-up sequence** (bring-up plan Steps 1-2): CLKSEL low, PWDN/RESET low → wait 1.5 s for
   the isolated rails, VCAP1 and the TPS3808 delay → PWDN/RESET high → 200 ms → 10 µs reset
   pulse → `SDATAC`.
2. **Identity**: `RREG ID`, pass if `(ID & 0x1F) == 0x1E` (REV_ID masked, as the plan insists).
3. **Configure**: `CONFIG3 0xEC` (internal reference + bias amplifier), 150 ms, `CONFIG1 0x92`
   (4000 SPS), `CONFIG2 0xC0`, `CH1..8SET 0x50` (gain 12, normal input), `BIAS_SENSP/N 0xFF`,
   `MISC1` (SRB1 only in the EEG preset).
4. **IMU**: `WHO_AM_I == 0x47`, RTC mode + pin 9 = CLKIN (the board's 32.000 kHz), `TMST_RES = 1`
   so timestamps are exactly 32 counts/ms (no ×1.024 scaling), 100 Hz ODR, low-noise mode.
5. **Stream**: `START` + `RDATAC`; the DRDY ISR flags a frame, the loop reads 27 bytes into a
   64-deep ring; the IMU is read every 40th frame between ADC frames; output is CSV
   (`seq, LOFF status, ch1..ch8 µV, [ax ay az gx gy gz]`) or a CRC-8 binary frame.
6. **Diagnostics**: once a second the DRDY rate (expect 4000 ± 1 Hz) and overrun count.

Serial commands (921600 baud): `n` normal gain 12 / 4 kSPS · `e` EEG preset (gain 24, 250 SPS,
SRB1) · `s` shorted-input noise test (Step 4; expect ≈ 0.65 µV_RMS ≈ 14.7 codes RMS) · `t` internal
test signal (Step 5) · `c` CSV · `b` binary · `r` dump registers · `i` IMU read · `h` help.

Flowchart: [`docs/FLOWCHART.md`](docs/FLOWCHART.md) (mermaid) / `docs/flowchart_firmware.png`.

## Build

Arduino-ESP32 core 3.3.x, FQBN `esp32:esp32:esp32s3`. With arduino-cli:

```bash
arduino-cli compile --fqbn esp32:esp32:esp32s3 --warnings all firmware/convey_host_esp32s3
arduino-cli upload  --fqbn esp32:esp32:esp32s3 -p COM5 firmware/convey_host_esp32s3
```

Build log (2026-08-23, arduino-cli 1.5.1, esp32 core 3.3.11, `--warnings all`, zero warnings):

```
Sketch uses 313214 bytes (23%) of program storage space. Maximum is 1310720 bytes.
Global variables use 24608 bytes (7%) of dynamic memory, leaving 303072 bytes for local variables. Maximum is 327680 bytes.
```

## Files

| File | |
|---|---|
| `convey_host_esp32s3.ino` | setup/loop, ring buffer, serial commands, CSV/binary output |
| `pins.h` | J1 pin map |
| `ads1299.h/.cpp` | ADS1299 commands, registers, power-up, configure, frame read |
| `icm42688.h/.cpp` | ICM-42688-P WHO_AM_I, RTC/CLKIN configuration, sample read |
| `frame.h` | binary frame layout, CRC-8/MAXIM, LSB scaling |

License: MIT (`LICENSE-MIT` at the repo root).
