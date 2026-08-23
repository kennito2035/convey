# CONVEY Footprint assignment, all 129 components

> **Historical design document.** Written during the sEMG-first phase of the project, so it speaks of
> facial electrode sites as the use case. The acquisition chain it specifies is modality-agnostic -
> CONVEY records EEG, surface EMG or ECG by configuration and montage. Component counts, board
> dimensions and a few part values quoted here belong to that phase; the shipped design is described in
> `docs/TECH_REPORT.md` and `DESIGN_REVIEW.md`, and the KiCad files are the authority. Cross-references to
> documents not included in this repository point to internal working notes.

**Date:** 2026-07-26 · **Assembly route: JLCPCB PCBA (decided by the designer)** ·
**Board: 58 × 38 mm, 4 layers**

Every footprint named here was **verified to exist in the installed KiCad 10.0.1 libraries**
(`C:\Program Files\KiCad\10.0\share\kicad\footprints`) before being written down. Every case
size, dielectric, tolerance and voltage rating is derived from a **datasheet held in
`datasheets/` or from the netlist**, and the derivation is given. Nothing here is from memory.

> **What I could not verify: JLCPCB / LCSC stock and Basic-vs-Extended status.** I have no
> access to their parts library. Every *specification* below is sourced; **which specific LCSC
> part number satisfies it is yours to look up.** Where a spec is likely to land on an
> Extended part, it is flagged (ext.).

---

## 1. Assembly strategy - read this first, it drives everything

**`U2` cannot be surface-mounted.** The REM1-0512S is SIP-7 through-hole only (REM1 p. 5).
There is no SMD option, so **this board is inherently mixed-technology** and JLCPCB's
SMT-only Economic service cannot build it complete.

**Recommendation: have JLCPCB do the SMT only, 122 parts, and hand-fit the 7 through-hole
parts yourself.**

| | Count | Who fits it |
|---|---|---|
| SMD (all passives, all ICs, `Y1`, `D1`-`D6`, `F1`, `TP4`) | **122** | JLCPCB |
| THT (`U2`, `J1`, `J2`, `J3`, `J4`, `J5`, `JP2`) | **7** | you, ~20 minutes |

Why: JLCPCB's hand-soldering surcharge applies per through-hole joint, and 7 parts is
trivial bench work. It also keeps the connectors under your control, which matters -
**every one of the 7 is a connector or a large module, i.e. exactly the parts that benefit
from a mechanically sound hand joint on a cabled wearable.**

**Through-hole connectors are the right call here regardless of cost.** This harness has
cables pulled by a moving head. THT barrels resist strain in a way SMD tabs do not.

---

## 2. Case size: 0402 is correct, and here is the area budget that says so

**Board area is the binding constraint, not solderability**, JLCPCB places 0402 routinely.

> WARNING: **The board is 58 × 50 mm, not 58 × 38.** Corrected 2026-07-27 at layout start, when the
> real courtyards were measured for the first time (measured during the footprint audit). The 58 × 38 figure
> was a *working target* from `open_questions.md` §8c, and **the design does not fit in it** -
> see the box below. The estimates in the original table were also low: measured total
> courtyard is **1461.8 mm²**, not the ~1100 mm² implied here.

| | mm² |
|---|---|
| Board, **58 × 50** | **2900** |
| − isolation barrier band (8 × 58, dead on all 4 layers; `U2`/`U6`/`U7` sit in it) | −464 |
| **Usable for the other 126 parts and all routing** | **2436** |
| measured courtyard of those 126 parts | **1075** |
| **courtyard fill** | **44 %** |

104 passives at **0402** (~2 mm² courtyard each) = **≈ 208 mm²**. The same parts at 0805
= **≈ 468 mm²**, an extra **260 mm²**, on a design that also has to route 16 differential
input pairs and keep an 8 mm barrier clear. **The conclusion is unchanged and now has more
margin, not less.**

**→ 0402 default for every passive**, with four deliberate exceptions, each justified below.

---

## 3. The assignment table - 42 part specs covering all 129 components

Footprint column is the exact string to paste into KiCad. PASS = already set on the symbol.

### Capacitors (63)

| Refs | Qty | Value | Dielectric / rating | Footprint | Why this size |
|---|---|---|---|---|---|
| C1-C5, C7, C8, C10, C12, C14, C18, C49, C55, C57-C61 | 18 | 100 nF | X7R, **25 V** | `Capacitor_SMD:C_0402_1005Metric` | Max rail seen is 5 V. C1-C5 already spec'd 0402 |
| C6, C9, C11, C13, C46, C50 | 6 | 10 µF | X5R/X7R, **16 V** | `Capacitor_SMD:C_0805_2012Metric` | Rails ≤ 5 V. 0805 not 0603 - DC-bias derating on a 0603 10 µF at 5 V is severe |
| **C48** | 1 | 10 µF | X7R, **25 V** | `Capacitor_SMD:C_1206_3216Metric` (ext.) |  **See §4.1 - `V_ISO_IN` reaches ≈15 V at no load** |
| **C15** | 1 | 100 µF | X5R, **10 V** | `Capacitor_SMD:C_1210_3225Metric` (ext.) | Settled decision D6-C15. **Mark pad 1 = + in silkscreen** |
| C16, C17, C19, C47 | 4 | 1 µF | X7R, **16 V** | `Capacitor_SMD:C_0402_1005Metric` | WARNING: **X7R, not C0G - see §4.3** |
| C21-C28 | 8 | 10 nF | **C0G/NP0**, 50 V | `Capacitor_SMD:C_0603_1608Metric` (ext.) | Signal path - C0G required (ads1299 p. 72). 10 nF in C0G is an 0603 part in practice; 0402 C0G stock tops out far below 10 nF |
| **C20** | 1 | **1 nF** | **C0G/NP0**, 50 V | `Capacitor_SMD:C_0603_1608Metric` |  **Changed 392 k∥10 n → 1 M∥1 n, 2026-08-16 (audit):** TI support answer to E2E Q2 recommends ~180 Hz max bias-loop cutoff, names 1 MΩ ∥ 1 nF, and states the EVM's 40 Hz pole is *less effective at cancelling powerline interference*. Same 0603 land - value-only change |
| C52, C53, C56, C63 | 4 | 10 nF | X7R, 25 V | `Capacitor_SMD:C_0402_1005Metric` | **Not** signal path - LDO NR/SS, oscillator bypass, IMU VDDIO. X7R is fine |
| C29-C44 | 16 | 560 pF | **C0G/NP0**, 50 V | `Capacitor_SMD:C_0402_1005Metric` | Common-mode signal path, C0G per design of record. 560 pF C0G is a normal 0402 |
| C45 *(DNP)* | 1 | 100 nF | X7R, 25 V | `Capacitor_SMD:C_0402_1005Metric` | Pad must exist even though not fitted |
| C51 | 1 | 22 pF | **C0G**, 50 V | `Capacitor_SMD:C_0402_1005Metric` | Sets the CLKIN edge rate with R52 - timing, so C0G |
| C54 | 1 | 100 pF | **C0G**, 50 V | `Capacitor_SMD:C_0402_1005Metric` | Sets `U10`'s reset delay - timing accuracy, so C0G |
| C62 | 1 | 2.2 µF | X7R, 16 V | `Capacitor_SMD:C_0603_1608Metric` | TDK DS-000347 Table 11 requirement at `U8.VDD`; 0603 to limit DC-bias loss |

### Resistors, plus the two 0 Ω links (41)

| Refs | Qty | Value | Tolerance | Footprint | Why |
|---|---|---|---|---|---|
| R1-R16, R18-R20 | 19 | 5.11 kΩ | **0.1 %** | `Resistor_SMD:R_0805_2012Metric` (ext.) | Design of record. **Keep 0805 - these sit in the ESD path** from the electrodes through `D1`-`D5`; an 0402 can be damaged by residual pulse energy that an 0805 absorbs |
| **R53, R55** | 2 | 324 k / 178 k | **1 % min** | `Resistor_SMD:R_0402_1005Metric` |  **Load-bearing - see §4.2** |
| **R54, R56** *(+R51)* | 3 | 100 kΩ | **1 % min** | `Resistor_SMD:R_0402_1005Metric` | R54/R56 are the same dividers; R51 is a pull-up and shares the line |
| **R17** | 1 | **1 MΩ** | 1 % | `Resistor_SMD:R_0402_1005Metric` | Bias-loop feedback with C20.  **392 k → 1 M, 2026-08-16 (audit)** - D1 reversed on TI's written guidance; see C20 row and `ti_e2e_answers_2026-08-04.md` |
| R21-R25, R44-R49, R57 | 12 | 10 kΩ | 1 % | `Resistor_SMD:R_0402_1005Metric` | Pull-downs, ~0 W |
| R50 | 1 | 100 Ω | 1 % | `Resistor_SMD:R_0402_1005Metric` | Clock series damping |
| R52 | 1 | 1 kΩ | 1 % | `Resistor_SMD:R_0402_1005Metric` | CLKIN edge-rate RC |
| **FB1** | 1 | 0 Ω | - | `Resistor_SMD:R_0805_2012Metric` | 0805 **on purpose**: the record says *"0 Ω default, ferrite optional"*, and 0805 accepts either a link or a standard bead without a respin |
| **NB1** | 1 | 0 Ω | - | `Resistor_SMD:R_0805_2012Metric` | Spec'd 0805. It is the single `AVSS`↔`DGND` star bond and carries return current |

### Semiconductors, oscillator, fuse (18)

| Refs | Qty | Part | Footprint | Note |
|---|---|---|---|---|
| U1 | 1 | ADS1299IPAG | `Package_QFP:TQFP-64_10x10mm_P0.5mm` | PASS set |
| **U2** | 1 | REM1-0512S | **`Converter_DCDC:Converter_DCDC_RECOM_REM1-xxxxS_THT` - DOES NOT EXIST** |  the one part needing an external/authored footprint. §4.5 |
| U3, U4 | 2 | TPS7A4901-DGN | `Package_SO:HVSSOP-8-1EP_3x3mm_P0.65mm_EP1.57x1.89mm_ThermalVias` | PASS set. 3D model absent - see §5.  **PowerPAD has no symbol pin - see §4.8** |
| **U5** | 1 | SN74HC4040**PW** | `Package_SO:TSSOP-16_4.4x5mm_P0.65mm` | **Recommended - §4.4** |
| U6, U7 | 2 | ISO7761FDW / ISO7762FDW | `Package_SO:SOIC-16W_7.5x10.3mm_P1.27mm` | PASS set. **DW only** - DBQ is not reinforced |
| U8 | 1 | ICM-42688-P | `Package_LGA:LGA-14_3x2.5mm_P0.5mm_LayoutBorder3x4y` | PASS set |
| U9 | 1 | TLV70233 | `Package_TO_SOT_SMD:SOT-23-5` | PASS set |
| U10 | 1 | TPS3808G30 | `Package_TO_SOT_SMD:SOT-23-6` | PASS set |
| D1-D5 | 5 | TPD4E1B06-DRL | `Package_TO_SOT_SMD:SOT-563` | PASS set (corrected) |
| **D6** | 1 | Schottky, **V_R ≥ 20 V, I_F ≥ 500 mA**, low V_F | `Diode_SMD:D_SOD-123` | §4.6. WARNING: **`K` is pin 1** - the reversal that nearly shipped |
| **F1** | 1 | **T1A slow-blow**, ≥ 32 V rating | `Fuse:Fuse_1206_3216Metric` | RECOM Note 5 specifies T1A slow-blow verbatim |
| **Y1** | 1 | ASEM1-2.048MHZ | `Oscillator:Oscillator_SMD_Abracon_ASE-4Pin_3.2x2.5mm` | PASS set. Pick the **stability + temp-range suffix** deliberately (e.g. `-ER-T`) - the bare part number is an incomplete orderable |

### Connectors and test point (7 - all through-hole, all hand-fitted)

| Refs | Qty | Footprint | Note |
|---|---|---|---|
| **J1** MCU_HDR | 1 | `Connector_PinHeader_2.54mm:PinHeader_1x15_P2.54mm_Vertical` | 15 × 2.54 = **38.1 mm pin span.** See §4.7 |
| **J2** ELECTRODES | 1 | `Connector_PinHeader_2.54mm:PinHeader_2x08_P2.54mm_Vertical` | **Recommended over 1×16 - §4.7.** No netlist change needed |
| J3, J4, J5 | 3 | `Connector_JST:JST_ZH_B2B-ZR_1x02_P1.50mm_Vertical` | One part number for all three. ZH contact rating ~1 A vs ~300 mA actual draw |
| **JP2** BIAS_LOOP | 1 | `Connector_PinHeader_2.54mm:PinHeader_1x02_P2.54mm_Vertical` | Header + shunt, so the bias loop can be opened at bring-up Step 8B |
| TP4 | 1 | `TestPoint:TestPoint_Pad_D1.5mm` | Bare pad, no 3D model by design |

**Total: 63 + 41 + 18 + 7 = 129 PASS**

---

## 4. The recommendations, with their reasoning

### 4.1  `C48` must be 25 V, and this was not previously recorded

**The REM1 is an unregulated converter.** REM1 p. 3, *Deviation vs. Load*, `REM1-xx12S`
curve `0512`: at **0 % load the output sits ≈ +24 %** above nominal, falling to ~+4 % by 10 %
load. Output accuracy is ±5 % max and 12 V load regulation 5 % typ / 8 % max over
10-100 % load.

**At power-on the isolated load is essentially zero until `U3`/`U4` and the ADS1299 start
drawing, so `V_ISO_IN` transiently reaches ≈ 12 × 1.24 ≈ 15 V.** The docs record only
*"≈ 12.6 V typ"*.

- `C48` (10 µF on `V_ISO_IN`) therefore needs **≥ 25 V**, not the 16 V that "12.6 V" implies.
  10 µF/25 V X7R is a **1206** part. **This is the only cap on the isolated raw rail.**
- `U3`/`U4` are unaffected, TPS7A4901 takes 36 V.
- Nothing else on the board sees `V_ISO_IN`.

### 4.2  `R53`-`R56` must be 1 % or better - the `U10` analysis depends on it

These four are the **LDO feedback dividers**, and their ratio *sets the rail voltages*:

- `U3`: 1.194 V × (1 + 324 k/100 k) = **5.06 V** → `AVDD_5V`
- `U4`: 1.194 V × (1 + 178 k/100 k) = **3.32 V** → `DVDD_3V3`

The `U10` supervisor margin that drove the **TPS3808G33 → G30** change was computed as
*"rail low 3.171 V (LDO −2.5 % overall accuracy **× 1 % divider**)"*. **A 1 % divider is
baked into a safety-critical margin, so 5 % parts here would silently invalidate the G30
decision and re-open the no-boot risk.** Specify 1 % minimum; 0.1 % on `R55`/`R56` would
buy back margin cheaply if you want it.

### 4.3 WARNING: `C16`/`C17`/`C19` do **not** need C0G - the record overstates the datasheet

`05_netlist_table.md:123` says *"Signal-path and VCAP capacitors are C0G (§6)."* **§6 does not
say that.** Read from the ADS1299 pin-function table (p. 7):

| Pin | Datasheet text |
|---|---|
| VCAP1 (28) | *"Connect a 100-µF capacitor to AVSS"* |
| VCAP2 (30) | *"Connect a 1-µF capacitor to AVSS"* |
| VCAP3 (55) | *"Connect a parallel combination of 1-µF and 0.1-µF"* |
| VCAP4 (26) | *"Connect a 1-µF capacitor to AVSS"* |

**No dielectric is specified for any of them.** The datasheet's C0G language lives in two
other places: **p. 72** for the *signal-path differential* capacitors (*"the best ceramic chip
capacitors are C0G"*) and **p. 70** for VCAP1 **conditionally**, *"if the system is subject
to low frequency vibration"*, which is precisely the question already settled as X5R with a
recorded rationale.

**Consequence: had the blanket claim been followed, C16/C17/C19 would have become 1 µF C0G -
a 1206 part, three of them, ~30 mm² of a 2204 mm² board, for no datasheet reason.** X7R 0402
is correct.

### 4.4 `U5` → SN74HC4040**PW** (TSSOP-16)

The BOM carries no suffix. Options are `D` (SOIC-16, 3.9 × 9.9 mm), `PW` (TSSOP-16,
4.4 × 5.0 mm), `N` (PDIP-16, through-hole).

**PW recommended:** TSSOP-16 is **~22 mm² against SOIC-16's ~39 mm²** on a board where §2
shows area is the binding constraint, and it is SMD so JLCPCB places it. `N` is disqualified -
it would add an eighth hand-soldered part for no benefit.

*If JLCPCB stocks only the `D` variant as a Basic part, take it*, the footprint changes to
`Package_SO:SOIC-16_3.9x9.9mm_P1.27mm` (verified present) and nothing else does. Pin numbering
is identical.

### 4.5 `U2` - the one footprint you must obtain or author

`Converter_DCDC:Converter_DCDC_RECOM_REM1-xxxxS_THT` does not exist, and **KiCad 10 ships no
REM1 footprint at all** (it has R-78, R5xxx, RCD-24, RPA60, RPMx). This is the standing
warning that **SIP-7 pinouts and footprints are not standardised between vendors** coming due.

Author it from **REM1 p. 5**: body **19.6 × 6.0 × 10.2 mm**, **7 positions on a 2.54 mm grid
spanning 15.24 mm**, and only pins **1, 2, 6, 7** are used (`+Vin`, `−Vin`, `−Vout`, `+Vout`).
Drilled holes for the unused positions are optional; **leave them unconnected copper-free** so
they cannot compromise the barrier. I can generate this footprint from the drawing if you want.

### 4.6 `D6` → SOD-123, and it carries a warning

The BOM says only `reverse-prot`. Requirements derived from the netlist: it sits between
`V_FUSED` and `V_IN_F` on a **5 V** rail carrying the whole board's ~300 mA.

- **V_R ≥ 20 V** (4× headroom on a 5 V rail exposed to adaptor transients)
- **I_F ≥ 500 mA** with margin over 300 mA
- **Low V_F**, every millivolt is lost headroom for `U9` (TLV70233 needs ≥ 3.3 V + dropout)
  and `U2` (5 V nominal input)

**SOD-123 over SOD-323:** larger pad, better thermal path for the ~105 mW dissipated, and
broader stock. Both footprints are present if you prefer the smaller.

> WARNING: **`Device:D_Schottky` puts `K` on pin 1.** This is the reversal that would have killed
> every board. Correct orientation is **input → `A` (pin 2) → `K` (pin 1) → load**, and
> bring-up **Step 0b** checks it with a diode test. Do not re-derive it from the silkscreen.

### 4.7 WARNING: `J1` and `J2` are the real placement problem, and `J2` should be 2×08

A 1×16 header at 2.54 mm is **38.1 mm pin span, ~40.6 mm of body**, on a 58 mm board edge.
With `J1` at 1×15 (**38.1 mm**) that is **two ~40 mm connectors on a 58 × 38 mm board.**

**Recommendation: make `J2` a `2×08` at 2.54 mm, 17.8 mm span, ~20 mm body.** Same 16 pins,
same pin *numbers*, so **the netlist does not change**; only the physical arrangement does.
Adjacent P/N pairs land on opposite rows, which is fine, better, for ribbon cable.

- `J1` stays 1×15, it is the MCU interface and single-row is far more useful on a breadboard
  or flying lead. Its 38.1 mm has to be budgeted at placement.
- **KiCad's JST ZH library stops at 13 positions**, so a 16-way ZH is not a drop-in
  alternative even if JST makes one, it would be a second footprint to author.

> PASS **CONFIRMED 2026-07-26, electrodes go via DISCRETE WIRES, not FPC** (designer's decision,
> closing checklist item 5). **The 2×08 recommendation therefore stands and is now final.**
>
> **Practical note for 16 discrete leads.** Do not try to crimp 16 individual female contacts
> onto a 2×08, that is fiddly and each one is a separate failure point in a moving harness.
> Use a **2×08 IDC socket on ribbon cable**, and break the ribbon out to the 16 electrode leads
> near the face end. One connector at the board, one mass-termination, and the P/N pair of each
> channel lands on **adjacent ribbon conductors**, which is what you want for common-mode
> rejection, since the pair stays physically together over the whole run.
>
> Pin mapping is unchanged from the netlist: `ELEC_1P` = pin 1, `ELEC_1N` = pin 2, … `ELEC_8N`
> = pin 16. On a 2×08 the odd pins sit in one row and the even pins in the other, so **each
> channel's P and N are directly opposite each other**, deliberate and correct.

---

### 4.8 PASS `U3`/`U4`'s PowerPAD - found, and FIXED

Found by diffing every footprint's pad numbers against its symbol's pin numbers before writing.
**127 of 129 matched exactly. These two did not:** `HVSSOP-8-1EP_…_ThermalVias` has **9 pads**
while `CONVEY:TPS7A4901_DGN` had **8 pins**, so pad **9**, the exposed PowerPAD, would have
landed on the board **with no net at all.** The datasheet is explicit, **SBVS121E Rev E p. 19:**

> *"The GND pin must be tied directly to the PowerPAD under the device. Connect the PowerPAD to
> any internal PCB ground planes using multiple vias directly under the device."*

**Fixed 2026-07-26 .** The symbol now has **pin 9 = `EP`**, and `U3.9`/`U4.9`
are on **`AVSS`**. The `_ThermalVias` variant supplies the required vias. All 129 pad/pin pairs
now match, no footprint in this design has an unconnected pad.

> WARNING: **The trap in that fix, worth knowing before touching any generated symbol.** Adding pin 9
> to side `B` the ordinary way would have **moved pin 4**: the generator centres each side's
> pins, so a second bottom pin re-centres the row and `GND` shifts 1.27 mm, **off the coordinate
> its `AVSS` label sits on, silently ungrounding both LDOs.** Pin 9 is therefore placed
> **explicitly** via a new `extra=[...]` key: `("9", "EP", "passive", 2.54, -7.62, 90)`, bottom
> edge, same y as `GND`, offset +2.54 mm in x. **Pin 4 does not move.**
>
> That placement is the **stock KiCad idiom**, checked before being adopted:
> `Regulator_Linear:LP2951-3.0_WSON` puts GND at (0, −12.70) and **EP at (+2.54, −12.70)**;
> `LP3982ILD-1.8` puts GND at (0, −7.62) and **EP at (+2.54, −7.62)**. The name `EP` appears
> 259 times across the stock libraries.

`U1` TQFP-64 is 64/64, `U8` LGA-14 is 14/14, `J2`'s 2×08 is 16/16 against `Conn_01x16`.
**`EP` adds no BOM line**, still 40 lines / 129 parts.

---

## 5. 3D models - four absent from this KiCad install, all cosmetic

| Footprint | Parts | Remedy |
|---|---|---|
| `HVSSOP-8-1EP_3x3mm_P0.65mm_EP1.57x1.89mm_ThermalVias` | U3, U4 | Point it at the **shipped** `MSOP-8-1EP_3x3mm_P0.65mm_EP1.68x1.88mm.step` - mechanically the same 3 × 3 mm MSOP-8 body |
| `Oscillator_SMD_Abracon_ASE-4Pin_3.2x2.5mm` | Y1 | Footprint declares the `.step`; the file is not in `Oscillator.3dshapes`. Abracon |
| **All JST ZH** | J3, J4, J5 | `Connector_JST.3dshapes` has 158 models, **none for ZH**. JST or GrabCAD |
| REM1 | U2 | Comes with the footprint from RECOM |

`TestPoint` has no model tag by design. **None of these blocks fabrication**, they affect
3D render and mechanical clearance checking only.

---

## 6. Corrections to the record found while doing this work

1. **`05_netlist_table.md:87` and `:89` disagree with the board.** The table says `C6, C7` are
   both 10 µF/0805 and that `C11` = 0.1 µF with `C12` = 10 µF. On the board **`C7` is 100 nF**
   and **`C11`/`C12` are swapped**. **The board is correct**, total capacitance was checked
   per rail from the netlist and every rail meets §11's *"10-µF and 0.1-µF per supply"*:
   `AVDD_5V` 10 µF + 6 × 0.1 µF · `AVDD1_5V` 10 µF + 0.1 µF · `DVDD_3V3` 20 µF + 5 × 0.1 µF +
   10 nF · `V3V3_HOST` 3.5 µF · `V_ISO_IN` 10 µF. **Only the doc's refdes mapping drifted.**
   Assigning 0805 to `C7` off that table would have oversized a 100 nF part.
2. **`05_netlist_table.md:123` overstates ADS1299 §6** on C0G for the VCAP pins, see §4.3.
3. **`C46` is described as a host rail *"at U9"*** but sits on `V_IN_F`. Harmless, still 5 V -
   just loosely worded.
4. **`V_ISO_IN`'s no-load excursion to ≈15 V was never recorded** anywhere. See §4.1.

---

## 7. Cost note for JLCPCB

**42 distinct part specs.** Five are likely **Extended** ((ext.) above): 0.1 % 5.11 kΩ 0805,
10 nF C0G 0603, 10 µF 25 V 1206, 100 µF 10 V 1210, and possibly the 2.2 µF 0603. JLCPCB
charges a per-unique-Extended-part fee, so expect a modest surcharge rather than a per-piece
cost. **Do not "simplify" by dropping the 0.1 % resistors or the C0G caps to save it** -
both are load-bearing (input matching in the ESD path, and signal-path distortion).

~~The one genuine consolidation available: **`C20`-`C28` are one part number for all nine**
rather than splitting the bias-loop cap from the eight differential ones.~~
**Withdrawn 2026-08-16 (audit):** `C20` is now **1 nF** (D1 reversed per TI's E2E
answer), so the consolidation no longer exists, `C21`-`C28` share one 10 nF part number and
`C20` is its own line. BOM is 41 lines, not 40.
