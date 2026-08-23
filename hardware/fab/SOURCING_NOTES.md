# CONVEY - LCSC/JLCPCB sourcing provenance

Every `LCSC Part #` in `CONVEY_bom_jlcpcb.csv` was found by live web lookup on 2026-08-17
and traced to an LCSC/JLCPCB product listing. **Stock and Basic/Extended status change
daily, re-verify quantities in the JLC order preview.** Nothing below was quoted from
memory; blank lines mean "could not verify a correct part, do NOT guess".

**Read the two addenda at the end of this file first.** They supersede the tables above them where the
two overlap: C15 is the Panasonic POSCAP (C79109), F1 no longer exists (the eFuse replaces it), the
external-source list is six lines, and the BOM shipped in this folder is 50 lines / 140 designators.

## Verified LCSC numbers (original pass; see the addenda for later lines)

| line | part chosen | LCSC # | evidence / note |
|---|---|---|---|
| 100n 0402 ×18 | Samsung CL05B104KB54PNC, X7R **50 V** | C307331 | JLC partdetail; exceeds 25 V spec |
| 10u 0805 ×6 | Samsung CL21A106KAYNNNE, X5R **25 V** | C15850 | JLC partdetail; exceeds 16 V spec |
| C15 100u 1210 | Samsung CL32A107KAJNNNE, X5R **25 V** | C2840614 | **superseded**: C15 is now the polymer tantalum C79109, see the addendum |
| 1u 0402 ×4 | Samsung CL05A105KO5NNNC, **X5R** 16 V | C29266 | WARNING: deviation, see below |
| C20 1n 0603 | Samsung CL10C102JB8NNNC, **C0G** 50 V | C163508 | LCSC listing; C0G per spec |
| 10n C0G 0603 ×8 | Murata GRM1885C1H103JA01D, **C0G** 50 V | C85973 | LCSC listing; signal path, C0G per ads1299 p.72 |
| C48 10u 1206 | Samsung CL31B106KAHNNNE, **X7R 25 V** | C14860 | exact spec match (the 25 V line) |
| C51 22p | Samsung CL05C220JB5NNNC, C0G 50 V | C70464 | LCSC listing |
| 10n X7R 0402 ×4 | Samsung CL05B103KB5NNNC, X7R 50 V | C15195 | LCSC listing |
| C54 100p | Samsung CL05C101JB5NNNC, C0G 50 V | C26409 | LCSC listing |
| C62 2u2 0603 | Samsung CL10A225KO8NNNC, **X5R** 16 V | C23630 | WARNING: deviation, see below |
| D6 | B5819W SOD-123 Schottky **40 V / 1 A** | C8598 | exceeds ≥20 V / ≥500 mA spec; low V_F |
| FB1, NB1 0R 0805 | UNI-ROYAL 0805W8F0000T5E | C17477 | JLC basic list |
| J1 1×15 header | generic 2.54 mm 1×15 THT | C54102 | JLC partdetail (hand-solder part) |
| J3/J4/J5 | **JST B2B-ZR(LF)(SN) - THT top-entry** | C158011 | WARNING: the commonly-listed `B2B-ZR-SM4-TF` is **SMT** - wrong for this THT footprint |
| R17 1M 1% 0402 | UNI-ROYAL 0402WGF1004TCE | C26083 | JLC basic list |
| 10k 1% 0402 ×12 | UNI-ROYAL 0402WGF1002TCE | C25744 | JLC basic list |
| R50 100R 1% | UNI-ROYAL 0402WGF1000TCE | C25076 | JLC basic list |
| 100k 1% ×3 | UNI-ROYAL 0402WGF1003TCE | C25741 | JLC basic list; covers R54/R56 1 % rule |
| R52 1k 1% | UNI-ROYAL 0402WGF1001TCE | C11702 | JLC basic list |
| R53 324k 1% | (MPN TBC at order) | C2479405 | jlcsearch index, ±1 %, 10 000 stock - **verify MPN in preview** |
| R55 178k 1% | (MPN TBC at order) | C3013156 | jlcsearch index, ±1 %, 30 278 stock - **verify MPN in preview** |
| U1 | TI ADS1299IPAG**R** | C476817 | LCSC listing (reel variant of IPAG; same die/package) |
| U2 | RECOM REM1-0512S | C5847711 | JLC partdetail (THT hand-solder; one-stop parts order) |
| U3/U4 | TI TPS7A4901DGNR | C16430 | LCSC listing |
| U7 | TI ISO7762FDWR | C5216457 | LCSC datasheet URL carries the C# |
| U8 | **TDK InvenSense ICM-42688-P** | C1850418 | LCSC/JLC listing - genuine-TDK channel; re-confirm origin at order |
| U9 | TI TLV70233DBVR (**TI original**) | C26833 | WARNING: LCSC also lists an MSKSEMI clone (C20627176) - do not take it |
| U10 | TI TPS3808G30DBVR | C189211 | LCSC listing; **G30**, never G33 |

## WARNING: Documented spec deviations (designer sign-off)

1. **1 µF 0402 (C16/C17/C19/C47): X5R instead of spec'd X7R.** 1 µF X7R\@16 V in 0402 is
   not a standard product anywhere. These are LDO noise-reduction/bypass, X5R is
   electrically acceptable; the §4.3 concern (don't use C0G/class-1 here) is unaffected.
2. **C62 2.2 µF 0603: X5R instead of X7R**, same situation (that combo doesn't exist at
   16 V in 0603); TDK Table 11 requires the value, not the dielectric.
3. **Voltage upgrades** (50 V for 25 V spec etc.) throughout, strictly better, no action.

## External-source lines (originally 7, now 6: F1 was deleted, see the addendum) - DigiKey/Mouser, NOT LCSC

| refs | order exactly | why external |
|---|---|---|
| R1-R16, R18-R20 | **5.11 kΩ 0.1 % 0805** (Stackpole RNCF0805TKE5K11 or Vishay TNPW08055K11BEEA) | 0.1 % not found on LCSC; 19 pcs, electrode chain matching |
| C29-C44 | **Murata GRM1555C1H561JA01D** (560 pF C0G 0402 50 V) | no live LCSC listing (Samsung equivalent obsolete) |
| D1-D5 | **TPD4E1B06DRLR** |  LCSC stocks only DCKR - **different package AND different pinout**; never substitute |
| U5 | **SN74HC4040PWR** (TSSOP-16) | LCSC stocks SOIC `DR` only - wrong footprint |
| U6 | **ISO7761FDWR** | not stocked; **F suffix and DW package are load-bearing** (fail-safe-low + reinforced) |
| Y1 | **ASEM1-2.048MHZ-LR-T** | `-LR` (−40…+85 °C) not stocked at LCSC; never `-ER` |
| F1 | 1206 **T1A slow-blow ≥32 V** (Bel C1T 1 A or Littelfuse 0468001.NRHF) | no LCSC C# verified; search "1206 time-lag 1A" in the JLC picker at order time |

J2/JP2: any 2.54 mm THT header stock (breakaway strip covers both) + one jumper shunt.

These 7 lines are exactly the SMT-critical minority, decide at order time between
(a) JLC "Global Sourcing Parts" for them, (b) consigned parts, or (c) hand-placing the
five external SMD lines after assembly (R-line, C-line, D1-D5, U5, U6, Y1 are all
hand-solderable except U6 needs care).

## Primary lookup sources

- LCSC product pages (C-numbers above), e.g. [C16430](https://www.lcsc.com/product-detail/C16430.html), [C1850418](https://www.lcsc.com/product-detail/C1850418.html), [C26833](https://www.lcsc.com/product-detail/C26833.html), [C189211](https://www.lcsc.com/product-detail/C189211.html), [C15195](https://www.lcsc.com/product-detail/C15195.html), [C70464](https://www.lcsc.com/product-detail/Multilayer-Ceramic-Capacitors-MLCC-SMD-SMT_SAMSUNG_CL05C220JB5NNNC_C70464.html), [C26409](https://lcsc.com/product-detail/Multilayer-Ceramic-Capacitors-MLCC-SMD-SMT_Samsung-Electro-Mechanics_C26409.html), [C85973](https://lcsc.com/product-detail/Multilayer-Ceramic-Capacitors-MLCC-SMD-SMT_MuRata_GRM1885C1H103JA01D_10nF-103-5-50V_C85973.html), [C8598](https://www.lcsc.com/product-detail/Schottky-Barrier-Diodes-SBD_Changjiang-Electronics-Tech-CJ-B5819W-SL_C8598.html), [C158011](https://www.lcsc.com/product-detail/Wire-To-Board-Wire-To-Wire-Connector_JST-B2B-ZR-LF-SN_C158011.html), [C476817](https://www.lcsc.com/product-detail/Analog-Front-End-AFE_Texas-Instruments-ADS1299IPAGR_C476817.html)
- JLCPCB partdetail pages: [C5847711 REM1-0512S](https://jlcpcb.com/partdetail/RecomPower-REM10512S/C5847711), [C1850418 ICM-42688-P](https://jlcpcb.com/partdetail/ICM-42688-P/C1850418), [C307331](https://jlcpcb.com/partdetail/291005-CL05B104KB54PNC/C307331), [C15850](https://jlcpcb.com/partdetail/16532-CL21A106KAYNNNE/C15850), [C2840614](https://jlcpcb.com/partdetail/3020510-CL32A107KAJNNNE/C2840614), [C14860](https://jlcpcb.com/partdetail/15532-CL31B106KAHNNNE/C14860), [C54102](https://jlcpcb.com/partdetail/Made_inChina-1x15P_254mm/C54102)
- [JLCPCB basic-parts list (community mirror)](https://github.com/josemariaaraujo/JLCPCB-Basic-Parts/blob/master/Basic%20Parts.csv) for the UNI-ROYAL resistor codes; [jlcsearch index](https://jlcsearch.tscircuit.com) for the 324k/178k stock check
- External-part references: [TPD4E1B06DRLR](https://www.ti.com/product/TPD4E1B06), [ISO7761FDWR](https://www.ti.com/product/ISO7761/part-details/ISO7761FDWR), [SN74HC4040PWR](https://www.ti.com/product/SN74HC4040/part-details/SN74HC4040PWR), [RNCF0805TKE5K11](https://www.digikey.com/en/products/detail/stackpole-electronics-inc/RNCF0805TKE5K11/6242272), [GRM1555C1H561JA01D](https://www.findmychip.com/parts/GRM1555C1H561JA01D), [ASEM datasheet](https://abracon.com/Oscillators/ASEM.pdf)

---

## Addendum (2026-08-17) - POWER/STATUS LED chains (4 new BOM lines)

All four numbers verified against live LCSC/JLCPCB listings on the day (house rule:
nothing from memory):

| Ref | Value | Package | LCSC | Part | Evidence |
|-----|-------|---------|------|------|----------|
| D7 | RED LED | 0603 | **C2286** | Hubei KENTO KT-0603R (Vf 1.8-2.4 V @ 20 mA, 615-630 nm) | jlcpcb.com/partdetail/C2286 · lcsc.com/product-detail/C2286.html |
| D8 | BLUE LED | 0603 | **C2288** | Hubei KENTO KT-0603B | lcsc.com/product-detail/...KT-0603B_C2288.html |
| R58 | 1.5k 1% | 0603 | **C22843** | UNI-ROYAL 0603WAF1501T5E | lcsc.com/product-detail/...0603WAF1501T5E_C22843.html |
| R59 | 330 1% | 0603 | **C23138** | UNI-ROYAL 0603WAF3300T5E | lcsc.com/product-detail/C23138.html |

Design currents: D7 ≈ 1.9 mA ((5.0 − 2.1) / 1.5k) on V_IN_F; D8 ≈ 2 mA ((3.3 − 2.65) / 330)
on DVDD_3V3, ~24 mW drawn from the isolated budget upstream of U4, negligible vs the
REM1's 1 W rating. Both KENTO parts are the classic JLC-stocked 0603 indicator family.
LED polarity: KiCad `LED_0603_1608Metric` pad 1 = cathode; verify JLC rotation in the
order preview like the other polarized parts.

---

## Addendum (2026-08-23) - eFuse input protection, polymer-tantalum C15, LDO/REM1 input caps

All numbers below were read from live LCSC product pages on the day (house rule: nothing from memory;
stock changes daily, re-verify in the JLC preview). Two first-choice resistors were OUT OF STOCK on
the day (68k C36871, 75k C25798) and the divider was re-solved around stocked E24 values.

| Ref | Value | Package | LCSC | Part | Stock seen | Evidence / note |
|-----|-------|---------|------|------|-----------|-----------------|
| U11 | TPS259631DDAR | HSOIC-8 PowerPAD (DDA) | **C2155778** | TI TPS259631DDAR (adjustable OVLO, auto-retry) | 4,858 | lcsc.com/product-detail/C2155778.html; datasheet SLVSET8A on disk. Do NOT take TPS25962x (fixed clamp, no cutoff) or TPS259630 (latch-off) |
| C15 | 100u_TANT | B-case 3528 on the 1210 pads | **C79109** | Panasonic POSCAP **6TPE100MAZB** 100 µF 6.3 V, 35 mΩ | 46,056 | lcsc.com/...6TPE100MAZB_100uF-107-20-6-3V_C79109.html; land pattern a 1.6/b 2.7/c 1.4 vs board 1.15/2.7/1.8 - terminals land fully on the pads (heel 0.05, toe 0.30 mm). **POLARIZED: pad 1 = `+` silk = VCAP1.** Replaces C2840614 (X5R MLCC) per SBAS499C §11 p.70 |
| C64, C65 | 1u_25V | 0603 | **C29936** | Samsung CL10B105KA8NNNC X7R 25 V | 2,474,010 | lcsc.com/product-detail/C29936.html; V_ISO_IN is ≈12.6 V unregulated |
| C66 | 10u | 0805 | C15850 | (existing line) Samsung CL21A106KAYNNNE X5R 25 V | - | REM1 +Vin bulk, same part as C46 |
| C67 | 10n | 0402 | C15195 | (existing line) Samsung CL05B103KB5NNNC X7R 50 V | 4,892,100 | U11 dVdt: SR = 42000/10000 = 4.2 mV/µs |
| C68 | 100n | 0402 | C307331 | (existing line) | - | U11 IN bypass (SLVSET8A p.30) |
| R60 | 51k 1% | 0402 | **C25794** | UNI-ROYAL 0402WGF5102TCE | 1,976,200 | divider top (IN→EN) |
| R61 | 5.6k 1% | 0402 | **C25908** | UNI-ROYAL 0402WGF5601TCE | 207,700 | divider middle (EN→OVLO) |
| R62 | 15k 1% | 0402 | **C25756** | UNI-ROYAL 0402WGF1502TCE | 273,200 | divider bottom (OVLO→GND) |
| R63 | 2k 1% | 0402 | **C4109** | UNI-ROYAL 0402WGF2001TCE | 5,448,500 | RILM: I_LIM = 903/2000 + 0.0112 = 0.463 A |

Design numbers (SLVSET8A p.22/p.28 formulas): R_tot = 71.6 k; **V_OV(rising) = 1.2 × 71.6/15 = 5.73 V**
(5.50-5.92 V worst case with the 1.17-1.22 V reference and 1 % resistors; TLV702 abs max 6.0 V, REM1
operating max 5.5 V); V_OV(falling) 5.25 V; **V_UV(rising) = 1.2 × 71.6/20.6 = 4.17 V**, falling 3.82 V;
EN pin at a 19 V input = 5.5 V (< 6 V recommended, 7 V abs max); divider current 70 µA at 5 V.
**D6 (B5819W) STAYS upstream of U11**, the TPS2596 has no reverse-polarity protection (VIN abs min −0.3 V).

**F1 is DELETED**, the eFuse current limit replaces the T1A slow-blow (the REM1 datasheet's recommended
fuse, p.3 note 5). The external-source list is now 6 lines (5.11k 0.1 %, 560 pF C0G, TPD4E1B06DRLR,
SN74HC4040PWR, ISO7761FDWR, ASEM1-2.048MHZ-LR-T).
