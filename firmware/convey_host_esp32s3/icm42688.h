// SPDX-License-Identifier: MIT
// ICM-42688-P driver, minimal (TDK DS-000347 v1.6). CONVEY feeds the IMU a 32.000 kHz CLKIN derived
// from the ADS1299's 2.048 MHz oscillator (÷64), so RTC mode is enabled and timestamps are exact.
// REFERENCE FIRMWARE: compiles, NOT tested on hardware.
#pragma once
#include <Arduino.h>
#include <SPI.h>

namespace imu {

// bank 0
enum : uint8_t {
  REG_DEVICE_CONFIG = 0x11, REG_INT_CONFIG = 0x14, REG_TEMP_DATA1 = 0x1D, REG_ACCEL_DATA_X1 = 0x1F,
  REG_SIGNAL_PATH_RESET = 0x4B,
  REG_INTF_CONFIG0 = 0x4C, REG_INTF_CONFIG1 = 0x4D, REG_PWR_MGMT0 = 0x4E, REG_GYRO_CONFIG0 = 0x4F,
  REG_ACCEL_CONFIG0 = 0x50, REG_TMST_CONFIG = 0x54, REG_WHO_AM_I = 0x75, REG_BANK_SEL = 0x76
};
// bank 1
enum : uint8_t { REG_TMSTVAL0 = 0x62, REG_INTF_CONFIG5 = 0x7B };

constexpr uint8_t WHO_AM_I_EXPECTED = 0x47;   // DS-000347 §14.35

// With RTC mode on and TMST_RES = 1 the timestamp counter advances once per CLKIN period
// (DS-000347 §12.7), so it counts at the CLKIN frequency: 32 000 per second on this board.
// Full-scale selection, the one place it is defined. FS_SEL is bits 7:5 of GYRO_CONFIG0 (p. 77)
// and ACCEL_CONFIG0 (p. 78): gyro range = 2000 dps >> FS_SEL, accelerometer range = 16 g >> FS_SEL.
// Bits 3:0 = 1000 select 100 Hz.
constexpr uint8_t GYRO_CONFIG0_VALUE  = 0x48;   // FS_SEL 010 = ±500 dps, 65.5 LSB per dps
constexpr uint8_t ACCEL_CONFIG0_VALUE = 0x48;   // FS_SEL 010 = ±4 g, 8192 LSB per g
constexpr int GYRO_RANGE_DPS = 2000 >> (GYRO_CONFIG0_VALUE >> 5);
constexpr int ACCEL_RANGE_G  = 16 >> (ACCEL_CONFIG0_VALUE >> 5);
constexpr float CLKIN_HZ = 32000.0f;
constexpr float CLKIN_TOLERANCE = 0.02f;      // accept 31 360 to 32 640 counts per second

struct Sample { int16_t ax, ay, az, gx, gy, gz; int16_t temp_raw; };

void begin(SPIClass& spi);    // drives nCS_IMU high. Call only when the board is known to be powered.
bool check_id(uint8_t* raw = nullptr);
// Soft reset, wait, then switch the I2C interface off (INTF_CONFIG0 |= 0x03) and make INT1
// push-pull. MUST run before any ADS1299 SPI traffic, and again after every soft reset.
// Returns true when WHO_AM_I is right and the I2C-off bits read back; *locked reports the
// readback alone. Without a confirmed lock the ADS1299 must not be addressed.
bool reset_and_lock_spi(uint8_t* who = nullptr, bool* locked = nullptr);
void configure_100hz();       // gyro ±500 dps, accel ±4 g, low-noise, 100 Hz, timestamp registers on. Internal clock.
// RTC mode on, then measure the timestamp counter against the host clock for 100 ms. If it does
// not count at 32 kHz, RTC mode is switched off again and false is returned.
bool enable_clkin_checked(float* measured_hz = nullptr);
bool read(Sample& s);         // 14 bytes from TEMP_DATA1: temp(2) accel(6) gyro(6), big-endian
uint8_t rreg(uint8_t reg);
void wreg(uint8_t reg, uint8_t val);

// Timestamp counter access, one short SPI transaction each, for the run-time clock watchdog.
void tmst_strobe();           // bank 0: latch the counter into TMSTVAL
void select_bank(uint8_t b);
uint32_t tmst_read_bank1();   // bank 1 must be selected: 20-bit latched value

}  // namespace imu
