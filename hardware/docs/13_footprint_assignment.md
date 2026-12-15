# CONVEY Footprint assignment, all 156 components

> **Design document.** It uses facial sEMG as its worked use case, so it speaks of facial
> electrode sites. The acquisition chain it specifies is modality-agnostic: CONVEY records EEG, surface EMG or ECG by configuration and montage. The assignment tables in §3
> agree with `hardware/kicad/CONVEY.net` and the BOM. The design is described in
> `docs/TECH_REPORT.md` and `DESIGN_REVIEW.md`, and the KiCad files are the authority.

**Assembly route: JLCPCB PCBA**, SMT on the top side, through-hole
parts fitted by hand · **Board: 64 × 64 mm, 4 layers, 1.6 mm, ENIG, black solder mask**

Every footprint named here exists in the KiCad 10 stock libraries or in the project library
`hardware/kicad/CONVEY.pretty`. Every case size, dielectric, tolerance and voltage rating is
derived from a **datasheet listed in `DATASHEETS.md`, from the netlist, or from the part
listing recorded in `../fab/SOURCING_NOTES.md`**, and the derivation is given.

> **JLCPCB / LCSC stock and Basic-vs-Extended status change daily.** The LCSC numbers chosen
> for each line, with the date each was read, are in `../fab/SOURCING_NOTES.md`; re-check
> stock in the order preview. Where a spec is likely to land on an Extended part, it is
> flagged (ext.).

---

## 1. Assembly strategy - read this first, it drives everything

**`U2` cannot be surface-mounted.** The XP Power IMB0105S12 is SIP-7 through-hole only
(IMB01 data sheet p. 4).
There is no SMD option, so **this board is inherently mixed-technology** and JLCPCB's
SMT-only Economic service cannot build it complete.

**JLCPCB places the 137 SMD parts; the 7 through-hole parts are fitted by hand.**

| | Count | Who fits it |
|---|---|---|
| SMD parts in the BOM and the placement file: every fitted passive and IC except the THT module `U2`, plus `Y1`, `D1`-`D8`, `FB1` and `NB1` | **137** | JLCPCB |
| THT (`U2`, `J1`, `J2`, `J3`, `J4`, `J5`, `JP2`) | **7** | by hand |
| Unfitted footprints (`C45`, `C71`-`C74`, `R66`): no part, no solder paste | 6 | nobody |
| Board features with no part: `H1`-`H4` (unplated M3 holes), `JP3` (solder jumper, open), `TP4` (test pad) | 6 | - |
| **Total in the netlist** | **156** | |

The BOM (`../fab/CONVEY_bom_jlcpcb.csv`) carries the 144 fitted designators on 51 lines; the
placement file (`../fab/CONVEY_cpl_jlcpcb_top.csv`) carries the 137 SMD designators. The three
fiducials `FID1`-`FID3` are on the board only.

Why: JLCPCB's hand-soldering surcharge applies per through-hole joint, and 7 parts is
modest bench work. It also keeps the connectors under your control, which matters -
**every one of the 7 is a connector or a large module, i.e. exactly the parts that benefit
from a mechanically sound hand joint on a cabled wearable.**

**Through-hole connectors are the right call here regardless of cost.** This harness has
cables pulled by a moving head. THT barrels resist strain in a way SMD tabs do not.

---

## 2. Case size: 0402 is correct, and here is the area budget that says so

**Board area is the binding constraint, not solderability**, JLCPCB places 0402 routinely.

| | mm² |
|---|---|
| Board, **64 × 64** | **4096** |
| − isolation barrier band (8 × 64, no copper on all 4 layers; `U2`/`U6`/`U7` sit across it) | −512 |
| **Usable for the other parts and all routing** | **3584** |
| courtyard of those parts (computed from the board file) | **≈ 1525** |
| **courtyard fill** | **≈ 43 %** |

79 footprints are **0402** (53 capacitors, 26 resistors), about 1.7 mm² of courtyard each
(≈ 133 mm² in all). At 0805 (about 6.5 mm² each) the same parts would take about 510 mm², on a design that also has to route 16 differential input
pairs, keep an 8 mm barrier clear and keep 4 mm copper-free rings around the mounting
holes. **0402 stays the default.**

**→ 0402 default for every passive**, with deliberate exceptions, each justified in §3.

---

## 3. The assignment table - every component

Footprint column is the exact string in the netlist. Ratings are those of the parts recorded
in `../fab/SOURCING_NOTES.md` (all at or above the spec in this table).

### Capacitors (74, of which 5 unfitted)

| Refs | Qty | Value | Dielectric / rating | Footprint | Why this size |
|---|---|---|---|---|---|
| C1-C3, C8, C10, C14, C18, C49, C55, C57-C61, C68 | 15 | 100 nF | X7R, ≥ 25 V | `Capacitor_SMD:C_0402_1005Metric` | Max rail seen is 5 V |
| C4, C5, C7, C12, C16, C17, C19, C47 | 8 | 1 µF | X5R, 16 V | `Capacitor_SMD:C_0402_1005Metric` | Supply-pin and VCAP2-VCAP4 capacitors on ≤ 5 V rails. **X5R, not C0G - see §4.3** |
| C6, C9, C11, C13, C46, C50 | 6 | 10 µF | X5R, **25 V** | `Capacitor_SMD:C_0805_2012Metric` | 0805 not 0603 - DC-bias derating on a 0603 part is severe |
| C64, C65, C66 | 3 | 22 µF | X5R, **25 V** | `Capacitor_SMD:C_0805_2012Metric` | `C64`/`C65`: TPS7A49 input capacitors on `V_ISO_IN` (12 V nominal); 22 µF so that more than 2.2 µF remains under DC bias, see §4.1. `C66`: `U2` input on `V_IN_F`, beside pins 1 and 2 (the converter's application note uses 47 µF there for its EMC rating; no EMC claim is made) |
| **C48** | 1 | 10 µF | X7R, **25 V** | `Capacitor_SMD:C_1206_3216Metric` (ext.) | **See §4.1 - `V_ISO_IN` is unregulated and unspecified below 10 % load** |
| **C15** | 1 | 100 µF | **polymer tantalum**, 6.3 V (Panasonic POSCAP 6TPE100MAZB, B case) | `Capacitor_SMD:C_1210_3225Metric` (ext.) | VCAP1 needs a nonferroelectric part (ADS1299 §11). The B-case part fits the 1210 land. **Polarised: pad 1 = `+` = `VCAP1`, marked in silkscreen** |
| **C20** | 1 | **1 nF** | **C0G/NP0**, 50 V | `Capacitor_SMD:C_0603_1608Metric` | Bias-loop feedback with `R17` (pole 159 Hz) |
| C21-C28 | 8 | **4.7 nF** | **C0G/NP0**, 50 V | `Capacitor_SMD:C_0603_1608Metric` (ext.) | Differential input filter - C0G required in the signal path |
| C29-C44 | 16 | **470 pF** | **C0G/NP0**, 50 V | `Capacitor_SMD:C_0402_1005Metric` | Common-mode input filter, C0G (Murata GRM1555C1H471JA01D) |
| C51 | 1 | 22 pF | **C0G**, 50 V | `Capacitor_SMD:C_0402_1005Metric` | Sets the CLKIN edge rate with R52 - timing, so C0G |
| C52, C53, C56, C63, C67, C69, C70 | 7 | 10 nF | X7R, 50 V | `Capacitor_SMD:C_0402_1005Metric` | **Not** signal path - LDO NR/SS, oscillator bypass, IMU VDDIO, eFuse dV/dt, LDO feed-forward (`C69`, `C70`). X7R is fine |
| C54 | 1 | 100 pF | **C0G**, 50 V | `Capacitor_SMD:C_0402_1005Metric` | Sets `U10`'s reset delay - timing accuracy, so C0G |
| C62 | 1 | 2.2 µF | X7R, 10 V | `Capacitor_SMD:C_0603_1608Metric` | TDK DS-000347 Table 11 (p. 22) value and dielectric at `U8.VDD`: X7R, 2.2 µF ±10 %. LCSC C100082, Samsung CL10B225KP8NNNC; about 1.9 µF at 3.3 V on its typical DC-bias curve |
| C45 *(DNP)* | 1 | 100 nF | - | `Capacitor_SMD:C_0402_1005Metric` | `BIASREF` option; pad exists, not fitted |
| C71 *(DNP)* | 1 | 1 nF | (C0G if fitted) | `Capacitor_SMD:C_0402_1005Metric` | Bias-loop tuning position in parallel with `C20` |
| C72, C73 *(DNP)* | 2 | 470 pF | (C0G if fitted) | `Capacitor_SMD:C_0402_1005Metric` | `SRB1`/`SRB2` to `AVSS` tuning positions |
| C74 *(DNP)* | 1 | 10 pF | (C0G if fitted) | `Capacitor_SMD:C_0402_1005Metric` | `CLK_2M048` to `DGND` tuning position, behind `R50` (330 Ω). 10 pF is the footprint's nominal value; if the clock at `U1` pin 37 rings, fit 2.2 pF to 22 pF C0G, smallest first, then check levels and edges as in `10_bringup_plan.md` Step 3. See `04_schematic_spec.md` [5] |

The five unfitted capacitor positions, and the unfitted `R66` below, have no solder-paste
opening, so a stencil leaves them bare.

### Resistors, plus the two 0 Ω links (50, of which 1 unfitted)

| Refs | Qty | Value | Tolerance | Footprint | Why |
|---|---|---|---|---|---|
| R1-R16, R18-R20 | 19 | 5.11 kΩ | **0.1 %**, 25 ppm thin film | `Resistor_SMD:R_0805_2012Metric` (ext.) | **Keep 0805 - these sit in the ESD path** from the electrodes through `D1`-`D5`; an 0805 absorbs residual pulse energy better than an 0402 |
| **R53, R54** | 2 | 324 kΩ / 100 kΩ | **1 % / 0.1 %** | `Resistor_SMD:R_0402_1005Metric` | **`U3` (AVDD) feedback divider - see §4.2** |
| **R55, R56** | 2 | 178 kΩ / 100 kΩ | **1 % min** | `Resistor_SMD:R_0402_1005Metric` | **`U4` (DVDD) feedback divider - see §4.2** |
| **R60, R61, R62** | 3 | 51 kΩ / 5.6 kΩ / 15 kΩ | **0.1 %** | `Resistor_SMD:R_0402_1005Metric` | `U11` UVLO/OVLO divider; 0.1 % keeps the over-voltage lock-out window tight |
| **R17** | 1 | **1 MΩ** | 1 % | `Resistor_SMD:R_0402_1005Metric` | Bias-loop feedback with `C20` |
| R21-R25, R44-R49, R57, R65 | 13 | 10 kΩ | 1 % | `Resistor_SMD:R_0402_1005Metric` | Pull-downs (CLKSEL, GPIO, isolated-side inputs, `SPI_DOUT_ISO`) and the `nCS_IMU` pull-up `R65` |
| R51, R64 | 2 | 100 kΩ | 1 % | `Resistor_SMD:R_0402_1005Metric` | `PWR_GOOD` pull-up; `CLK_2M048` pull-down |
| R50 | 1 | 330 Ω | 1 % | `Resistor_SMD:R_0402_1005Metric` | Clock series resistor, limits contention current |
| R52 | 1 | 1 kΩ | 1 % | `Resistor_SMD:R_0402_1005Metric` | CLKIN edge-rate RC |
| R63 | 1 | 2 kΩ | 1 % | `Resistor_SMD:R_0402_1005Metric` | `U11` current limit (0.46 A) |
| R58, R59 | 2 | 1.5 kΩ / 330 Ω | 1 % | `Resistor_SMD:R_0603_1608Metric` | POWER and STATUS LED resistors |
| R66 *(DNP)* | 1 | 2.4 kΩ | (0.25 W if fitted) | `Resistor_SMD:R_1206_3216Metric` | Dummy load on `V_ISO_IN` for `U2`'s 10 % minimum load, §4.1. 1206 because, fitted, it dissipates 60 mW at 12 V (calculation), close to an 0402's usual 62.5 mW rating |
| **FB1** | 1 | 0 Ω | - | `Resistor_SMD:R_0805_2012Metric` | 0805 **on purpose**: `FB1` is 0 Ω by default with a ferrite as an option (`05_netlist_table.md` §1a), and 0805 accepts either a link or a standard bead without a respin |
| **NB1** | 1 | 0 Ω | - | `Resistor_SMD:R_0805_2012Metric` | Spec'd 0805. It is the single `AVSS`↔`DGND` star bond and carries return current |

### Semiconductors and oscillator (20)

| Refs | Qty | Part | Footprint | Note |
|---|---|---|---|---|
| U1 | 1 | ADS1299IPAG | `Package_QFP:TQFP-64_10x10mm_P0.5mm` | stock footprint |
| **U2** | 1 | IMB0105S12 | `CONVEY:IMB0105S12_SIP7` | project footprint, authored from the IMB01 data sheet p. 4 (§4.5). THT, hand-soldered; bought separately, not placed by the assembler |
| U3, U4 | 2 | TPS7A4901 (DGN) | `CONVEY:TPS7A4901_HVSSOP-8-1EP_3x3mm_P0.65mm_ThermalVias` | project copy of the stock HVSSOP-8 thermal-via footprint, paste reduced so it avoids the open thermal vias. **PowerPAD = pin 9 on `AVSS` - see §4.8** |
| **U5** | 1 | SN74HC4040**PW** | `Package_SO:TSSOP-16_4.4x5mm_P0.65mm` | **§4.4.** Order SN74HC4040**PWR**; the SOIC `D` version does not fit this land |
| U6, U7 | 2 | ISO7761FDW / ISO7762FDW | `CONVEY:SOIC-16W_7.5x10.3mm_P1.27mm_8mmCreepage` | project copy of the stock SOIC-16W footprint with the inboard pad edges pulled in to give 8.000 mm pad-to-pad across the barrier (the stock land pattern gives 7.25 mm). **DW only.** SLLSER1H rates both DW and DBQ reinforced per DIN EN IEC 60747-17 (VDE 0884-17), but only DW-16 carries the 5000 V_RMS UL 1577 rating (DBQ 3000 V_RMS), the 2 MOPP rating per CSA/IEC 60601-1 at 250 V_RMS and the > 8 mm creepage and clearance (DBQ > 3.7 mm); CQC rates DBQ basic insulation only |
| U8 | 1 | ICM-42688-P | `CONVEY:ICM-42688-P_LGA-14_3x2.5mm_P0.5mm` | project footprint |
| U9 | 1 | TLV70233 | `Package_TO_SOT_SMD:SOT-23-5` | stock |
| U10 | 1 | TPS3808G30 | `Package_TO_SOT_SMD:SOT-23-6` | stock |
| U11 | 1 | TPS259631DDAR | `CONVEY:Texas_HTSOP-8-1EP_3.9x4.9mm_P1.27mm_EP2.95x4.9mm_Mask2.4x3.1mm_ThermalVias` | project copy of the stock HTSOP-8 footprint (HSOIC-8 PowerPAD, DDA), with a solid zone connection on the thermal vias |
| D1-D5 | 5 | TPD4E1B06**DRL** | `Package_TO_SOT_SMD:SOT-563` | DRL only (`TPD4E1B06DRLR`) - the DCK variant has a different pinout. Pin 1 orientation of all five is to be checked in the assembly preview before ordering |
| **D6** | 1 | B5819W Schottky, **40 V / 1 A** | `Diode_SMD:D_SOD-123` | §4.6. WARNING: **`K` is pin 1**; the cathode band faces `U11` |
| D7, D8 | 2 | red / blue LED | `LED_SMD:LED_0603_1608Metric` | POWER and STATUS. Pad 1 = cathode |
| **Y1** | 1 | SX3M2.048M20F30TNN (SCTF) | `CONVEY:ASEM1-2.048MHZ_3.2x2.5mm` | project footprint for a 3.2 × 2.5 mm 4-pad oscillator; pin order 1 tri-state, 2 GND, 3 output, 4 V_DD (SCTF data sheet p. 4). Its pads (0.9 × 1.0 mm at 2.10 × 1.90 mm centres) cover the part's terminals |

### Connectors, jumpers, holes and test pad (12)

| Refs | Qty | Footprint | Note |
|---|---|---|---|
| **J1** MCU_HDR | 1 | `Connector_PinHeader_2.54mm:PinHeader_1x15_P2.54mm_Vertical` | 14 × 2.54 = **35.56 mm pin span**, 15 × 2.54 = 38.1 mm body. See §4.7 |
| **J2** ELECTRODES | 1 | `Connector_PinHeader_2.54mm:PinHeader_2x08_P2.54mm_Horizontal` | **2×08 right-angle - §4.7.** Generic header, no LCSC number |
| J3, J4 | 2 | `CONVEY:JST_ZH_B2B-ZR_1x02_P1.50mm_Vertical` | JST ZH, part **B2B-ZR-3.4(LF)(SN)**, the 3.4 mm solder-tail variant for the 1.6 mm board. Bias and SRB electrodes |
| **J5** | 1 | `Connector_JST:JST_PH_B2B-PH-K_1x02_P2.00mm_Vertical` | 5 V power input, JST **PH** 2.0 mm (B2B-PH-K-S). A different series from `J3`/`J4` (ZH, 1.5 mm), chosen so that a patient ZH plug does not fit the power input; confirm with a real ZHR-2 plug before ordering that it cannot seat, even partly |
| **JP2** BIAS_LOOP | 1 | `Connector_PinHeader_2.54mm:PinHeader_1x02_P2.54mm_Vertical` | Header + shunt (`BIASOUT` to `BIASIN`); the shunt is needed only for the ADS1299 §9.3.2.4.1 options, normal acquisition does not use it |
| **JP3** 3V3_LINK | 1 | `Jumper:SolderJumper-2_P1.3mm_Open_RoundedPad1.0x1.5mm` | Solder jumper, **open by default**; links `J1` pin 1 to `V3V3_HOST` only if bridged. Copper only, no part |
| H1-H4 | 4 | `MountingHole:MountingHole_3.2mm_M3` | **Unplated** M3 holes, no pad, no net, with a 4.0 mm copper keepout on all layers. Use nylon screws, standoffs and washers, at least at `H3`/`H4` on the patient side: metal hardware linking a host-side and a patient-side hole would leave only about 1 mm of creepage |
| TP4 | 1 | `TestPoint:TestPoint_Pad_D1.5mm` | `BIASREF` test pad, about 6 mm left of the `U1` body. Bare pad, no 3D model by design |

**Total: 74 + 50 + 20 + 12 = 156.** Plus the board-only fiducials `FID1`-`FID3`
(`Fiducial:Fiducial_1mm_Mask2mm`).

---

## 4. The recommendations, with their reasoning

### 4.1  `C48` must be 25 V

**The IMB0105S12 is an unregulated converter.** Its data sheet (IMB01 p. 2) gives a set
accuracy of ±3 % max, line regulation of ±1.5 % max and load regulation of ±10 % max from
10 % to full load. Added, that puts `V_ISO_IN` at **about 10.3 V to 13.7 V** between 10 % and
full load (calculation, 12 V ± 14.5 %); the board's estimated load is above 10 %
(`11_part_selection.md` §5).

**Below 10 % load the data sheet gives no output voltage.** It states the 10 % minimum load
as *"required for regulation"*, and the converter may run in burst mode at 12 to 28 kHz at
light load. At power-on the isolated load is small until `U3`/`U4` and the ADS1299 start
drawing. The unfitted `R66` (2.4 kΩ, 1206) is the dummy load for that case; `10_bringup_plan.md`
Step 0c (*Isolated converter: start-up and light-load regulation*) decides whether to fit it from
`V_ISO_IN` measured with the ADS1299 powered down.

- `C48` (10 µF on `V_ISO_IN`, at the `U2` output) therefore needs **≥ 25 V**, not the 16 V
  that the nominal 12 V alone would suggest: 25 V covers the specified range with margin, and
  the unspecified light-load voltage is checked at bring-up. 10 µF/25 V X7R is a **1206** part.
- `C64`/`C65`, the LDO input capacitors on the same rail, are 22 µF **25 V** X5R 0805. At
  this voltage an X5R part keeps only part of its capacitance. On the manufacturers' typical
  curves a 4.7 µF 25 V 0603 part keeps under 1 µF at 12.6 V (Murata, listed in
  `DATASHEETS.md`) and a 10 µF 25 V 0805 part about 1.8 µF (Samsung CL21A106KAYNNNE), both
  below the 2.2 µF the TPS7A49 needs at `IN`. The fitted Murata GRM21BR61E226ME44L keeps
  3.8 µF at 12.4 V and 3.0 µF at 12.6 V with its −20 % tolerance (typical curve and
  calculation; `../fab/SOURCING_NOTES.md`).
- `U3`/`U4` are unaffected, TPS7A4901 takes 36 V.
- Nothing else on the board sees `V_ISO_IN`.

### 4.2  `R53`-`R56` must be 1 % or better - the `U10` analysis depends on it

These four are the **LDO feedback dividers**, and their ratio *sets the rail voltages*
(V_REF 1.185 V typ, SBVS121E):

- `U3`: 1.185 V × (1 + 324 k/100 k) = **5.024 V** → `AVDD_5V`
- `U4`: 1.185 V × (1 + 178 k/100 k) = **3.294 V** → `DVDD_3V3`

The `U10` supervisor margin behind the choice of the **TPS3808G30** was computed as
*"rail low 3.171 V (LDO −2.5 % overall accuracy **× 1 % divider**)"*. **A 1 % divider is
baked into a safety-critical margin, so 5 % parts here would silently invalidate the G30
choice and open a no-boot risk.** `R53`, `R55` and `R56` are 1 %. `R54` is **0.1 %** (25 ppm).
With these parts the AVDD window is 4.83 V to 5.19 V, inside the 4.75 V to 5.25 V range of the
ADS1299 (calculation, `../fab/README_ORDERING.md`).

### 4.3 `C16`/`C17`/`C19` do **not** need C0G

**§6 does not ask for C0G on the VCAP pins.** Read from the ADS1299 pin-function table (p. 7):

| Pin | Datasheet text |
|---|---|
| VCAP1 (28) | *"Connect a 100-µF capacitor to AVSS"* |
| VCAP2 (30) | *"Connect a 1-µF capacitor to AVSS"* |
| VCAP3 (55) | *"Connect a parallel combination of 1-µF and 0.1-µF"* |
| VCAP4 (26) | *"Connect a 1-µF capacitor to AVSS"* |

**No dielectric is specified for any of them.** The datasheet's C0G language lives in two
other places: **p. 72** for the *signal-path differential* capacitors (*"the best ceramic chip
capacitors are C0G"*) and **p. 70** for VCAP1 **conditionally**: a nonferroelectric capacitor
(tantalum or C0G) where the board is subjected to high- or low-frequency vibration. That is
why `C15` (VCAP1) is a polymer tantalum.

**Consequence: a blanket C0G rule would have made C16/C17/C19 1 µF C0G parts, 1206 size,
three of them, for no datasheet reason.** X5R/X7R 0402 is correct; the fitted parts are X5R
16 V (`../fab/SOURCING_NOTES.md`).

### 4.4 `U5` → SN74HC4040**PW** (TSSOP-16)

Options are `D` (SOIC-16, 3.9 × 9.9 mm), `PW` (TSSOP-16, 4.4 × 5.0 mm), `N` (PDIP-16,
through-hole).

**PW is fitted:** TSSOP-16 is **~22 mm² against SOIC-16's ~39 mm²** on a board where §2
shows area is the binding constraint, and it is SMD so JLCPCB places it. `N` is disqualified -
it would add an eighth hand-soldered part for no benefit.

The board has the TSSOP-16 land, so the order must be **SN74HC4040PWR**. The SOIC (`D`)
variant does not fit this land; the BOM line names the `PWR` part.

### 4.5 `U2` - the converter footprint

**KiCad 10 ships no footprint for this module** (it has R-78, R5xxx, RCD-24, RPA60, RPMx), and
**SIP-7 pinouts and footprints are not standardised between vendors**.
`CONVEY:IMB0105S12_SIP7` is a project footprint drawn from the **IMB01 data sheet p. 4**: body
**22.0 × 7.5 mm, 12.5 mm high including 0.5 mm end feet**, pins 0.5 mm in diameter on a
2.54 mm grid, pin 1 3.5 mm from the body end and the pin row 2.0 mm from the back face, and
only pins **1, 2, 6, 7** exist (`+Vin`, `−Vin`, `−Vout`, `+Vout`; 2.54 mm, 10.16 mm, 2.54 mm
apart). Pads are 1.508 mm with 1.0 mm drills. The courtyard is the body plus the data sheet's
0.5 mm case tolerance plus 0.25 mm. Positions 3 to 5 have no hole and no copper, so `U2` puts
no copper inside the barrier band: pins 1/2 sit on the host side, pins 6/7 on the isolated
side, with 8.65 mm of bare board between the pin 2 and pin 6 pads (calculation).

The library also holds `CONVEY:REM1-0512S_SIP7`, the land of the RECOM REM1-0512S (same pins
and the same four holes); no part on the board uses it.

### 4.6 `D6` → SOD-123, and it carries a warning

Requirements derived from the netlist: it sits between `V_IN` (`J5`) and `V_IN_D` (the `U11`
input) on a **5 V** rail carrying the whole board's ~300 mA (estimate). The fitted part is a
B5819W, 40 V / 1 A.

- **V_R ≥ 20 V** (4× headroom on a 5 V rail exposed to adaptor transients)
- **I_F ≥ 500 mA** with margin over 300 mA
- **Low V_F**, every millivolt is lost headroom for `U9` (TLV70233 needs ≥ 3.3 V + dropout)
  and `U2` (5 V nominal input)

**SOD-123 over SOD-323:** larger pad, better thermal path for the ~105 mW dissipated, and
broader stock. Both footprints are present if you prefer the smaller.

> WARNING: **`Device:D_Schottky` puts `K` on pin 1.** Fitted the other way round, `D6` would
> block all power to the board. Correct orientation is **input → `A` (pin 2) → `K` (pin 1) → load**: the
> cathode band faces `U11`. Bring-up **Step 0b** (`10_bringup_plan.md`) checks it with a diode test. Do not re-derive
> it from the silkscreen.

### 4.7 `J1` and `J2` are the real placement problem, and `J2` is 2×08

A 1×16 header at 2.54 mm is **38.1 mm pin span, ~40.6 mm of body**, on a 64 mm board edge.
With `J1` at 1×15 (35.56 mm pin span, **38.1 mm** of body) that is **two ~40 mm connectors on a 64 × 64 mm board.**

**`J2` is a `2×08` at 2.54 mm, 17.8 mm span, ~20 mm body.** Same 16 pins,
same pin *numbers* as a 1×16, so **the netlist is the same**; only the physical arrangement differs.
Adjacent P/N pairs land on opposite rows, which is fine, better, for ribbon cable.

- `J1` stays 1×15, it is the MCU interface and single-row is far more useful on a breadboard
  or flying lead. Its 38.1 mm body has to be budgeted at placement.
- **KiCad's JST ZH library stops at 13 positions**, so a 16-way ZH is not a drop-in
  alternative even if JST makes one, it would be a second footprint to author.

> **Electrodes connect via DISCRETE WIRES, not FPC**, so `J2` is the 2×08 header.
>
> **Practical note for 16 discrete leads.** Do not try to crimp 16 individual female contacts
> onto a 2×08, that is fiddly and each one is a separate failure point in a moving harness.
> Use a **2×08 IDC socket on ribbon cable**, and break the ribbon out to the 16 electrode leads
> near the face end. One connector at the board, one mass-termination, and the P/N pair of each
> channel lands on **adjacent ribbon conductors**, which is what you want for common-mode
> rejection, since the pair stays physically together over the whole run.
>
> Pin mapping follows the netlist: `ELEC_1P` = pin 1, `ELEC_1N` = pin 2, … `ELEC_8N`
> = pin 16. On a 2×08 the odd pins sit in one row and the even pins in the other, so **each
> channel's P and N are directly opposite each other**, deliberate and correct.

---

### 4.8 `U3`/`U4`'s PowerPAD is pin 9 on `AVSS`

The `HVSSOP-8-1EP_…_ThermalVias` land has **9 pads**: pads 1-8 for the pins and pad **9**
for the exposed PowerPAD. The `CONVEY:TPS7A4901_DGN` symbol therefore carries **pin 9 =
`EP`**, so the pad has a net; without it the PowerPAD would land on the board **with no net
at all.** The datasheet is explicit, **SBVS121E Rev E p. 19:**

> *"The GND pin must be tied directly to the PowerPAD under the device. Connect the PowerPAD to
> any internal PCB ground planes using multiple vias directly under the device."*

`U3.9`/`U4.9` are on **`AVSS`**, and the `_ThermalVias` variant supplies the required vias.
Every pad/pin pair matches; no footprint in this design has an unconnected pad.

> **Symbol detail.** Pin 9 sits on the bottom edge at the same y as `GND` (pin 4), offset
> +2.54 mm in x, so `GND` keeps the coordinate its `AVSS` label sits on. This is the stock
> KiCad idiom: `Regulator_Linear:LP2951-3.0_WSON` puts GND at (0, −12.70) and **EP at
> (+2.54, −12.70)**; `LP3982ILD-1.8` puts GND at (0, −7.62) and **EP at (+2.54, −7.62)**.

`U1` TQFP-64 is 64/64, `U8` LGA-14 is 14/14, `J2`'s 2×08 is 16/16 against `Conn_01x16`.
**`EP` adds no BOM line.** The same pad-to-pin agreement for every part is checked by
`hardware/kicad/verify_board.py --gate` (pad-net parity against the netlist).

---

## 5. 3D models - cosmetic only

| Footprint | Parts | Model |
|---|---|---|
| `CONVEY:TPS7A4901_HVSSOP-8-1EP_…_ThermalVias` | U3, U4 | stock `MSOP-8-1EP_3x3mm_P0.65mm_EP1.68x1.88mm.step` - mechanically the same 3 × 3 mm MSOP-8 body |
| `CONVEY:ASEM1-2.048MHZ_3.2x2.5mm` | Y1 | Abracon vendor model of a body the same size, in `hardware/kicad/CONVEY.3dshapes/` |
| `CONVEY:JST_ZH_B2B-ZR_1x02_P1.50mm_Vertical` | J3, J4 | JST's own model in `CONVEY.3dshapes/` (KiCad 10 ships none for ZH) |
| `CONVEY:IMB0105S12_SIP7` | U2 | simplified body drawn for the project from the data-sheet dimensions, `IMB0105S12.step` in `CONVEY.3dshapes/` |
| `CONVEY:ICM-42688-P_LGA-14_3x2.5mm_P0.5mm` | U8 | vendor model in `CONVEY.3dshapes/` |
| everything else, including `J5` (JST PH) and `U11` | | KiCad 10 stock models |

`TestPoint` has no model tag by design. Origins and hashes of the models in
`CONVEY.3dshapes/` are in `DATASHEETS.md`. **None of these affects fabrication**; they serve the 3D render and
mechanical clearance checks only.

---

## 6. Cross-checks against the netlist

1. **Supply decoupling, per rail, from the netlist.** Every ADS1299 supply meets §11's
   *"10-µF and 0.1-µF per supply"*: `AVDD_5V` 10 µF (`C6`) + 3 × 1 µF + 3 × 0.1 µF ·
   `AVDD1_5V` 10 µF + 0.1 µF · `DVDD_3V3` 2 × 10 µF + 1 µF + 5 × 0.1 µF + 10 nF ·
   `V3V3_HOST` 1 µF + 2.2 µF + 3 × 0.1 µF + 10 nF · `V_ISO_IN` 10 µF + 2 × 22 µF.
   `05_netlist_table.md` §1a maps each part to its pin.
2. **ADS1299 §6 names no dielectric for the VCAP pins**, see §4.3.
3. **`C46` sits on `V_IN_F`** at the `U9` input (10 µF); `C66` (22 µF) is at the `U2` input.
   Together they are the 32 µF the eFuse's inrush slope charges.
4. **`V_ISO_IN` is about 10.3 V to 13.7 V between 10 % and full load and unspecified below**
   (calculation from the data-sheet limits), which sets the 25 V rating of every capacitor on
   that rail. See §4.1.

---

## 7. Cost note for JLCPCB

**51 BOM lines.** The parts likely to be **Extended** are those flagged (ext.) above (0.1 %
5.11 kΩ 0805, 4.7 nF C0G 0603, 10 µF 25 V 1206, the 100 µF polymer tantalum) and the 0.1 %
0402 resistors.
Every line carries a JLCPCB/LCSC number except the two generic headers `J2` and `JP2`. `U2`
is bought separately and soldered by hand; `U6` and `U7` go through JLCPCB's global
sourcing (see `../fab/SOURCING_NOTES.md`). JLCPCB charges a
per-unique-Extended-part fee, so expect a modest surcharge rather than a per-piece cost.
**Do not "simplify" by dropping the 0.1 % resistors or the C0G caps to save it** - both are
load-bearing (input matching in the ESD path, and signal-path distortion).

`C20` (1 nF, bias loop) and `C21`-`C28` (4.7 nF, input filter) are separate lines.
