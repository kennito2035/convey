// SPDX-License-Identifier: MIT
// ============================================================================================
//  CONVEY reference host firmware, ESP32-S3 (Arduino-ESP32 3.x), for hardware Rev 53
//  REFERENCE FIRMWARE: compiles (arduino-cli, esp32:esp32:esp32s3), NOT tested on hardware -
//  the CONVEY board has not been fabricated yet. Register sequences follow
//  hardware/docs/10_bringup_plan.md and the datasheets cited in the drivers.
// --------------------------------------------------------------------------------------------
//  What it does
//   1. Puts every J1 signal in its safe state, then waits until the board is powered
//      (nCS_IMU is pulled high by the board itself)
//   2. Resets the IMU and switches its I2C interface off BEFORE any ADS1299 traffic
//   3. Power-up sequence for the isolated side: nPWDN/nRESET release, 4 s wait for VCAP1,
//      reset pulse, SDATAC
//   4. Reads the ADS1299 ID register and checks (ID & 0x1F) == 0x1E. A failure stops here.
//   5. Writes CONFIG3/1/2, CH1..8SET, BIAS_SENS, LOFF, MISC1 through guarded writes
//      (CLK_EN can never be set, the uA lead-off currents are refused, CONFIG1 is read back)
//   6. START + RDATAC; every accepted DRDY falling edge reads one 27-byte frame
//   7. Brings up the ICM-42688-P in RTC/CLKIN mode (32.000 kHz from the board), only after
//      measuring that the clock is there, and reads it between ADC frames
//   8. Streams CSV (human) or binary CRC frames (plot_serial.py) over USB serial
//  Safety functions that run all the time during acquisition
//   - bias cutoff: a channel pinned at a rail for 250 ms switches the bias amplifier off;
//     the lock survives a host reset and only the command 'a' clears it
//   - DRDY watchdog: no frame for 8 frame periods stops acquisition and powers the ADC down
//   - IMU clock watchdog: reports when the IMU timestamp counter stops following 32 kHz
//  Serial commands (single characters):
//   n  M8 sEMG, gain 12, 4 kSPS, SRB1 (isolated fixture only)     e  EEG preset: gain 24, 250 SPS, SRB1
//   s  shorted-input noise test (bring-up Step 4)                    t  internal test signal (Step 5)
//   c  CSV output (default)   b  binary output   r  dump ADS registers   i  IMU WHO_AM_I + sample
//   v  version (the word VERSION works too)   a  re-arm the bias amplifier after a cutoff   h  help
// ============================================================================================
#include <SPI.h>
#include <Preferences.h>
#include "driver/gpio.h"
#include "esp_timer.h"
#include "pins.h"
#include "ads1299.h"
#include "icm42688.h"
#include "frame.h"
#include "fault.h"

// Acquisition configuration version (hardware/docs/08_acquisition_contract.md §9). The input RC
// network is a MAJOR field: this board has 5.11 k per leg, 4.7 nF differential, 470 pF common
// mode, so data from this build must not be mixed with CONVEY-ACQ-1.x data. Copy this string into the header
// of every recording.
// Separate builds prevent an accidental live montage change via the serial port.
#ifdef CONVEY_BIPOLAR_FIXTURE
static const char VERSION[] = "CONVEY-ACQ-3.0.0-B8";
static const char NORMAL_NAME[] = "B8 bipolar gain12 4kSPS";
#else
static const char VERSION[] = "CONVEY-ACQ-3.0.0-M8";
static const char NORMAL_NAME[] = "M8 SRB1 gain12 4kSPS";
#endif

// ---- safety settings: change them here and nowhere else ----
// Bias cutoff (rule 4). A channel counts as "at the rail" at 99 % of full scale.
// Full scale is 2^23 - 1 = 8388607 codes. An electrode that falls off also pins its channel,
// so a loose electrode trips this cutoff too. That is intended: the safe side.
static const int32_t  RAIL_CODE            = 8304721;   // 0.99 x 8388607
static const uint32_t RAIL_STUCK_US        = 250000;    // pinned for this long -> bias amplifier off (limit: 1 s)
// The detector is a leaky timer: time at the rail counts up, time away from it counts down at a
// quarter of the rate. A channel that clips on and off (mains riding on a DC fault) still trips
// once it spends more than a fifth of the time at the rail; one short artefact does not.
static const uint32_t RAIL_LEAK_DIVIDER    = 4;
static const uint32_t BAD_STATUS_LIMIT     = 8;         // this many unreadable frames in a row = fault
// The power-up bias electrode check (BIAS_STAT) keeps the bias amplifier off when it reports
// "not connected". Its procedure is not confirmed on hardware; set this to false if bring-up
// Step 8 shows that the check misreads a connected electrode.
static const bool     BIAS_STAT_BLOCKS_BIAS = true;
static const uint32_t DRDY_WATCHDOG_PERIODS = 8;        // rule 6: no frame for this many periods = fault
static const uint32_t DRDY_START_GRACE_US   = 200000;   // filter settling after START before the watchdog arms
static const uint32_t DRDY_HOLDOFF_MAX_US   = 100;      // rule 9: ignore edges this long after an accepted one...
static const uint32_t DRDY_HOLDOFF_PERCENT  = 40;       // ...but never longer than 40 % of the frame period
// Time between "host-side 3.3 V seen" and the first signal driven high. Assumption, not measured:
// the isolated rails are up well within this. Check it in bring-up Step 1.
static const uint32_t RAILS_SETTLE_MS       = 500;
// Serial output never blocks the loop: a data frame that does not fit in the transmit buffer
// is dropped and counted, so the bias cutoff and the watchdogs keep their timing whatever the
// serial port does. The sequence number still advances, so the host sees every dropped frame
// as a gap.
static const size_t   SERIAL_TX_BUFFER      = 4096;
static const size_t   SERIAL_TEXT_RESERVE   = 512;      // kept free of data frames so status lines always fit

static SPIClass spi(FSPI);

static inline uint32_t now_us() { return (uint32_t)esp_timer_get_time(); }

// ---- DRDY-driven ring buffer of raw 27-byte frames ----
static const int RING = 64;
static uint8_t ring[RING][ads::FRAME_BYTES];
static volatile uint16_t head = 0, tail = 0;
static volatile uint32_t drdy_count = 0, drdy_rejected = 0, overrun = 0;
static volatile uint32_t last_edge_us = 0, holdoff_us = DRDY_HOLDOFF_MAX_US;
// Single producer (ISR). Capture the accepted edge index before SPI and retain it in the ring.
static uint32_t consumed_edge = 0;
static uint16_t edge_seq[RING];

// Rule 9: a ringing DRDY edge must not be taken for two frames.
void IRAM_ATTR on_drdy() {
  uint32_t t = (uint32_t)esp_timer_get_time();
  if ((uint32_t)(t - last_edge_us) < holdoff_us) { drdy_rejected = drdy_rejected + 1; return; }
  last_edge_us = t;
  drdy_count = drdy_count + 1;
}

// Rev 53 M8 bench profile. J2 P inputs only, J4.1 SRB1 and separate J3.1 bias.
// Do not duplicate the shared reference eight times in the feedback sum.
static ads::Settings normal_settings() {
  ads::Settings s;
#ifndef CONVEY_BIPOLAR_FIXTURE
  s.misc1 = ads::MISC1_SRB1;
  s.bias_sensn = 0;
#endif
  return s;
}
static ads::Settings cfg = normal_settings();
static const char* cfg_name = NORMAL_NAME;
static Fault fault = F_NONE;
static bool acquiring = false;
static bool binary = false;
static bool imu_ok = false, imu_rtc = false;
static bool bias_on = false, bias_locked = false;
static int gain = 12;
static uint32_t period_us = 250, wd_limit_us = 2000, wd_arm_us = 0;
static bool wd_armed = false;
static uint32_t frames_read = 0, bad_status = 0, tx_dropped = 0;
static uint32_t last_rate_us = 0, last_rate_count = 0, last_fault_msg_ms = 0;
static uint32_t rail_acc_us[8], rail_last_us = 0, bad_run = 0;
static Preferences nvs;

// IMU clock watchdog state (rule 6)
static uint8_t  ts_step = 0, ts_bad = 0;
static bool     ts_have_prev = false;
static uint32_t ts_prev_cnt = 0, ts_prev_us = 0, ts_cur_cnt = 0, ts_cur_us = 0, ts_last_ms = 0;

static bool emit(const uint8_t* p, size_t n, size_t reserve = SERIAL_TEXT_RESERVE) {
  if ((size_t)Serial.availableForWrite() < n + reserve) { tx_dropped++; return false; }
  Serial.write(p, n);
  return true;
}

static bool board_powered() {            // nCS_IMU must be an input: R65 on the board pulls it to the board's 3.3 V
  for (int i = 0; i < 20; ++i) { if (!gpio_get_level((gpio_num_t)PIN_CS_IMU)) return false; delay(1); }
  return true;
}

// The bias lock is kept in flash. A host reset (brown-out, crash, or the automatic reset when a
// program opens the serial port) must not switch the bias amplifier back on after a cutoff:
// only the operator command 'a' clears the lock.
static bool lock_load() { nvs.begin("convey", true); bool v = nvs.getBool("bias_lock", false); nvs.end(); return v; }
static void lock_store(bool v) { nvs.begin("convey", false); nvs.putBool("bias_lock", v); nvs.end(); }

static void acq_stop() {
  detachInterrupt(digitalPinToInterrupt(PIN_DRDY));     // rule 6: no DRDY interrupt outside acquisition
  acquiring = false;
  consumed_edge = drdy_count;
  ads::stop_continuous();
}

static void acq_start() {
  period_us = ads::frame_period_us(cfg.config1);
  uint32_t h = period_us * DRDY_HOLDOFF_PERCENT / 100;
  holdoff_us = h < DRDY_HOLDOFF_MAX_US ? h : DRDY_HOLDOFF_MAX_US;
  wd_limit_us = period_us * DRDY_WATCHDOG_PERIODS;
  for (int ch = 0; ch < 8; ++ch) rail_acc_us[ch] = 0;
  bad_run = 0;
  if (imu_ok) imu::select_bank(0);       // a clock check may have been cut short with bank 1 selected
  ts_step = 0; ts_have_prev = false; ts_bad = 0;
  head = 0; tail = 0;
  ads::start_continuous();
  uint32_t now = now_us();
  rail_last_us = now;
  last_edge_us = now;
  wd_armed = false; wd_arm_us = now + DRDY_START_GRACE_US;
  last_rate_us = now; last_rate_count = drdy_count;
  attachInterrupt(digitalPinToInterrupt(PIN_DRDY), on_drdy, FALLING);
  acquiring = true;
}

// Any fault ends here: acquisition stopped, bias amplifier off, ADS1299 powered down, every J1
// signal back in its safe state. Only a host reset leaves this state. No SPI traffic happens
// here: nPWDN low powers down everything on the chip, the bias amplifier included (SBAS499C
// §9.4.3), and the board may be without power, in which case no J1 line may stay high.
static void enter_fault(Fault f, const char* detail) {
  detachInterrupt(digitalPinToInterrupt(PIN_DRDY));
  acquiring = false; consumed_edge = drdy_count;
  ads::power_down();
  spi.end();
  j1_all_safe();
  bias_on = false; imu_ok = false; imu_rtc = false;
  fault = f;
  Serial.printf("\n# FAULT %s%s%s. Acquisition stopped, bias amplifier off, ADS1299 powered down. Reset the host to restart.\n",
                fault_text(f), detail[0] ? ": " : "", detail);
  last_fault_msg_ms = millis();
}

// Rule 4: switch the bias amplifier off and keep it off until the operator re-arms it.
static void bias_cutoff(int ch, int32_t code) {
  ads::Status st = ads::bias_off();
  bias_on = false; bias_locked = true;
  if (st != ads::OK) { enter_fault(F_CONFIG, ads::status_text(st)); lock_store(true); return; }
  ads::resume_continuous();
  lock_store(true);                      // after the amplifier is off: the flash write takes milliseconds
  uint32_t now = now_us();
  last_edge_us = now; wd_armed = false; wd_arm_us = now + DRDY_START_GRACE_US;
  Serial.printf("\n# FAULT bias_cutoff: channel %d pinned at a rail (code %ld) for %lu ms. Bias amplifier OFF and locked. "
                "Check the electrodes, then send 'a' to re-arm.\n", ch + 1, (long)code, (unsigned long)(RAIL_STUCK_US / 1000));
}

static void rail_check(const uint8_t* f, uint32_t now) {
  uint32_t dt = now - rail_last_us;
  rail_last_us = now;
  if (dt > 10000) dt = 10000;            // a long gap between frames counts as 10 ms at most
  for (int ch = 0; ch < 8; ++ch) {
    int32_t v = ads::sign_extend_24(f + 3 + 3 * ch);
    if (v >= RAIL_CODE || v <= -RAIL_CODE) {
      rail_acc_us[ch] += dt;
      if (rail_acc_us[ch] >= RAIL_STUCK_US) { bias_cutoff(ch, v); return; }
    } else {
      uint32_t leak = dt / RAIL_LEAK_DIVIDER;
      rail_acc_us[ch] = rail_acc_us[ch] > leak ? rail_acc_us[ch] - leak : 0;
    }
  }
}

static void apply(const char* name) {
  if (fault != F_NONE) { Serial.printf("# refused: in FAULT state (%s)\n", fault_text(fault)); return; }
  cfg_name = name;
  if (acquiring) acq_stop();
  ads::Settings eff = cfg;
  if (bias_locked) eff.config3 &= (uint8_t)~ads::CONFIG3_PD_BIAS;
  // The rail detector can only see a bias fault on channels that look at their electrodes.
  // In the shorted-input and test-signal modes it is blind, so the bias amplifier stays off.
  if (eff.chset & ads::CHSET_MUX_MASK) eff.config3 &= (uint8_t)~ads::CONFIG3_PD_BIAS;
  if (eff.config3 & ads::CONFIG3_PD_BIAS) {
    bool connected = ads::bias_electrode_connected();
    Serial.printf("# bias electrode power-up check (BIAS_STAT): %s\n", connected ? "connected" : "NOT connected");
    if (!connected && BIAS_STAT_BLOCKS_BIAS) {
      eff.config3 &= (uint8_t)~ads::CONFIG3_PD_BIAS;
      Serial.println("# bias amplifier left OFF. Attach the bias electrode and send the mode command again.");
    }
  }
  ads::Status st = ads::configure(eff);
  if (st != ads::OK) { enter_fault(F_CONFIG, ads::status_text(st)); return; }
  bias_on = (eff.config3 & ads::CONFIG3_PD_BIAS) != 0;
  acq_start();
  Serial.printf("# mode: %s  CONFIG1=0x%02X CONFIG2=0x%02X CONFIG3=0x%02X CHnSET=0x%02X MISC1=0x%02X gain=%d bias=%s%s\n",
                name, eff.config1, eff.config2, eff.config3, eff.chset, eff.misc1, gain,
                bias_on ? "on" : "off", bias_locked ? " (locked after cutoff, 'a' re-arms)" : "");
}

static void print_version() { Serial.printf("# VERSION %s\n", VERSION); }

// One line the host can read before a recording. locked: RTC/CLKIN mode on and the last checks
// saw 32 kHz. lost: it was locked and two checks in a row were off. unlocked: the 32 kHz clock
// was not confirmed at start-up. no_imu: the IMU is not in use (not found, or FAULT state).
// While the IMU is in use, a line with the full-scale range the firmware wrote comes first, so
// a host can check it against the range it stores with a recording. Does no SPI, so it is safe
// in every state.
static const char* imu_clock_state() {
  if (!imu_ok) return "no_imu";
  if (!imu_rtc) return "unlocked";
  return ts_bad >= 2 ? "lost" : "locked";
}
static void print_imu_clock() {
  if (imu_ok) Serial.printf("# IMURANGE gyro_dps=%d accel_g=%d\n", imu::GYRO_RANGE_DPS, imu::ACCEL_RANGE_G);
  Serial.printf("# IMUCLK %s\n", imu_clock_state());
}

static void help() {
  Serial.println("# CONVEY host (REFERENCE, untested on hardware). n normal | e EEG | s short | t test | c csv | b bin | "
                 "r regs | i imu | k imu clock | v version | a re-arm bias | h help");
}

// 'v' may be the first letter of the word VERSION (the acquisition contract names the command
// that way). The rest of the word must not be read as single-letter commands: "version" would
// otherwise run e, r, s, i, n. Discard input up to the end of the line or 20 ms of silence.
static void swallow_word() {
  uint32_t t0 = millis();
  while (millis() - t0 < 20) {
    if (Serial.available()) { char c = (char)Serial.read(); if (c == '\n' || c == '\r') return; t0 = millis(); }
    else delay(1);
  }
}

static void wait_for_board() {
  uint32_t last_msg = millis() - 2000;
  for (;;) {
    if (board_powered()) {
      delay(RAILS_SETTLE_MS);
      if (board_powered()) return;
    }
    if (millis() - last_msg >= 2000) {
      Serial.println("# waiting: CONVEY board not powered (nCS_IMU reads low). Apply 5 V to J5. No J1 signal is driven high.");
      last_msg = millis();
    }
    while (Serial.available()) { char c = (char)Serial.read(); if (c == 'v' || c == 'V') { print_version(); swallow_word(); } }
    delay(50);
  }
}

void setup() {
  j1_all_safe();                                     // rules 1 and 7: before anything else, also before Serial
#if !(ARDUINO_USB_CDC_ON_BOOT && !ARDUINO_USB_MODE)
  Serial.setTxBufferSize(SERIAL_TX_BUFFER);          // must come before begin()
#endif
  Serial.begin(921600);
#if ARDUINO_USB_CDC_ON_BOOT
  Serial.setTxTimeoutMs(0);                          // native USB: never wait for a host that is not reading
#endif
  delay(300);
  Serial.println("# CONVEY reference host firmware, ESP32-S3, REFERENCE BUILD, NOT TESTED ON HARDWARE");
  print_version();

  wait_for_board();
  Serial.println("# board power detected (nCS_IMU high)");

  spi.begin(PIN_SCLK, PIN_MISO_ADS, PIN_MOSI, -1);
  gpio_set_drive_capability((gpio_num_t)PIN_SCLK, GPIO_DRIVE_CAP_0);   // rule 9: weakest SCLK drive against ringing
  imu::begin(spi);                                   // nCS_IMU high: the first signal driven high
  ads::begin(spi);

  // Rule 3: IMU reset and I2C switched off before the first ADS1299 SPI byte.
  uint8_t who = 0;
  bool locked = false;
  bool imu_present = imu::reset_and_lock_spi(&who, &locked);
  Serial.printf("# ICM-42688-P WHO_AM_I=0x%02X -> %s\n", who, imu_present ? "PASS, I2C interface off, INT1 push-pull" : "not responding");
  if (!locked) {                                     // rule 3: no ADS1299 traffic past an IMU that may still listen on I2C
    enter_fault(F_IMU_LOCK, "the ADS1299 was not powered up");
    return;
  }
  bias_locked = lock_load();
  if (bias_locked) Serial.println("# bias amplifier is LOCKED OFF by an earlier cutoff. Check the electrodes, then send 'a'.");

  Serial.printf("# ADS1299 power-up: nPWDN released, waiting %lu ms for VCAP1\n", (unsigned long)ads::POWERUP_WAIT_MS);
  ads::power_up();                                   // rule 1
  uint8_t id = 0;
  bool ok = ads::check_id(&id);
  Serial.printf("# ADS1299 ID=0x%02X -> %s\n", id, ok ? "PASS (8-ch ADS1299)" : "FAIL");
  if (!ok) {
    if (ads::lines_look_unpowered()) enter_fault(F_ISO_UNPOWERED, "check the isolated supply before anything else");
    else enter_fault(F_ADS_ID, (id == 0x00 || id == 0xFF) ? "no SPI answer (check nCS, SCLK, MISO)" : "unexpected device variant");
    return;
  }

  if (imu_present) {
    imu::configure_1khz();
    if (imu::rreg(imu::REG_GYRO_CONFIG0) != imu::GYRO_CONFIG0_VALUE ||
        imu::rreg(imu::REG_ACCEL_CONFIG0) != imu::ACCEL_CONFIG0_VALUE) {
      enter_fault(F_CONFIG, "IMU range or 1 kHz ODR readback failed");
      return;
    }
    float hz = 0;
    imu_rtc = imu::enable_clkin_checked(&hz);        // rule 3: RTC mode only with a confirmed 32 kHz clock
    Serial.printf("# IMU clock: timestamp counter runs at %.0f counts/s -> %s\n", hz,
                  imu_rtc ? "PASS, RTC/CLKIN mode (32.000 kHz from the board)"
                          : "CLKIN NOT confirmed, RTC mode left off. IMU data is NOT synchronised to the ADC clock");
    imu_ok = true;
  }

  apply(NORMAL_NAME);
  help();
}

static void handle_command(char c) {
  switch (c) {
    case 'v': case 'V': print_version(); swallow_word(); return;
    case 'h': help(); return;
    case 'k': print_imu_clock(); return;
    case 'c': binary = false; Serial.println("# csv"); return;
    case 'b': binary = true;  Serial.println("# binary"); return;
    default: break;
  }
  if (fault != F_NONE) return;            // nothing below may touch the board in the FAULT state
  switch (c) {
    case 'n': cfg = normal_settings(); gain = 12; apply(NORMAL_NAME); break;
    case 'e': cfg = ads::Settings{}; cfg.config1 = ads::CONFIG1_250SPS; cfg.chset = ads::CHSET_G24_NORMAL;
              cfg.misc1 = ads::MISC1_SRB1; gain = 24; apply("EEG gain24 250SPS SRB1"); break;
    case 's': cfg = ads::Settings{}; cfg.config3 = ads::CONFIG3_REF_ONLY; cfg.chset = ads::CHSET_G12_SHORT; gain = 12;
              apply("shorted-input noise test (Step 4): expect ~0.65 uVrms = ~14.5 codes rms"); break;
    case 't': cfg = ads::Settings{}; cfg.config2 = ads::CONFIG2_TEST_ON; cfg.chset = ads::CHSET_G12_TEST; gain = 12;
              apply("internal test signal (Step 5): +/-1.875 mV square, 0.977 Hz"); break;
    case 'a': if (bias_locked) { bias_locked = false; lock_store(false); Serial.println("# bias amplifier re-armed by operator"); apply(cfg_name); }
              else Serial.println("# bias amplifier is not locked"); break;
    case 'r': acq_stop(); ads::dump_registers(Serial); acq_start(); break;
    case 'i': { imu::Sample s; uint8_t w; ts_step = 0; ts_have_prev = false;
                bool idok = imu::check_id(&w); bool rd = imu::read(s);
                Serial.printf("# IMU WHO_AM_I=0x%02X %s  a=%d,%d,%d g=%d,%d,%d t=%d %s\n", w, idok ? "ok" : "BAD",
                              s.ax, s.ay, s.az, s.gx, s.gy, s.gz, s.temp_raw, rd ? "" : "(no data)"); break; }
    default: break;
  }
}

// Rule 6: once a second, latch the IMU timestamp counter and compare its rate with the host
// clock. Strobe immediately after an IMU read, use phases 1/2/3 to select/read/restore.
// A sequence gap cancels a partial watch before any subsequent bank-0 sample read.
static void imu_clock_watch(uint16_t phase) {
  switch (ts_step) {
    case 0:
      if (phase == 0 && millis() - ts_last_ms >= 1000) {
        imu::tmst_strobe(); ts_cur_us = now_us(); ts_last_ms = millis(); ts_step = 1;
      }
      break;
    case 1: imu::select_bank(1); ts_step = 2; break;
    case 2: ts_cur_cnt = imu::tmst_read_bank1(); ts_step = 3; break;
    case 3: {
      imu::select_bank(0); ts_step = 0;
      if (ts_have_prev) {
        float hz = (float)((ts_cur_cnt - ts_prev_cnt) & 0xFFFFF) * 1.0e6f / (float)(uint32_t)(ts_cur_us - ts_prev_us);
        bool good = hz > imu::CLKIN_HZ * (1.0f - imu::CLKIN_TOLERANCE) && hz < imu::CLKIN_HZ * (1.0f + imu::CLKIN_TOLERANCE);
        if (good) {
          if (ts_bad >= 2) Serial.println("\n# IMU clock back at 32 kHz");
          ts_bad = 0;
        } else if (ts_bad < 2 && ++ts_bad == 2) {
          Serial.printf("\n# WARN imu_clkin_lost: IMU timestamp counter at %.0f counts/s, expected 32000. "
                        "IMU data is NOT synchronised to the ADC clock\n", hz);
        }
      }
      ts_prev_cnt = ts_cur_cnt; ts_prev_us = ts_cur_us; ts_have_prev = true;
      break;
    }
  }
}

void loop() {
  if (Serial.available()) handle_command((char)Serial.read());

  if (fault != F_NONE) {                  // latched: repeat the reason so a late terminal still sees it
    if (millis() - last_fault_msg_ms >= 5000) {
      Serial.printf("# FAULT %s. Board power: %s. Reset the host to restart.\n", fault_text(fault),
                    gpio_get_level((gpio_num_t)PIN_CS_IMU) ? "present" : "absent");
      last_fault_msg_ms = millis();
    }
    delay(10);
    return;
  }
  if (!acquiring) return;

  const uint32_t edge = drdy_count;
  if (edge != consumed_edge) {
    consumed_edge = edge;
    edge_seq[head] = (uint16_t)edge;
    uint16_t next = (head + 1) % RING;
    if (next == tail) { overrun = overrun + 1; tail = (tail + 1) % RING; }   // drop oldest
    if (ads::read_frame(ring[head])) {
      frames_read++; bad_run = 0;
      const uint8_t* f = ring[head];
      head = next;
      if (bias_on) { rail_check(f, now_us()); if (fault != F_NONE) return; }
    } else {
      bad_status++;                       // status word did not start with 1100: frame not passed on, but counted
      // Unreadable frames hide a pinned channel from the bias cutoff, so a run of them is a fault.
      if (++bad_run >= BAD_STATUS_LIMIT) { enter_fault(F_BAD_DATA, "the bias cutoff cannot see the channels"); return; }
    }
  }

  // The stream uses the accepted DRDY index, including across bad ADS status and ring loss.
  if (tail != head) {
    const uint16_t seq = edge_seq[tail];
    const uint8_t* f = ring[tail];
    tail = (tail + 1) % RING;
    imu::Sample s{}; bool have_imu = false;
    const uint16_t phase = seq % 4;
    if (ts_step && ts_step != phase) {
      imu::select_bank(0);
      ts_step = 0;
    }
    if (imu_ok && phase == 0) have_imu = imu::read(s);
    if (imu_rtc) imu_clock_watch(phase);

    if (binary) {
      BinFrame bf; bf.seq = seq;
      memcpy(bf.ads, f, 27);
      memset(bf.imu, 0, 14);
      if (have_imu) {
        int16_t v[7] = {s.temp_raw, s.ax, s.ay, s.az, s.gx, s.gy, s.gz};
        for (int i = 0; i < 7; ++i) { bf.imu[2 * i] = (uint8_t)(v[i] >> 8); bf.imu[2 * i + 1] = (uint8_t)v[i]; }
      }
      bf.crc = crc8_maxim((const uint8_t*)&bf.seq, 2 + 27 + 14);
      emit((const uint8_t*)&bf, sizeof(bf));
    } else {
      // CSV: seq, loff_stat(hex), ch1..ch8 in microvolts, [ax ay az gx gy gz]
      float uv = lsb_nV(gain) / 1000.0f;
      // A line is about 85 bytes, up to about 160. This is for bring-up at a terminal: no
      // serial port setting carries it at 4 kSPS without dropped lines (see the README).
      char line[224];
      int n = snprintf(line, sizeof line, "%u,%02X%02X", seq, f[0], f[1]);
      for (int ch = 0; ch < 8; ++ch) n += snprintf(line + n, sizeof line - n, ",%.3f", ads::sign_extend_24(f + 3 + 3 * ch) * uv);
      if (have_imu) n += snprintf(line + n, sizeof line - n, ",%d,%d,%d,%d,%d,%d", s.ax, s.ay, s.az, s.gx, s.gy, s.gz);
      line[n++] = '\n';
      emit((const uint8_t*)line, (size_t)n);
    }
  }

  // Rule 6, DRDY watchdog. The interrupt records the time of every accepted edge, so a slow
  // serial port cannot trip this by itself. Read the edge time first, then the clock.
  uint32_t last = last_edge_us;
  uint32_t now = now_us();
  // Compare the deadline only during startup. A signed deadline check becomes
  // negative again after 2^31 us, well within one paced recording.
  if (!wd_armed && (int32_t)(now - wd_arm_us) >= 0) wd_armed = true;
  if (wd_armed && (uint32_t)(now - last) > wd_limit_us) {
    bool unpowered = ads::lines_look_unpowered();
    enter_fault(unpowered ? F_ISO_UNPOWERED : F_DRDY_LOST, unpowered ? "" : "no DRDY edge for 8 frame periods");
    return;
  }

  // Once a second: DRDY rate (bring-up Step 3 expects 4000 +/- 1 Hz at CONFIG1 0x92)
  if ((uint32_t)(now - last_rate_us) >= 1000000) {
    uint32_t count = drdy_count;
    float hz = (float)(count - last_rate_count) * 1.0e6f / (float)(uint32_t)(now - last_rate_us);
    float expect = 1.0e6f / (float)period_us;
    bool rate_ok = hz > expect * 0.98f && hz < expect * 1.02f;
    static uint32_t last_dropped = 0;
    bool dropping = tx_dropped != last_dropped;
    last_dropped = tx_dropped;
    if (!binary || !rate_ok || dropping) {
      char msg[256];
      int n = snprintf(msg, sizeof msg, "%s# drdy %.0f Hz (expected %.0f)%s  not read %lu  rejected edges %lu  bad status %lu  overrun %lu  tx dropped %lu%s\n",
                    binary ? "\n" : "", hz, expect, rate_ok ? "" : "  WARN rate out of tolerance",
                    (unsigned long)(count - frames_read - bad_status), (unsigned long)drdy_rejected,
                    (unsigned long)bad_status, (unsigned long)overrun, (unsigned long)tx_dropped,
                    dropping ? "  WARN serial port too slow, frames dropped" : "");
      if (n > (int)sizeof msg - 1) n = sizeof msg - 1;
      uint32_t keep = tx_dropped;
      emit((const uint8_t*)msg, (size_t)n, 0);         // uses the reserved space, never blocks
      tx_dropped = keep;                               // a status line is not a data frame
    }
    last_rate_count = count; last_rate_us = now;
  }
}
