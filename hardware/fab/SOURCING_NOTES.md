# CONVEY - Component Sourcing Provenance

Every `LCSC Part #` in `CONVEY_bom_jlcpcb.csv` (51 lines, 144 designators) was verified against live LCSC/JLCPCB listings. Re-verify live stock at checkout. Blank LCSC lines are generic 2.54 mm headers (`J2`, `JP2`). Six DNP footprints (`C45`, `C71` to `C74`, `R66`), `TP4`, `JP3`, `H1` to `H4`, and `FID1` to `FID3` are omitted from BOM/CPL by design.

## Verified BOM part numbers

| Designators | Part | LCSC # | Key constraint / check date |
|---|---|---|---|
| `U1` | TI **ADS1299IPAGR** (TQFP-64) | `C476817` | Reel variant of IPAG |
| `U2` | XP Power **IMB0105S12** (SIP-7, THT) | `C6061795` | Out of stock at LCSC (2026-12-16); buy separately (Mouser/DigiKey), hand-solder |
| `U3`, `U4` | TI **TPS7A4901DGNR** (HVSSOP-8) | `C16430` | Ultralow-noise 36 V LDO |
| `U5` | TI **SN74HC4040PWR** (TSSOP-16) | `C2682105` | 2026-12-16; never SOIC `DR` (wrong footprint) |
| `U6` | TI **ISO6761FQDWRQ1** (DW-16, 5F/1R) | `C5216367` | 2026-12-21, Extended (replaces OOS ISO7761FDWR); **DW-16 + F suffix mandatory** |
| `U7` | TI **ISO6762FQDWRQ1** (DW-16, 4F/2R) | `C5216383` | 2026-12-21, Extended (replaces ISO7762FDWR); **DW-16 + F suffix mandatory** |
| `U8` | TDK **ICM-42688-P** (LGA-14) | `C1850418` | Genuine TDK channel only |
| `U9` | TI **TLV70233DBVR** (SOT-23-5) | `C26833` | TI original only; avoid clone `C20627176` |
| `U10` | TI **TPS3808G30DBVR** (SOT-23-6) | `C189211` | **G30** (2.79 V) only, never G33 |
| `U11` | TI **TPS259631DDAR** (HSOIC-8) | `C2155778` | Auto-retry adjustable OVLO; never TPS25962x/30 |
| `Y1` | SCTF **SX3M2.048M20F30TNN** (3.2x2.5) | `C2901549` | 2026-12-16; 2.048 MHz +/-20 ppm CMOS, 1.62 to 3.63 V; no substitute |
| `D1` to `D5` | TI **TPD4E1B06DRLR** (SOT-563) | `C1972953` | 2026-12-16; **DRLR only** (never DCKR or MCC clone `C2905651`) |
| `D6` | B5819W Schottky 40 V / 1 A (SOD-123) | `C8598` | Reverse-polarity protection upstream of `U11` |
| `D7`, `D8` | KT-0603R (red) / KT-0603B (blue) LED | `C2286` / `C2288` | Pad 1 = cathode |
| `C15` | Panasonic POSCAP **6TPE100MAZB** 100 uF 6.3 V | `C79109` | Non-ferroelectric polymer tantalum on `VCAP1`; **polarized (`+` = pad 1)** |
| `C64` to `C66` | Murata **GRM21BR61E226ME44L** 22 uF 25 V X5R 0805 | `C86816` | 2026-12-13; **no substitute** (DC-bias table below) |
| `C48` | Samsung CL31B106KAHNNNE 10 uF 25 V X7R 1206 | `C14860` | Isolated 12 V bulk cap |
| `C62` | Samsung CL10B225KP8NNNC 2.2 uF 10 V X7R 0603 | `C100082` | 2026-12-13; X7R per DS-000347 Table 11 (~1.9 uF at 3.3 V) |
| `C21` to `C28` | Murata GRM1885C1H472JA01D 4.7 nF 50 V **C0G** 0603 | `C85980` | 2026-11-20; input filter diff cap |
| `C29` to `C44` | Murata GRM1555C1H471JA01D 470 pF 50 V **C0G** 0402 | `C76971` | 2026-12-16; input filter CM cap |
| `C20` | Samsung CL10C102JB8NNNC 1 nF 50 V **C0G** 0603 | `C163508` | Bias-loop feedback cap |
| `C51` / `C54` | Samsung C0G 50 V 0402: 22 pF / 100 pF | `C70464` / `C26409` | CLKIN filter / supervisor delay |
| 100 nF x15 | Samsung CL05B104KB54PNC X7R 50 V 0402 | `C307331` | Decoupling |
| 10 nF x7 | Samsung CL05B103KB5NNNC X7R 50 V 0402 | `C15195` | `C52, C53, C56, C63, C67, C69, C70` |
| 1 uF x8 | Samsung CL05A105KO5NNNC X5R 16 V 0402 | `C29266` | Supply / VCAP decoupling (X5R, +/-15 % to 85 C) |
| 10 uF x6 | Samsung CL21A106KAYNNNE X5R 25 V 0805 | `C15850` | `C6, C9, C11, C13, C46, C50` |
| `R1` to `R16`, `R18` to `R20` | Yageo RT0805BRD075K11L **5.11 kOhm 0.1 %** 25 ppm 0805 | `C865574` | 2026-12-16; matched front-end resistors |
| `R53` / `R54` | 324 kOhm 1 % (`RMCF0402FT324K`) / 100 kOhm **0.1 %** (`RT0402BRD07100KL`) | `C2479405` / `C852472` | `U3` AVDD divider (5.02 V nom, 4.83 to 5.19 V worst case) |
| `R55` / `R56` | 178 kOhm 1 % (verify MPN in preview) / 100 kOhm 1 % | `C3013156` / `C25741` | `U4` DVDD divider (3.29 V nom); `C25741` also `R51, R64` |
| `R60` to `R62` | **0.1 %** 0402: 51 k / 5.6 k / 15 k | `C852828` / `C5455509` / `C2902639` | `U11` eFuse UVLO/OVLO divider |
| `R63`, `R50`, `R52`, `R17`, 10k x13 | UNI-ROYAL 1 % 0402: 2k / 330R / 1k / 1M / 10k | `C4109` / `C25104` / `C11702` / `C26083` / `C25744` | Standard 0402 resistors |
| `R58`, `R59`, `FB1`/`NB1` | 0603 1.5k / 330R; 0805 0R | `C22843` / `C23138` / `C17477` | LEDs and star/AVDD1 links |
| `J1`, `J3`/`J4`, `J5` | 1x15 header / JST `B2B-ZR-3.4(LF)(SN)` / JST `B2B-PH-K-S(LF)(SN)` | `C54102` / `C163033` / `C131337` | THT hand-solder connectors (`J2`, `JP2` generic 2.54 mm) |

## Critical part notes

### `U2` (XP Power IMB0105S12, hand-soldered)
- **Specs (XP IMB01 datasheet, 30 Apr 2026):** 5 V in (4.5 to 5.5 V, 9 V/100 ms surge), 12 V / 84 mA / 1 W unregulated out, 4 kVAC 60 s reinforced, **2 x MOPP at 300 Vrms**, 20 pF typ isolation cap, <= 2 uA patient leakage, 220 uF max load cap (board nominal ~99 uF).
- **Light load:** Requires >= 10 % load (8.4 mA) to regulate; may burst at 12 to 28 kHz below 10 %. Fit unfitted `R66` (2.4 kOhm, 1206, >= 0.25 W) only if Step 0c shows out-of-regulation voltage. No external surge/EFT filter is fitted (no EMC claim).

### `U6` and `U7` (TI ISO6761FQDWRQ1 / ISO6762FQDWRQ1)
- Drop-in AEC-Q100 DW-16 replacements (TI `SLLSFK2C` Rev C) for out-of-stock ISO7761FDWR / ISO7762FDWR: identical 16-pin mapping, > 8 mm creepage/clearance, F fail-safe-low outputs, UL 1577 **5,000 Vrms**, VDE 0884-17 reinforced (`VIOSM 10,000 Vpk`), CSA IEC 60601-1 **2 MOPP at 250 Vrms**, 50 Mbps, 18 ns max `t_PD`, 7 ns max `PWD`, 3.2 ns max `tr/tf` at 3.3 V.
- Outputs are undetermined during power-up ramps across 1.05 to 1.71 V and 1.89 to 2.25 V (`SLLSFK2C` Table 8-2 note 2); steady 3.3 V rails sit inside 2.25 to 5.5 V, and bring-up Step 1 scopes `nPWDN_ISO`/`nRESET_ISO`.

### `C64`/`C65` DC bias on `V_ISO_IN` (~10.3 to 13.7 V)
TPS7A4901 requires >= 2.2 uF effective input capacitance (`SBVS121E` §9.1.3). Typical 25 C DC-bias curves (read 2026-12-13):

| Part | @ 12.4 V | @ 12.6 V | @ 15.0 V | @ 12.6 V (-tol) |
|---|---|---|---|---|
| **Murata GRM21BR61E226ME44L (22 uF 25 V, fitted `C86816`)** | **3.81 uF** | **3.75 uF** | **3.08 uF** | **3.00 uF** |
| Samsung CL21A106KAYNNNE (10 uF 25 V, `C15850`) | 1.81 uF | 1.77 uF | 1.39 uF | 1.60 uF |

### Unfitted bench-tuning parts (not in BOM)
If fitted on the bench: C0G 0402 for `C71` (1 to 3.3 nF), `C72`/`C73` (470 pF), `C74` (2.2 to 22 pF, smallest first); 1206 >= 0.25 W 2.4 kOhm for `R66`.
