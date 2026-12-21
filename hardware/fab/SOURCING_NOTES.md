# CONVEY - LCSC/JLCPCB sourcing provenance

Every `LCSC Part #` in `CONVEY_bom_jlcpcb.csv` was found by live web lookup and traced to an
LCSC/JLCPCB product listing. The date of each lookup is in the tables below; rows without a date
were looked up on 2026-08-17. **Stock and Basic/Extended status change daily: re-verify quantities
in the JLC order preview.** A blank LCSC number means "could not verify a correct part, do NOT guess".

The BOM in this folder has 51 lines and 144 designators: 49 lines with an LCSC number and the 2
generic header lines `J2` and `JP2`. One of the 49, `U2`, is bought outside the assembly order (see
"Part bought separately" below). Not in the BOM on purpose: `H1` to `H4` (unplated holes), `TP4` (bare
test pad), `C45`, `C71` to `C74` and `R66` (unfitted footprints), `JP3` (solder jumper, copper only),
`FID1` to `FID3` (board-only fiducials).

Method for the lines read on 2026-11-20 and 2026-12-12: each number was read from the live lcsc.com
product page (part number, value, tolerance, dielectric or TCR, voltage, package and the "In-Stock"
figure). The jlcsearch index was used only to find candidates; each candidate was then opened on
lcsc.com.

## Verified LCSC numbers

| line | part chosen | LCSC # | evidence / note |
|---|---|---|---|
| 100n 0402 x15 | Samsung CL05B104KB54PNC, X7R **50 V** | C307331 | JLC partdetail, 2026-08-17; exceeds 25 V spec |
| 10u 0805 x6 (`C6`, `C9`, `C11`, `C13`, `C46`, `C50`) | Samsung CL21A106KAYNNNE, X5R **25 V** | C15850 | JLC partdetail, 2026-08-17 |
| C64, C65, C66 22u 0805 | Murata GRM21BR61E226ME44L, 22 uF, +/-20 %, X5R **25 V** | **C86816** | LCSC and JLCPCB part records, 2026-12-13: 42,780 and 50,378 in stock, JLCPCB Extended. `C64`/`C65` are the TPS7A49 input capacitors on the `U2` output: see the DC-bias note below. `C66` is the `U2` input capacitor next to its pins 1 and 2 (XP's application note, data sheet p. 4, puts 47 uF 16 V 1210 X5R there for its EN55011 Class A emissions rating; no emissions claim is made for this board) |
| C15 100u | Panasonic POSCAP **6TPE100MAZB**, polymer tantalum 100 uF 6.3 V, 35 mOhm, B case (3528) on the 1210 pads | **C79109** | lcsc.com, 2026-08-23, 46,056 in stock. **POLARIZED: pad 1 = `+` silk = VCAP1.** A non-ferroelectric part on VCAP1, as SBAS499C section 11 (p. 70) recommends where the board sees vibration |
| 1u 0402 x8 | Samsung CL05A105KO5NNNC, **X5R** 16 V | C29266 | lcsc.com, 2026-11-20, 698,950 in stock. WARNING: deviation, see below |
| C20 1n 0603 | Samsung CL10C102JB8NNNC, **C0G** 50 V | C163508 | LCSC listing, 2026-08-17; C0G per spec |
| 4n7 0603 x8 (`C21` to `C28`) | Murata GRM1885C1H472JA01D, 4.7 nF, 5 %, **C0G**, 50 V | **C85980** | lcsc.com, 2026-11-20, 80,950 in stock; input-filter differential capacitor |
| 470p 0402 x16 (`C29` to `C44`) | Murata GRM1555C1H471JA01D, 470 pF, 5 %, **C0G**, 50 V | **C76971** | JLCPCB, 2026-12-16, 207,273 in stock; the input-filter common-mode capacitors |
| 5.11k 0.1% 0805 x19 (`R1` to `R16`, `R18` to `R20`) | Yageo RT0805BRD075K11L, 0.1 %, 25 ppm, thin film | **C865574** | JLCPCB, 2026-12-16, 451 in stock (38 needed for two boards); electrode chain matching. Same tolerance and temperature coefficient as Stackpole RNCF0805BTE5K11 and Vishay TNPW08055K11BEEA, which had no stock |
| D1 to D5 | TI **TPD4E1B06DRLR** (SOT-563, DRL) | **C1972953** | JLCPCB, 2026-12-16, 19,968 in stock. Never the DCKR package (different package AND different pinout) and never the MCC "-TP" part C2905651 |
| U5 | TI **SN74HC4040PWR** (TSSOP-16) | **C2682105** | JLCPCB, 2026-12-16, 1,590 in stock. Never the SOIC `DR` version: wrong footprint |
| C48 10u 1206 | Samsung CL31B106KAHNNNE, **X7R 25 V** | C14860 | exact spec match (the 25 V line) |
| C51 22p | Samsung CL05C220JB5NNNC, C0G 50 V | C70464 | LCSC listing, 2026-08-17 |
| 10n X7R 0402 x7 (`C52`, `C53`, `C56`, `C63`, `C67`, `C69`, `C70`) | Samsung CL05B103KB5NNNC, X7R 50 V | C15195 | lcsc.com, 2026-12-12, 513,600 in stock |
| C54 100p | Samsung CL05C101JB5NNNC, C0G 50 V | C26409 | LCSC listing, 2026-08-17 |
| C62 2u2 0603 | Samsung CL10B225KP8NNNC, **X7R** 10 V | **C100082** | LCSC and JLCPCB part records, 2026-12-13: 128,300 and 154,805 in stock, JLCPCB Extended. X7R as DS-000347 Table 11 specifies, see below |
| D6 | B5819W SOD-123 Schottky **40 V / 1 A** | C8598 | exceeds the 20 V / 500 mA spec; low V_F |
| FB1, NB1 0R 0805 | UNI-ROYAL 0805W8F0000T5E | C17477 | JLC basic list |
| J1 1x15 header | generic 2.54 mm 1x15 THT | C54102 | JLC partdetail (hand-solder part) |
| J3, J4 | **JST B2B-ZR-3.4(LF)(SN)**, ZH 1.5 mm 2-pin THT top-entry, 3.4 mm solder tail for the 1.6 mm board | **C163033** | lcsc.com, 2026-11-20, 23,930 in stock. WARNING: the commonly listed `B2B-ZR-SM4-TF` is **SMT** and wrong for this THT footprint |
| J5 | **JST B2B-PH-K-S(LF)(SN)**, PH 2.0 mm 2-pin THT | **C131337** | lcsc.com, 2026-11-20, 240,360 in stock. PH, so the ZH patient plugs cannot mate with the power input |
| R17 1M 1% 0402 | UNI-ROYAL 0402WGF1004TCE | C26083 | JLC basic list |
| 10k 1% 0402 x13 | UNI-ROYAL 0402WGF1002TCE | C25744 | lcsc.com, 2026-12-12, 12,498,300 in stock |
| R50 330R 1% | UNI-ROYAL 0402WGF3300TCE, 100 ppm | **C25104** | lcsc.com, 2026-11-20, 1,258,700 in stock; series resistor from `Y1` to CLK_2M048 |
| 100k 1% x3 (`R51`, `R56`, `R64`) | UNI-ROYAL 0402WGF1003TCE | C25741 | lcsc.com, 2026-11-20, 340,400 in stock; covers the `R56` 1 % rule. `R64` is the CLK_2M048 pull-down |
| R52 1k 1% | UNI-ROYAL 0402WGF1001TCE | C11702 | JLC basic list |
| R53 324k 1% | Stackpole RMCF0402FT324K, 1 %, 100 ppm, thick film | **C2479405** | LCSC and JLCPCB part records, 2026-12-13: 8,900 and 8,970 in stock, JLCPCB Extended; `U3` AVDD feedback top. A 0.1 % part at this value (TE CPF0402B324KE1, C4187295) had 4 pieces in stock on the same day; the AVDD window with the 1 % part is in `README_ORDERING.md` |
| R54 100k 0.1% | YAGEO RT0402BRD07100KL, 0.1 %, 25 ppm, thin film | **C852472** | lcsc.com, 2026-11-20, 1,301,100 in stock; `U3` AVDD feedback bottom |
| R55 178k 1% | (MPN TBC at order) | C3013156 | jlcsearch index, 2026-08-17, 1 %, 30,278 stock: **verify MPN in preview** |
| R60 51k 0.1% | YAGEO RT0402BRD0751KL, 0.1 %, 25 ppm, thin film | **C852828** | lcsc.com, 2026-11-20, 27,720 in stock; `U11` divider top |
| R61 5.6k 0.1% | YAGEO AT0402BRD075K6L, 0.1 %, 25 ppm, thin film | **C5455509** | lcsc.com, 2026-11-20, 14,180 in stock; `U11` divider middle (the first choice RT0402BRD075K6L, C852861, was out of stock) |
| R62 15k 0.1% | Viking ARG02BTC1502, 0.1 %, 25 ppm, thin film | **C2902639** | lcsc.com, 2026-11-20, 9,300 in stock; `U11` divider bottom (the first choice RT0402BRD0715KL, C852545, was out of stock) |
| R63 2k 1% | UNI-ROYAL 0402WGF2001TCE | **C4109** | lcsc.com, 2026-08-23, 5,448,500 in stock; `U11` current-limit resistor |
| U1 | TI ADS1299IPAG**R** | C476817 | LCSC listing (reel variant of IPAG; same die and package) |
| U2 | XP Power **IMB0105S12** | C6061795 | listed at LCSC with no stock (2026-12-16); bought from Mouser instead, see "Part bought separately" below |
| U3/U4 | TI TPS7A4901DGNR | C16430 | LCSC listing |
| U6 | TI **ISO6761FQDWRQ1** (AEC-Q100) | **C5216367** | JLCPCB/LCSC, 2026-12-21, 428 in stock, Extended (replaces out-of-stock ISO7761FDWR). **F suffix and DW-16 package are load-bearing** (fail-safe low, 5,000 Vrms, reinforced, 2 MOPP at 250 Vrms per CSA IEC 60601-1, SLLSFK2C); never non-F or DBQ |
| U7 | TI **ISO6762FQDWRQ1** (AEC-Q100) | **C5216383** | JLCPCB/LCSC, 2026-12-21, 9,820 in stock, Extended (replaces short-stock ISO7762FDWR). Same DW-16 package, F fail-safe low, and CSA IEC 60601-1 2 MOPP at 250 Vrms rating (SLLSFK2C) |
| U8 | **TDK InvenSense ICM-42688-P** | C1850418 | LCSC/JLC listing, genuine-TDK channel; re-confirm origin at order |
| U9 | TI TLV70233DBVR (**TI original**) | C26833 | WARNING: LCSC also lists an MSKSEMI clone (C20627176); do not take it |
| U10 | TI TPS3808G30DBVR | C189211 | LCSC listing; **G30**, never G33 |
| U11 | TI TPS259631DDAR, HSOIC-8 PowerPAD (DDA), adjustable OVLO, auto-retry | **C2155778** | lcsc.com, 2026-08-23, 4,858 in stock. Do NOT take TPS25962x (fixed clamp, no cutoff) or TPS259630 (latch-off) |
| Y1 | SCTF **SX3M2.048M20F30TNN**, 2.048 MHz CMOS oscillator, 3.2 x 2.5 mm | **C2901549** | JLCPCB, 2026-12-16, 3,031 in stock, Extended. No substitute; see "Y1 oscillator" below |
| D7 RED LED 0603 | Hubei KENTO KT-0603R | **C2286** | jlcpcb.com/partdetail/C2286, 2026-08-17 |
| D8 BLUE LED 0603 | Hubei KENTO KT-0603B | **C2288** | LCSC listing, 2026-08-17 |
| R58 1.5k 1% 0603 | UNI-ROYAL 0603WAF1501T5E | **C22843** | LCSC listing, 2026-08-17 |
| R59 330R 1% 0603 | UNI-ROYAL 0603WAF3300T5E | **C23138** | LCSC listing, 2026-08-17 |

## Dielectric choices to know about

1. **1 uF 0402 (`C4`, `C5`, `C7`, `C12`, `C16`, `C17`, `C19`, `C47`): X5R, not X7R.**
   These are supply-pin decoupling (`C4`, `C5`,
   `C7` on AVDD, `C12` on DVDD), VCAP2 to VCAP4 bypass (`C16`, `C17`, `C19`) and host 3.3 V bypass
   (`C47`). X5R holds +/-15 % up to +85 C, which this board does not reach; the capacitance loss under DC bias has
   not been read from the part's curve. A class-1 (C0G) part is not practical at these values.
2. **C62 2.2 uF 0603 (IMU VDD bypass): X7R,** as TDK DS-000347 Table 11 (p. 22) specifies (X7R,
   2.2 uF, +/-10 %). At 3.3 V the fitted part (C100082, 10 V) keeps about 1.9 uF on Samsung's typical
   DC-bias curve; the X5R 16 V part of the same size and maker (CL10A225KO8NNNC) keeps about 1.4 uF
   (both read on 2026-12-13).
3. **Voltage upgrades** (50 V for a 25 V spec and so on) throughout: strictly better, no action.

## Part bought separately: `U2`

`U2` is the XP Power **IMB0105S12** isolated DC/DC converter. LCSC lists it as C6061795 with no
stock (2026-12-16); it is bought from Mouser (209-IMB0105S12, 16 in stock on 2026-12-15) and soldered
by hand, so it is in neither the SMT job nor the CPL. Figures from the data sheet (XP Power, IMB01
series, 30 April 2026):

| item | IMB0105S12 | page |
|---|---|---|
| Pins | 1 +Vin, 2 -Vin, 6 -Vout, 7 +Vout (SIP-7) | 4 |
| Isolation | 4 kVAC for 60 s, reinforced, 2 x MOPP at 300 Vrms; isolation capacitance 20 pF typical | 2 |
| Patient leakage current | 2 uA maximum | 2 |
| Input | 4.5 to 5.5 V; input surge 9 V for 100 ms | 1, 2 |
| Output | 12 V, 84 mA, 1 W, unregulated; minimum load 10 % for regulation; may enter burst mode at 12 to 28 kHz at light load | 1, 2 |
| Maximum capacitive load | 220 uF | 1 |
| Body | 22.0 x 7.5 mm, 12.5 mm overall height including the 0.5 mm end feet; case tolerance +/-0.5 mm | 4 |

The minimum load is the reason for the unfitted dummy-load footprint `R66` (see "Unfitted tuning
footprints" below). The data sheet's application note (p. 4) shows an external surge and EFT filter
for the IMB0105 (a 330 uF electrolytic and a 1.5KE7.5CA TVS); it is not fitted, and no immunity or
emissions claim is made for this board. The isolation statement for the board stays 2 MOPP at
250 Vrms by component ratings, not certified (see `README_ORDERING.md`, "Safety-critical notes").

J2/JP2: any 2.54 mm THT header stock (a breakaway strip covers both) + one jumper shunt.

## U6 and U7 digital isolators (updated 2026-12-21)

`U6` is the TI **ISO6761FQDWRQ1** (`C5216367`, 5 forward / 1 reverse) and `U7` is the TI **ISO6762FQDWRQ1** (`C5216383`, 4 forward / 2 reverse), both AEC-Q100 reinforced digital isolators in the DW-16 wide-body SOIC package (TI SLLSFK2C Rev C). They are drop-in replacements for the originally specified ISO7761FDWR / ISO7762FDWR (out of stock across distributors in December 2026) with identical 16-pin mapping, identical DW-16 footprint and > 8 mm package creepage/clearance, F-suffix fail-safe low outputs, CSA IEC 60601-1 **2 MOPP at 250 Vrms** working voltage (Master contract 220991), UL 1577 **5,000 Vrms** (File E181974), and VDE 0884-17 reinforced insulation (Cert 40040142; VIOSM 10,000 Vpk vs 12,800 Vpk; CMTI 100 kV/us min / 150 kV/us typ; 50 Mbps max data rate; 18 ns max propagation delay at 3.3 V). Because ISO676x-Q1 also supports 1.8 V operation, outputs are undetermined during supply ramps across 1.05 to 1.71 V and 1.89 to 2.25 V (SLLSFK2C Table 8-2 note 2); steady 3.3 V rails sit cleanly in 2.25 to 5.5 V, and bring-up Step 1 scopes `nPWDN_ISO` and `nRESET_ISO` on power-up.

## Y1 oscillator

`Y1` is the SCTF SX3M2.048M20F30TNN (C2901549). Data sheet: SCTF "Multi Voltage MHz Crystal
Oscillator", revision 05/12/2026. The figures below are from that data sheet; the checks against the
board are calculated.

- Package 3.2 x 2.5 mm with pins 1 tri-state, 2 GND, 3 output, 4 VDD (p. 4), the pin order of the
  footprint `ASEM1-2.048MHZ_3.2x2.5mm`. The footprint pads (1.0 x 0.9 mm on 1.9 x 2.1 mm centres)
  cover the terminals of the drawing.
- Supply 1.62 to 3.63 V (p. 1). `DVDD_3V3` is about 3.15 to 3.42 V worst case (calculated from the
  TPS7A49 accuracy of +/-2.5 % on 1.185 V, the 1 % divider `R55`/`R56` and up to 100 nA of
  feedback-pin current).
- Output high at least 0.9 x VDD (p. 1). The ADS1299 clock input needs at least 0.8 x DVDD, and the
  oscillator runs from the same rail.
- Enable: pin 1 at or above 0.7 x VDD, or open, enables the output; at or below 0.3 x VDD disables
  it (p. 1). Pin 1 is driven by `PWR_GOOD` from the supervisor `U10`. `R64` (100 k) holds the clock
  line low while the output is disabled.
- Not given by the data sheet: an absolute maximum supply rating. 2.048 MHz is not in the maker's
  list of standard part numbers ("contact us" for other frequencies, p. 5); the part number decodes
  to 2.048 MHz, +/-20 ppm, -40 to +85 C, CMOS by the maker's ordering key (p. 5), and JLCPCB lists and
  stocks it.

## Design numbers behind some lines

**POWER/STATUS LEDs** (estimates): `D7` (red, `R58` 1.5k from V_IN_F) about 1.5 to 2.1 mA, from
(V_IN_F - V_F) / 1.5k with V_IN_F 4.6 to 5.0 V and V_F 1.8 to 2.4 V (the LCSC listing of C2286 gives
that V_F at 20 mA). `D8` (blue, `R59` 330 Ohm from DVDD_3V3 = 3.29 V) about 0.6 mA at the 3.1 V V_F
that the LCSC listing of C2288 gives, more if V_F is lower at this small current: up to about 2 mA at
2.65 V. At 2 mA, taken through `U4` from the 12 V `U2` output, that is about 24 mW of the isolated
budget, negligible against the 1 W rating of the IMB0105S12. LED polarity: KiCad `LED_0603_1608Metric` pad 1 =
cathode; verify the JLC rotation in the order preview like the other polarized parts.

**`U11` eFuse divider** (`R60` 51k, `R61` 5.6k, `R62` 15k; SLVSET8A rising thresholds 1.2 V typical,
1.17 to 1.22 V for OVLO; design values): R_tot = 71.6k; **OVLO rising = 1.2 x 71.6 / 15 = 5.73 V**,
5.58 to 5.83 V over the OVLO threshold range with the 0.1 % resistors. That window is below the 6 V
absolute maximum of the TLV702 input but above the 5.5 V recommended maximum input of the TLV702 and
the 5.5 V maximum input of the IMB0105S12 (4.5 to 5.5 V, with a 9 V surge allowed for 100 ms, data
sheet p. 2): with `V_IN_D` between 5.5 V and the trip point, `U9` and `U2` run outside their
specified input range, so keep the source at 5.0 V. OVLO falling about 5.25 V; **UVLO rising = 1.2 x 71.6 / 20.6 = 4.17 V**, falling about 3.82 V; divider current
70 uA at 5 V. I_LIM = 903 / 2000 + 0.0112 = 0.46 A (`R63` = 2k). dV/dt = 42000 / 10000 pF = 4.2 mV/us
(`C67` = 10 nF). **`D6` (B5819W) sits upstream of `U11`**: the TPS2596 has no reverse-polarity
protection (VIN absolute minimum -0.3 V). There is no fuse: the eFuse current limit protects the
input. The 0.1 % divider keeps the
OVLO trip point inside a narrow window; the trip point is not set lower because a lower one would trip
on 5.25 V sources.

**`C64`/`C65` DC bias.** The TPS7A49 needs at least 2.2 uF of input capacitance (SBVS121E section
9.1.3; 10 uF nominal, p. 5). `C64`/`C65` sit on V_ISO_IN, the unregulated 12 V output of `U2`. The
IMB0105S12 data sheet gives no load curve; its limits (initial set accuracy +/-3 %, load regulation
+/-10 % from 10 % to full load, line regulation +/-1.5 %, p. 2) put V_ISO_IN at about 10.3 to 13.7 V above
10 % load (calculated, the three limits added), well inside the 25 V rating and below the 15 V
column of the table. Below 10 % load the data sheet states no output voltage; `R66` is the remedy if
bring-up Step 0c finds the rail out of regulation. A class-2 capacitor loses much of its value at that bias,
which is why these two are 22 uF parts. Typical curves at 25 C, read from the
makers' product pages on 2026-12-13; the tolerance columns are calculated from them:

| Part | 12.4 V | 12.6 V | 15.0 V | 12.6 V, low tolerance | 14.9 V, low tolerance | Test signal |
|---|---|---|---|---|---|---|
| Murata GRM21BR61E226ME44L, 22 uF 25 V X5R 0805 (fitted, C86816) | 3.81 uF | 3.75 uF | 3.08 uF | 3.00 uF | 2.48 uF | 0.5 Vrms |
| Samsung CL21A106KAYNNNE, 10 uF 25 V X5R 0805 (C15850) | 1.81 uF | 1.77 uF | 1.39 uF | 1.60 uF | 1.27 uF | not stated on the page |
| Murata GRM21BR61H106KE43L, 10 uF 50 V X5R 0805 (C440198) | 2.52 uF | 2.48 uF | 2.04 uF | 2.23 uF | 1.85 uF | 1 Vrms |

Sources: https://pim.murata.com/en-us/pim/details/?partNum=GRM21BR61E226ME44%23,
https://product.samsungsem.com/mlcc/CL21A106KAYNNN.do,
https://pim.murata.com/en-us/pim/details/?partNum=GRM21BR61H106KE43%23.

Limits of these figures: they are typical curves, not guaranteed minimums. The 22 uF curve is taken
with a 0.5 Vrms test signal; the part's AC-voltage curve at 0 V bias shows about 21 % less capacitance
at 0.01 Vrms, and how much of that remains under 12 V of bias was not read from any data. If all of it
remained, the 22 uF part would give about 2.4 uF at 12.6 V with the low tolerance (calculated). The
combined effect of bias and temperature was not read. `C48` (10 uF X7R 1206, about 3.3 uF at 12.6 V
on Samsung's typical curve) is on the same rail next to `U2`, 8.2 mm from `U3` pin 8 and 13.4 mm from
`U4` pin 8 in a straight line (`C64` is 2.5 mm from `U3` pin 8, `C65` 1.9 mm from `U4` pin 8; read
from the board file), so it adds bulk capacitance but is not counted as a regulator input capacitor.
The IMB0105S12 allows 220 uF of capacitive load (XP Power data sheet, p. 1); the nominal capacitance
on the isolated supply rails is about 99 uF (calculated from the netlist). The bring-up plan checks
both LDO outputs for oscillation on a scope.

## Unfitted tuning footprints

`C71`, `C72`, `C73`, `C74` (0402) are not in the BOM and need no sourcing for the order. If one is fitted
on the bench, use a C0G/NP0 0402 part: `C71` 1 nF to 3.3 nF, `C72`/`C73` 470 pF, `C74` 2.2 pF to
22 pF, smallest value first (see the bring-up plan, Step 3).
`R66` (1206, V_ISO_IN to AVSS) is likewise not in the BOM: it is a dummy load for `U2`, fitted only if
bring-up Step 0c shows V_ISO_IN out of regulation at light load. If fitted, use 2.4 kOhm, 0.25 W or more
(5 mA and 60 mW at 12 V, calculated).
No LCSC number has been checked for these values.

## Primary lookup sources

- LCSC product pages (C-numbers above), e.g. [C16430](https://www.lcsc.com/product-detail/C16430.html), [C1850418](https://www.lcsc.com/product-detail/C1850418.html), [C26833](https://www.lcsc.com/product-detail/C26833.html), [C189211](https://www.lcsc.com/product-detail/C189211.html), [C15195](https://www.lcsc.com/product-detail/C15195.html), [C70464](https://www.lcsc.com/product-detail/Multilayer-Ceramic-Capacitors-MLCC-SMD-SMT_SAMSUNG_CL05C220JB5NNNC_C70464.html), [C26409](https://lcsc.com/product-detail/Multilayer-Ceramic-Capacitors-MLCC-SMD-SMT_Samsung-Electro-Mechanics_C26409.html), [C8598](https://www.lcsc.com/product-detail/Schottky-Barrier-Diodes-SBD_Changjiang-Electronics-Tech-CJ-B5819W-SL_C8598.html), [C476817](https://www.lcsc.com/product-detail/Analog-Front-End-AFE_Texas-Instruments-ADS1299IPAGR_C476817.html), [C79109](https://www.lcsc.com/product-detail/C79109.html), [C2155778](https://www.lcsc.com/product-detail/C2155778.html), [C29266](https://www.lcsc.com/product-detail/C29266.html), [C85980](https://www.lcsc.com/product-detail/C85980.html), [C25104](https://www.lcsc.com/product-detail/C25104.html), [C25741](https://www.lcsc.com/product-detail/C25741.html), [C4187295](https://www.lcsc.com/product-detail/C4187295.html), [C852472](https://www.lcsc.com/product-detail/C852472.html), [C852828](https://www.lcsc.com/product-detail/C852828.html), [C5455509](https://www.lcsc.com/product-detail/C5455509.html), [C2902639](https://www.lcsc.com/product-detail/C2902639.html), [C163033](https://www.lcsc.com/product-detail/C163033.html), [C131337](https://www.lcsc.com/product-detail/C131337.html), [C6061795](https://www.lcsc.com/product-detail/C6061795.html), [C2901549](https://www.lcsc.com/product-detail/C2901549.html), [C76971](https://www.lcsc.com/product-detail/C76971.html), [C865574](https://www.lcsc.com/product-detail/C865574.html), [C1972953](https://www.lcsc.com/product-detail/C1972953.html), [C2682105](https://www.lcsc.com/product-detail/C2682105.html), [C5216367](https://www.lcsc.com/product-detail/C5216367.html), [C5216383](https://www.lcsc.com/product-detail/C5216383.html)
- JLCPCB partdetail pages: [C1850418 ICM-42688-P](https://jlcpcb.com/partdetail/ICM-42688-P/C1850418), [C307331](https://jlcpcb.com/partdetail/291005-CL05B104KB54PNC/C307331), [C15850](https://jlcpcb.com/partdetail/16532-CL21A106KAYNNNE/C15850), [C14860](https://jlcpcb.com/partdetail/15532-CL31B106KAHNNNE/C14860), [C54102](https://jlcpcb.com/partdetail/Made_inChina-1x15P_254mm/C54102), [C2286](https://jlcpcb.com/partdetail/C2286)
- [JLCPCB basic-parts list (community mirror)](https://github.com/josemariaaraujo/JLCPCB-Basic-Parts/blob/master/Basic%20Parts.csv) for the UNI-ROYAL resistor codes; [jlcsearch index](https://jlcsearch.tscircuit.com) for the 178k stock check and for finding candidates
- Manufacturer references: [TPD4E1B06DRLR](https://www.ti.com/product/TPD4E1B06), [ISO6761FQDWRQ1](https://www.ti.com/product/ISO6761-Q1/part-details/ISO6761FQDWRQ1), [ISO6762FQDWRQ1](https://www.ti.com/product/ISO6762-Q1/part-details/ISO6762FQDWRQ1), [SN74HC4040PWR](https://www.ti.com/product/SN74HC4040/part-details/SN74HC4040PWR), [GRM1555C1H471JA01D](https://www.digikey.com/en/products/detail/murata-electronics/GRM1555C1H471JA01D/587210)
