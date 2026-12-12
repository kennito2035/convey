// SPDX-License-Identifier: MIT
// Serial frame formats for the CONVEY host. REFERENCE FIRMWARE: compiles, NOT tested on hardware.
#pragma once
#include <Arduino.h>

// Binary frame (mode 'b'):  A5 5A | seq16 LE | ads[27] | imu[14] | crc8
//   ads[27]  = ADS1299 RDATAC frame as received (3 status bytes + 8 x 24-bit big-endian samples)
//   imu[14]  = temp(2) ax ay az gx gy gz (int16 big-endian), all zero if the IMU was not read this tick
//   crc8     = CRC-8/MAXIM (poly 0x31 reflected) over seq..imu
struct __attribute__((packed)) BinFrame {
  uint8_t  sync0 = 0xA5, sync1 = 0x5A;
  uint16_t seq;
  uint8_t  ads[27];
  uint8_t  imu[14];
  uint8_t  crc;
};

inline uint8_t crc8_maxim(const uint8_t* d, size_t n) {
  uint8_t c = 0;
  while (n--) { c ^= *d++; for (int i = 0; i < 8; ++i) c = (c & 1) ? (c >> 1) ^ 0x8C : (c >> 1); }
  return c;
}

// ADC scaling (hardware/docs/08_acquisition_contract.md §2): LSB = 2*VREF/gain/2^24, VREF = 4.5 V
inline float lsb_nV(int gain) { return 2.0f * 4.5e9f / (float)gain / 16777216.0f; }   // gain 12 -> 44.70 nV
