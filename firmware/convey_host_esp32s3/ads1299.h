// SPDX-License-Identifier: MIT
// ADS1299 driver (TI SBAS499C). Register values follow CONVEY's bring-up plan
// (hardware/docs/10_bringup_plan.md) and acquisition contract (hardware/docs/08_acquisition_contract.md).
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
constexpr uint8_t CONFIG2_TEST_ON = 0xD0;  // INT_CAL=1: internal test signal, ±1.875 mV ((VREFP - VREFN) / 2400), 0.977 Hz (f_CLK / 2^21)
constexpr uint8_t CONFIG3_REF_BIAS= 0xEC;  // PD_REFBUF=1, BIASREF_INT=1, PD_BIAS=1 (bias amp on, ref on)
constexpr uint8_t CONFIG3_REF_ONLY= 0xE0;  // reference on, bias amp off (noise-floor test)
constexpr uint8_t CHSET_G12_NORMAL= 0x50;  // PD=0, GAIN=101 (12), SRB2=0, MUX=000 normal electrode input
constexpr uint8_t CHSET_G12_SHORT = 0x51;  // MUX=001 input short  (Step 4 noise floor)
constexpr uint8_t CHSET_G12_TEST  = 0x55;  // MUX=101 test signal  (Step 5)
constexpr uint8_t CHSET_G24_NORMAL= 0x60;  // GAIN=110 (24) for EEG
constexpr uint8_t CHSET_MUX_MASK  = 0x07;  // MUX != 000: the channel does not look at its electrode
constexpr uint8_t MISC1_SRB1      = 0x20;  // SRB1=1: route SRB1 to all negative inputs (EEG reference)
constexpr uint8_t BIAS_SENS_ALL   = 0xFF;  // all channels into the bias derivation

// --- bits the safety rules depend on ---
// Rule numbers in the comments of this firmware: 1 power-up order, 2 clock contention,
// 3 IMU interface, 4 bias cutoff, 5 lead-off current, 6 unpowered isolated side and watchdogs,
// 9 DRDY hold-off and SCLK drive. firmware/README.md, "Safety behaviour", describes them.
constexpr uint8_t CONFIG1_CLK_EN        = 0x20;  // §9.6.1.2 bit 5. Must stay 0 on this board (rule 2).
constexpr uint8_t CONFIG3_BIASREF_INT   = 0x08;  // §9.6.1.4 bit 3
constexpr uint8_t CONFIG3_PD_BIAS       = 0x04;  // bit 2: 1 = bias amplifier ON, 0 = OFF (rule 4)
constexpr uint8_t CONFIG3_BIAS_LOFF_SENS= 0x02;  // bit 1: bias sense for the power-up check
constexpr uint8_t CONFIG3_BIAS_STAT     = 0x01;  // bit 0, read only: 1 = bias electrode NOT connected
constexpr uint8_t LOFF_ILEAD_UA         = 0x08;  // §9.6.1.5 ILEAD_OFF bit 1: set = 6 uA or 24 uA (rule 5: forbidden)
constexpr uint8_t CONFIG4_PD_LOFF_COMP  = 0x02;  // CONFIG4 bit 1: 1 = lead-off comparators enabled

// Rule 1: time from nPWDN release to the reset pulse. VCAP1 (100 uF) charges through about 9.8 k,
// time constant about 1 s (model result, not measured), and the reset is only valid once VCAP1 is
// above 1.1 V. After bring-up Step 1, replace 4000 with 1.5 x the measured time from nPWDN release
// to VCAP1 = 1.1 V. Never make it shorter than that product.
constexpr uint32_t POWERUP_WAIT_MS = 4000;

struct Settings {
  uint8_t config1 = CONFIG1_4KSPS;
  uint8_t config2 = CONFIG2_TEST_OFF;
  uint8_t config3 = CONFIG3_REF_BIAS;
  uint8_t chset   = CHSET_G12_NORMAL;   // written to CH1SET..CH8SET
  uint8_t misc1   = 0x00;               // 0x20 for SRB1 (EEG)
  uint8_t bias_sensp = BIAS_SENS_ALL, bias_sensn = BIAS_SENS_ALL;
  uint8_t loff = 0x00, loff_sensp = 0x00, loff_sensn = 0x00;  // lead-off off by default
};

// Result of every register write that a safety rule covers.
enum Status : uint8_t {
  OK = 0,
  ERR_CLK_EN,            // a CONFIG1 value with CLK_EN = 1 was requested: refused, nothing written
  ERR_LOFF_CURRENT,      // a LOFF value with a uA lead-off current was requested: refused, nothing written
  ERR_CONFIG1_READBACK,  // CONFIG1 did not read back as written
  ERR_CONFIG3_READBACK   // the bias amplifier could not be confirmed OFF
};
const char* status_text(Status s);

constexpr int FRAME_BYTES = 27;  // 3 status + 8 x 3 bytes (RDATAC, 8 channels)

void begin(SPIClass& spi);              // board must be powered: stores the bus, drives nCS high
void power_up();                        // rule 1 sequence, blocking for POWERUP_WAIT_MS (4 s)
void power_down();                      // START, nPWDN, nRESET, nCS all low: everything on the chip off
bool check_id(uint8_t* raw = nullptr);  // (ID & 0x1F) == 0x1E
bool lines_look_unpowered();            // nDRDY low and MISO low for 1 ms: isolated side has no supply (rule 6)
bool bias_electrode_connected();        // BIAS_STAT power-up check; bias amplifier is OFF afterwards
Status configure(const Settings& s);    // SDATAC, checked WREG of everything, no START
void start_continuous();                // START high + RDATAC
void resume_continuous();               // RDATAC only (after bias_off during acquisition)
void stop_continuous();                 // SDATAC + START low
Status bias_off();                      // SDATAC, PD_BIAS = 0, read back. Leaves the device in SDATAC.
bool read_frame(uint8_t* out27);        // one 27-byte frame (call after DRDY falling edge)
uint8_t rreg(uint8_t reg);
Status wreg(uint8_t reg, uint8_t val);  // guarded: see Status
uint32_t frame_period_us(uint8_t config1);  // 62.5 us x 2^DR: 250 at 4 kSPS, 4000 at 250 SPS
void dump_registers(Print& out);
int32_t sign_extend_24(const uint8_t* p);  // big-endian 24-bit -> int32

}  // namespace ads
