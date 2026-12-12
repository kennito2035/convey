// SPDX-License-Identifier: MIT
// REFERENCE FIRMWARE: compiles, NOT tested on hardware (board not yet fabricated).
#include "ads1299.h"
#include "pins.h"
#include "driver/gpio.h"

namespace ads {

static SPIClass* s_spi = nullptr;
static uint8_t s_config3 = 0x60;   // last value written to CONFIG3 (0x60 = reset value, §9.6.1.4)
// SCLK rate. SBAS499C §7.6 allows an SCLK period down to 50 ns. Two things bound it here:
// multi-byte commands need 4 tCLK (1.96 us at 2.048 MHz) from the end of one byte to the end of
// the next (§9.5.3.1), which a byte time of 4 us at 2 MHz meets with no inserted delay; and a
// 27-byte RDATAC frame at 4000 SPS needs 216 bits in < 250 us, so >= 0.9 MHz. 2 MHz meets both.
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

const char* status_text(Status s) {
  switch (s) {
    case OK:                   return "ok";
    case ERR_CLK_EN:           return "CONFIG1 with CLK_EN=1 refused (clock contention, rule 2)";
    case ERR_LOFF_CURRENT:     return "LOFF with a uA lead-off current refused (rule 5: 6 nA or 24 nA only)";
    case ERR_CONFIG1_READBACK: return "CONFIG1 did not read back as written (rule 2)";
    case ERR_CONFIG3_READBACK: return "bias amplifier could not be confirmed off (rule 4)";
  }
  return "?";
}

// The pins were put in the safe state by j1_all_safe(): nPWDN, nRESET, START, CLKSEL and nCS low,
// nDRDY an input. The caller has confirmed that the board is powered, so the chip select goes
// high here: the IMU is addressed on the shared SCLK and MOSI before the ADS1299 is powered up,
// and the ADS1299 must not be selected during that traffic. nPWDN and nRESET stay low. CLKSEL
// stays low for the life of the program (rule 2: the board's own 2.048 MHz oscillator is the
// only clock source).
void begin(SPIClass& spi) {
  s_spi = &spi;
  s_config3 = 0x60;
  cs_high();
}

// Rule 1 (SBAS499C §11.1, Figure 76, Table 30). The caller has confirmed that the board is powered.
// Supplies and the oscillator are already up; nPWDN and nRESET are released together, then the
// device needs t_POR (2^18 tCLK = 128 ms) AND VCAP1 above 1.1 V before the reset pulse counts.
// VCAP1 is the slow one, so the wait is POWERUP_WAIT_MS. The supervisor on the isolated side
// (TPS3808, about 1.25 ms) covers none of this. No SPI traffic happens during the wait.
void power_up() {
  digitalWrite(PIN_CLKSEL, LOW);
  digitalWrite(PIN_START, LOW);
  cs_high();
  digitalWrite(PIN_PWDN, HIGH);
  digitalWrite(PIN_RESET, HIGH);
  delay(POWERUP_WAIT_MS);
  digitalWrite(PIN_RESET, LOW);  delayMicroseconds(10);   // reset pulse >= 2 tCLK (about 1 us)
  digitalWrite(PIN_RESET, HIGH); delay(1);                // >= 18 tCLK (about 9 us) before commands
  select_miso();
  cmd(CMD_SDATAC);                    // device powers up in RDATAC; stop it before RREG/WREG
  s_config3 = 0x60;
}

// nPWDN low powers down all on-chip circuitry (§9.4.3), the bias amplifier included.
void power_down() {
  digitalWrite(PIN_START, LOW);
  digitalWrite(PIN_PWDN, LOW);
  digitalWrite(PIN_RESET, LOW);
  cs_low();
  digitalWrite(PIN_CLKSEL, LOW);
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

static void wreg_raw(uint8_t reg, uint8_t val) {
  select_miso();
  s_spi->beginTransaction(kSpi); cs_low();
  s_spi->transfer(CMD_WREG | (reg & 0x1F)); s_spi->transfer(0x00); s_spi->transfer(val);
  delayMicroseconds(2);
  cs_high(); s_spi->endTransaction();
  if (reg == REG_CONFIG3) s_config3 = val;
}

// The only way to write a register from outside this file. Two values can never reach the chip:
// CONFIG1 with CLK_EN = 1 (rule 2) and LOFF with a uA lead-off current (rule 5). CONFIG1 is read
// back after every write.
Status wreg(uint8_t reg, uint8_t val) {
  if (reg == REG_CONFIG1) {
    if (val & CONFIG1_CLK_EN) return ERR_CLK_EN;
    wreg_raw(reg, val);
    return rreg(REG_CONFIG1) == val ? OK : ERR_CONFIG1_READBACK;
  }
  if (reg == REG_LOFF && (val & LOFF_ILEAD_UA)) return ERR_LOFF_CURRENT;
  wreg_raw(reg, val);
  return OK;
}

// Bring-up plan Step 2: mask REV_ID (bits 7:5, "subject to change"), never compare the whole byte.
bool check_id(uint8_t* raw) {
  uint8_t id = rreg(REG_ID);
  if (raw) *raw = id;
  return (id & 0x1F) == 0x1E;   // DEV_ID=11 (ADS1299), NU_CH=10 (8 channels); 0x1D = -6, 0x1C = -4 variant
}

// Rule 6: the isolators are fail-safe-low parts, so with no supply on the isolated side the host
// sees nDRDY low and MISO low all the time. A working ADS1299 only pulses nDRDY low briefly.
bool lines_look_unpowered() {
  select_miso();
  for (int i = 0; i < 10; ++i) {
    if (gpio_get_level((gpio_num_t)PIN_DRDY) || gpio_get_level((gpio_num_t)PIN_MISO_ADS)) return false;
    delayMicroseconds(100);
  }
  return true;
}

// Rule 4, power-up check (SBAS499C §9.3.2.4.4, Figure 37): with the bias amplifier OFF, a current
// source and a comparator sense whether the bias electrode is connected; the result is CONFIG3
// bit 0. It cannot be used while the bias amplifier runs. The datasheet gives no step list for
// this check: enabling the lead-off comparators (CONFIG4) and the 150 ms wait are this firmware's
// reading of the text, to be confirmed in bring-up Step 8. Call in SDATAC state only.
bool bias_electrode_connected() {
  wreg_raw(REG_CONFIG4, CONFIG4_PD_LOFF_COMP);
  wreg_raw(REG_CONFIG3, CONFIG3_REF_ONLY | CONFIG3_BIASREF_INT | CONFIG3_BIAS_LOFF_SENS);   // PD_BIAS = 0
  delay(150);                                         // internal reference settling
  bool not_connected = (rreg(REG_CONFIG3) & CONFIG3_BIAS_STAT) != 0;
  wreg_raw(REG_CONFIG3, CONFIG3_REF_ONLY);            // still bias OFF; configure() decides what comes next
  wreg_raw(REG_CONFIG4, 0x00);
  return !not_connected;
}

// Nothing is written unless the whole configuration passes rules 2 and 5.
Status configure(const Settings& s) {
  if (s.config1 & CONFIG1_CLK_EN) return ERR_CLK_EN;
  if (s.loff & LOFF_ILEAD_UA)     return ERR_LOFF_CURRENT;
  cmd(CMD_SDATAC);
  wreg_raw(REG_CONFIG3, s.config3);   // reference + bias first: internal ref needs ~150 ms to settle
  delay(150);
  Status st = wreg(REG_CONFIG1, s.config1);
  if (st != OK) return st;
  wreg_raw(REG_CONFIG2, s.config2);
  for (uint8_t r = REG_CH1SET; r <= REG_CH1SET + 7; ++r) wreg_raw(r, s.chset);
  wreg_raw(REG_BIAS_SENSP, s.bias_sensp);
  wreg_raw(REG_BIAS_SENSN, s.bias_sensn);
  st = wreg(REG_LOFF, s.loff);
  if (st != OK) return st;
  wreg_raw(REG_LOFF_SENSP, s.loff_sensp);
  wreg_raw(REG_LOFF_SENSN, s.loff_sensn);
  wreg_raw(REG_MISC1, s.misc1);
  return OK;
}

void start_continuous()  { digitalWrite(PIN_START, HIGH); delay(1); select_miso(); cmd(CMD_RDATAC); }
void resume_continuous() { select_miso(); cmd(CMD_RDATAC); }
void stop_continuous()   { cmd(CMD_SDATAC); digitalWrite(PIN_START, LOW); }

// Rule 4 cutoff. The reference buffer and every other CONFIG3 bit stay as they were; only the
// bias amplifier is switched off. The write is read back and the WHOLE byte is compared (bit 0,
// BIAS_STAT, is read only and left out). Bits 6:5 always read 11, so a dead MISO line (0x00 or
// 0xFF) cannot pass for a confirmation. If the chip does not confirm, the caller powers the
// whole device down.
Status bias_off() {
  cmd(CMD_SDATAC);
  uint8_t want = s_config3 & (uint8_t)~CONFIG3_PD_BIAS;
  wreg_raw(REG_CONFIG3, want);
  return ((rreg(REG_CONFIG3) ^ want) & (uint8_t)~CONFIG3_BIAS_STAT) ? ERR_CONFIG3_READBACK : OK;
}

bool read_frame(uint8_t* out) {
  select_miso();
  s_spi->beginTransaction(kSpi); cs_low();
  for (int i = 0; i < FRAME_BYTES; ++i) out[i] = s_spi->transfer(0x00);
  cs_high(); s_spi->endTransaction();
  // status word: 1100 + LOFF_STATP[7:0] + LOFF_STATN[7:0] + bits 7:4 of the GPIO register
  return (out[0] & 0xF0) == 0xC0;
}

// §9.6.1.2: DR = 000 is 16 kSPS (62.5 us), each step doubles the period.
uint32_t frame_period_us(uint8_t config1) { return (125u << (config1 & 0x07)) / 2u; }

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
