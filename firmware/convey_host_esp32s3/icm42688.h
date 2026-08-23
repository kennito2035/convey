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
  REG_INTF_CONFIG0 = 0x4C, REG_INTF_CONFIG1 = 0x4D, REG_PWR_MGMT0 = 0x4E, REG_GYRO_CONFIG0 = 0x4F,
  REG_ACCEL_CONFIG0 = 0x50, REG_TMST_CONFIG = 0x54, REG_WHO_AM_I = 0x75, REG_BANK_SEL = 0x76
};
// bank 1
enum : uint8_t { REG_INTF_CONFIG5 = 0x7B };

constexpr uint8_t WHO_AM_I_EXPECTED = 0x47;   // DS-000347 §14.35

struct Sample { int16_t ax, ay, az, gx, gy, gz; int16_t temp_raw; };

void begin(SPIClass& spi);
bool check_id(uint8_t* raw = nullptr);
// RTC mode + CLKIN on pin 9 + gyro/accel in low-noise mode at 100 Hz ODR (DS-000347 §12.7, §14.36, §15.x)
bool configure_clkin_100hz();
bool read(Sample& s);         // 14 bytes from TEMP_DATA1: temp(2) accel(6) gyro(6), big-endian
uint8_t rreg(uint8_t reg);
void wreg(uint8_t reg, uint8_t val);

}  // namespace imu
