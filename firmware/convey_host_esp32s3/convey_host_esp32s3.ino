// SPDX-License-Identifier: MIT
// ============================================================================================
//  CONVEY reference host firmware, ESP32-S3 (Arduino-ESP32 3.x)
//  REFERENCE FIRMWARE: compiles (arduino-cli, esp32:esp32:esp32s3), NOT tested on hardware -
//  the CONVEY board has not been fabricated yet. Register sequences follow
//  hardware/docs/10_bringup_plan.md and the datasheets cited in the drivers.
// --------------------------------------------------------------------------------------------
//  What it does
//   1. Power-up sequence for the isolated side (CLKSEL low, PWDN/RESET release, reset pulse, SDATAC)
//   2. Reads the ADS1299 ID register and checks (ID & 0x1F) == 0x1E
//   3. Writes CONFIG3/1/2, CH1..8SET, BIAS_SENS, (LOFF), MISC1
//   4. START + RDATAC; every DRDY falling edge reads one 27-byte frame into a ring buffer (ISR-safe)
//   5. Brings up the ICM-42688-P in RTC/CLKIN mode (32.000 kHz from the board) and reads it
//      between ADC frames (separate MISO lines, one SPI peripheral)
//   6. Streams CSV (human) or binary CRC frames (plot_serial.py) over USB serial
//  Serial commands (single characters):
//   n  normal electrode input, gain 12, 4 kSPS (sEMG/ECG default)     e  EEG preset: gain 24, 250 SPS, SRB1
//   s  shorted-input noise test (bring-up Step 4)                    t  internal test signal (Step 5)
//   c  CSV output (default)   b  binary output   r  dump ADS registers   i  IMU WHO_AM_I + sample   h  help
// ============================================================================================
#include <SPI.h>
#include "pins.h"
#include "ads1299.h"
#include "icm42688.h"
#include "frame.h"

static SPIClass spi(FSPI);

// ---- DRDY-driven ring buffer of raw 27-byte frames ----
static const int RING = 64;
static uint8_t ring[RING][ads::FRAME_BYTES];
static volatile uint16_t head = 0, tail = 0;
static volatile uint32_t drdy_count = 0, overrun = 0;
static volatile bool drdy_flag = false;

void IRAM_ATTR on_drdy() { drdy_flag = true; drdy_count = drdy_count + 1; }

static ads::Settings cfg;
static bool binary = false;
static bool imu_ok = false;
static uint16_t seq = 0;
static int gain = 12;
static uint32_t last_rate_ms = 0, last_rate_count = 0;

static void apply(const char* name) {
  ads::stop_continuous();
  ads::configure(cfg);
  ads::start_continuous();
  Serial.printf("# mode: %s  CONFIG1=0x%02X CONFIG2=0x%02X CONFIG3=0x%02X CHnSET=0x%02X MISC1=0x%02X gain=%d\n",
                name, cfg.config1, cfg.config2, cfg.config3, cfg.chset, cfg.misc1, gain);
}

static void help() {
  Serial.println("# CONVEY host (REFERENCE, untested on hardware). n normal | e EEG | s short | t test | c csv | b bin | r regs | i imu | h help");
}

void setup() {
  Serial.begin(921600);
  delay(300);
  Serial.println("# CONVEY reference host firmware, ESP32-S3, REFERENCE BUILD, NOT TESTED ON HARDWARE");
  spi.begin(PIN_SCLK, PIN_MISO_ADS, PIN_MOSI, -1);
  ads::begin(spi);
  imu::begin(spi);

  ads::power_up();                                   // bring-up plan Steps 1-2
  uint8_t id = 0;
  bool ok = ads::check_id(&id);
  Serial.printf("# ADS1299 ID=0x%02X -> %s\n", id, ok ? "PASS (8-ch ADS1299)" :
                (id == 0x00 || id == 0xFF) ? "FAIL: SPI dead (check CS/SCLK/MISO, SDATAC first)" : "unexpected variant");

  uint8_t who = 0;
  imu_ok = imu::check_id(&who) && imu::configure_clkin_100hz();
  Serial.printf("# ICM-42688-P WHO_AM_I=0x%02X -> %s\n", who, imu_ok ? "PASS, RTC/CLKIN mode" : "not responding");

  attachInterrupt(digitalPinToInterrupt(PIN_DRDY), on_drdy, FALLING);
  apply("normal gain12 4kSPS");
  help();
  last_rate_ms = millis();
}

static void handle_command(char c) {
  switch (c) {
    case 'n': cfg = ads::Settings{}; gain = 12; apply("normal gain12 4kSPS"); break;
    case 'e': cfg = ads::Settings{}; cfg.config1 = ads::CONFIG1_250SPS; cfg.chset = ads::CHSET_G24_NORMAL;
              cfg.misc1 = ads::MISC1_SRB1; gain = 24; apply("EEG gain24 250SPS SRB1"); break;
    case 's': cfg = ads::Settings{}; cfg.config3 = ads::CONFIG3_REF_ONLY; cfg.chset = ads::CHSET_G12_SHORT; gain = 12;
              apply("shorted-input noise test (Step 4): expect ~0.65 uVrms = ~14.7 codes rms"); break;
    case 't': cfg = ads::Settings{}; cfg.config2 = ads::CONFIG2_TEST_ON; cfg.chset = ads::CHSET_G12_TEST; gain = 12;
              apply("internal test signal (Step 5): +/-1 mV square, 1 Hz"); break;
    case 'c': binary = false; Serial.println("# csv"); break;
    case 'b': binary = true;  Serial.println("# binary"); break;
    case 'r': ads::stop_continuous(); ads::dump_registers(Serial); ads::start_continuous(); break;
    case 'i': { imu::Sample s; uint8_t w; bool idok = imu::check_id(&w); bool rd = imu::read(s);
                Serial.printf("# IMU WHO_AM_I=0x%02X %s  a=%d,%d,%d g=%d,%d,%d t=%d %s\n", w, idok ? "ok" : "BAD",
                              s.ax, s.ay, s.az, s.gx, s.gy, s.gz, s.temp_raw, rd ? "" : "(no data)"); break; }
    case 'h': help(); break;
    default: break;
  }
}

void loop() {
  if (Serial.available()) handle_command((char)Serial.read());

  if (drdy_flag) {
    drdy_flag = false;
    uint16_t next = (head + 1) % RING;
    if (next == tail) { overrun = overrun + 1; tail = (tail + 1) % RING; }   // drop oldest
    if (ads::read_frame(ring[head])) head = next;
  }

  // Drain one frame per loop iteration; read the IMU every 40th ADC frame (100 Hz at 4 kSPS)
  if (tail != head) {
    const uint8_t* f = ring[tail];
    tail = (tail + 1) % RING;
    seq++;
    imu::Sample s{}; bool have_imu = false;
    if (imu_ok && (seq % 40) == 0) have_imu = imu::read(s);

    if (binary) {
      BinFrame bf; bf.seq = seq;
      memcpy(bf.ads, f, 27);
      memset(bf.imu, 0, 14);
      if (have_imu) {
        int16_t v[7] = {s.temp_raw, s.ax, s.ay, s.az, s.gx, s.gy, s.gz};
        for (int i = 0; i < 7; ++i) { bf.imu[2 * i] = (uint8_t)(v[i] >> 8); bf.imu[2 * i + 1] = (uint8_t)v[i]; }
      }
      bf.crc = crc8_maxim((const uint8_t*)&bf.seq, 2 + 27 + 14);
      Serial.write((const uint8_t*)&bf, sizeof(bf));
    } else {
      // CSV: seq, loff_stat(hex), ch1..ch8 in microvolts, [ax ay az gx gy gz]
      float uv = lsb_nV(gain) / 1000.0f;
      Serial.printf("%u,%02X%02X", seq, f[0], f[1]);
      for (int ch = 0; ch < 8; ++ch) Serial.printf(",%.3f", ads::sign_extend_24(f + 3 + 3 * ch) * uv);
      if (have_imu) Serial.printf(",%d,%d,%d,%d,%d,%d", s.ax, s.ay, s.az, s.gx, s.gy, s.gz);
      Serial.print('\n');
    }
  }

  // Once a second: DRDY rate check (bring-up Step 3 expects 4000 +/- 1 Hz at CONFIG1 0x92)
  uint32_t now = millis();
  if (now - last_rate_ms >= 1000) {
    uint32_t n = drdy_count - last_rate_count;
    if (!binary) Serial.printf("# drdy %lu Hz  overrun %lu\n", (unsigned long)n, (unsigned long)overrun);
    last_rate_count = drdy_count; last_rate_ms = now;
  }
}
