// SPDX-License-Identifier: MIT
// ADS1299 driver (TI SBAS499C). Register values follow CONVEY's bring-up plan
// (hardware/docs/10_bringup_plan.md) and acquisition contract (08_stage2_contract.md).
// REFERENCE FIRMWARE: compiles, NOT tested on hardware.
#pragma once
#include <Arduino.h>
#include <SPI.h>

namespace ads {

// --- SPI commands (SBAS499C §9.5.2) ---
enum : uint8_t {
  CMD_WAKEUP = 0x02, CMD_STANDBY = 0x04, CMD_RESET = 0x06, CMD_START = 0x08, CMD_STOP = 0x0A,
  CMD_RDATAC = 0x10, CMD_SDATAC = 0x11, CMD_RDATA = 0x12, CMD_RREG = 0x20, CMD_WREG = 0x40
};
// --- registers (§9.6) ---
enum : uint8_t {
  REG_ID = 0x00, REG_CONFIG1 = 0x01, REG_CONFIG2 = 0x02, REG_CONFIG3 = 0x03, REG_LOFF = 0x04,
  REG_CH1SET = 0x05, /* CH2SET..CH8SET = 0x06..0x0C */
  REG_BIAS_SENSP = 0x0D, REG_BIAS_SENSN = 0x0E, REG_LOFF_SENSP = 0x0F, REG_LOFF_SENSN = 0x10,
  REG_LOFF_FLIP = 0x11, REG_LOFF_STATP = 0x12, REG_LOFF_STATN = 0x13, REG_GPIO = 0x14,
  REG_MISC1 = 0x15, REG_MISC2 = 0x16, REG_CONFIG4 = 0x17
};

// --- CONVEY defaults (bring-up plan Step 4 / contract §1-2) ---
constexpr uint8_t CONFIG1_4KSPS   = 0x92;  // DR=010 -> fMOD/256 = 4000 SPS, daisy off, CLK out off
constexpr uint8_t CONFIG1_250SPS  = 0x96;  // DR=110 -> 250 SPS (EEG)
constexpr uint8_t CONFIG2_TEST_OFF= 0xC0;  // internal test signal off
constexpr uint8_t CONFIG2_TEST_ON = 0xD0;  // INT_CAL=1: internal test signal, ±1 mV (VREF/2.4 MV), 1 Hz
constexpr uint8_t CONFIG3_REF_BIAS= 0xEC;  // PD_REFBUF=1, BIASREF_INT=1, PD_BIAS=1 (bias amp on, ref on)
constexpr uint8_t CONFIG3_REF_ONLY= 0xE0;  // reference on, bias amp off (noise-floor test)
constexpr uint8_t CHSET_G12_NORMAL= 0x50;  // PD=0, GAIN=101 (12), SRB2=0, MUX=000 normal electrode input
constexpr uint8_t CHSET_G12_SHORT = 0x51;  // MUX=001 input short  (Step 4 noise floor)
constexpr uint8_t CHSET_G12_TEST  = 0x55;  // MUX=101 test signal  (Step 5)
constexpr uint8_t CHSET_G24_NORMAL= 0x60;  // GAIN=110 (24) for EEG
constexpr uint8_t MISC1_SRB1      = 0x20;  // SRB1=1: route SRB1 to all negative inputs (EEG reference)
constexpr uint8_t BIAS_SENS_ALL   = 0xFF;  // all channels into the bias derivation

struct Settings {
  uint8_t config1 = CONFIG1_4KSPS;
  uint8_t config2 = CONFIG2_TEST_OFF;
  uint8_t config3 = CONFIG3_REF_BIAS;
  uint8_t chset   = CHSET_G12_NORMAL;   // written to CH1SET..CH8SET
  uint8_t misc1   = 0x00;               // 0x20 for SRB1 (EEG)
  uint8_t bias_sensp = BIAS_SENS_ALL, bias_sensn = BIAS_SENS_ALL;
  uint8_t loff = 0x00, loff_sensp = 0x00, loff_sensn = 0x00;  // lead-off off by default
};

constexpr int FRAME_BYTES = 27;  // 3 status + 8 x 3 bytes (RDATAC, 8 channels)

void begin(SPIClass& spi);              // configures pins; does NOT power up
void power_up();                        // bring-up plan Steps 1-2 sequence (blocking ~1.3 s)
bool check_id(uint8_t* raw = nullptr);  // (ID & 0x1F) == 0x1E
void configure(const Settings& s);      // SDATAC, WREG all, no START
void start_continuous();                // START high + RDATAC
void stop_continuous();                 // SDATAC + START low
bool read_frame(uint8_t* out27);        // one 27-byte frame (call after DRDY falling edge)
uint8_t rreg(uint8_t reg);
void wreg(uint8_t reg, uint8_t val);
void dump_registers(Print& out);
int32_t sign_extend_24(const uint8_t* p);  // big-endian 24-bit -> int32

}  // namespace ads
