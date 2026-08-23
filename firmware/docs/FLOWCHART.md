# Host firmware algorithm - flowchart

Rendered image: `flowchart_firmware.png`. Same
logic as `convey_host_esp32s3.ino`; register values from `hardware/docs/10_bringup_plan.md`.

```mermaid
flowchart TD
  A([Power on / reset]) --> B[Init serial 921600<br/>FSPI: SCLK 12, MOSI 11<br/>separate MISO pins: ADC 13, IMU 14]
  B --> C[CLKSEL_H = LOW  → on-board 2.048 MHz oscillator<br/>PWDN = LOW, RESET = LOW, START = LOW]
  C --> D[Wait 1.5 s<br/>isolated rails · VCAP1 100 µF · TPS3808 delay]
  D --> E[PWDN = HIGH, RESET = HIGH, wait 200 ms<br/>RESET pulse 10 µs, wait 1 ms<br/>SDATAC]
  E --> F{RREG ID<br/>ID & 0x1F == 0x1E ?}
  F -- no --> F1[Report SPI dead / wrong variant<br/>continue for diagnostics]
  F -- yes --> G
  F1 --> G[WREG CONFIG3 0xEC  reference + bias on, wait 150 ms<br/>CONFIG1 0x92  4 kSPS · CONFIG2 0xC0<br/>CH1..8SET 0x50  gain 12 · BIAS_SENSP/N 0xFF · MISC1]
  G --> H{IMU WHO_AM_I<br/>== 0x47 ?}
  H -- yes --> H1[RTC_MODE = 1 · pin 9 = CLKIN 32.000 kHz<br/>TMST_RES = 1  32 counts / ms, no ×1.024 scaling<br/>ODR 100 Hz, low-noise mode]
  H -- no --> H2[IMU disabled for this run]
  H1 --> I
  H2 --> I[START = HIGH · RDATAC<br/>attach DRDY falling-edge ISR]
  I --> L{{Main loop}}
  L --> S{Serial command?}
  S -- n / e / s / t --> S1[SDATAC → rewrite registers → START + RDATAC<br/>normal · EEG gain 24 / 250 SPS / SRB1 · shorted input · test signal]
  S -- c / b / r / i --> S2[CSV · binary · dump registers · IMU read]
  S1 --> L
  S2 --> L
  L --> Q{DRDY flag set?}
  Q -- yes --> R[SPI read 27 bytes → 64-frame ring buffer<br/>overrun → drop oldest]
  R --> L
  L --> T{Frame in ring?}
  T -- yes --> U[Every 40th frame: read IMU 14 bytes<br/>between ADC frames on its own MISO line]
  U --> V{Output mode}
  V -- CSV --> X[seq, LOFF status, ch1..8 in µV, IMU<br/>LSB = 2 · 4.5 V / gain / 2²⁴]
  V -- binary --> W[A5 5A · seq16 · ads 27 B · imu 14 B · CRC-8]
  X --> L
  W --> L
  L --> Y[Every 1 s: print DRDY rate  expect 4000 ± 1 Hz  and overrun count]
  Y --> L
```
