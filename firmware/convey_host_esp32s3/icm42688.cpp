// SPDX-License-Identifier: MIT
// REFERENCE FIRMWARE: compiles, NOT tested on hardware (board not yet fabricated).
#include "icm42688.h"
#include "pins.h"
#include "driver/gpio.h"
#include "esp_timer.h"

namespace imu {

static SPIClass* s_spi = nullptr;
static const SPISettings kSpi(4000000, MSBFIRST, SPI_MODE3);   // ICM-42688-P: SPI mode 0 or 3, <= 24 MHz

static inline void cs_low()  { digitalWrite(PIN_CS_IMU, LOW); }
static inline void cs_high() { digitalWrite(PIN_CS_IMU, HIGH); }
static inline void select_miso() { spiAttachMISO(s_spi->bus(), PIN_MISO_IMU); }

// nCS_IMU is the first J1 signal the host drives high (rule 3: before any SPI
// transaction and before the ADS1299 is touched). The output level is set before the pin
// becomes an output so that it does not dip low. IMU_INT1 stays a plain input: the IMU end is
// switched to push-pull in reset_and_lock_spi(), so the line is always driven.
void begin(SPIClass& spi) {
  s_spi = &spi;
  gpio_set_level((gpio_num_t)PIN_CS_IMU, 1);
  pinMode(PIN_CS_IMU, OUTPUT); cs_high();
  pinMode(PIN_IMU_INT1, INPUT);
}

uint8_t rreg(uint8_t reg) {
  select_miso();
  s_spi->beginTransaction(kSpi); cs_low();
  s_spi->transfer(0x80 | reg);
  uint8_t v = s_spi->transfer(0x00);
  cs_high(); s_spi->endTransaction();
  return v;
}

void wreg(uint8_t reg, uint8_t val) {
  select_miso();
  s_spi->beginTransaction(kSpi); cs_low();
  s_spi->transfer(reg & 0x7F); s_spi->transfer(val);
  cs_high(); s_spi->endTransaction();
}

bool check_id(uint8_t* raw) {
  wreg(REG_BANK_SEL, 0);
  uint8_t v = rreg(REG_WHO_AM_I);
  if (raw) *raw = v;
  return v == WHO_AM_I_EXPECTED;
}

// Rule 3. The IMU shares SCLK and MOSI with the ADS1299. After a reset its I2C
// interface is enabled again, and traffic meant for the ADS1299 could be decoded by it, so:
//   DEVICE_CONFIG (0x11) bit 0 = 1   soft reset, then wait at least 1 ms (DS-000347 §14.1)
//   INTF_CONFIG0  (0x4C) |= 0x03     UI_SIFS_CFG = 11, "Disable I2C" (p. 75)
//   INT_CONFIG    (0x14) bit 1 = 1   INT1 push-pull (reset value is open drain, §14.3; the board
//                                    has no pull-up on IMU_INT1)
bool reset_and_lock_spi(uint8_t* who, bool* locked_out) {
  wreg(REG_BANK_SEL, 0);
  wreg(REG_DEVICE_CONFIG, 0x01);
  delay(2);
  wreg(REG_BANK_SEL, 0);
  uint8_t ic0 = rreg(REG_INTF_CONFIG0);
  wreg(REG_INTF_CONFIG0, ic0 | 0x03);
  wreg(REG_INT_CONFIG, 0x02);
  bool locked = (rreg(REG_INTF_CONFIG0) & 0x03) == 0x03;
  if (locked_out) *locked_out = locked;
  return check_id(who) && locked;
}

// TMST_CONFIG (0x54, p. 81), reset value 0x23:
//   bit 5 reserved (kept at its reset value 1)   bit 4 TMST_TO_REGS_EN = 1 (TMST_VALUE readable)
//   bit 3 TMST_RES = 1                           bit 0 TMST_EN = 1
// TMST_RES = 1 means one count per CLKIN period in RTC mode: exactly 32 counts per ms at
// 32.000 kHz, no 32.768/32.000 = 1.024 scaling (the scaling trap is in the bring-up plan, Step 9).
void configure_100hz() {
  wreg(REG_BANK_SEL, 0);
  wreg(REG_TMST_CONFIG, 0x39);
  // Full scale: the sensor noise (0.028 dps and 0.65 mg RMS in 100 Hz, DS-000347 p. 11 and 12) is
  // above one count at these ranges, so a narrower range would only resolve noise, while ±2 g
  // would leave 1 g of headroom on the axis that carries gravity.
  wreg(REG_GYRO_CONFIG0,  0x48);            // FS_SEL 010 = ±500 dps, 65.5 LSB per dps (p. 77), ODR 1000 = 100 Hz
  wreg(REG_ACCEL_CONFIG0, 0x48);            // FS_SEL 010 = ±4 g, 8192 LSB per g (p. 78),      ODR 1000 = 100 Hz
  wreg(REG_PWR_MGMT0, 0x0F);                // gyro + accel low-noise mode
  delay(45);                                // gyro start-up: do not access registers for >= 200 us; data valid after ~45 ms
}

void tmst_strobe() { wreg(REG_SIGNAL_PATH_RESET, 0x04); }   // TMST_STROBE (p. 73)
void select_bank(uint8_t b) { wreg(REG_BANK_SEL, b); }

uint32_t tmst_read_bank1() {
  uint8_t b[3];
  select_miso();
  s_spi->beginTransaction(kSpi); cs_low();
  s_spi->transfer(0x80 | REG_TMSTVAL0);
  for (int i = 0; i < 3; ++i) b[i] = s_spi->transfer(0x00);
  cs_high(); s_spi->endTransaction();
  return ((uint32_t)(b[2] & 0x0F) << 16) | ((uint32_t)b[1] << 8) | b[0];
}

static uint32_t strobe_and_read(uint32_t* host_us) {
  tmst_strobe();
  *host_us = (uint32_t)esp_timer_get_time();
  select_bank(1);
  uint32_t v = tmst_read_bank1();
  select_bank(0);
  return v;
}

static void set_rtc_mode(bool on) {
  wreg(REG_BANK_SEL, 0);
  uint8_t ic1 = rreg(REG_INTF_CONFIG1);
  wreg(REG_INTF_CONFIG1, on ? (uint8_t)((ic1 & ~0x03) | 0x04 | 0x01)   // RTC_MODE=1, CLKSEL=01 (PLL when available, else RC)
                            : (uint8_t)(ic1 & ~0x04));
  wreg(REG_BANK_SEL, 1);
  uint8_t ic5 = rreg(REG_INTF_CONFIG5);
  wreg(REG_INTF_CONFIG5, on ? (uint8_t)((ic5 & ~0x06) | 0x04)          // PIN9_FUNCTION = 10 -> CLKIN
                            : (uint8_t)(ic5 & ~0x06));
  wreg(REG_BANK_SEL, 0);
}

// Rule 3, last item, and bring-up plan Step 9 / DS-000347 §12.7 "RTC (CLKIN) mode".
// The firmware cannot see pin 9 before RTC mode is on, so the confirmation has two parts. The
// caller only gets here after the ADS1299 answered, which means the isolated side is powered and
// its oscillator runs. Then RTC mode is switched on and the timestamp counter is measured against
// the host clock for 100 ms. Anything other than 32 kHz switches RTC mode off again, so the IMU
// never stays in RTC mode without a confirmed clock.
bool enable_clkin_checked(float* measured_hz) {
  set_rtc_mode(true);
  delay(20);
  uint32_t t0, t1;
  uint32_t v0 = strobe_and_read(&t0);
  delay(100);
  uint32_t v1 = strobe_and_read(&t1);
  float hz = (float)((v1 - v0) & 0xFFFFF) * 1.0e6f / (float)(t1 - t0);
  if (measured_hz) *measured_hz = hz;
  bool ok = hz > CLKIN_HZ * (1.0f - CLKIN_TOLERANCE) && hz < CLKIN_HZ * (1.0f + CLKIN_TOLERANCE);
  if (!ok) set_rtc_mode(false);
  return ok;
}

bool read(Sample& s) {
  uint8_t b[14];
  select_miso();
  s_spi->beginTransaction(kSpi); cs_low();
  s_spi->transfer(0x80 | REG_TEMP_DATA1);
  for (int i = 0; i < 14; ++i) b[i] = s_spi->transfer(0x00);
  cs_high(); s_spi->endTransaction();
  auto be16 = [](const uint8_t* p) { return (int16_t)(((uint16_t)p[0] << 8) | p[1]); };
  s.temp_raw = be16(b);
  s.ax = be16(b + 2);  s.ay = be16(b + 4);  s.az = be16(b + 6);
  s.gx = be16(b + 8);  s.gy = be16(b + 10); s.gz = be16(b + 12);
  return !(s.ax == -32768 && s.ay == -32768 && s.az == -32768);   // 0x8000 = invalid/not ready
}

}  // namespace imu
