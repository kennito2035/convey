# Host firmware algorithm - flowchart

Same logic as `convey_host_esp32s3.ino` (Rev 53 M8 default, with `-DCONVEY_BIPOLAR_FIXTURE` B8 option); register values follow `hardware/docs/10_bringup_plan.md`.
`flowchart_firmware.png` is an earlier rendered diagram snapshot; the Mermaid source below is current.

```mermaid
flowchart TD
  A([Power on / reset]) --> B[Every J1 output LOW, nCS_IMU left as input<br/>then init serial 921600]
  B --> B1{nCS_IMU reads HIGH ?<br/>board pulls it to its own 3.3 V}
  B1 -- no --> B2[Print 'board not powered'<br/>drive nothing high, check again]
  B2 --> B1
  B1 -- yes --> C[FSPI: SCLK 12 lowest drive strength, MOSI 11<br/>separate MISO pins: ADC 13, IMU 14]
  C --> C1[nCS_IMU = HIGH · IMU soft reset, 2 ms<br/>INTF_CONFIG0 or 0x03  I2C off · INT1 push-pull<br/>before any ADS1299 SPI traffic]
  C1 -- I2C-off bits not read back --> FX
  C1 --> D[CLKSEL_H = LOW  on-board 2.048 MHz oscillator<br/>PWDN = HIGH, RESET = HIGH]
  D --> E[Wait 4 s for VCAP1, no SPI traffic<br/>RESET pulse 10 µs, wait 1 ms<br/>SDATAC]
  E --> F{RREG ID<br/>ID & 0x1F == 0x1E ?}
  F -- no --> FX([FAULT: isolated side unpowered<br/>or ADS1299 did not identify])
  F -- yes --> H{IMU WHO_AM_I<br/>== 0x47 ?}
  H -- yes --> H1[ODR 1000 Hz, low-noise mode, TMST_RES = 1<br/>RTC_MODE = 1 · pin 9 = CLKIN<br/>measure timestamp counter for 100 ms]
  H1 --> H3{32 000 counts / s ?}
  H3 -- yes --> G
  H3 -- no --> H4[RTC mode off again<br/>report 'CLKIN not confirmed']
  H4 --> G
  H -- no --> H2[IMU disabled for this run]
  H2 --> G[Bias electrode check with bias amplifier off  BIAS_STAT<br/>not connected: bias amplifier stays off]
  G --> G1[Guarded WREG: CONFIG3 0xEC, wait 150 ms<br/>CONFIG1 0x92 with readback  CLK_EN never set<br/>CONFIG2 0xC0 · CH1..8SET 0x50 · MISC1 0x20 M8 / 0x00 B8<br/>BIAS_SENSP 0xFF, BIAS_SENSN 0x00 M8 / 0xFF B8 · LOFF 0x00]
  G1 -- refused or readback wrong --> FX
  G1 --> I[START = HIGH · RDATAC<br/>attach DRDY falling-edge ISR  hold-off 100 µs]
  I --> L{{Main loop}}
  L --> S{Serial command?}
  S -- n / e / s / t / a --> S1[SDATAC → bias check → rewrite registers → START + RDATAC<br/>normal · EEG gain 24 / 250 SPS / SRB1 · shorted input · test signal · re-arm bias]
  S -- c / b / r / i / k / v --> S2[CSV · binary · dump registers · IMU read · IMU clock state · version]
  S1 --> L
  S2 --> L
  L --> Q{DRDY flag set?}
  Q -- yes --> R[SPI read 27 bytes → 64-frame ring buffer<br/>overrun → drop oldest]
  R -- 8 unreadable frames in a row --> FX
  R --> R1{Bias on and a channel<br/>at 99 % of full scale for 250 ms ?}
  R1 -- yes --> R2[SDATAC · PD_BIAS = 0 with readback · RDATAC<br/>bias locked in flash until command 'a']
  R1 -- no --> L
  R2 --> L
  L --> T{Frame in ring?}
  T -- yes --> U[Every 4th accepted edge: read IMU 14 bytes<br/>once a second: latch IMU timestamp counter, check 32 kHz]
  U --> V{Output mode}
  V -- CSV --> X[seq, LOFF status, ch1..8 in µV, IMU<br/>LSB = 2 · 4.5 V / gain / 2²⁴]
  V -- binary --> W[A5 5A · seq16 · ads 27 B · imu 14 B · CRC-8]
  X --> TX{Fits in the serial<br/>transmit buffer ?}
  W --> TX
  TX -- yes --> TW[Write to the serial port]
  TX -- no --> TD[Drop the frame and count it<br/>its sequence number is skipped<br/>never wait for the port]
  TW --> L
  TD --> L
  L --> WD{No DRDY edge<br/>for 8 frame periods ?}
  WD -- yes --> FX
  WD -- no --> Y[Every 1 s: DRDY rate  expect 4000 ± 1 Hz<br/>frames not read, rejected edges, overruns<br/>frames dropped at the serial port, with a warning]
  Y --> L
  FX --> FY[Acquisition stopped · bias amplifier off · ADS1299 powered down<br/>every J1 signal back to its safe state<br/>reason printed every 5 s until host reset]
```
