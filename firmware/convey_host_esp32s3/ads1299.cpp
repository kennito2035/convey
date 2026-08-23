// SPDX-License-Identifier: MIT
// REFERENCE FIRMWARE: compiles, NOT tested on hardware (board not yet fabricated).
#include "ads1299.h"
#include "pins.h"

namespace ads {

static SPIClass* s_spi = nullptr;
// SBAS499C §7.6: SCLK <= fCLK/4 for RDATAC; 2.048 MHz clock -> use 4 MHz? No: fSCLK <= 4 MHz is the
// datasheet maximum only with fCLK 2.048 MHz for non-continuous reads; for a 27-byte RDATAC frame
// at 4000 SPS we need 216 bits in < 250 us -> >= 0.9 MHz. 2 MHz is safe in both respects.
static const SPISettings kSpi(2000000, MSBFIRST, SPI_MODE1);  // CPOL=0, CPHA=1 (§9.5.1)

static inline void cs_low()  { digitalWrite(PIN_CS_ADS, LOW); }
static inline void cs_high() { digitalWrite(PIN_CS_ADS, HIGH); }
static inline void select_miso() { spiAttachMISO(s_spi->bus(), PIN_MISO_ADS); }

static void cmd(uint8_t c) {
  s_spi->beginTransaction(kSpi); cs_low();
  s_spi->transfer(c);
  delayMicroseconds(2);          // t_SDECODE: 4 tCLK = 2 us at 2.048 MHz
  cs_high(); s_spi->endTransaction();
}

void begin(SPIClass& spi) {
  s_spi = &spi;
  pinMode(PIN_CS_ADS, OUTPUT); cs_high();
  pinMode(PIN_DRDY, INPUT_PULLUP);
  pinMode(PIN_RESET, OUTPUT); pinMode(PIN_PWDN, OUTPUT); pinMode(PIN_START, OUTPUT); pinMode(PIN_CLKSEL, OUTPUT);
  digitalWrite(PIN_CLKSEL, LOW);   // LOW = external clock = CONVEY's on-board 2.048 MHz oscillator (CLKSEL pin, §9.4.1.1)
  digitalWrite(PIN_PWDN, LOW);     // hold in power-down until power_up()
  digitalWrite(PIN_RESET, LOW);
  digitalWrite(PIN_START, LOW);
}

// Bring-up plan Step 1 (power-up sequencing, SBAS499C §11.1): supplies and the oscillator come up
// first (the isolated side is supervised by TPS3808: ~1.25 s after DVDD), then PWDN/RESET are
// released, then a reset pulse, then SDATAC before any register access.
void power_up() {
  delay(1500);                        // isolated rails + VCAP1 (100 uF) + supervisor delay
  digitalWrite(PIN_PWDN, HIGH);
  digitalWrite(PIN_RESET, HIGH);
  delay(200);                         // 2^18 tCLK = 128 ms oscillator wake-up at 2.048 MHz, with margin
  digitalWrite(PIN_RESET, LOW);  delayMicroseconds(10);   // reset pulse >= 2 tCLK
  digitalWrite(PIN_RESET, HIGH); delay(1);                // 18 tCLK = 9 us before commands
  select_miso();
  cmd(CMD_SDATAC);                    // device powers up in RDATAC; stop it before RREG/WREG
}

uint8_t rreg(uint8_t reg) {
  select_miso();
  s_spi->beginTransaction(kSpi); cs_low();
  s_spi->transfer(CMD_RREG | (reg & 0x1F)); s_spi->transfer(0x00);   // one register
  delayMicroseconds(2);
  uint8_t v = s_spi->transfer(0x00);
  cs_high(); s_spi->endTransaction();
  return v;
}

void wreg(uint8_t reg, uint8_t val) {
  select_miso();
  s_spi->beginTransaction(kSpi); cs_low();
  s_spi->transfer(CMD_WREG | (reg & 0x1F)); s_spi->transfer(0x00); s_spi->transfer(val);
  delayMicroseconds(2);
  cs_high(); s_spi->endTransaction();
}

// Bring-up plan Step 2: mask REV_ID (bits 7:5, "subject to change"), never compare the whole byte.
bool check_id(uint8_t* raw) {
  uint8_t id = rreg(REG_ID);
  if (raw) *raw = id;
  return (id & 0x1F) == 0x1E;   // DEV_ID=11 (ADS1299), NU_CH=10 (8 channels); 0x1D = -6, 0x1C = -4 variant
}

void configure(const Settings& s) {
  cmd(CMD_SDATAC);
  wreg(REG_CONFIG3, s.config3);   // reference + bias first: internal ref needs ~150 ms to settle
  delay(150);
  wreg(REG_CONFIG1, s.config1);
  wreg(REG_CONFIG2, s.config2);
  for (uint8_t r = REG_CH1SET; r <= REG_CH1SET + 7; ++r) wreg(r, s.chset);
  wreg(REG_BIAS_SENSP, s.bias_sensp);
  wreg(REG_BIAS_SENSN, s.bias_sensn);
  wreg(REG_LOFF, s.loff);
  wreg(REG_LOFF_SENSP, s.loff_sensp);
  wreg(REG_LOFF_SENSN, s.loff_sensn);
  wreg(REG_MISC1, s.misc1);
}

void start_continuous() { digitalWrite(PIN_START, HIGH); delay(1); select_miso(); cmd(CMD_RDATAC); }
void stop_continuous()  { cmd(CMD_SDATAC); digitalWrite(PIN_START, LOW); }

bool read_frame(uint8_t* out) {
  select_miso();
  s_spi->beginTransaction(kSpi); cs_low();
  for (int i = 0; i < FRAME_BYTES; ++i) out[i] = s_spi->transfer(0x00);
  cs_high(); s_spi->endTransaction();
  // status word: 1100 + LOFF_STATP[7:0] + LOFF_STATN[7:0] + GPIO[3:0]  (§9.5.2.2)
  return (out[0] & 0xF0) == 0xC0;
}

int32_t sign_extend_24(const uint8_t* p) {
  int32_t v = ((int32_t)p[0] << 16) | ((int32_t)p[1] << 8) | p[2];
  if (v & 0x800000) v -= 0x1000000;
  return v;
}

void dump_registers(Print& out) {
  static const char* names[] = {"ID","CONFIG1","CONFIG2","CONFIG3","LOFF","CH1SET","CH2SET","CH3SET","CH4SET",
    "CH5SET","CH6SET","CH7SET","CH8SET","BIAS_SENSP","BIAS_SENSN","LOFF_SENSP","LOFF_SENSN","LOFF_FLIP",
    "LOFF_STATP","LOFF_STATN","GPIO","MISC1","MISC2","CONFIG4"};
  for (uint8_t r = 0; r <= REG_CONFIG4; ++r) {
    out.printf("  0x%02X %-11s = 0x%02X\n", r, names[r], rreg(r));
  }
}

}  // namespace ads
