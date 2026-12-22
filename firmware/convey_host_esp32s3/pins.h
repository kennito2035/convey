// SPDX-License-Identifier: MIT
// CONVEY reference host firmware, J1 <-> ESP32-S3 pin map.
// REFERENCE FIRMWARE: compiles, NOT tested on hardware (board not yet fabricated).
#pragma once
#include <Arduino.h>

// J1 (1x15, 2.54 mm) on the CONVEY board -> ESP32-S3 GPIO (works on Waveshare ESP32-S3-Zero
// 18-pin side headers and ESP32-S3-DevKitC-1; avoids ESP32-S3-Zero underside pad GPIO 14)
//  J1.1  NOT CONNECTED (see below)    J1.9   nPWDN        -> GPIO 7
//  J1.2  GND_HOST    -> GND           J1.10  START        -> GPIO 6
//  J1.3  SPI_SCLK    -> GPIO 12       J1.11  CLKSEL_H     -> GPIO 5  (always LOW = on-board 2.048 MHz oscillator)
//  J1.4  SPI_MOSI    -> GPIO 11       J1.12  nCS_IMU      -> GPIO 4
//  J1.5  SPI_MISO    -> GPIO 13       J1.13  IMU_INT1     -> GPIO 3
//  J1.6  nCS (ADS)   -> GPIO 10       J1.14  SPI_MISO_IMU -> GPIO 2
//  J1.7  nDRDY       -> GPIO 9        J1.15  GND_HOST     -> GND
//  J1.8  nRESET      -> GPIO 8
//
// J1.1: leave it OPEN. Never wire it to the ESP32 3V3 pin. The board makes its own host-side
// 3.3 V from the 5 V on J5; with JP3 open (the default) J1.1 is not connected to anything, and
// with JP3 bridged it becomes a 3.3 V OUTPUT of the board. The host shares ground and signals only.
//
// The ADC and the IMU have SEPARATE MISO lines (hardware/docs/08_acquisition_contract.md §17): the
// ADS1299 DOUT reaches J1 through an isolator output that is push-pull and has no enable, so it
// drives its line all the time. We keep one FSPI peripheral and re-attach the MISO input pin before
// talking to each device (spiAttachMISO), reading the IMU only between DRDY frames.

static const int PIN_SCLK     = 12;
static const int PIN_MOSI     = 11;
static const int PIN_MISO_ADS = 13;
static const int PIN_CS_ADS   = 10;
static const int PIN_DRDY     = 9;
static const int PIN_RESET    = 8;
static const int PIN_PWDN     = 7;
static const int PIN_START    = 6;
static const int PIN_CLKSEL   = 5;
static const int PIN_CS_IMU   = 4;
static const int PIN_IMU_INT1 = 3;
static const int PIN_MISO_IMU = 2;

// Safe state of the J1 harness: every signal the host drives is LOW, everything else is an
// input without a pull resistor. Call it as the first statement of setup() and on every fault.
//  - The ADS1299 wants all digital inputs low before its supplies are up (SBAS499C §11.1).
//  - A pin driven high into an unpowered board can back-power the isolators.
//  - nCS_IMU is left as an input on purpose: the board's own 10 k pull-up (R65) holds it high
//    whenever the board is powered, and the host reads it to learn whether the board is powered.
// If the SPI peripheral is running, call SPI.end() first so these pins are plain GPIO again.
inline void j1_all_safe() {
  static const int outs[] = {PIN_PWDN, PIN_RESET, PIN_START, PIN_CLKSEL, PIN_CS_ADS, PIN_SCLK, PIN_MOSI};
  for (int p : outs) { pinMode(p, OUTPUT); digitalWrite(p, LOW); }
  static const int ins[] = {PIN_CS_IMU, PIN_DRDY, PIN_MISO_ADS, PIN_MISO_IMU, PIN_IMU_INT1};
  for (int p : ins) pinMode(p, INPUT);
}
