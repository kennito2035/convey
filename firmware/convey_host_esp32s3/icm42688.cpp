// SPDX-License-Identifier: MIT
// REFERENCE FIRMWARE: compiles, NOT tested on hardware (board not yet fabricated).
#include "icm42688.h"
#include "pins.h"

namespace imu {

static SPIClass* s_spi = nullptr;
static const SPISettings kSpi(4000000, MSBFIRST, SPI_MODE3);   // ICM-42688-P: SPI mode 0 or 3, <= 24 MHz

static inline void cs_low()  { digitalWrite(PIN_CS_IMU, LOW); }
static inline void cs_high() { digitalWrite(PIN_CS_IMU, HIGH); }
static inline void select_miso() { spiAttachMISO(s_spi->bus(), PIN_MISO_IMU); }

void begin(SPIClass& spi) {
  s_spi = &spi;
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

// Bring-up plan Step 9 / DS-000347 §12.7 "RTC (CLKIN) mode":
//   INTF_CONFIG1 (bank 0, 0x4D) bit 2 RTC_MODE = 1      -> use external 32 kHz clock
//   INTF_CONFIG5 (bank 1, 0x7B) bits 2:1 PIN9_FUNCTION = 10 -> pin 9 = CLKIN
//   TMST_CONFIG  (bank 0, 0x54) TMST_RES = 1 -> 1 RTC period per count: exactly 32 counts/ms at 32.000 kHz,
//   no 32.768/32.000 = 1.024 scaling needed (the scaling trap is documented in the bring-up plan, Step 9).
bool configure_clkin_100hz() {
  wreg(REG_BANK_SEL, 0);
  wreg(REG_DEVICE_CONFIG, 0x01);            // soft reset
  delay(2);
  wreg(REG_BANK_SEL, 0);
  uint8_t ic1 = rreg(REG_INTF_CONFIG1);
  wreg(REG_INTF_CONFIG1, (ic1 & ~0x03) | 0x04 | 0x01);   // RTC_MODE=1, CLKSEL=01 (PLL when available, else RC)
  wreg(REG_BANK_SEL, 1);
  uint8_t ic5 = rreg(REG_INTF_CONFIG5);
  wreg(REG_INTF_CONFIG5, (ic5 & ~0x06) | 0x04);          // PIN9_FUNCTION = 10 -> CLKIN
  wreg(REG_BANK_SEL, 0);
  wreg(REG_TMST_CONFIG, 0x29);              // TMST_TO_REGS_EN=1, TMST_RES=1 (bit3), TMST_EN=1
  wreg(REG_GYRO_CONFIG0,  0x68);            // ±2000 dps (000), ODR 100 Hz (1000)
  wreg(REG_ACCEL_CONFIG0, 0x68);            // ±16 g (000),  ODR 100 Hz (1000)
  wreg(REG_PWR_MGMT0, 0x0F);                // gyro + accel low-noise mode
  delay(45);                                // gyro start-up: do not access registers for >= 200 us; data valid after ~45 ms
  return check_id();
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
