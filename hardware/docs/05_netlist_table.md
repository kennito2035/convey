# CONVEY Canonical Net List

> **Design document.** It uses facial sEMG as its worked use case, so it speaks of facial
> electrode sites. The acquisition chain it specifies is modality-agnostic: CONVEY records EEG, surface EMG or ECG by configuration and montage. The net tables, part values
> and footprints below agree with `hardware/kicad/CONVEY.net`. The design is described in
> `docs/TECH_REPORT.md` and `DESIGN_REVIEW.md`, and the KiCad files are the authority.

**This is the canonical artifact.** Every other document renders from it. It is what a
human checks with the ADS1299 datasheet open. §13 lists every component with its value,
footprint and fitted state.

Board: **CONVEY**, hardware **Rev 53** (KiCad title block) · AFE: **ADS1299IPAG** (TQFP-64 PAG)

Net class: `A` analog · `D` digital · `P` power · **`PC` patient-contact**

---

## 0. Scope and completeness - read before using

| Block | Pin-level completeness | Why |
|---|---|---|
| ADS1299 core (U1), all 64 pins | **COMPLETE - verified** | Pin table extracted from datasheet §6 and independently diffed 64/64 against the KiCad 10 stock symbol |
| Analog front end, bias, reference, clock | **COMPLETE** | All values traceable to datasheet or reference designs |
| **Isolation barrier `U6`/`U7`, LDOs `U3`/`U4`, TVS `D1`-`D5`, IMU `U8`** | **COMPLETE - pins read from the datasheet** | Part selection: `11_part_selection.md`. Pins read from TI **SLLSER1H** Rev H, **SBVS121E** Rev E, **SLVSBQ8E** Rev E and TDK **DS-000347** version 1.6 §4.1, all four listed with their SHA-256 in `DATASHEETS.md`. |
| **Isolated DC-DC `U2`, counter `U5`, host regulator `U9`, supervisor `U10`, oscillator `Y1`** | **COMPLETE - pins read from the datasheet** | Every pin read from the manufacturer's own document. Sources, all listed with their SHA-256 in `DATASHEETS.md`: XP Power **IMB01** series, 30 April 2026 (`U2`), TI **SCLS160E** Rev E (`U5`), TI **SLVSAG6D** Rev D (`U9`), TI **SBVS050M** Rev M (`U10`), SCTF **Multi Voltage MHz Crystal Oscillator** (0CM to 7CM series), revision 05/12/2026 (`Y1`). |
| **eFuse `U11`, input chain, indicator LEDs, `JP3`, test pad `TP4`** | **COMPLETE - pins read from the datasheet and the netlist** | `U11` = TPS259631DDAR, pins read from TI **SLVSET8A** Rev A (`DATASHEETS.md`). §1 and §1b. |

**Every pin in this net list is read from a manufacturer datasheet listed in `DATASHEETS.md`.**
No pin is assumed.

> **`U10` is the TPS3808G30** (2.79 V threshold, SBVS050M). Its pins are the same in every
> threshold option; the option matters because the G33 part (3.07 V threshold, before
> tolerance and hysteresis) leaves too little margin below the lowest `DVDD_3V3` the LDO and
> divider tolerances allow (design calculation), which could hold the oscillator off.

---

## 1. Power nets

| Net | Class | Connected pins (refdes.pin) | Notes |
|---|---|---|---|
| `V_IN` | P | J5.1, **D6.2** (A) | 5 V input through `J5` (JST PH, 2.0 mm pitch, 2-pin) from a USB power bank or a 5 V adaptor. Host side, **non-isolated**. The only copper ahead of the reverse-polarity diode; keep it as short as the connector allows. |
| `V_IN_D` | P | **D6.1** (K), **U11.4** (IN), R60.1, C68.1 | Reverse-protected input, ahead of the eFuse. `C68` (0.1 µF) is the `U11` input bypass; `R60` is the top of the UVLO/OVLO divider (§1b). |
| `V_IN_F` | P | **U11.5** (OUT), **U9.1** (IN), **U9.3** (EN, tied to IN), **U2.1** (+Vin), C46.1, C66.1, R58.1 | Protected input: reverse-protected by `D6` and switched by the `U11` eFuse. Everything downstream sees this. `R58` feeds the POWER LED `D7`. |
| `GND_HOST` | P | J5.2, J1.2, J1.15, **U11.1** (GND), **U11.9** (PowerPAD), **U9.2** (GND), **U2.2** (−Vin), **U6.8**, **U7.8**, **U7.4**, **U7.5**, **U8.6**, **U8.7**, **U8.2**, **U8.3**, **U8.10**, **U8.11**, C46.2, C47.2, **C51.2**, **C57.2, C58.2, C61.2, C62.2, C63.2**, C66.2, C67.2, C68.2, R62.2, R63.2, D7.1 | Host-side 0 V. **Never bonded to AVSS/DGND.** `U7.4`/`U7.5` are the two spare isolator inputs, tied low (§9). `U8.7` is `RESV` - DS-000347 §4.1 says *"Connect to GND"* (mandatory, unlike pins 2/3/10/11 which are *"No Connect or Connect to GND"*; this board grounds those four as well). See the `U8` note below. |
| `V3V3_HOST` | P | **U9.5** (OUT), **U6.1**, **U7.1**, **U8.8**, **U8.5**, **JP3.2**, **R65.2**, C47.1, **C57.1, C58.1, C61.1, C62.1, C63.1** | Host-side 3.3 V from `U9`. `U8.8` = `VDD`, `U8.5` = `VDDIO`. `R65` (10 kΩ) pulls `nCS_IMU` up to this rail. **Not wired to `J1`**: see `J1_3V3`. |
| `J1_3V3` | P | **J1.1**, **JP3.1** | `J1` pin 1. Joined to `V3V3_HOST` only through the solder jumper `JP3`, which is **open by default**, so a host 3.3 V output cannot be tied onto the `U9` regulator output. The board is powered from `J5`; leave `J1` pin 1 unconnected unless `JP3` is bridged on purpose. |
| `V_ISO_IN` | P | **U2.7** (+Vout), **U3.8**, **U3.5**, **U4.8**, **U4.5**, C48.1, C64.1, C65.1, R66.1 (DNP) | Isolated raw rail out of the DC-DC (`U2`, XP Power IMB0105S12): 12 V nominal, unregulated; **about 10.3 V to 13.7 V** while the load is at least 10 % of the 84 mA rating (calculation: the data sheet's set accuracy, line and load regulation limits added, 12 V ± 14.5 %, IMB01 p. 2). Below 10 % load the data sheet gives no output voltage; `R66` (2.4 kΩ, 1206, **not fitted**) is the dummy load for that case (§9B). `U3.8`/`U4.8` = `IN`, `U3.5`/`U4.5` = `EN` (tied to `IN`). `C64`/`C65` (22 µF, 25 V, 0805) are the LDO input capacitors; `C48` (10 µF, 25 V, 1206) sits at the `U2` output. |
| `AVDD_5V` | P | **U3.1**, U1.19, U1.21, U1.22, U1.56, U1.59, FB1.1, C1.1-C7.1, C69.1, R53.1 | **5.0 V ±5 %** analog. §7.3 range 4.75-5.25 V. `U3.1` = `OUT`. `R53`/`C69` are the upper feedback resistor and the feed-forward capacitor of `U3` (§9B). *(There are no unused-input ties (`R26`-`R41`): CONVEY uses all 8 channels.)* |
| `AVDD1_5V` | P | U1.54, FB1.2, C8.1, C9.1 | Charge-pump supply. See the FB1 note below. |
| `AVSS` | P | **U2.6** (−Vout), **U3.4**, **U3.9** (PowerPAD), **U4.4**, **U4.9** (PowerPAD), **NB1.1**, U1.20, U1.23, U1.32, U1.53, U1.57, U1.58, U1.25, C1.2-C9.2, **C11.2**, C13.2-C19.2, C29.2-C44.2, C45.2 (DNP), C48.2, C52.2, C53.2, C64.2, C65.2, C72.2 (DNP), C73.2 (DNP), D1.2-D5.2, R54.2, R56.2, R66.2 (DNP) | Analog 0 V. **U1.25 (VREFN) tied here** per §9.3.1.3.4 Fig 25. `C11` is the `U4` output capacitor and returns to `U4`'s own ground here, not to `DGND`. `D1.2`-`D5.2` are the TVS ground pins. *(There are no SRB tie-offs (`R42`/`R43`): both SRB pins are wired to electrodes. `C45`, `C72`, `C73` and `R66` **are** on the board as footprints, flagged with the `(dnp yes)` attribute and not fitted.)* |
| `DVDD_3V3` | P | **U4.1**, U1.48, U1.50, C10.1, C11.1, C12.1, **Y1.4**, U5.16, **U10.6** (VDD), **U10.5** (SENSE), **U10.3** (MR), **R51.2**, **U6.16**, **U7.16**, C49.1, C50.1, **C55.1**, **C56.1**, **C59.1, C60.1**, C70.1, R55.1, R59.1 | 3.3 V isolated digital. §7.3 DVDD range **1.8-3.6 V** ⇒ 3.3 V valid. `U4.1` = `OUT`; `U6.16`/`U7.16` = `VCC2`. `R55`/`C70` are the upper feedback resistor and feed-forward capacitor of `U4` (§9B); `R59` feeds the STATUS LED `D8`. |
| `DGND` | P | **NB1.2**, U1.31, U1.33, U1.41, U1.49, U1.51, U5.8, **U5.11**, **Y1.2**, **U10.2**, R21.2, R22.2-R25.2, **R44.2-R49.2**, R57.2, R64.2, C10.2, C12.2, C49.2, C50.2, **U6.9**, **U7.9**, **C54.2**, **C55.2**, **C56.2**, **C59.2, C60.2**, C74.2 (DNP), D8.1 | Isolated digital 0 V. `U6.9`/`U7.9` = `GND2`. **`U5.11` = `CLR`, tied low (see §7).** `U10.2` = TPS3808 GND; `Y1.2` = oscillator GND; `D8.1` = STATUS LED cathode. |

> ### WARNING: `D6` orientation, read this before touching the input chain
>
> **KiCad's `Device:D_Schottky` puts `K` (cathode) on pin 1 and `A` (anode) on pin 2**, not
> the intuitive anode-first order. Correct series reverse protection is therefore
> **input → `A` = pin 2 → `K` = pin 1 → load**, which is what the table above specifies.
> Assembly: the cathode band of `D6` faces `U11`.
>
> The full input chain is:
> `J5.1 → [V_IN] → D6.A → D6.K → [V_IN_D] → U11 IN (pin 4) → U11 OUT (pin 5) → [V_IN_F] → U9, U2, C46, C66, R58`
>
> `D6` sits ahead of the eFuse because the TPS2596 has no reverse-polarity protection of its own.

### 1b. Input protection - `U11` eFuse and the indicator LEDs

`U11` is a TI **TPS259631DDAR** eFuse (HSOIC-8 PowerPAD, pins from SLVSET8A). There is no fuse on
the board: `U11` limits current, locks out over- and under-voltage, and controls the inrush
slope.

| Net | Class | Connected pins | Note |
|---|---|---|---|
| `U11_EN` | P | **U11.3** (EN/UVLO), R60.2, R61.1 | Middle of the three-resistor divider `R60`/`R61`/`R62` (51 kΩ / 5.6 kΩ / 15 kΩ, all 0.1 %) |
| `U11_OVLO` | P | **U11.8** (OVLO), R61.2, R62.1 | Bottom tap of the same divider |
| `U11_ILM` | P | **U11.7** (ILM), R63.1 | `R63` = 2 kΩ to `GND_HOST` sets the current limit |
| `U11_DVDT` | P | **U11.2** (dVdt), C67.1 | `C67` = 10 nF to `GND_HOST` sets the output slew rate |
| - | - | **U11.6** (`FLT`) | open-drain fault output, not used, no net |
| `Net-(D7-A)` | P | D7.2 (A), R58.2 | POWER LED (red): `V_IN_F` → `R58` 1.5 kΩ → `D7` → `GND_HOST` |
| `Net-(D8-A)` | P | D8.2 (A), R59.2 | STATUS LED (blue): `DVDD_3V3` → `R59` 330 Ω → `D8` → `DGND`, lit only when the whole isolated chain is up |

Design values from the SLVSET8A equations (thresholds 1.2 V typ, 1.17 V to 1.22 V over
temperature; calculation, not measured):

```
UVLO rising   1.2 V × (51k + 5.6k + 15k) / (5.6k + 15k) = 4.17 V
OVLO rising   1.2 V × (51k + 5.6k + 15k) / 15k          = 5.73 V   (5.58 V to 5.83 V over the threshold range)
I_LIM         903 / R_ILM + 0.0112 A = 903 / 2000 + 0.0112 = 0.46 A
dV/dt         42000 / C_dVdt(pF) = 42000 / 10000          = 4.2 mV/µs
inrush        (C46 + C66) × dV/dt = 32 µF × 4.2 mV/µs      = 134 mA
```

The inrush figure covers the capacitance on `V_IN_F` only. `U2` starts at the same time into
the capacitors on `V_ISO_IN`, so the input current may briefly reach the 0.46 A limit
(calculation, not tested; the first power-up in `10_bringup_plan.md` scopes `V_IN_F`).

A 9 V or 12 V adaptor plugged into `J5` therefore locks out instead of reaching `U9` or `U2`.

> **`AVSS` ↔ `DGND` bond, `NB1`.** Single star point beside `U1`, at x 139.3, y 74.4: about
> 5 mm off the right edge of the package body, near its upper-right corner. Per §12.1 *"the
> split between the analog and digital grounds must be connected together at the ADC."*
> `NB1` is a 0 Ω 0805 and **appears on both nets above.** It is what holds the §7.1
> AVSS-to-DGND window (−3 V … +0.2 V); without it nothing would enforce that limit.

### 1a. Supply decoupling - values

The datasheet gives **three different prescriptions** for the supply pins; §11 is adopted,
with the §6 1 µF per supply pin added on the AVDD and DVDD rails. The Placement column gives
the distance on the board from the capacitor's supply pad to the nearest same-net pin of the
part it serves, pad centre to pad centre.

| Source | Prescription |
|---|---|
| §6 Pin Functions (pp. 6-7) | *"Connect a 1-µF capacitor to AVSS"* (AVDD) / *"…to AVSS1"* (AVDD1) / *"…to DGND"* (DVDD) |
| **§11 Power Supply Recommendations (p. 70)** | *"Bypass each device supply with 10-µF and 0.1-µF solid ceramic capacitors."* ← **adopted** |
| Figure 77 (p. 71) | 1 µF + 0.1 µF |

| Ref | Value | Rail | Placement |
|---|---|---|---|
| C1-C3 | **0.1 µF** X7R 0402 ×3 | `AVDD_5V` | `U1` AVDD pins 22, 19, 56: about 1.5 mm each |
| C4, C5, C7 | **1 µF** X5R 0402 ×3 | `AVDD_5V` | `C5` 1.5 mm from pin 59, `C4` 1.9 mm and `C7` 2.7 mm from pin 19 - the §6 *"1-µF capacitor"* per supply pin |
| C6 | **10 µF** X5R 0805 | `AVDD_5V` | `U3` output capacitor, 2.1 mm from `U3.1` |
| C8 / C9 | **0.1 µF** / **10 µF** | `AVDD1_5V` | 1.5 mm / 4.2 mm from pin 54 |
| C10 / C12 | **0.1 µF** / **1 µF** | `DVDD_3V3` | `C10` 1.9 mm from pin 48; **`C12` 5.5 mm from pin 50** |
| C11 | **10 µF** X5R 0805 | `DVDD_3V3` to **`AVSS`** | `U4` output capacitor, 1.9 mm from `U4.1`, returned to `U4`'s ground |
| C46, C47 | 10 µF / 1 µF | `V_IN_F` / `V3V3_HOST` | 2.6 mm from `U9.3` / 2.9 mm from `U9.5` - satisfies TLV702's *"1-µF ceramic at IN and OUT"* |
| C66 | **22 µF, 25 V**, X5R 0805 | `V_IN_F` | `U2` input, beside pins 1 and 2: 4.7 mm from `U2.1` |
| C68 | 0.1 µF | `V_IN_D` | `U11` input bypass, 2.0 mm from `U11.4` |
| C48 | 10 µF, 25 V, 1206 | `V_ISO_IN` | 3.8 mm from `U2.7` (+Vout) |
| C64, C65 | **22 µF, 25 V**, X5R 0805 | `V_ISO_IN` | `C64` 2.5 mm from `U3.8`, `C65` 1.9 mm from `U4.8` - TPS7A49 needs ≥ 2.2 µF at `IN` (SBVS121E), and a 22 µF part keeps about 3.8 µF at 12.4 V of DC bias (see note below) |
| C49, C50 | 0.1 µF / 10 µF | `DVDD_3V3` | `C49` 1.9 mm from `U10.3`; `C50` 4.9 mm from `Y1.4` |
| **C57** | **0.1 µF** | `V3V3_HOST` | **`U7.1` (VCC1), 1.8 mm** - TI SLLSER1H Table 8-1 |
| **C58** | **0.1 µF** | `V3V3_HOST` | **`U6.1` (VCC1), 2.7 mm** - TI SLLSER1H Table 8-1 |
| **C59** | **0.1 µF** | `DVDD_3V3` | **`U7.16` (VCC2), 2.2 mm** - TI SLLSER1H Table 8-1 |
| **C60** | **0.1 µF** | `DVDD_3V3` | **`U6.16` (VCC2), 2.6 mm** - TI SLLSER1H Table 8-1 |
| **C61 / C62** | **0.1 µF / 2.2 µF** | `V3V3_HOST` | **`U8.8` (VDD), 2.8 mm / 4.7 mm** - TDK DS-000347 §4.3 Table 11 (p. 22, which specifies X7R; the BOM `C62` is an X7R part) |
| **C63** | **10 nF** | `V3V3_HOST` | **`U8.5` (VDDIO), 1.1 mm** - TDK DS-000347 §4.3 Table 11 |

> **`C64`/`C65` are 22 µF, 25 V, 0805 because of DC bias.** The TPS7A49 needs at least
> 2.2 µF at `IN` (SBVS121E). At the 12 V nominal of the rail, a class-2 capacitor
> keeps only part of its value. On the manufacturers' typical curves a 4.7 µF, 25 V, X5R
> 0603 part (Murata GRM188R61E475KE11, listed in `DATASHEETS.md`) keeps under 1 µF at
> 12.6 V, and a 10 µF, 25 V, X5R 0805 part (Samsung CL21A106KAYNNNE) about 1.8 µF. The
> fitted part is a Murata GRM21BR61E226ME44L (22 µF, ±20 %, 25 V, X5R, 0805): 3.8 µF at
> 12.4 V and 3.1 µF at 15 V on its typical curve (25 °C, 0.5 Vrms test signal), and 3.0 µF
> at 12.6 V with the −20 % tolerance (calculation). These are typical figures, not
> guaranteed minimums, and nothing here is measured on a board.

> ### `C57`-`C63`: **manufacturer-required** decoupling on the isolators and the IMU
>
> The TLV702 and `U2` input capacitors (`C46`-`C50`, `C66`) do not cover the parts that sit on
> `V3V3_HOST` and on the isolated side of the isolators, and both of those specify
> decoupling explicitly:
>
> - **TI SLLSER1H Table 8-1** *(Design Parameters)*: *"Decoupling capacitor between VCC1 and
>   GND1, **0.1 µF**"*, *"Decoupling capacitor from VCC2 and GND2, **0.1 µF**"*, and the
>   text: *"the ISO776x family of devices only requires two external bypass capacitors to
>   operate."* **Not optional.** `U6` and `U7` each need one per side ⇒ `C57`-`C60`.
> - **TDK DS-000347 §4.3 Table 11** *(Bill of Materials for External Components)*: VDD bypass
>   **0.1 µF + 2.2 µF X7R**, VDDIO bypass **10 nF X7R** ⇒ `C61`, `C62`, `C63`.
>
> `C47` (1 µF) is the TLV702 output capacitor and does not substitute for these.

X5R/X7R is acceptable **here and only here**, §11's ferroelectric warning is specific to
`VCAP1` and the reference node. Signal-path capacitors are C0G; `VCAP1` (`C15`) is a polymer
tantalum and `VCAP2`-`VCAP4` (`C16`-`C19`) are X5R/X7R, for which §6 names no dielectric.

> **`FB1` is an option, fitted as 0 Ω.** §11 says *"star connect AVDD1 to the AVDD pins and
> AVSS1 to the AVSS pins"*: a star is a layout topology, not a series impedance, and §11 warns
> AVDD1 *"has transients at fCLK"* which would develop a voltage across a bead. **FB1 is
> 0 Ω by default, ferrite optional.** `AVSS1` (pin 53) is merged into `AVSS`, so the star is
> a layout rule that **no netlist check can verify**.

---

## 2. ADS1299 (U1) - all 64 pins, exactly once

| Pin | Name | Net | Class | Source |
|---|---|---|---|---|
| 1 | IN8N | `IN8N` | PC | §6 |
| 2 | IN8P | `IN8P` | PC | §6 |
| 3 | IN7N | `IN7N` | PC | §6 |
| 4 | IN7P | `IN7P` | PC | §6 |
| 5 | IN6N | `IN6N` | PC | §6 |
| 6 | IN6P | `IN6P` | PC | §6 |
| 7 | IN5N | `IN5N` | PC | §6 |
| 8 | IN5P | `IN5P` | PC | §6 |
| 9 | IN4N | `IN4N` | PC | §6 |
| 10 | IN4P | `IN4P` | PC | §6 |
| 11 | IN3N | `IN3N` | PC | §6 |
| 12 | IN3P | `IN3P` | PC | §6 |
| 13 | IN2N | `IN2N` | PC | §6 |
| 14 | IN2P | `IN2P` | PC | §6 |
| 15 | IN1N | `IN1N` | PC | §6 |
| 16 | IN1P | `IN1P` | PC | §6 |
| 17 | SRB1 | `SRB1` | PC | §6 |
| 18 | SRB2 | `SRB2` | PC | §6 |
| 19 | AVDD | `AVDD_5V` | P | §6 |
| 20 | AVSS | `AVSS` | P | §6 |
| 21 | AVDD | `AVDD_5V` | P | §6 |
| 22 | AVDD | `AVDD_5V` | P | §6 |
| 23 | AVSS | `AVSS` | P | §6 |
| 24 | VREFP | `VREFP` | A | §6 |
| 25 | VREFN | `AVSS` | P | §9.3.1.3.4 - *"When using the internal voltage reference, connect VREFN to AVSS"* |
| 26 | VCAP4 | `VCAP4` | A | §6 |
| 27 | NC | **unconnected (intentional)** | - | §6 *"No connection, leave as open circuit"* |
| 28 | VCAP1 | `VCAP1` | A | §6 |
| 29 | NC | **unconnected (intentional)** | - | §6 |
| 30 | VCAP2 | `VCAP2` | A | §6 |
| 31 | RESV1 | `DGND` | P | §6 *"Reserved for future use, connect directly to DGND"* |
| 32 | AVSS | `AVSS` | P | §6 |
| 33 | DGND | `DGND` | P | §6 |
| 34 | DIN | `SPI_DIN_ISO` | D | §6 |
| 35 | PWDN | `nPWDN_ISO` | D | §6 |
| 36 | RESET | `nRESET_ISO` | D | §6 |
| 37 | CLK | `CLK_2M048` | D | §6 |
| 38 | START | `START_ISO` | D | §6 |
| 39 | CS | `nCS_ISO` | D | §6 |
| 40 | SCLK | `SPI_SCLK_ISO` | D | §6 |
| 41 | DAISY_IN | `DGND` | P | §10.1.1 *"If not daisy-chaining devices, tie DAISYIN directly to DGND"* |
| 42 | GPIO1 | `GPIO1` | D | §6 |
| 43 | DOUT | `SPI_DOUT_ISO` | D | §6 |
| 44 | GPIO2 | `GPIO2` | D | §6 |
| 45 | GPIO3 | `GPIO3` | D | §6 |
| 46 | GPIO4 | `GPIO4` | D | §6 |
| 47 | DRDY | `nDRDY_ISO` | D | §6 |
| 48 | DVDD | `DVDD_3V3` | P | §6 |
| 49 | DGND | `DGND` | P | §6 |
| 50 | DVDD | `DVDD_3V3` | P | §6 |
| 51 | DGND | `DGND` | P | §6 |
| 52 | CLKSEL | `CLKSEL` | D | §6 |
| 53 | AVSS1 | `AVSS` | P | §6 (star-connected at layout per §11) |
| 54 | AVDD1 | `AVDD1_5V` | P | §11 *"star connect AVDD1 to the AVDD pins"* |
| 55 | VCAP3 | `VCAP3` | A | §6 |
| 56 | AVDD | `AVDD_5V` | P | §6 |
| 57 | AVSS | `AVSS` | P | §6 |
| 58 | AVSS | `AVSS` | P | §6 |
| 59 | AVDD | `AVDD_5V` | P | §6 |
| 60 | BIASREF | `BIASREF` | A | §6 |
| 61 | BIASINV | `BIASINV` | A | §6 |
| 62 | BIASIN | `BIASIN` | A | §6 |
| 63 | BIASOUT | `BIASOUT` | A | §6 |
| 64 | RESERVED | **unconnected (intentional)** | - | §6 *"Reserved for future use, leave as open circuit"* |

**Pin completeness: 64/64 accounted for, each appearing exactly once.**
Three pins (27, 29, 64) are intentionally unconnected with the datasheet quotation
justifying each. No pin is unaccounted for.

---

## 3. Analog front end - per channel, ×8

Identical topology on all sixteen inputs. `n` = 1…8; `x` ∈ {P, N}.

```
  J2.pin ──┬── D[1-4].ch ──┬── R[1-16] 5.11k ──┬────────── U1.IN‹n›‹x›
  electrode│   TVS to AVSS  │  (0.1%, 0805)    │
           │                │                  ├── C[29-44] 470pF C0G ── AVSS
           │                │                  │        (common-mode)
           │                │                  └── C[21-28] 4.7nF C0G ── IN‹n›N
           │                │                            (differential, P→N)
```

| Net | Class | Connected pins | Value / note |
|---|---|---|---|
| `IN1P` … `IN8P`, `IN1N` … `IN8N` | **PC** | `U1.‹1-16›`, `R‹1-16›.2`, `C‹29-44›.1`, `C‹21-28›.1 or .2` | ADC-side node |
| `ELEC_1P` … `ELEC_8N` | **PC** | `J2.‹1-16›`, TVS pin per the map below, `R‹1-16›.1` | Electrode-side node, before series R |

Per channel `n`: `IN‹n›P` carries `C‹27+2n›`.1 and `C‹20+n›`.1, `IN‹n›N` carries `C‹28+2n›`.1
and `C‹20+n›`.2 (so `C21` and `C29`/`C30` belong to channel 1, `C28` and `C43`/`C44` to channel
8). Per-net pin lists are in §13b.

**Layout order on every patient line.** The copper of each of the 19 patient lines (16 inputs,
`BIAS_ELEC`, `SRB1_ELEC`, `SRB2_ELEC`) runs from the connector pin through its TVS pad and only
then to the series resistor, so a surge meets the clamp before anything else on the board. The
board check `hardware/kicad/check_tvs_inline.py` confirms this for all 19 lines; the netlist alone cannot,
because the TVS pin and the resistor are on the same net.

### TVS channel map - `D1`-`D5`, TPD4E1B06 in **DRL (SOT-6)**

Pins read from SLVSBQ8E Rev E, Figure 4-2 and Table 4-1. **DRL only**, the DCK (SC70-6)
variant has a *different* pinout (IO2 = 2, GND = 3) and is not interchangeable.

`IO1` = 1 · `GND` = **2** · `IO2` = 3 · `IO3` = 4 · `NC` = 5 · `IO4` = 6

| Device | Pin 1 (IO1) | Pin 3 (IO2) | Pin 4 (IO3) | Pin 6 (IO4) | Pin 2 (GND) |
|---|---|---|---|---|---|
| `D1` | `ELEC_1P` | `ELEC_1N` | `ELEC_2P` | `ELEC_2N` | `AVSS` |
| `D2` | `ELEC_3P` | `ELEC_3N` | `ELEC_4P` | `ELEC_4N` | `AVSS` |
| `D3` | `ELEC_5P` | `ELEC_5N` | `ELEC_6P` | `ELEC_6N` | `AVSS` |
| `D4` | `ELEC_7P` | `ELEC_7N` | `ELEC_8P` | `ELEC_8N` | `AVSS` |
| `D5` | `BIAS_ELEC` | `SRB1_ELEC` | `SRB2_ELEC` | *(spare - leave open)* | `AVSS` |

> **Both legs of a differential pair are on the same die, deliberately.** Channel
> capacitance is 0.7 pF typ / 0.95 pF max, and what degrades CMRR is *mismatch* between the
> P and N legs, not absolute value. Same package, same die, same process step is the
> cheapest possible matching. **Do not split a pair across two devices during layout.**
>
> `D5.6` is the one spare channel of twenty. Leave it open, it is not a convenient place to
> park an unrelated signal, because anything tied there shares the clamp with the bias
> electrode.

### Series resistance - derived, not copied

The three reference designs disagree by 15× (Cyton 2.2 kΩ, OpenHardwareExG 5.22 kΩ,
ads1298-breakout 32.1 kΩ), so this value is derived.

Johnson noise per resistor over a 500 Hz band, at 300 K:
```
v_n = √(4kTRB) = √(4 · 1.381e−23 · 300 · R · 500)
R = 5.11 kΩ →  √(1.656e−20 · 5110 · 500) = √(4.231e−14) = 0.206 µV_RMS
two in series (P and N) → 0.206 · √2 = 0.291 µV_RMS
```
Against the ADC's 0.65 µV_RMS (gain 12, 4 kSPS, Table 3), band-limited to 500 Hz
≈ 0.44 µV_RMS:
```
total = √(0.44² + 0.291²) = √(0.1936 + 0.0847) = 0.528 µV_RMS   → +20 % over the ADC alone
```
Comparison: 2.2 kΩ → 0.48 µV (+9 %) · **5.11 kΩ → 0.53 µV (+20 %)** · 32.1 kΩ → 0.85 µV (+93 %).

### Fault current

> **A short from an electrode to a rail is not the fault case.** §7.1 note (2) bounds
> current for **overdrive beyond the rail**, not for a node shorted to a rail: a node held at
> AVDD or AVSS sits inside the clamp window and draws essentially nothing. The case that
> matters is a source beyond the rails.

§7.1 note (2): *"Limit the input current to 10 mA or less if the analog input voltage
exceeds AVDD + 0.3 V or is less than AVSS − 0.3 V."*

```
5.11 kΩ holds the clamp to 10 mA only while the fault source stays within
        10 mA × 5.11 kΩ = 51.1 V  of the clamped rail.

Mains contact, 230 V RMS → 325 V peak:
        (325 − 5.3) / 5110 = 62.6 mA        → 6.3× OVER the absolute maximum
```

**So the series resistor alone is not mains-fault protection, and must not be described as
if it were.** What actually protects the part is, in order:

1. **The isolation barrier**, the patient domain has no galvanic path to mains at all.
   This is the primary protection and the reason it is populated by default.
2. **The TVS array (`D1`-`D5` = TPD4E1B06-DRL)**, which clamps before the series resistance
   sees full voltage: V_RWM ±5.5 V, V_BR 7 V min, **V_CLAMP 10.9 V typ at 1 A**
   (SLVSBQ8E Rev E; no maximum is given). Residual overdrive (calculation, at the typical
   clamp voltage):

   ```
   5.9 V beyond the rail / 5.11 kΩ = 1.15 mA     vs 10 mA abs-max  →  8.7× margin
   ```

   Note V_CLAMP is specified for 8/20 µs surge, not DC: the margin is against ESD-class
   events, which is the TVS's job.
3. **The 5.11 kΩ itself**, which handles the residual and limits ordinary
   ESD/motion-artifact excursions.

`5.11 kΩ` is adopted on the noise/protection trade above, not on a mains-fault margin it
does not provide.

### Antialiasing

> **The input RC has an antialiasing role**, for interference folded down from around
> `f_MOD`. §9.3.2.1.1: *"The input R-C antialiasing filters in the system should be chosen
> such that any interference in frequencies around multiples of fMOD are attenuated
> sufficiently."*

`f_MOD = 1.024 MHz`. First-order attenuation at that frequency (calculation):

```
differential (corner 3.16 kHz):  20·log₁₀(1 024 000 / 3156)   = 50.2 dB
             (4.7 nF alone, 3.31 kHz: 20·log₁₀(1 024 000 / 3313) = 49.8 dB)
common-mode  (corner 66.3 kHz):  20·log₁₀(1 024 000 / 66 268) = 23.8 dB
```

The differential path is well attenuated. **The common-mode path is only about 24 dB down
at `f_MOD`**, adequate for a first-order network but worth stating rather than glossing.
Increasing `C_cm` would improve it and simultaneously worsen CMRR by tightening the
matching requirement, so 470 pF is held and the residual is recorded.

### Filter corners

`C21`-`C28` = **4.7 nF** C0G (0603), the input capacitor of TI's Figure 74 and of the
ADS1299EEG-FE EVM (SLAU443B), and `C29`-`C44` = **470 pF** C0G (0402), set by the §10.2 ratio
rule below. Calculation:

```
differential:  f = 1/(2π · (R_P+R_N) · (C_diff + C_cm/2))
                 = 1/(2π · 10.22 kΩ · (4.7 nF + 235 pF))                    = 3.16 kHz
               4.7 nF alone, without the two 470 pF in series across the pair:  3.31 kHz
common-mode :  f = 1/(2π · R · C_cm)           = 1/(2π · 5.11 kΩ · 470 pF)  = 66.3 kHz
```
**3.16 kHz is the differential corner of the network as built**; 3.31 kHz is the figure for
`C_diff` on its own.
Both corners are for a zero-impedance source. The electrode-skin impedance is in series with the
5.11 kΩ resistors and lowers the differential corner: taken as a plain resistance per electrode,
10 kΩ gives about 1.07 kHz, 20 kΩ about 640 Hz and 50 kΩ about 290 Hz (calculation). The impedance
of a real electrode depends on frequency, so these figures are indicative only; the bring-up plan
measures it on the electrodes in use.
`C_cm` is **10× smaller** than `C_diff`, the lower edge of §10.2: *"the capacitors should be
10 or 20 times smaller than the differential capacitor to ensure their effect of CMRR
is minimized."* Both C0G/NP0, X5R/X7R are ferroelectric and piezoelectric, and this
board is worn on a moving face.

The on-chip decimation filters *"also provide antialias filtering"* (§9.3.1.3.3); the
input RC adds RF/EMI rejection and the attenuation around `f_MOD` computed above.

---

## 4. Bias (RLD) drive - patient-contact

| Net | Class | Connected pins | Note |
|---|---|---|---|
| `BIASOUT` | A | `U1.63`, `R17.1`, `C20.1`, `C71.1` **(DNP)**, `R18.1`, `JP2.1` | Amplifier output |
| `BIASINV` | A | `U1.61`, `R17.2`, `C20.2`, `C71.2` **(DNP)** | Inverting input; feedback node. `C71` is an unfitted 0402 footprint in parallel with `C20`, for tuning the loop at bring-up |
| `BIASIN` | A | `U1.62`, `JP2.2` | `JP2` joins `BIASOUT` to `BIASIN` for the §9.3.2.4.1 options: rerouting the bias drive to an input through the multiplexer, or measuring it (`BIAS_MEAS`). The loop itself is closed by `R17`/`C20` and the electrodes, not by `JP2`. `BIASIN` may float when unused (SBAS499C §10.1.1, p. 61), and the reference firmware never sets `BIAS_MEAS` or selects a `BIASIN` multiplexer setting, so the shunt position has no effect on normal acquisition. Fit the shunt only to use those options |
| `BIASREF` | A | `U1.60`, `TP4.1`, `C45.1` **(DNP)** | Unused when `BIASREF_INT = 1`; §10.1.1 permits float or AVSS. `TP4` is a 1.5 mm test pad about 6 mm left of the `U1` body (5.9 mm from pin 60); `C45`'s footprint is kept as an option |
| `BIAS_ELEC` | **PC** | `R18.2`, **`D5.1`** (IO1), `J3.1` | To the bias electrode. `J3.2` is not connected |

> ### DNP convention
>
> **DNP is a KiCad attribute, not a value-string decoration.** Six footprints carry
> `(dnp yes)` with a plain part value: `C45` (100n, `BIASREF`), `C71` (1n, `BIASOUT` to
> `BIASINV`), `C72` and `C73` (470p, `SRB1`/`SRB2` to `AVSS`), `C74` (10p, `CLK_2M048` to
> `DGND`) and `R66` (2.4k, 1206, `V_ISO_IN` to `AVSS`, the dummy load of §9B). They are in the netlist and on the board, are absent from the BOM and the placement
> file, and have no solder-paste opening, so an assembler cannot populate them by accident.
> `C71` to `C74` are bench-tuning positions: they exist because bias-loop stability with real
> electrodes, the input noise floor and clock-edge behaviour can only be confirmed on hardware;
> `R66` exists because the isolated converter's output below 10 % load is not specified.
>
> **Convention:** build attributes live in the attribute (`dnp`, `exclude_from_bom`,
> `on_board`); the Value field holds the part value. `C15`'s
> `100u_TANT` is not an exception: the part type is part of the value, and the wrong one there
> is a real ordering error (the BOM line spells out the polymer tantalum and its polarity).

**Feedback network: `R17 = 1 MΩ` (0402), `C20 = 1 nF` C0G (0603).** Pole 159 Hz
(calculation): a bandwidth that keeps two or three mains harmonics (50/60 Hz and their
multiples up to about 150 Hz) inside the loop. The data-sheet example (TI Figures
33/34/68, followed by OpenHardwareExG `R33`/`C33` and ads1298-breakout `R65`/`C59`) is
1 MΩ ∥ 1.5 nF, pole 106.1 Hz; TI's ADS1299EEG-FE EVM uses **392 kΩ ∥ 0.01 µF** (SLAU443B
Fig. 58), pole 40.6 Hz. Both stay possible without a new board: `C20` is a 0603 position and
the unfitted `C71` (0402) sits in parallel with it, so the pole can be lowered at bring-up
(`C71` = 1 nF gives 79.6 Hz), and `R17` can be swapped.

```
pole      f = 1/(2π · 1 MΩ · 1 nF) = 159.2 Hz
DC gain   |Vout/Vin| = Rf · N / 330 kΩ          (§10.2, Equation 11)
          N = 12 sensed inputs (6 channels × 2 sides) → 1 MΩ · 12 / 330 kΩ = 36.4
          N = 16 sensed inputs (8 channels × 2 sides) → 1 MΩ · 16 / 330 kΩ = 48.5
```

**Loop stability with real electrodes is not established.** It depends on electrode
impedance and cable capacitance, which no file on this board can supply; it is a bring-up
measurement, and `C71` is there for it.

> **The datasheet contradicts itself on the internal summing resistance:**
>
> | Value | Where |
> |---|---|
> | **220 kΩ** | Figure 38 (p. 33), **Figure 72 (p. 66)**, **Figure 73 (p. 67)**, and the last two are *inside §10.2 itself* |
> | **330 kΩ** | one sentence of §10.2 (p. 68) + Equation 11 |
>
> So it is **three figures against one sentence and one equation**, with §10.2 internally
> contradicting itself. Eq. 11 is the only stated *gain expression*, which is why the gains
> above use 330 kΩ, but the figures favour 220 kΩ.
>
> **Design response: compensate for the worst case, which is 220 kΩ** (highest loop gain,
> hardest to stabilise): `1 MΩ × 16 / 220 kΩ = 72.7`. `R17`, `C20` and the unfitted `C71`
> let the pole be retuned at bring-up. Both gain figures are kept.

`R18 = 5.11 kΩ` patient-protection resistor in series with the bias electrode, matching
the input-path series resistance. Neither ads1298-breakout nor Cyton fits one; TI's
Figure 37 explicitly shows a *"Patient Protection Resistor"* in this position.

---

## 5. SRB1 / SRB2 - referential-montage routing

| Net | Class | Connected pins | Note |
|---|---|---|---|
| `SRB1` | **PC** | `U1.17`, `R19.1`, `C72.1` **(DNP)** | Global reference bus. `C72` (470 pF, 0402, unfitted) to `AVSS` is a bench-tuning position beside `R19`. *(No tie-off: SRB1 is in use, it goes to an electrode via `J4`.)* |
| `SRB1_ELEC` | **PC** | `R19.2`, **`D5.3`** (IO2), `J4.1` | 5.11 kΩ series |
| `SRB2` | **PC** | `U1.18`, `R20.1`, `C73.1` **(DNP)** | Per-channel reference. `C73` (470 pF, 0402, unfitted) to `AVSS`, as `C72`. *(No tie-off, as for SRB1.)* |
| `SRB2_ELEC` | **PC** | `R20.2`, **`D5.4`** (IO3), `J4.2` | 5.11 kΩ series |

> **Three separate TVS channels, not one.** `D5` is a quad array: `BIAS_ELEC`, `SRB1_ELEC`
> and `SRB2_ELEC` each take their own channel (IO1, IO2, IO3) and IO4 is spare. One shared
> channel would **short the bias and both reference electrodes together.**

> **SRB1 and SRB2 are not swapped; do not "fix" them.** SRB1 = pin 17, SRB2 = pin 18,
> agreed by four independent sources: the ADS1299 datasheet §6 pin diagram; the
> OpenBCI Cyton DesignSpark library (`CGatePinArray` offset 77594 pairing gate-index 19→pad 17
> and 18→pad 18 against the name list `.RESV1.SRB2.SRB1.VCAP4`); OpenHardwareExG
> `ads1299.lib` (`X SRB1 17 …` / `X SRB2 18 …`); and the KiCad 10 stock symbol.
> Residual caveat: DesignSpark stores net-to-pad connectivity in binary object
> references, so the Cyton *wire* routing could not be decoded, only its symbol mapping.
> There is no evidence of a swap anywhere.

**There are no SRB tie-offs (`R42`/`R43` do not exist).** §10.1.1 *"Tie SRB1 and SRB2
directly to AVSS or leave them floating if unused"* does not apply: both SRB pins go to
electrodes at `J4`, so neither is unused.

---

## 6. Reference and VCAP network

| Net | Class | Connected pins | Value | Source |
|---|---|---|---|---|
| `VREFP` | A | `U1.24`, `C13.1`, `C14.1` | 10 µF + 0.1 µF to AVSS | §6 *"Connect a minimum 10-µF capacitor to VREFN"* |
| `VCAP1` | A | `U1.28`, `C15.1` (+) | **100 µF polymer tantalum**, 6.3 V, Panasonic POSCAP 6TPE100MAZB (B case, 3.5 × 2.8 mm) on the 1210 land. Schematic value `100u_TANT`, symbol `Device:C_Polarized` | §6 + §11 |

> ### `C15` = **100 µF polymer tantalum**, polarised, pad 1 (+) = `VCAP1`
>
> ADS1299 §11, verbatim: *"in systems where the board is subjected to high- or low-frequency
> vibration, install a nonferroelectric capacitor, such as a tantalum or class 1 capacitor (C0G
> or NPO). EIA class 2 and class 3 dielectrics such as (X7R, X5R, X8R, and so forth) are
> ferroelectric. The piezoelectric property of these capacitors can appear as electrical noise
> coming from the capacitor. **When using internal reference, noise on the VCAP1 node results
> in performance degradation.**"*
>
> **CONVEY does use the internal reference** (`CONFIG3` bit 7, `PD_REFBUF` = 1), and a
> face-worn board is subject to movement, so `VCAP1` gets the nonferroelectric part §11 names.
> **100 µF in C0G is not a real part**, so the choice is a tantalum; a polymer tantalum is
> used. TI's own EVM fits a 100 µF X5R ceramic here (SLAU443B `C9`); CONVEY follows §11
> instead.
>
> **Polarity is load-bearing.** The schematic symbol is `Device:C_Polarized`, the silkscreen
> carries a `+` beside pad 1 (`VCAP1`), pad 2 is `AVSS`, and the BOM line states the
> polarity. Check it in the assembly preview. The 1210 land accepts the B-case part.
>
> The residual question, whether movement still couples into `VCAP1`, is a two-minute
> bring-up check, `10_bringup_plan.md` **Step 2b**, run as a confirmation.

| Net | Class | Connected pins | Value | Source |
|---|---|---|---|---|
| `VCAP2` | A | `U1.30`, `C16.1` | 1 µF | §6 |
| `VCAP3` | A | `U1.55`, `C17.1`, `C18.1` | 1 µF ∥ 0.1 µF | §6 |
| `VCAP4` | A | `U1.26`, `C19.1` | 1 µF | §6 |

Both reference designs get this wrong and are **not** followed: ads1298-breakout fits
22 µF (not 100 µF) and ties VCAP3 straight to the 5 V rail with no capacitor at all;
OpenHardwareExG carries a 120-pt schematic note reading *"VCAP capacitor values do not
match datasheet. (But seem to work fine for us.)"*

---

## 7. Clock block - the IMU synchronisation mechanism

| Net | Class | Connected pins | Note |
|---|---|---|---|
| `CLK_OSC` | D | **`Y1.3`** (OUT), `R50.1` | Oscillator output |
| `CLK_2M048` | D | `R50.2`, `U1.37`, **`U5.10`** (CLK), `R64.1`, `C74.1` **(DNP)** | **2.048 MHz** master, via `R50 = 330 Ω` series. `R64` = 100 kΩ to `DGND` holds the clock inputs low while `Y1`'s output is disabled; `C74` (unfitted, 0402) to `DGND` is a bench-tuning position for the clock edge: 2.2 pF to 22 pF C0G, starting with the smallest value, only if the clock at `U1` pin 37 rings (10 pF is the footprint's nominal value). The oscillator is rated for a 15 pF load at its output pin (SCTF data sheet, p. 1); `C74` sits behind `R50`, which limits the edge current to 3.3 V / 330 Ω = 10 mA (calculation). After fitting it, check the levels and edges at `U1` pin 37 as in `10_bringup_plan.md` Step 3 (`04_schematic_spec.md` [5]). |
| `CLK_32K` | D | **`U5.2`** (Q_F, ÷64), **`U7.11`** (ISO6762F-Q1 ch E input) | Crosses the barrier to `U7.6` → `R52` → `U8.9` (IMU CLKIN). **`R52`/`C51` are mandatory** - see §9 edge rate |
| `CLKSEL` | D | `U1.52`, `R21.1`, **`U7.14`** (`OUTB`) | 10 kΩ to DGND ⇒ **CLKSEL = 0 = external clock**, and host-drivable across the barrier |
| `PWR_GOOD` | D | **`U10.1`** (RESET, open-drain), **`Y1.1`** (tri-state/OE), `R51.1` | Gates the oscillator until DVDD is stable. **`R51` is a pull-UP** - see §7a |

> ### WARNING: **The ÷64 tap is pin 2 (`Q_F`), not pin 7**
>
> **Pin 7 is `Q_B`, the ÷4 output.** From TI **SCLS160E** Rev E (SN74HC4040), Figure 4-1:
>
> | Pin | 9 | 7 | 6 | 5 | 3 | **2** | 4 |
> |---|---|---|---|---|---|---|---|
> | Output | Q_A | Q_B | Q_C | Q_D | Q_E | **Q_F** | Q_G |
> | Divisor | ÷2 | ÷4 | ÷8 | ÷16 | ÷32 | **÷64** | ÷128 |
> | From 2.048 MHz | 1.024 M | **512 k** | 256 k | 128 k | 64 k | **32.000 k** | 16 k |
>
> Taking the clock from pin 7 would deliver **512 kHz** to the IMU's CLKIN, **16× too fast,
> and an order of magnitude outside the 31-50 kHz `F_RTC` window**. The IMU would not lock,
> and the ADC/IMU synchronisation mechanism, the reason this divider exists, would fail.
> `CLK = 10`, `VCC = 16`, `GND = 8`. TI letters the outputs `Q_A`-`Q_L`; the KiCad symbol
> numbers them `Q0`-`Q11`, so pin 2 is `Q5` there. Count divider stages, not labels.

> ### **`CLR` (pin 11) is tied to `DGND`**
>
> On the SN74HC4040 `CLR` is **active-HIGH**: left floating it is undefined, and if it
> drifts high the counter is held cleared and never counts. `U5.11` is on the `DGND` net
> above.

> ### **There is no CLKSEL jumper (`JP1` does not exist)**
>
> **What the board does instead:**
>
> ```
> CLKSEL   ← R21 10 kΩ to DGND   (defined LOW at power-up, before anything runs)
>          ← U7.14 OUTB          (host-drivable through the isolator, J1.11 → U7.3 INB)
> ```
>
> A jumper would be **redundant against a host-driven line**, and the §11.1 requirement, a
> defined level at power-up before firmware runs, is already met **twice over**: by `R21`,
> and by the **F-suffix isolator defaulting its outputs LOW on power loss**. That silicon
> behaviour is one reason for the `F` variant.

### 7a. Power-up state - required by §11.1

> §11.1 (p. 70): *"Before device power up, all digital and analog inputs must be low. At the
> time of power up, keep all of these signals low until the power supplies have stabilized"*
> and *"Allow time for the supply voltages to reach their final value, and then begin
> supplying the master clock signal to the CLK pin."* Isolator outputs alone do not hold
> U1 pins 34-40 in a defined state while the isolated supply comes up, and a free-running
> `Y1` would supply CLK the instant DVDD rises. The parts below satisfy both clauses.

| Ref | Value | Function |
|---|---|---|
| **R44-R49** | 10 kΩ ×6 to `DGND` | Pull-downs on the ISO side of `SPI_DIN_ISO`, `nPWDN_ISO`, `nRESET_ISO`, `START_ISO`, `nCS_ISO`, `SPI_SCLK_ISO` - guarantees all digital inputs are **low** through power-up regardless of isolator default state |
| **U10** | **TPS3808G30DBV** - fixed threshold, 2.79 V (3.0 V option), SOT-23-6 | Asserts `PWR_GOOD` only after `DVDD_3V3` is stable. Pins: `RESET` 1, `GND` 2, `MR` 3, `CT` 4, `SENSE` 5, `VDD` 6 (SBVS050M Rev M) |
| **Y1.1** | tri-state input, driven by `PWR_GOOD` | **CLK is not supplied until the supplies have settled**, per §11.1. SCTF: pin 1 at ≥ 0.7 × V_DD or open = output active; ≤ 0.3 × V_DD = output disabled (data sheet p. 1 and p. 7) |
| **R51** | **100 kΩ `PWR_GOOD` → `DVDD_3V3` (PULL-UP)** | Pull-up for the open-drain `RESET` output; a pull-down here would be wrong for this part |
| **C54** | 100 pF, `U10.4` (`CT`) → `DGND` | Sets the reset delay: **1.25 ms typ, 0.75 ms min, 1.75 ms max** (SBVS050M electrical table, `CT` = 100 pF row) |
| **C55** | 0.1 µF, `U10.6` (`VDD`) → `DGND` | Supervisor decoupling, per the datasheet's pin note |
| **C56** | 0.01 µF, `Y1.4` → `DGND` | Oscillator bypass - the SCTF test circuit (p. 7) places 0.01 µF **between pins 4 and 2** |

> ### WARNING: **`R51` must be a pull-up**
>
> TPS3808's `RESET` is an **open-drain output** requiring a pull-up of 10 kΩ-1 MΩ. A
> pull-down to `DGND` there would hold `PWR_GOOD` low permanently: **the oscillator would
> never be enabled.**
>
> Behaviour with the pull-up: during start-up `RESET` is actively driven **low**, so
> `PWR_GOOD` is low and `Y1`'s output is disabled, the §11.1 requirement is still met, and met more
> robustly than by a passive pull-down. After the delay expires `RESET` releases and `R51`
> pulls `PWR_GOOD` high, enabling the oscillator.
>
> **Delay budget.** `C54` = 100 pF gives **1.25 ms typ (0.75 ms to 1.75 ms)**. That delay
> only lets `DVDD_3V3` settle before the oscillator starts; it does **not** cover the
> `V(VCAP1) > 1.1 V` precondition or `t_POR` (= 2¹⁸ `t_CLK` = 128.0 ms at 2.048 MHz). `VCAP1`
> (100 µF) charges only after `nPWDN` is released, which takes of the order of a second
> (estimate). The host firmware covers it: it releases `nPWDN` and `nRESET`, waits **4 s**
> with no SPI traffic, and only then sends the reset pulse (`firmware/README.md`).
>
> `MR` (pin 3) is tied to `DVDD_3V3` (it has an internal 90 kΩ pull-up, but tying it is
> explicit); `SENSE` (pin 5) monitors `DVDD_3V3` directly, no divider needed on the fixed
> threshold variant.

> Note the `nPWDN_ISO` / `nRESET_ISO` pull-downs hold the device **in** power-down and
> reset at start-up, which is the wanted state. Firmware releases them, then waits as
> above.

### 7b. CLK contention on the internal-oscillator strap

> §9.3.2.2 Table 6: with `CLKSEL = 1` and `CONFIG1.CLK_EN = 1`, the CLK pin status is
> *"Output: internal clock oscillator"*. With `Y1` wired to pin 37, that setting would have
> the ADS1299 driving into the oscillator's output.

Two mitigations, both applied:
1. **`R50 = 330 Ω`** in series between `Y1` and pin 37 limits contention current to
   about 10 mA (3.3 V / 330 Ω, estimate) rather than a hard short. The host firmware also
   refuses any `CONFIG1` value with `CLK_EN` (bit 5) set and keeps `CLKSEL_H` low
   (`firmware/README.md`).
2. **There is no CLKSEL strap.** CONVEY's operating configuration
   is **always `CLKSEL = 0`**, because the IMU synchronisation scheme depends on the shared
   external clock. With no strap, `CLKSEL` is held low by `R21` and can only be raised
   **deliberately, by the host driving `J1.11` through the isolator**, there is no jumper a
   person can leave in the wrong position. Selecting internal-oscillator mode would still
   require `Y1` depopulated or its `OE` held low.

```
Y1 = 2.048 MHz  →  U1.CLK           (§7.3 fCLK window 1.5-2.048-2.25 MHz  PASS)
                   →  U5 ÷64 → 32.000 kHz → IMU CLKIN  (version 1.6 §3.7: min 31 / TYP 32 / max 50 kHz PASS)

ADS1299:  fMOD = fCLK/2 = 1.024 MHz
          DR[2:0] = 010 → fMOD/256 → f_DR = 4000 SPS
          −3 dB BW = 0.262 × 4000 = 1048 Hz
IMU    :  CLKIN = 32.000 kHz exactly = the TYP value of version 1.6 §3.7 Table 8
```

**Why 2.048 MHz.** It is simultaneously the ADS1299's §7.3 **NOM** value *and* its §7.5
characterization point (*"All specifications are at … external fCLK = 2.048 MHz"*), and
÷64 lands on **32.000 kHz, the IMU's TYP CLKIN** per version 1.6 §3.7 Table 8
(min 31 / **typ 32** / max 50 kHz). Both parts run at their nominal clock; nothing is
off-characterization.

> **Why not 2.097152 MHz.** That clock would give exactly 32.768 kHz after ÷64, which
> matters only for a *fixed* `32.768/30` FIFO timestamp scaling. DS-000347 version 1.6 §12.7
> gives the scaling as `32.768 / RTC Frequency`, parameterised, and works its example at
> **32 kHz**. 2.048 MHz keeps the ADS1299 on its characterization point and exactly on the
> tabulated 4000 SPS noise row with no √f scaling, and it is a common oscillator frequency
> (2.097152 MHz is not).

**Firmware note.** version 1.6 §12.7 also documents `TMST_RES`. With `TMST_RES = 1` the
timestamp resolution becomes one RTC clock period, so at ODR 1 kHz the FIFO value is
**exactly 32** and `1/32 kHz × 32 = 1000 µs`, **no fractional scaling in firmware at
all.** Prefer this mode.

`R21` implements the datasheet's own instruction for two-state mode pins: §6 footnote (1)
*"Set the two-state mode setting pins high to DVDD or low to DGND through 10-kΩ
resistors."* There is no strap to DVDD (`JP1` does not exist): `R21` alone implements the
footnote, and the host can drive the pin high through `U7.14` if internal-oscillator mode is
ever wanted.

> **OpenHardwareExG is not followed here:** that design leaves CLKSEL with *no* pull
> resistor on either side of its barrier, so the pin is undefined from power-up until
> firmware runs `digitalWrite(PIN_CLKSEL, HIGH)`. CONVEY straps it in hardware.

---

## 8. GPIO and unused-digital termination

| Net | Class | Connected pins | Note |
|---|---|---|---|
| `GPIO1` | D | `U1.42`, `R22.1` | 10 kΩ to DGND |
| `GPIO2` | D | `U1.44`, `R23.1` | 10 kΩ to DGND |
| `GPIO3` | D | `U1.45`, `R24.1` | 10 kΩ to DGND |
| `GPIO4` | D | `U1.46`, `R25.1` | 10 kΩ to DGND |

> ### **There is no GPIO / mode-select header (`J6` does not exist)**
>
> The board's connectors are `J1`-`J5`. Each GPIO net carries exactly two nodes: the ADS1299
> pin and its pull-down. CONVEY's electrodes sit at fixed sites, so a mode-select jumper has
> no use, and the hardware-vs-firmware analysis (`04_schematic_spec.md` [10]) concludes that
> mode selection is a **register write, not a jumper**.

Citations for the GPIO termination (it is in the §6 table, not §10.1.1, which does not
mention GPIO):
- **§6 Pin Functions** (GPIO1-4 rows): *"General-purpose input/output pin n. Connect to
  DGND with a ≥10-kΩ resistor if unused."*
- **§9.3.2.3**: *"If configured as inputs, these pins must be driven (do not float). The
  GPIO pins are set as inputs after power-on or after a reset."* and *"The pins should be
  shorted to DGND if not used."*

The datasheet conditions the pull-downs on *"if unused"*, and **GPIO1-4 are unused.** Both
citations apply directly and unconditionally:

- §6 makes the ≥10 kΩ pull-down the plain datasheet case for an unused GPIO.
- §9.3.2.3 independently requires it regardless, because **the default state after every
  reset is *input*** and an input must be driven, not floated.

`R22`-`R25` are therefore **mandatory on two independent grounds**.

---

## 9. Isolation barrier - **pin-level, parts selected**

Signals crossing, with direction relative to the patient-isolated domain:

| Signal | ISO-side net | HOST-side net | Direction |
|---|---|---|---|
| SPI clock | `SPI_SCLK_ISO` | `SPI_SCLK` | HOST → ISO |
| SPI data in | `SPI_DIN_ISO` | `SPI_MOSI` | HOST → ISO |
| Chip select | `nCS_ISO` | `nCS` | HOST → ISO |
| Reset | `nRESET_ISO` | `nRESET` | HOST → ISO |
| Power-down | `nPWDN_ISO` | `nPWDN` | HOST → ISO |
| Start | `START_ISO` | `START` | HOST → ISO |
| Clock select | `CLKSEL` | `CLKSEL_H` | HOST → ISO - **the only way to raise `CLKSEL`.** `R21` holds it low by default, and the host firmware keeps `CLKSEL_H` low |
| SPI data out | `SPI_DOUT_ISO` | `SPI_MISO` | ISO → HOST - **must NOT be shared with the IMU, see below** |
| Data ready | `nDRDY_ISO` | `nDRDY` | ISO → HOST |
| **32.000 kHz clock** | `CLK_32K` | `CLK_32K_H` | **ISO → HOST** |

**Requirement: ≥7 forward + ≥3 reverse channels, 3.3 V both sides, reinforced rating.**

**Selected (updated 2026-12-21): `U6` = ISO6761FQDWRQ1 (5F/1R), `U7` = ISO6762FQDWRQ1 (4F/2R) = 9F/3R**,
two spare forward channels, pin-for-pin drop-in AEC-Q100 replacements for the original ISO7761F-DW / ISO7762F-DW baseline. Reinforced per DIN EN IEC 60747-17 (VDE 0884-17), 5000 V_RMS UL 1577, 2 MOPP at 250 Vrms (CSA IEC 60601-1) in **DW-16**.
Pins below match TI **SLLSFK2C** Rev C (and baseline SLLSER1H Rev H, Table 4-1, `DATASHEETS.md`).

> WARNING: **DW-16 only.** Never substitute a narrower-body package (such as DBQ-16 in the ISO776x family, rated 3000 V_RMS with > 3.7 mm creepage) across a patient-connected barrier. Specify `ISO6761FQDWRQ1` / `ISO6762FQDWRQ1` explicitly in the BOM.
>
> WARNING: **F suffix is load-bearing.** Without it, outputs default **high** on power/signal loss.
> ADS1299 §11.1 requires all digital inputs low before power-up; the F variants deliver that
> in silicon (t_DO 0.1 µs typ / 0.3 µs max below V_CC = 1.2 V per SLLSFK2C §6.18). `R44`-`R49` stay, they cover the window
> before the isolator's own supply is valid (including the ISO676x-Q1 1.05 to 2.25 V power-up ramp, SLLSFK2C Table 8-2 note 2).

### `U6` - ISO6761FQDWRQ1 (5 forward, 1 reverse)

`VCC1` = 1 · `GND1` = 8 · `GND2` = 9 · `VCC2` = 16

| Ch | Host-side pin | Net (host) | ISO-side pin | Net (ISO) | Direction |
|---|---|---|---|---|---|
| A | **2** IN | `SPI_SCLK` | **15** OUT | `SPI_SCLK_ISO` | → |
| B | **3** IN | `SPI_MOSI` | **14** OUT | `SPI_DIN_ISO` | → |
| C | **4** IN | `nCS` | **13** OUT | `nCS_ISO` | → |
| D | **5** IN | `nRESET` | **12** OUT | `nRESET_ISO` | → |
| E | **6** IN | `nPWDN` | **11** OUT | `nPWDN_ISO` | → |
| F | **7** OUT | `nDRDY` | **10** IN | `nDRDY_ISO` | ← |

### `U7` - ISO6762FQDWRQ1 (4 forward, 2 reverse)

`VCC1` = 1 · `GND1` = 8 · `GND2` = 9 · `VCC2` = 16

| Ch | Host-side pin | Net (host) | ISO-side pin | Net (ISO) | Direction |
|---|---|---|---|---|---|
| A | **2** IN | `START` | **15** OUT | `START_ISO` | → |
| B | **3** IN | `CLKSEL_H` | **14** OUT | `CLKSEL` | → |
| C | **4** IN | **tie to `GND_HOST`** | **13** OUT | *(spare, leave open)* | → |
| D | **5** IN | **tie to `GND_HOST`** | **12** OUT | *(spare, leave open)* | → |
| E | **6** OUT | `CLK_32K_H` → `R52` | **11** IN | `CLK_32K` | ← |
| F | **7** OUT | `SPI_MISO` | **10** IN | `SPI_DOUT_ISO` | ← |

> **Spare inputs must be tied, not floated**, `U7.4` and `U7.5` to `GND_HOST`. Their
> outputs (13, 12) are left open.
>
> **`CLK_32K` is on channel E and `SPI_DOUT` on F, adjacent.** Channel-to-channel skew is
> 6 ns max (`SLLSFK2C` §6.18) and the SPI is not sampled on the 32 kHz edge, so this is acceptable, but if
> layout allows, keeping a ground trace between the two output tracks costs nothing.

**Propagation-delay budget for the clock channel.** The 32.000 kHz CLKIN crosses one
isolator channel. Isolator propagation delay is a *fixed* offset, not jitter, so it
shifts the IMU sampling phase by a constant that calibrates out. For the selected ISO6762FQDWRQ1 (`SLLSFK2C` §6.18),
t_PD max is **18 ns** at 3.3 V against the
**31.25 µs** CLKIN period = **0.058 % of one cycle**. Pulse-width distortion, the number
that actually matters, is **7 ns max** → duty shifts 50 % → 50.022 %.

### WARNING: Edge rate - `R52`/`C51` are mandatory, not optional

ISO676x-Q1 output rise/fall at 3.3 V is **3.2 ns max** (`SLLSFK2C` §6.18; predecessor ISO776x was 1 ns typ, 3 ns max). ICM-42688-P version 1.6 **§3.7**
specifies `tRiseRTC` **minimum 5 ns**. The isolator drives the IMU's CLKIN faster
than its specified floor, so the edge must be slowed at the IMU end:

```
U7.6 ──[ R52 1 kΩ ]──┬── U8.9  (IMU CLKIN)
                     │
                   [ C51 22 pF ]
                     │
                   GND_HOST
```

τ = 22 ns → 10-90 % rise ≈ **48 ns**, an order of magnitude inside the 5-500 ns window at
both ends. Duty-cycle error 0.31 %, so `tHIGHRTC` stays at ~15.6 µs against a 1 µs minimum.
**Place `R52`/`C51` at the IMU, not at the isolator.** On the board `C51` is 1.1 mm from
`U8.9`, and `R52` sits between the two parts, 7.5 mm from `U8.9` and 9.3 mm from `U7.6` (pad
centre to pad centre). Full derivation: `11_part_selection.md` §6.

---

## 9B. Isolated LDOs `U3`, `U4` - TPS7A4901-DGN

Pins read from TI **SBVS121E** Rev E (`DATASHEETS.md`). 8-pin HVSSOP PowerPAD:

`OUT` = 1 · `FB` = 2 · `NC` = 3 · `GND` = 4 · `EN` = 5 · `NR/SS` = 6 · **`DNC` = 7** · `IN` = 8

> WARNING: **Pin 7 is DNC and TI means it literally:** *"Do not connect. Do not route this pin to
> any electrical net, not even GND or IN."* This is **not** the same as pin 3 (`NC`), which
> may be left open **or** tied to GND. A layout that grounds pin 7 out of habit is wrong.
> **PowerPAD** solders to the plane for thermal.

### The part is adjustable - a feedback divider is required

TPS7A4901 has no fixed-voltage option; without the divider the output is undefined.

TI's Equation 5: `R1 = R2 × (VOUT / VFB(nom) − 1)`, **VFB(nom) = 1.185 V**.
TI's Equation 4 constrains the lower resistor: `VREF(max) / R2 > 5 µA` → **R2 < 242.4 kΩ**.
`R2 = 100 kΩ` is TI's own worked-example value and is used for both rails.

| LDO | Rail | R1 (OUT→FB) | R2 (FB→GND) | V_OUT achieved | Error |
|---|---|---|---|---|---|
| `U3` | `AVDD_5V` | **`R53` = 324 kΩ 1 %** | **`R54` = 100 kΩ 0.1 %** | **5.024 V** | +0.49 % |
| `U4` | `DVDD_3V3` | **`R55` = 178 kΩ 1 %** | **`R56` = 100 kΩ 1 %** | **3.294 V** | −0.17 % |

Both inside spec: AVDD §7.3 range is 4.75-5.25 V; DVDD range is 1.8-3.6 V. Divider current
is 11.85 µA, comfortably above the 5 µA stability floor. `R53` is a 1 % part and `R54` a
0.1 % part. The AVDD window, with the ±2.5 % overall accuracy that SBVS121E gives on the
1.185 V feedback voltage and its 100 nA maximum feedback current (32 mV through `R53`), is
4.83 V to 5.19 V, inside 4.75 V to 5.25 V (calculation); `R55`/`R56` must be 1 % or better
because the `U10` threshold margin assumes it.

**Feed-forward capacitors.** `C69` (10 nF, across `R53`, `AVDD_5V` to `U3_FB`) and `C70`
(10 nF, across `R55`, `DVDD_3V3` to `U4_FB`) are the C_FF of SBVS121E §9.1.4 and Figure 29.
They improve power-supply rejection below 200 kHz and lower the output noise at output
voltages above the reference. They also change the loop, so LDO stability with them fitted
is a bring-up check; a different value or an open position can be fitted without a new
board.

| Net | Connected pins | Note |
|---|---|---|
| `AVDD_5V` | `U3.1`, `R53.1`, `C69.1` | plus the rail connections in §1 |
| `U3_FB` | `U3.2`, `R53.2`, `R54.1`, `C69.2` | keep this node small - high impedance. On the top layer, no via |
| `AVSS` | `U3.4`, `U3.9`, `R54.2`, `C52.2` | `U3.9` = PowerPAD |
| `U3_NRSS` | `U3.6`, `C52.1` | **`C52` = 10 nF** |
| `V_ISO_IN` | `U3.8`, `U3.5` (`EN` tied to `IN`), `C64.1` | `EN` may tie to `IN` if unused, per Table 4-1 |
| `DVDD_3V3` | `U4.1`, `R55.1`, `C70.1` | plus §1 |
| `U4_FB` | `U4.2`, `R55.2`, `R56.1`, `C70.2` | On the top layer, no via |
| `AVSS` | `U4.4`, `U4.9`, `R56.2`, `C53.2` | `U4.9` = PowerPAD |
| `U4_NRSS` | `U4.6`, `C53.1` | **`C53` = 10 nF** |
| `V_ISO_IN` | `U4.8`, `U4.5`, `C65.1` | |
| - | `U3.3`, `U4.3` (`NC`) | open or GND |
| - | **`U3.7`, `U4.7` (`DNC`)** | **no net, no copper** |

> **`C52`/`C53` = 10 nF is the noise-reduction capacitor**: it bypasses the internal
> band-gap. Fit it on **both** LDOs, the digital one included: DVDD noise reaches the analog
> domain through the ADC's own supply rejection. Data sheet figures (SBVS121E, 10 Hz to
> 100 kHz): **15.4 µV_RMS** with C_NR/SS = 10 nF at V_OUT = V_REF, and **21.15 µV_RMS** at
> V_OUT = 5 V with C_NR/SS = C_FF = 10 nF (V_IN 6.2 V), the data-sheet condition closest to
> `U3` on this board. The board's own rail noise is not known until it is built. `C52`/`C53` also set soft-start,
> t_SS = 1.4 × C_NR/SS = **14 ms**.

### The DC-DC output voltage has a floor for optimal LDO performance

SBVS121E (p. 16) states dropout headroom `VIN − VOUT − VDO(max)` *"for optimal performance
must be at least 1 V"*, with VDO(max) = 600 mV at 150 mA. It is a condition for optimal
performance, not an operating limit. For `AVDD_5V`:

```
VIN ≥ 5.0 + 0.6 + 1.0 = 6.6 V     ← the isolated rail must clear this
```

**So `V_ISO_IN` ≥ 6.6 V for optimal performance.** `U2` is the XP Power IMB0105S12, 5 V in and
12 V out (nominal, unregulated; about 10.3 V to 13.7 V between 10 % and full load,
calculated from the data-sheet limits), which clears the floor with room to spare; the LDOs
accept up to 36 V. A 5 V→5 V isolated module would not work here.

**`U2` needs 10 % load to regulate.** The IMB01 data sheet (p. 2) states a minimum load of
10 % (8.4 mA for this model) for regulation and burst mode at 12 to 28 kHz at light load, and
gives no output voltage below 10 % load. The board's estimated isolated-side load is 24 to
32 mA (`11_part_selection.md` §5); it is below 10 % at power-up, and may stay near or below
it while the ADS1299 is powered down (estimate). `R66` (2.4 kΩ, 1206, `V_ISO_IN` to `AVSS`, **not fitted**, no solder paste) is a
dummy load: fitted, it draws 5 mA and dissipates 60 mW at 12 V (calculation). Whether to
fit it is decided in `10_bringup_plan.md` Step 0c (*Isolated converter: start-up and light-load
regulation*) from `V_ISO_IN` and its ripple with the ADS1299 powered down.
The capacitance on the rail (`C48` + `C64` + `C65` = 54 µF nominal) is inside the data sheet's
220 µF maximum capacitive load (IMB01 p. 1).

---

## 10. Host-side blocks - functional specification

| Block | Nets | Note |
|---|---|---|
| MCU header `J1` (1×15) | pin 1 `J1_3V3`, 2 `GND_HOST`, 3 `SPI_SCLK`, 4 `SPI_MOSI`, 5 `SPI_MISO`, 6 `nCS`, 7 `nDRDY`, 8 `nRESET`, 9 `nPWDN`, 10 `START`, 11 `CLKSEL_H`, 12 `nCS_IMU`, 13 `IMU_INT1`, 14 `SPI_MISO_IMU`, 15 `GND_HOST` | 2.54 mm, MCU-agnostic. **Not wired to any specific dev-board footprint.** 3.3 V logic confirmed from §7.3: DVDD range **1.8-3.6 V**, so 3.3 V sits inside it. Pin 1 reaches `V3V3_HOST` only through `JP3` (open by default, §1): the board is powered from `J5`, and only signals and ground are shared with the host. |
| IMU `U8` | `SPI_SCLK`, `SPI_MOSI`, `SPI_MISO_IMU`, `nCS_IMU` (pulled up by `R65`), `IMU_INT1`, **`IMU_CLKIN`** (from `CLK_32K_H` via `R52`), `V3V3_HOST` | ICM-42688-P. Shares `SPI_SCLK`/`SPI_MOSI` with the ADS1299 and has its own chip select and its own data-out line. Placed **host-side**, so its supply and ground currents stay outside the microvolt analog domain. Its SPI clock and data-in are the same host lines that feed `U6`, so IMU transfers do toggle two isolator channels and the isolated `SPI_SCLK_ISO`/`SPI_DIN_ISO` nets (with the ADS1299 deselected); only `nCS_IMU`, `IMU_INT1` and the IMU data-out stay host-side. `R65` (10 kΩ to `V3V3_HOST`) keeps the IMU deselected while the host is not driving `nCS_IMU`. **Pin map below.** |
| Power `J5`, `D6`, `U11`, `U9` | `V_IN`, `V_IN_D`, `V_IN_F`, `V3V3_HOST`, `GND_HOST` | 5 V from a USB power bank or a 5 V adaptor; the eFuse locks out anything above 5.73 V (design value; 5.83 V at the worst-case threshold, §1b). The isolation barrier is what makes a mains adaptor acceptable for the patient side. |

### `U8` - ICM-42688-P, LGA-14

Pins read from TDK **DS-000347 version 1.6 §4.1**, Table 10 (`DATASHEETS.md`).
VDD and VDDIO ranges are both **1.71-3.6 V** (§ *Features*), so 3.3 V is valid on both.

| Pin | Name | Net | Note |
|---|---|---|---|
| 1 | `AP_SDO / AP_AD0` | **`SPI_MISO_IMU`** | 4-wire SPI data out. **Its own net - see the bus-contention note below** |
| 2 | `RESV` | `GND_HOST` | *"No Connect or Connect to GND"*; grounded on this board |
| 3 | `RESV` | `GND_HOST` | as above |
| 4 | `INT1 / INT` | `IMU_INT1` | push-pull or open drain |
| 5 | `VDDIO` | `V3V3_HOST` | |
| 6 | `GND` | `GND_HOST` | **the only true ground pin** |
| **7** | `RESV` | **`GND_HOST` - mandatory** | §4.1 says *"Connect to GND"*, **not** the optional wording used for 2/3/10/11 |
| 8 | `VDD` | `V3V3_HOST` | |
| **9** | `INT2 / FSYNC / CLKIN` | **`IMU_CLKIN`** (`CLK_32K_H` via `R52`, `C51` to `GND_HOST`) | see the edge-rate note in §9 |
| 10 | `RESV` | `GND_HOST` | grounded on this board |
| 11 | `RESV` | `GND_HOST` | grounded on this board |
| 12 | `AP_CS` | `nCS_IMU` | dedicated chip select |
| 13 | `AP_SCL / AP_SCLK` | `SPI_SCLK` | |
| 14 | `AP_SDA / AP_SDIO / AP_SDI` | `SPI_MOSI` | 4-wire SPI data in |

> **The part has one ground.** The ICM-42688-P has a **single** `GND` (pin 6). Pin 7 is a
> reserved pin that DS-000347 §4.1 says to connect to GND; unlike pins 2/3/10/11 (*"No
> Connect or Connect to GND"*), it is not an optional tie. All of them are on `GND_HOST`.
>
> **Pin 9 is multiplexed.** Using it as `CLKIN` consumes `INT2` and `FSYNC`. The design uses
> `INT1` (pin 4) for the data-ready interrupt, so nothing is lost, but a later request for
> a second interrupt or frame-sync input has nowhere to go.

> ### WARNING: **The IMU cannot share the ADS1299's MISO line**
>
> Bus sharing works because a de-selected slave tri-states its MISO. The ADS1299 does
> exactly that, but its `DOUT` reaches the host *through the isolator*, and **ISO776x has no
> output enable**: its pin table carries only `INx`, `OUTx`, `VCC1/2` and `GND1/2`. Its output
> is push-pull and **always driving**. On a shared line, whenever the host selected the IMU,
> the isolator would fight the IMU's `AP_SDO` driver: two push-pull outputs shorted together
> (KiCad ERC reports it as `Pins of type Output and Output are connected`), corrupting every
> IMU transaction and stressing both parts.
>
> **So the IMU has its own return line, `SPI_MISO_IMU`, on `J1.14`.** No extra components;
> the host header carries one more pin. `SPI_MISO` has exactly two endpoints (`U7.7` →
> `J1.5`) and `SPI_MISO_IMU` two (`U8.1` → `J1.14`).
>
> **The host software consequence:** the host cannot read both devices on one SPI peripheral's MISO.
> Either use two SPI peripherals, or mux in firmware. `08_acquisition_contract.md` §17 spells
> this out for the host.
>
> **`SPI_DOUT_ISO` must not float.** `R44`-`R49` pull down the six *forward* isolator
> outputs on the isolated side; `SPI_DOUT_ISO` is the isolator input fed by the ADS1299's
> `DOUT`. When the ADS1299 is de-selected that pin goes Hi-Z, and a floating CMOS input at
> mid-rail is undefined logic and draws crossbar current.
> **`R57` = 10 kΩ to `DGND`** holds it.

---

## 11. Net sanity

| Check | Result |
|---|---|
| Every net has ≥2 endpoints | **PASS.** All 100 connected nets have at least two pins. The 29 single-pin blocks are intentional no-connects, listed in §13b. `BIASREF` is used only through `TP4` and the unfitted `C45` (§10.1.1 permits floating it). |
| **KiCad ERC** | **PASS - 0 errors**, run as part of `hardware/kicad/verify_board.py --gate`. The exported `CONVEY.net` holds **156 components** and **129 net blocks: 100 connected nets** (98 named, plus the two LED anode nets KiCad names `Net-(D7-A)` and `Net-(D8-A)`) and **29 single-pin `unconnected-*` blocks**, each an intentional no-connect (listed in §13b). The two cases ERC is most likely to catch on this board, output-vs-output contention on `SPI_MISO` and a floating `SPI_DOUT_ISO`, are designed out (§10). |
| No duplicate refdes | **PASS.** The 156 designators are **C1-C74, R1-R25, R44-R66, D1-D8, U1-U11, Y1, J1-J5, JP2, JP3, FB1, NB1, TP4, H1-H4**. Six positions are unfitted footprints (`C45`, `C71`-`C74`, `R66`); `H1`-`H4` are unplated mounting holes with no pad and no net; `JP3` is a solder jumper made of copper only. **`R26`-`R43`, `J6` and `JP1` do not exist** (no unused input or SRB pin to tie off, no mode header, no CLKSEL jumper). The three fiducials `FID1`-`FID3` exist only on the board, not in the schematic. |
| Every pin on exactly one net, or explicitly unconnected | **PASS for every part.** `U1` 64/64 against the datasheet pin table; every other part by the pad-net parity check of `verify_board.py --gate`, which compares each board pad with this netlist. The open pins are the 29 `unconnected-*` blocks of §13b. |
| Net names used consistently | **PASS.** Every ISO-side digital net carries `_ISO`; no two nets differ only by case or separator. |
| **Power/ground nets terminate at a source** | **PASS.** `V_IN_F` is fed by `U11.5`, `V3V3_HOST` by `U9.5`, `V_ISO_IN` by `U2.7` with its isolated return `U2.6` on `AVSS`, `AVDD_5V` by `U3.1` and `DVDD_3V3` by `U4.1` (§1). |
| **Power-up input state (§11.1)** | **PASS** - see §7a. |

### Full-scale and LSB

At gain 12, from §9.3.1.3.2 Equation 5 with VREF = 4.5 V:

| Gain | Full scale | Span | LSB |
|---|---|---|---|
| **12** (sEMG default) | **±375 mV** | 750 mV | **44.703 nV** |
| 24 | ±187.5 mV | 375 mV | 22.352 nV |

Complete table for all seven gains is in `08_acquisition_contract.md` §2.

---

## 12. What is not yet in this net list

**Nothing.** Every pin is read from its manufacturer's datasheet (§0, `DATASHEETS.md`):

1. **All IC pins** are read from the datasheets, including `U2`, `U5`, `U9`, `U10` and `Y1`.
2. **`U5` (74HC4040)**: TI **SCLS160E** Rev E Figure 4-1, ÷64 = `Q_F` pin 2, `CLR` (pin 11)
   tied to `DGND` (§7). The exported KiCad netlist agrees (`U5` pin 2 → `CLK_32K`).
3. **TVS array channel-to-pin mapping for D1-D5**: §3. The map is **DRL-package-specific**.
4. **Electrode connector J2 pin order**: `ELEC_1P` = pin 1, `ELEC_1N` = pin 2, … `ELEC_8N` =
   pin 16. `J2` is a 2×08 right-angle header, so odd pins form one row and even pins the
   other, and each channel's P and N sit opposite each other.
5. **`Y1` = SX3M2.048M20F30TNN**: SCTF oscillator data sheet, p. 4 pin table of the 3CM
   series (3.2 × 2.5 mm), **1 = Tri-State, 2 = GND, 3 = Output, 4 = Vdd**. Its test circuit
   (p. 7) has 0.01 µF between pins 4 and 2, the value of `C56`, and gives the tri-state
   polarity used at `Y1.1`. The project footprint `CONVEY:ASEM1-2.048MHZ_3.2x2.5mm` (named after another
   3.2 × 2.5 mm oscillator with the same pin order) fits this part's terminals
   (`13_footprint_assignment.md`).

What remains open lies outside the net list: electrode positions on a real face, the items
to settle before ordering (`../fab/README_ORDERING.md`), and the bring-up measurements
(`10_bringup_plan.md`).

---

## 13. Component list - every part in `CONVEY.net`

Values and footprints exactly as in the netlist (KiCad value strings, KiCad footprint
names). 156 components: **144 fitted parts** (137 SMD parts for the assembler's placement
file and 7 through-hole parts fitted by hand; together the 144 designators of the BOM),
**6 unfitted footprints**, and **6 board features with no part** (`H1`-`H4`, `JP3`, the test
pad `TP4`). The three fiducials `FID1`-`FID3` exist only on the board.

| Refs | Qty | Value | Footprint | State | Role |
|---|---|---|---|---|---|
| C1-C3, C8, C10, C14, C18, C49, C55, C57-C61, C68 | 15 | `100n` | `Capacitor_SMD:C_0402_1005Metric` | fitted | supply decoupling (§1a); `C14` VREFP, `C18` VCAP3, `C55` U10 |
| C4, C5, C7, C12, C16, C17, C19, C47 | 8 | `1u` | `Capacitor_SMD:C_0402_1005Metric` | fitted | AVDD/DVDD pin capacitors, VCAP2-VCAP4, `U9` output |
| C6, C9, C11, C13, C46, C50 | 6 | `10u` | `Capacitor_SMD:C_0805_2012Metric` | fitted | LDO outputs (`C6`, `C11`), AVDD1, VREFP, input of `U9` |
| C64, C65, C66 | 3 | `22u` | `Capacitor_SMD:C_0805_2012Metric` | fitted | inputs of `U3`, `U4`, `U2` |
| C15 | 1 | `100u_TANT` | `Capacitor_SMD:C_1210_3225Metric` | fitted | VCAP1, polymer tantalum, polarised (§6) |
| C20 | 1 | `1n` | `Capacitor_SMD:C_0603_1608Metric` | fitted | bias-loop feedback, C0G (§4) |
| C21-C28 | 8 | `4n7` | `Capacitor_SMD:C_0603_1608Metric` | fitted | differential input filter, C0G (§3) |
| C29-C44 | 16 | `470p` | `Capacitor_SMD:C_0402_1005Metric` | fitted | common-mode input filter, C0G (§3) |
| C45 | 1 | `100n` | `Capacitor_SMD:C_0402_1005Metric` | not fitted (DNP) | BIASREF option |
| C48 | 1 | `10u` | `Capacitor_SMD:C_1206_3216Metric` | fitted | `V_ISO_IN` at the `U2` output, 25 V |
| C51 | 1 | `22p` | `Capacitor_SMD:C_0402_1005Metric` | fitted | IMU CLKIN edge (§9) |
| C52, C53, C56, C63, C67, C69, C70 | 7 | `10n` | `Capacitor_SMD:C_0402_1005Metric` | fitted | LDO NR/SS (`C52`, `C53`), oscillator bypass, IMU VDDIO, eFuse dV/dt, LDO feed-forward (`C69`, `C70`) |
| C54 | 1 | `100p` | `Capacitor_SMD:C_0402_1005Metric` | fitted | `U10` reset delay |
| C62 | 1 | `2u2` | `Capacitor_SMD:C_0603_1608Metric` | fitted | IMU VDD |
| C71 | 1 | `1n` | `Capacitor_SMD:C_0402_1005Metric` | not fitted (DNP) | bias-loop tuning position, in parallel with `C20` |
| C72, C73 | 2 | `470p` | `Capacitor_SMD:C_0402_1005Metric` | not fitted (DNP) | SRB1/SRB2 to AVSS tuning positions |
| C74 | 1 | `10p` | `Capacitor_SMD:C_0402_1005Metric` | not fitted (DNP) | clock-edge tuning position, `CLK_2M048` to DGND |
| D1-D5 | 5 | `TPD4E1B06` | `Package_TO_SOT_SMD:SOT-563` | fitted | electrode TVS arrays, DRL package |
| D6 | 1 | `reverse-prot_B5819W` | `Diode_SMD:D_SOD-123` | fitted | reverse-polarity Schottky, cathode toward `U11` |
| D7 | 1 | `RED` | `LED_SMD:LED_0603_1608Metric` | fitted | POWER LED |
| D8 | 1 | `BLUE` | `LED_SMD:LED_0603_1608Metric` | fitted | STATUS LED (isolated side) |
| FB1 | 1 | `0R` | `Resistor_SMD:R_0805_2012Metric` | fitted | AVDD1 link, ferrite optional |
| H1-H4 | 4 | `MountingHole_M3` | `MountingHole:MountingHole_3.2mm_M3` | unplated hole, no part | M3 mounting holes; nylon hardware at least at `H3`/`H4` |
| J1 | 1 | `MCU_HDR` | `Connector_PinHeader_2.54mm:PinHeader_1x15_P2.54mm_Vertical` | fitted | host header |
| J2 | 1 | `ELECTRODES` | `Connector_PinHeader_2.54mm:PinHeader_2x08_P2.54mm_Horizontal` | fitted | electrode header, right-angle |
| J3 | 1 | `JST_ZH_BIAS` | `CONVEY:JST_ZH_B2B-ZR_1x02_P1.50mm_Vertical` | fitted | bias electrode, 3.4 mm solder-tail ZH header |
| J4 | 1 | `JST_ZH_SRB` | `CONVEY:JST_ZH_B2B-ZR_1x02_P1.50mm_Vertical` | fitted | SRB1/SRB2 electrodes, 3.4 mm solder-tail ZH header |
| J5 | 1 | `JST_PH_PWR_IN` | `Connector_JST:JST_PH_B2B-PH-K_1x02_P2.00mm_Vertical` | fitted | 5 V power input; a ZH plug does not mate |
| JP2 | 1 | `BIAS_LOOP` | `Connector_PinHeader_2.54mm:PinHeader_1x02_P2.54mm_Vertical` | fitted | BIASOUT to BIASIN link, header + shunt; the shunt is needed only for the §9.3.2.4.1 options (§4) |
| JP3 | 1 | `3V3_LINK` | `Jumper:SolderJumper-2_P1.3mm_Open_RoundedPad1.0x1.5mm` | solder jumper, open, no part | `J1` pin 1 to `V3V3_HOST`, open by default |
| NB1 | 1 | `0R_star` | `Resistor_SMD:R_0805_2012Metric` | fitted | AVSS-DGND star bond |
| R1-R16, R18-R20 | 19 | `5.11k` | `Resistor_SMD:R_0805_2012Metric` | fitted | series resistors, 0.1 % thin film |
| R17 | 1 | `1M` | `Resistor_SMD:R_0402_1005Metric` | fitted | bias-loop feedback |
| R21-R25, R44-R49, R57, R65 | 13 | `10k` | `Resistor_SMD:R_0402_1005Metric` | fitted | CLKSEL, GPIO, isolated-side pull-downs, `SPI_DOUT_ISO` pull-down, `nCS_IMU` pull-up (`R65`) |
| R50 | 1 | `330` | `Resistor_SMD:R_0402_1005Metric` | fitted | clock series resistor |
| R51, R56, R64 | 3 | `100k` | `Resistor_SMD:R_0402_1005Metric` | fitted | `PWR_GOOD` pull-up, `U4` feedback bottom, clock pull-down |
| R52 | 1 | `1k` | `Resistor_SMD:R_0402_1005Metric` | fitted | IMU CLKIN edge |
| R53 | 1 | `324k_1%` | `Resistor_SMD:R_0402_1005Metric` | fitted | `U3` feedback top, 1 % |
| R54 | 1 | `100k_0.1%` | `Resistor_SMD:R_0402_1005Metric` | fitted | `U3` feedback bottom, 0.1 % |
| R55 | 1 | `178k` | `Resistor_SMD:R_0402_1005Metric` | fitted | `U4` feedback top, 1 % |
| R58 | 1 | `1.5k` | `Resistor_SMD:R_0603_1608Metric` | fitted | POWER LED |
| R59 | 1 | `330` | `Resistor_SMD:R_0603_1608Metric` | fitted | STATUS LED |
| R60 | 1 | `51k_0.1%` | `Resistor_SMD:R_0402_1005Metric` | fitted | eFuse divider top, 0.1 % |
| R61 | 1 | `5.6k_0.1%` | `Resistor_SMD:R_0402_1005Metric` | fitted | eFuse divider middle, 0.1 % |
| R62 | 1 | `15k_0.1%` | `Resistor_SMD:R_0402_1005Metric` | fitted | eFuse divider bottom, 0.1 % |
| R63 | 1 | `2k` | `Resistor_SMD:R_0402_1005Metric` | fitted | eFuse current limit |
| R66 | 1 | `2.4k` | `Resistor_SMD:R_1206_3216Metric` | not fitted (DNP) | dummy load on `V_ISO_IN` for `U2`'s minimum load (§9B) |
| TP4 | 1 | `TP_BIASREF` | `TestPoint:TestPoint_Pad_D1.5mm` | bare test pad, no part | BIASREF test pad, about 6 mm left of the `U1` body |
| U1 | 1 | `ADS1299IPAG` | `Package_QFP:TQFP-64_10x10mm_P0.5mm` | fitted | ADS1299 |
| U2 | 1 | `IMB0105S12` | `CONVEY:IMB0105S12_SIP7` | fitted | isolated DC-DC, 5 V to 12 V (XP Power) |
| U3, U4 | 2 | `TPS7A4901` | `CONVEY:TPS7A4901_HVSSOP-8-1EP_3x3mm_P0.65mm_ThermalVias` | fitted | isolated LDOs, AVDD 5 V and DVDD 3.3 V |
| U5 | 1 | `SN74HC4040` | `Package_SO:TSSOP-16_4.4x5mm_P0.65mm` | fitted | ÷64 counter |
| U6 | 1 | `ISO6761FQDWRQ1` | `CONVEY:SOIC-16W_7.5x10.3mm_P1.27mm_8mmCreepage` | fitted | isolator, 5 forward / 1 reverse (drop-in replacement for ISO7761FDW) |
| U7 | 1 | `ISO6762FQDWRQ1` | `CONVEY:SOIC-16W_7.5x10.3mm_P1.27mm_8mmCreepage` | fitted | isolator, 4 forward / 2 reverse (drop-in replacement for ISO7762FDW) |
| U8 | 1 | `ICM-42688-P` | `CONVEY:ICM-42688-P_LGA-14_3x2.5mm_P0.5mm` | fitted | IMU |
| U9 | 1 | `TLV70233` | `Package_TO_SOT_SMD:SOT-23-5` | fitted | host 3.3 V LDO |
| U10 | 1 | `TPS3808G30` | `Package_TO_SOT_SMD:SOT-23-6` | fitted | DVDD supervisor |
| U11 | 1 | `TPS259631DDAR` | `CONVEY:Texas_HTSOP-8-1EP_3.9x4.9mm_P1.27mm_EP2.95x4.9mm_Mask2.4x3.1mm_ThermalVias` | fitted | eFuse |
| Y1 | 1 | `SX3M2.048M20F30TNN` | `CONVEY:ASEM1-2.048MHZ_3.2x2.5mm` | fitted | 2.048 MHz oscillator (SCTF) |

### 13b. Net index - every net block in `CONVEY.net`

Pins in `refdes.pin` form. The 29 `unconnected-*` blocks at the end are single pins left open
on purpose (spare TVS and isolator channels, unused counter outputs, `NC`/`DNC`/`RESERVED`
pins, `J3.2`, the eFuse fault output).

| Net | Pins | Connected pins |
|---|---|---|
| `AVDD1_5V` | 4 | C8.1, C9.1, FB1.2, U1.54 |
| `AVDD_5V` | 16 | C1.1, C2.1, C3.1, C4.1, C5.1, C6.1, C7.1, C69.1, FB1.1, R53.1, U1.19, U1.21, U1.22, U1.56, U1.59, U3.1 |
| `AVSS` | 62 | C1.2, C2.2, C3.2, C4.2, C5.2, C6.2, C7.2, C8.2, C9.2, C11.2, C13.2, C14.2, C15.2, C16.2, C17.2, C18.2, C19.2, C29.2, C30.2, C31.2, C32.2, C33.2, C34.2, C35.2, C36.2, C37.2, C38.2, C39.2, C40.2, C41.2, C42.2, C43.2, C44.2, C45.2, C48.2, C52.2, C53.2, C64.2, C65.2, C72.2, C73.2, D1.2, D2.2, D3.2, D4.2, D5.2, NB1.1, R54.2, R56.2, R66.2, U1.20, U1.23, U1.25, U1.32, U1.53, U1.57, U1.58, U2.6, U3.4, U3.9, U4.4, U4.9 |
| `BIASIN` | 2 | JP2.2, U1.62 |
| `BIASINV` | 4 | C20.2, C71.2, R17.2, U1.61 |
| `BIASOUT` | 6 | C20.1, C71.1, JP2.1, R17.1, R18.1, U1.63 |
| `BIASREF` | 3 | C45.1, TP4.1, U1.60 |
| `BIAS_ELEC` | 3 | D5.1, J3.1, R18.2 |
| `CLKSEL` | 3 | R21.1, U1.52, U7.14 |
| `CLKSEL_H` | 2 | J1.11, U7.3 |
| `CLK_2M048` | 5 | C74.1, R50.2, R64.1, U1.37, U5.10 |
| `CLK_32K` | 2 | U5.2, U7.11 |
| `CLK_32K_H` | 2 | R52.1, U7.6 |
| `CLK_OSC` | 2 | R50.1, Y1.3 |
| `DGND` | 36 | C10.2, C12.2, C49.2, C50.2, C54.2, C55.2, C56.2, C59.2, C60.2, C74.2, D8.1, NB1.2, R21.2, R22.2, R23.2, R24.2, R25.2, R44.2, R45.2, R46.2, R47.2, R48.2, R49.2, R57.2, R64.2, U1.31, U1.33, U1.41, U1.49, U1.51, U5.8, U5.11, U6.9, U7.9, U10.2, Y1.2 |
| `DVDD_3V3` | 23 | C10.1, C11.1, C12.1, C49.1, C50.1, C55.1, C56.1, C59.1, C60.1, C70.1, R51.2, R55.1, R59.1, U1.48, U1.50, U4.1, U5.16, U6.16, U7.16, U10.3, U10.5, U10.6, Y1.4 |
| `ELEC_1N` | 3 | D1.3, J2.2, R2.1 |
| `ELEC_1P` | 3 | D1.1, J2.1, R1.1 |
| `ELEC_2N` | 3 | D1.6, J2.4, R4.1 |
| `ELEC_2P` | 3 | D1.4, J2.3, R3.1 |
| `ELEC_3N` | 3 | D2.3, J2.6, R6.1 |
| `ELEC_3P` | 3 | D2.1, J2.5, R5.1 |
| `ELEC_4N` | 3 | D2.6, J2.8, R8.1 |
| `ELEC_4P` | 3 | D2.4, J2.7, R7.1 |
| `ELEC_5N` | 3 | D3.3, J2.10, R10.1 |
| `ELEC_5P` | 3 | D3.1, J2.9, R9.1 |
| `ELEC_6N` | 3 | D3.6, J2.12, R12.1 |
| `ELEC_6P` | 3 | D3.4, J2.11, R11.1 |
| `ELEC_7N` | 3 | D4.3, J2.14, R14.1 |
| `ELEC_7P` | 3 | D4.1, J2.13, R13.1 |
| `ELEC_8N` | 3 | D4.6, J2.16, R16.1 |
| `ELEC_8P` | 3 | D4.4, J2.15, R15.1 |
| `GND_HOST` | 31 | C46.2, C47.2, C51.2, C57.2, C58.2, C61.2, C62.2, C63.2, C66.2, C67.2, C68.2, D7.1, J1.2, J1.15, J5.2, R62.2, R63.2, U2.2, U6.8, U7.4, U7.5, U7.8, U8.2, U8.3, U8.6, U8.7, U8.10, U8.11, U9.2, U11.1, U11.9 |
| `GPIO1` | 2 | R22.1, U1.42 |
| `GPIO2` | 2 | R23.1, U1.44 |
| `GPIO3` | 2 | R24.1, U1.45 |
| `GPIO4` | 2 | R25.1, U1.46 |
| `IMU_CLKIN` | 3 | C51.1, R52.2, U8.9 |
| `IMU_INT1` | 2 | J1.13, U8.4 |
| `IN1N` | 4 | C21.2, C30.1, R2.2, U1.15 |
| `IN1P` | 4 | C21.1, C29.1, R1.2, U1.16 |
| `IN2N` | 4 | C22.2, C32.1, R4.2, U1.13 |
| `IN2P` | 4 | C22.1, C31.1, R3.2, U1.14 |
| `IN3N` | 4 | C23.2, C34.1, R6.2, U1.11 |
| `IN3P` | 4 | C23.1, C33.1, R5.2, U1.12 |
| `IN4N` | 4 | C24.2, C36.1, R8.2, U1.9 |
| `IN4P` | 4 | C24.1, C35.1, R7.2, U1.10 |
| `IN5N` | 4 | C25.2, C38.1, R10.2, U1.7 |
| `IN5P` | 4 | C25.1, C37.1, R9.2, U1.8 |
| `IN6N` | 4 | C26.2, C40.1, R12.2, U1.5 |
| `IN6P` | 4 | C26.1, C39.1, R11.2, U1.6 |
| `IN7N` | 4 | C27.2, C42.1, R14.2, U1.3 |
| `IN7P` | 4 | C27.1, C41.1, R13.2, U1.4 |
| `IN8N` | 4 | C28.2, C44.1, R16.2, U1.1 |
| `IN8P` | 4 | C28.1, C43.1, R15.2, U1.2 |
| `J1_3V3` | 2 | J1.1, JP3.1 |
| `Net-(D7-A)` | 2 | D7.2, R58.2 |
| `Net-(D8-A)` | 2 | D8.2, R59.2 |
| `PWR_GOOD` | 3 | R51.1, U10.1, Y1.1 |
| `SPI_DIN_ISO` | 3 | R45.1, U1.34, U6.14 |
| `SPI_DOUT_ISO` | 3 | R57.1, U1.43, U7.10 |
| `SPI_MISO` | 2 | J1.5, U7.7 |
| `SPI_MISO_IMU` | 2 | J1.14, U8.1 |
| `SPI_MOSI` | 3 | J1.4, U6.3, U8.14 |
| `SPI_SCLK` | 3 | J1.3, U6.2, U8.13 |
| `SPI_SCLK_ISO` | 3 | R44.1, U1.40, U6.15 |
| `SRB1` | 3 | C72.1, R19.1, U1.17 |
| `SRB1_ELEC` | 3 | D5.3, J4.1, R19.2 |
| `SRB2` | 3 | C73.1, R20.1, U1.18 |
| `SRB2_ELEC` | 3 | D5.4, J4.2, R20.2 |
| `START` | 2 | J1.10, U7.2 |
| `START_ISO` | 3 | R49.1, U1.38, U7.15 |
| `U10_CT` | 2 | C54.1, U10.4 |
| `U11_DVDT` | 2 | C67.1, U11.2 |
| `U11_EN` | 3 | R60.2, R61.1, U11.3 |
| `U11_ILM` | 2 | R63.1, U11.7 |
| `U11_OVLO` | 3 | R61.2, R62.1, U11.8 |
| `U3_FB` | 4 | C69.2, R53.2, R54.1, U3.2 |
| `U3_NRSS` | 2 | C52.1, U3.6 |
| `U4_FB` | 4 | C70.2, R55.2, R56.1, U4.2 |
| `U4_NRSS` | 2 | C53.1, U4.6 |
| `V3V3_HOST` | 13 | C47.1, C57.1, C58.1, C61.1, C62.1, C63.1, JP3.2, R65.2, U6.1, U7.1, U8.5, U8.8, U9.5 |
| `VCAP1` | 2 | C15.1, U1.28 |
| `VCAP2` | 2 | C16.1, U1.30 |
| `VCAP3` | 3 | C17.1, C18.1, U1.55 |
| `VCAP4` | 2 | C19.1, U1.26 |
| `VREFP` | 3 | C13.1, C14.1, U1.24 |
| `V_IN` | 2 | D6.2, J5.1 |
| `V_IN_D` | 4 | C68.1, D6.1, R60.1, U11.4 |
| `V_IN_F` | 7 | C46.1, C66.1, R58.1, U2.1, U9.1, U9.3, U11.5 |
| `V_ISO_IN` | 9 | C48.1, C64.1, C65.1, R66.1, U2.7, U3.5, U3.8, U4.5, U4.8 |
| `nCS` | 2 | J1.6, U6.4 |
| `nCS_IMU` | 3 | J1.12, R65.1, U8.12 |
| `nCS_ISO` | 3 | R46.1, U1.39, U6.13 |
| `nDRDY` | 2 | J1.7, U6.7 |
| `nDRDY_ISO` | 2 | U1.47, U6.10 |
| `nPWDN` | 2 | J1.9, U6.6 |
| `nPWDN_ISO` | 3 | R48.1, U1.35, U6.11 |
| `nRESET` | 2 | J1.8, U6.5 |
| `nRESET_ISO` | 3 | R47.1, U1.36, U6.12 |
| `unconnected-(D1-NC-Pad5)` | 1 | D1.5 |
| `unconnected-(D2-NC-Pad5)` | 1 | D2.5 |
| `unconnected-(D3-NC-Pad5)` | 1 | D3.5 |
| `unconnected-(D4-NC-Pad5)` | 1 | D4.5 |
| `unconnected-(D5-IO4-Pad6)` | 1 | D5.6 |
| `unconnected-(D5-NC-Pad5)` | 1 | D5.5 |
| `unconnected-(J3-Pin_2-Pad2)` | 1 | J3.2 |
| `unconnected-(U1-NC-Pad27)` | 1 | U1.27 |
| `unconnected-(U1-NC-Pad29)` | 1 | U1.29 |
| `unconnected-(U1-RESERVED-Pad64)` | 1 | U1.64 |
| `unconnected-(U11-~{FLT}-Pad6)` | 1 | U11.6 |
| `unconnected-(U3-DNC-Pad7)` | 1 | U3.7 |
| `unconnected-(U3-NC-Pad3)` | 1 | U3.3 |
| `unconnected-(U4-DNC-Pad7)` | 1 | U4.7 |
| `unconnected-(U4-NC-Pad3)` | 1 | U4.3 |
| `unconnected-(U5-Q0-Pad9)` | 1 | U5.9 |
| `unconnected-(U5-Q1-Pad7)` | 1 | U5.7 |
| `unconnected-(U5-Q10-Pad15)` | 1 | U5.15 |
| `unconnected-(U5-Q11-Pad1)` | 1 | U5.1 |
| `unconnected-(U5-Q2-Pad6)` | 1 | U5.6 |
| `unconnected-(U5-Q3-Pad5)` | 1 | U5.5 |
| `unconnected-(U5-Q4-Pad3)` | 1 | U5.3 |
| `unconnected-(U5-Q6-Pad4)` | 1 | U5.4 |
| `unconnected-(U5-Q7-Pad13)` | 1 | U5.13 |
| `unconnected-(U5-Q8-Pad12)` | 1 | U5.12 |
| `unconnected-(U5-Q9-Pad14)` | 1 | U5.14 |
| `unconnected-(U7-OUTC-Pad13)` | 1 | U7.13 |
| `unconnected-(U7-OUTD-Pad12)` | 1 | U7.12 |
| `unconnected-(U9-NC-Pad4)` | 1 | U9.4 |
