> **Rev 53 training rig:** [M8 acquisition, wiring and safety hold](../hardware/docs/08_acquisition_contract.md) supersedes earlier acquisition defaults and all person-connected instructions including Steps 8 and 8B. Fixtures only. The rear enclosure is for data collection. The behind-ear product is future work.

# CONVEY reference host firmware - ESP32-S3

> **REFERENCE FIRMWARE, compiles, NOT tested on hardware.** The CONVEY board has not been
> fabricated yet, so this code has never talked to a real ADS1299 or ICM-42688-P on this board. It
> is written from the datasheets and from `hardware/docs/10_bringup_plan.md` so that the first
> power-up follows the same sequence the plan validates. Expect to adjust timings and the IMU
> register details on first contact with hardware; every value is commented with its source.

The CONVEY board has **no MCU**. J1 (1×15, 2.54 mm) exposes SPI + control lines to any host; this
sketch targets an **ESP32-S3** (Arduino-ESP32 core 3.x) because it has a hardware SPI peripheral
whose MISO input can be re-attached at run time, CONVEY provides **separate MISO lines** for the
ADC and the IMU (the ADS1299's DOUT reaches J1 through an isolator output that is push-pull and
has no enable, so it drives its line all the time and the IMU cannot share it; see
`hardware/docs/08_acquisition_contract.md` §17).

## Wiring - J1 → ESP32-S3 DevKitC-1

| J1 | Net | ESP32-S3 GPIO | | J1 | Net | ESP32-S3 GPIO |
|---|---|---|---|---|---|---|
| 1 | leave OPEN (never to 3V3) | none | | 9 | nPWDN | 7 |
| 2 | GND_HOST | GND | | 10 | START | 6 |
| 3 | SPI_SCLK | 12 | | 11 | CLKSEL_H | 5 (driven LOW = on-board oscillator) |
| 4 | SPI_MOSI | 11 | | 12 | nCS_IMU | 4 |
| 5 | SPI_MISO (ADS) | 13 | | 13 | IMU_INT1 | 3 |
| 6 | nCS (ADS) | 10 | | 14 | SPI_MISO_IMU | 14 |
| 7 | nDRDY | 9 (falling-edge interrupt) | | 15 | GND_HOST | GND |
| 8 | nRESET | 8 | | | | |

The board's host side is powered from **J5 (5 V)**, not from the ESP32. Only signals and ground
are shared through J1. **Do not wire J1 pin 1 to the ESP32 3V3 pin**: the board makes its own
host-side 3.3 V, and with JP3 open (the default) pin 1 is not connected at all. Keep J1 leads
short (< 15 cm), 2 MHz SPI.

## What the sketch does

1. **Safe start**: the first statement of `setup()` drives every J1 output low and leaves
   `nCS_IMU` as an input. The board pulls that line to its own 3.3 V (R65), so the firmware
   waits until it reads high before it drives anything high. With no board power it prints
   "waiting: CONVEY board not powered" and does nothing else.
2. **IMU first**: `nCS_IMU` high, IMU soft reset, 2 ms, `INTF_CONFIG0 |= 0x03` (I2C interface
   off), INT1 push-pull, `WHO_AM_I == 0x47`. This happens before the first ADS1299 SPI byte,
   because both chips share SCLK and MOSI. If the I2C-off bits do not read back, the firmware
   stops with a fault and the ADS1299 is never powered up.
3. **Power-up sequence**: PWDN/RESET high, then **4 s** with no SPI traffic (VCAP1 must pass
   1.1 V before the reset counts; the constant is `ads::POWERUP_WAIT_MS`), 10 µs reset pulse,
   1 ms, `SDATAC`.
4. **Identity**: `RREG ID`, pass if `(ID & 0x1F) == 0x1E` (REV_ID masked, as the plan insists).
   A failure stops here. If `nDRDY` and MISO are both stuck low the report is "isolated side
   unpowered", because the isolators hold their outputs low without a supply.
5. **Bias electrode check**: with the bias amplifier off, `BIAS_STAT` is read once. "Not
   connected" keeps the bias amplifier off. The shorted-input and test-signal modes always run
   with the bias amplifier off, because the cutoff cannot see the electrodes in those modes.
6. **Configure**: `CONFIG3 0xEC` (internal reference + bias amplifier), 150 ms, `CONFIG1 0x92`
   (4000 SPS), `CONFIG2 0xC0`, `CH1..8SET 0x50` (gain 12, normal input), `M8 BIAS_SENSP/N 0xFF/0x00`,
   `LOFF`, `MISC1` (0x20 in M8 or EEG, 0x00 for B8 or internal test). The writes are guarded, see the next section.
7. **IMU clock**: 1000 Hz ODR, gyro ±500 dps (65.5 LSB per dps), accelerometer ±4 g (8192 LSB per g), low-noise mode, `TMST_CONFIG 0x39` (`TMST_RES = 1`, timestamp
   registers readable). RTC mode + pin 9 = CLKIN is switched on and the timestamp counter is
   measured against the host clock for 100 ms. 32 000 counts per second (±2 %) keeps RTC mode;
   anything else switches it off again and says so.
8. **Stream**: `START` + `RDATAC`; the DRDY ISR flags a frame, the loop reads 27 bytes into a
   64-deep ring; the IMU is read every fourth accepted edge in M8 or B8 between ADC frames; output is CSV
   (`seq, LOFF status, ch1..ch8 µV, [ax ay az gx gy gz]`) or a CRC-8 binary frame of 46 bytes.
9. **Diagnostics**: once a second the DRDY rate (expect 4000 ± 1 Hz), frames not read,
   rejected edges, bad status words, overruns and frames dropped at the serial port. In binary
   mode the line only appears when the rate is out of tolerance or frames were dropped. All
   text lines start with `#`.

## Safety behaviour

These rules come from the hardware (Rev 53). None of them has been tested on hardware yet.

| Rule | What the firmware does |
|---|---|
| Clock contention | A `CONFIG1` value with `CLK_EN` (bit 5) set is refused. `CONFIG1` is read back after every write. `CLKSEL_H` is low at all times. |
| Lead-off current | A `LOFF` value that selects 6 µA or 24 µA is refused. Only 6 nA and 24 nA can be written. |
| Bias cutoff | While the bias amplifier is on, a channel at 99 % of full scale or more for 250 ms switches the bias amplifier off (`PD_BIAS = 0`, whole register read back). Time away from the rail counts down at a quarter of the rate, so a channel that clips on and off still trips. The lock is stored in flash: it survives a host reset and a power cycle, and only the operator command `a` clears it. A loose electrode trips this too. |
| Unreadable frames | 8 frames in a row with a wrong status word are a fault, because the bias cutoff cannot see the channels then. |
| DRDY watchdog | No accepted DRDY edge for 8 frame periods is a fault. |
| DRDY hold-off | After an accepted edge, further edges are ignored for 100 µs, or 40 % of the frame period if that is shorter. |
| SCLK drive | The SCLK pin runs at the lowest drive strength of the ESP32-S3. |
| IMU clock watchdog | Once a second the IMU timestamp counter is latched and compared with the host clock. A rate other than 32 kHz twice in a row prints `WARN imu_clkin_lost`; `IMU clock back at 32 kHz` follows if it returns. The acquisition continues, and `k` reports the state. |

A **fault** (IMU I2C lock not confirmed, ID check failed, isolated side unpowered, a refused or
unconfirmed register write, DRDY lost, unreadable frames) stops acquisition, switches the bias amplifier off, powers the ADS1299 down and
returns every J1 signal to its safe state. The reason is printed every 5 s. Only a host reset
leaves the fault state.

The tunable values (`RAIL_CODE`, `RAIL_STUCK_US`, `BIAS_STAT_BLOCKS_BIAS`, the watchdog and
hold-off settings, `RAILS_SETTLE_MS`) are at the top of the sketch; the power-up wait is in
`ads1299.h`.

## Version

The default version at boot and on `v` is `CONVEY-ACQ-3.0.0-M8`. Normal mode measures eight P inputs against SRB1. A separate `-DCONVEY_BIPOLAR_FIXTURE` build reports `CONVEY-ACQ-3.0.0-B8` for eight local P/N pairs. Stamp every recording. Never pool profiles. Sequence advances on accepted DRDY edges and wraps at 65536. Use native USB CDC for 4 kSPS binary. Scheduled IMU reads do not carry hardware timestamps.

Serial commands (921600 baud): `n` normal gain 12 / 4 kSPS · `e` EEG preset (gain 24, 250 SPS,
SRB1) · `s` shorted-input noise test (Step 4; expect ≈ 0.65 µV_RMS ≈ 14.5 codes RMS) · `t` internal
test signal (Step 5) · `c` CSV · `b` binary · `r` dump registers · `i` IMU read · `k` IMU clock state · `v` version ·
`a` re-arm the bias amplifier after a cutoff · `h` help.

`k` answers with the IMU range and the clock state. While the IMU is in use the first line is
`# IMURANGE gyro_dps=500 accel_g=4`, the full-scale range the firmware wrote (65.5 LSB per dps and
8192 LSB per g); a host should compare it with the range it stores with each recording. The last
line is `# IMUCLK locked`, `lost`, `unlocked` or `no_imu`:

| Answer | Meaning |
|---|---|
| `locked` | The counter rate is consistent with the 32 kHz clock. Independently verify sample timing and freshness. |
| `lost` | It was locked and the 32 kHz clock is no longer seen. |
| `unlocked` | The 32 kHz clock was not confirmed at start-up; the IMU runs from its own oscillator. |
| `no_imu` | The IMU did not answer, or the firmware is in the FAULT state. |

A lost IMU clock does not stop the acquisition: the ADC data is unaffected and no safety function
depends on the IMU. The host should ask with `k` before a recording and not start one unless the
answer is `locked`, and it should mark a recording in which `WARN imu_clkin_lost` appears, so
that its IMU data is not used as if it were synchronised.

Flowchart: [`docs/FLOWCHART.md`](docs/FLOWCHART.md) (mermaid) / `docs/flowchart_firmware.png`.

## Serial port and data rate

The data output never blocks. A frame that does not fit in the transmit buffer is dropped and
counted; its sequence number is skipped, so the host sees the gap. The firmware then prints
`WARN serial port too slow, frames dropped` with the running count (`tx dropped`). The bias
cutoff and the watchdogs keep their timing either way, because they do not wait for the port.

Which port `Serial` uses is a build setting, **USB CDC On Boot**:

| Build | `Serial` is | Capacity | Binary at 4 kSPS (184 kB/s) |
|---|---|---|---|
| `esp32:esp32:esp32s3` (the core default, USB CDC On Boot disabled) | UART0, the DevKitC-1 port marked **UART**, through the USB bridge at 921600 baud | 92 160 bytes per second | **Does not fit.** Half of the frames are dropped. |
| `esp32:esp32:esp32s3:CDCOnBoot=cdc` | the native USB port, marked **USB** | not limited by the baud rate; not measured on hardware | Expected to fit. Confirm at bring-up: no `tx dropped` warning and no sequence gaps. |

**Record through the native USB port.** The UART port cannot carry 4 kSPS binary. The most it
carries is 2003 binary frames per second (92 160 / 46), which is 1 kSPS and below among the
ADS1299 data rates.

CSV is for looking at a terminal during bring-up, not for recording. A line is about 85 bytes and
up to about 160 with large values and an IMU sample. Over the UART port that is safe at 500 SPS
and below, which among the two presets means the 250 SPS EEG preset only; at 4 kSPS lines are
dropped on the UART port (and counted). Use binary for anything that is kept.

The binary and CSV numbers above are calculated from the frame sizes and the baud rate. None of
them is measured, on either port.

## Build

Arduino-ESP32 core 3.3.x. With arduino-cli, for recording (native USB port):

```bash
arduino-cli compile --fqbn esp32:esp32:esp32s3:CDCOnBoot=cdc --warnings all firmware/convey_host_esp32s3
arduino-cli upload  --fqbn esp32:esp32:esp32s3:CDCOnBoot=cdc -p COM5 firmware/convey_host_esp32s3
```

In the Arduino IDE: Tools, USB CDC On Boot, Enabled. Leave the setting out (or Disabled) to get
the UART port instead, for bring-up at a terminal.

The 2026-12-17 native USB builds compiled at 326681 bytes for M8 and 326669 for B8. Each passed 27 simulator scenarios, including DRDY loss after the signed timer half-range. These builds have no physical validation.

Archived pre-M8 build log (2026-12-13, esp32 core 3.3.12, `--warnings all`, zero warnings in the sketch, both builds):

```
esp32:esp32:esp32s3:CDCOnBoot=cdc
Sketch uses 323774 bytes (24%) of program storage space. Maximum is 1310720 bytes.
Global variables use 24944 bytes (7%) of dynamic memory, leaving 302736 bytes for local variables. Maximum is 327680 bytes.

esp32:esp32:esp32s3
Sketch uses 328430 bytes (25%) of program storage space. Maximum is 1310720 bytes.
Global variables use 24768 bytes (7%) of dynamic memory, leaving 302912 bytes for local variables. Maximum is 327680 bytes.
```

## Files

| File | |
|---|---|
| `convey_host_esp32s3.ino` | setup/loop, ring buffer, serial commands, CSV/binary output |
| `pins.h` | J1 pin map, safe state of the J1 signals |
| `fault.h` | fault states |
| `ads1299.h/.cpp` | ADS1299 commands, registers, power-up, guarded register writes, bias cutoff, frame read |
| `icm42688.h/.cpp` | ICM-42688-P reset and I2C lock-out, checked RTC/CLKIN configuration, timestamp counter, sample read |
| `frame.h` | binary frame layout, CRC-8/MAXIM, LSB scaling |

License: MIT (`LICENSE-MIT` at the repo root).
