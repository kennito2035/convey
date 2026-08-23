# CONVEY Canonical Net List

> **Historical design document.** Written during the sEMG-first phase of the project, so it speaks of
> facial electrode sites as the use case. The acquisition chain it specifies is modality-agnostic -
> CONVEY records EEG, surface EMG or ECG by configuration and montage. Component counts, board
> dimensions and a few part values quoted here belong to that phase; the shipped design is described in
> `docs/TECH_REPORT.md` and `DESIGN_REVIEW.md`, and the KiCad files are the authority. Cross-references to
> documents not included in this repository point to internal working notes.

**This is the canonical artifact.** Every other document renders from it. It is what a
human checks with the ADS1299 datasheet open.

Board revision: **CONVEY-S1-A** · Date: 2026-07-25 · AFE: **ADS1299IPAG** (TQFP-64 PAG)

Net class: `A` analog · `D` digital · `P` power · **`PC` patient-contact**

---

## 0. Scope and completeness - read before using

| Block | Pin-level completeness | Why |
|---|---|---|
| ADS1299 core (U1), all 64 pins | **COMPLETE - verified** | Pin table extracted from datasheet §6 and independently diffed 64/64 against the KiCad 10 stock symbol |
| Analog front end, bias, reference, clock | **COMPLETE** | All values traceable to datasheet or reference designs |
| ~~Isolation barrier (U6/U7), isolated DC-DC (U2), LDOs (U3/U4), IMU (U8)~~ | ~~FUNCTIONAL ONLY~~ | *Superseded 2026-07-25 - see the two rows below.* |
| **Isolation barrier `U6`/`U7`, LDOs `U3`/`U4`, TVS `D1`-`D5`, IMU `U8`** | **COMPLETE - pins read from the datasheet** | Parts selected 2026-07-25 (`11_part_selection.md`). Pins read from TI **SLLSER1H** Rev H, **SBVS121E** Rev E, **SLVSBQ8E** Rev E and TDK **DS-000347** version 1.6 §4.1 - all four in `datasheets/`, hashed in `downloads/provenance.md`. |
| ~~Isolated DC-DC `U2`, host regulator `U9`, supervisor `U10`, oscillator `Y1`~~ | ~~FUNCTIONAL ONLY~~ | *Superseded 2026-07-26 - see the row below.* |
| ~~74HC4040 `U5`~~ | ~~PRESENT BUT ASSUMED~~ | *Superseded 2026-07-25/26 - see the row below.* |
| **Isolated DC-DC `U2`, counter `U5`, host regulator `U9`, supervisor `U10`, oscillator `Y1`** | **COMPLETE - pins read from the datasheet and independently re-verified** | Parts selected 2026-07-25/26; pins **re-read against the manufacturer's own document 2026-07-26** and confirmed correct in every case. Sources, all now in `datasheets/` and hashed in `downloads/provenance.md`: RECOM **REM1** current/2024 (`U2`), TI **SCLS160E** Rev E (`U5`), TI **SLVSAG6D** Rev D (`U9`), TI **SBVS050M** Rev M (`U10`), Abracon **ASEM** Rev P (`Y1`). Full verification table: `12_late_verification.md`. |

**Every pin in this net list is now read from a manufacturer datasheet held on disk.** No
`‹pin TBD›` remains. Where the phrase survives in prose below, it is describing the state at
the time that passage was written and is superseded by this table.

> WARNING: **`U10` is a live defect, not a pin error.** All of `U10`'s pin *numbers* are confirmed,
> but the **TPS3808G33 threshold option is wrong**, worst-case margin against this board's
> own `DVDD_3V3` is **−22.7 mV**, a potential no-boot. **Change to TPS3808G30.** See
> `12_late_verification.md` **D1**. The net list is unaffected: same package, same pinout.

---

## 1. Power nets

| Net | Class | Connected pins (refdes.pin) | Notes |
|---|---|---|---|
| `V_IN` | P | J5.1, **F1.1** | 5 V from AC-DC adaptor **or** battery pack. Host side, **non-isolated**. **Unfused** - this net is upstream of `F1` and is the only unprotected copper on the board. Keep it as short as the connector allows. |
| `V_FUSED` | P | **F1.2**, **D6.A** (pin 2) | **NEW 2026-07-26.** Between the fuse and the reverse-protection diode. `F1` = **T1A slow-blow**, per REM1 datasheet Note 5. |
| `V_IN_F` | P | **D6.K** (pin 1), **U9.1** (IN), **U2.1** (+Vin), C46.1 | Fused **and** reverse-protected input - everything downstream sees this. |

> ### WARNING: `D6` orientation, read this before touching the input chain
>
> **KiCad's `Device:D_Schottky` puts `K` (cathode) on pin 1 and `A` (anode) on pin 2**, not
> the intuitive anode-first order. Correct series reverse protection is therefore
> **input → `A` = pin 2 → `K` = pin 1 → load**, which is what the table above specifies.
>
> The emitted schematic had this **backwards** until 2026-07-26 (`D6.1` on the input side),
> which made the diode block forward current, **no power would have reached the board at
> all, on every unit.** This table was correct throughout; the generator was not. Fixed in
> both, and in the schematic generator with a comment so it cannot recur. See
> `12_late_verification.md` **D5**.
>
> The full input chain is now:
> `J5.1 → [V_IN] → F1 → [V_FUSED] → D6.A → D6.K → [V_IN_F] → U9, U2, C46`
| `GND_HOST` | P | J5.2, **U9.2** (GND), **U2.2** (−Vin), **U6.8**, **U7.8**, **U8.6**, **U8.7**, J1.2, J1.20, C46.2, C47.2, **C51.2**, **C57.2, C58.2, C61.2, C62.2, C63.2** | Host-side 0 V. **Never bonded to AVSS/DGND.** `U8.7` is `RESV` - DS-000347 §4.1 says *"Connect to GND"* (mandatory, unlike pins 2/3/10/11 which are *"No Connect or Connect to GND"*). See the `U8` note below. |
| `V3V3_HOST` | P | **U9.5** (OUT), **U9.3** (EN, tied to IN-side logic high - see note), **U6.1**, **U7.1**, **U8.8**, **U8.5**, J1.1, C47.1, **C57.1, C58.1, C61.1, C62.1, C63.1** | Host-side 3.3 V. `U8.8` = `VDD`, `U8.5` = `VDDIO` |
| `V_ISO_IN` | P | **U2.7** (+Vout), **U3.8**, **U4.8**, C48.1 | Isolated raw rail out of the DC-DC, **≈ 12.6 V typ**. `U3.8`/`U4.8` = `IN` |
| `AVDD_5V` | P | **U3.1**, U1.19, U1.21, U1.22, U1.56, U1.59, FB1.1, C1.1-C5.1, C6.1, C7.1 | **5.0 V ±5 %** analog. §7.3 range 4.75-5.25 V. `U3.1` = `OUT`. *(`R26`-`R41` removed 2026-07-26 - unused-input ties that were never emitted and have no function: CONVEY uses all 8 channels.)* |
| `AVDD1_5V` | P | U1.54, FB1.2, C8.1, C9.1 | Charge-pump supply. See the FB1 note below. |
| `AVSS` | P | **U2.6** (−Vout), **U3.4**, **U4.4**, **NB1.1**, U1.20, U1.23, U1.32, U1.53, U1.57, U1.58, U1.25, C1.2-C9.2, C13.2, C14.2, C15.2, C16.2, C17.2, C18.2, C19.2, C29-C44.2, C45.2 (DNP), C48.2 | Analog 0 V. **U1.25 (VREFN) tied here** per §9.3.1.3.4 Fig 25. *(`R42`/`R43` removed 2026-07-26 - SRB tie-offs that were never emitted; both SRB pins are wired to electrodes, so neither is unused. `C45` **is** on the board - value `100n`, flagged with the `(dnp yes)` attribute since the 2026-07-26 DNP-convention fix.)* |
| `DVDD_3V3` | P | **U4.1**, U1.48, U1.50, C10.1, C11.1, C12.1, **Y1.4**, U5.16, **U10.6** (VDD), **U10.5** (SENSE), **U10.3** (MR), **R51.2**, **U6.16**, **U7.16**, C49.1, C50.1, **C55.1**, **C56.1**, **C59.1, C60.1** | 3.3 V isolated digital. §7.3 DVDD range **1.8-3.6 V** ⇒ 3.3 V valid. `U4.1` = `OUT`; `U6.16`/`U7.16` = `VCC2` |
| `DGND` | P | **NB1.2**, U1.31, U1.33, U1.41, U1.49, U1.51, U5.8, **U5.11**, **Y1.2**, **U10.2**, R21.2, R22-R25.2, **R44-R49.2**, C10.2, C11.2, C12.2, C49.2, C50.2, **U6.9**, **U7.9**, **C54.2**, **C55.2**, **C59.2, C60.2** | Isolated digital 0 V. `U6.9`/`U7.9` = `GND2`. **`U5.11` = `CLR`, tied low - was missing (see §7).** `U10.2` = TPS3808 GND; `Y1.2` = oscillator GND |

> **`AVSS` ↔ `DGND` bond, `NB1`.** Single star point directly under U1, per §12.1 *"the
> split between the analog and digital grounds must be connected together at the ADC."*
> `NB1` is a 0 Ω 0805 and **now appears on both nets above.** In the first issue of this
> document it was described in prose and omitted from the tables, leaving the §7.1
> AVSS-to-DGND window (−3 V … +0.2 V) with nothing enforcing it. Caught cold by the
> independent verifier, `06_verification.md` **IV-3**.

### 1a. Supply decoupling - values

The datasheet gives **three different prescriptions** for the supply pins. Logged as
conflict **C14**; §11 adopted.

| Source | Prescription |
|---|---|
| §6 Pin Functions (pp. 6-7) | *"Connect a 1-µF capacitor to AVSS"* (AVDD) / *"…to AVSS1"* (AVDD1) / *"…to DGND"* (DVDD) |
| **§11 Power Supply Recommendations (p. 70)** | *"Bypass each device supply with 10-µF and 0.1-µF solid ceramic capacitors."* ← **adopted** |
| Figure 77 (p. 71) | 1 µF + 0.1 µF |

| Ref | Value | Rail | Placement |
|---|---|---|---|
| C1-C5 | **0.1 µF** X7R 0402 ×5 | `AVDD_5V` | one per AVDD pin (19, 21, 22, 56, 59), ≤2 mm |
| C6, C7 | **10 µF** X5R 0805 ×2 | `AVDD_5V` | bulk |
| C8 / C9 | **0.1 µF** / **10 µF** | `AVDD1_5V` | at pin 54 |
| C10, C11 / C12 | **0.1 µF** ×2 / **10 µF** | `DVDD_3V3` | one per DVDD pin (48, 50) / bulk |
| C46, C47 | 10 µF / 1 µF | host rails | at U9 - satisfies TLV702's *"1-µF ceramic at IN and OUT"* |
| C48 | 10 µF | `V_ISO_IN` | at U2 output |
| C49, C50 | 0.1 µF / 10 µF | `DVDD_3V3` | at U10 and Y1 |
| **C57** | **0.1 µF** | `V3V3_HOST` | **at `U6.1` (VCC1)** - TI SLLSER1H Table 8-1 |
| **C58** | **0.1 µF** | `V3V3_HOST` | **at `U7.1` (VCC1)** - TI SLLSER1H Table 8-1 |
| **C59** | **0.1 µF** | `DVDD_3V3` | **at `U6.16` (VCC2)** - TI SLLSER1H Table 8-1 |
| **C60** | **0.1 µF** | `DVDD_3V3` | **at `U7.16` (VCC2)** - TI SLLSER1H Table 8-1 |
| **C61 / C62** | **0.1 µF / 2.2 µF** | `V3V3_HOST` | **at `U8.8` (VDD)** - TDK DS-000347 §4.3 Table 11 |
| **C63** | **10 nF** | `V3V3_HOST` | **at `U8.5` (VDDIO)** - TDK DS-000347 §4.3 Table 11 |

> ### `C57`-`C63` added at the 2026-07-26 pre-layout audit, **manufacturer-required, and missing**
>
> **The host-side 3.3 V rail carried one 1 µF capacitor for four ICs.** An earlier check
> cross-referenced `C46`-`C50` against **TLV702 and REM1 only**, it never checked the two
> parts that actually sit on `V3V3_HOST`, and both specify decoupling explicitly:
>
> - **TI SLLSER1H Table 8-1** *(Design Parameters)*: *"Decoupling capacitor between VCC1 and
>   GND1, **0.1 µF**"*, *"Decoupling capacitor from VCC2 and GND2, **0.1 µF**"*, and the
>   text: *"the ISO776x family of devices only requires two external bypass capacitors to
>   operate."* **Not optional.** `U6` and `U7` each need one per side ⇒ `C57`-`C60`.
> - **TDK DS-000347 §4.3 Table 11** *(Bill of Materials for External Components)*: VDD bypass
>   **0.1 µF + 2.2 µF X7R**, VDDIO bypass **10 nF X7R** ⇒ `C61`, `C62`, `C63`.
>
> `C47` (1 µF) remains, it is the TLV702 output capacitor and does not substitute for these.
>
> **Purely additive: 7 capacitors onto existing nets, no new nets, no connectivity changed.**
> ERC re-run **0 violations**; barrier audit re-run **PASS**. Counts moved 122 → **129**
> components. Rollback: `CONVEY.kicad_sch.snapshot-pre-decoupling`.
>
> **This was the last moment to catch it.** After layout, missing decoupling is a respin or a
> bodge wire.

X5R/X7R is acceptable **here and only here**, §11's ferroelectric warning is specific to
`VCAP1` and the reference node. Signal-path and VCAP capacitors are C0G (§6).

> **`FB1` demoted to an option.** The first issue called it *"star-fed through FB1 per
> §11"*. That citation was wrong: §11 says *"star connect AVDD1 to the AVDD pins and AVSS1
> to the AVSS pins"*, a star is a layout topology, not a series impedance, and §11 warns
> AVDD1 *"has transients at fCLK"* which would develop a voltage across a bead. **FB1 is
> now 0 Ω by default, ferrite optional.** `AVSS1` (pin 53) stays merged into `AVSS`, so
> the star is a layout rule that **no netlist check can verify**, stated plainly rather
> than implied. Verifier **IV-10**.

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
| 37 | CLK | `CLK_2M048` | D | §6 *(net renamed from `CLK_2M097` 2026-07-25 - the 2.097152 MHz name was superseded)* |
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

**Check 6A, pin completeness: 64/64 accounted for, each appearing exactly once.**
Three pins (27, 29, 64) are intentionally unconnected with the datasheet quotation
justifying each. No pin is unaccounted for.

---

## 3. Analog front end - per channel, ×8

Identical topology on all sixteen inputs. `n` = 1…8; `x` ∈ {P, N}.

```
  J2.pin ──┬── D[1-4].ch ──┬── R[1-16] 5.11k ──┬────────── U1.IN‹n›‹x›
  electrode│   TVS to AVSS  │  (0.1%, 0805)    │
           │                │                  ├── C[29-44] 560pF C0G ── AVSS
           │                │                  │        (common-mode)
           │                │                  └── C[21-28] 10nF C0G ── IN‹n›N
           │                │                            (differential, P→N)
           └── R[26-41] 0Ω DNP ── AVDD_5V   ← fit ONLY if channel unused
```

| Net | Class | Connected pins | Value / note |
|---|---|---|---|
| `IN1P` … `IN8P`, `IN1N` … `IN8N` | **PC** | `U1.‹1-16›`, `R‹1-16›.2`, `C‹29-44›.1`, `C‹21-28›.1 or .2`, `R‹26-41›.2` | ADC-side node |
| `ELEC_1P` … `ELEC_8N` | **PC** | `J2.‹1-16›`, TVS pin per the map below, `R‹1-16›.1` | Electrode-side node, before series R |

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

### Fault current - corrected analysis

> **The first issue of this document got the fault model wrong**, and the independent
> verifier caught it (**IV-6**). It claimed *"a hard short from an electrode to either
> rail gives 5 V / 5.11 kΩ = 0.98 mA, 10× inside the absolute-maximum limit."* The
> arithmetic is right and the conclusion does not follow: §7.1 note (2) bounds current for
> **overdrive beyond the rail**, not for a node shorted to a rail, a node held at AVDD or
> AVSS sits inside the clamp window and draws essentially nothing.

Correct analysis. §7.1 note (2): *"Limit the input current to 10 mA or less if the analog
input voltage exceeds AVDD + 0.3 V or is less than AVSS − 0.3 V."*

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
   sees full voltage. ~~Its standoff and clamping voltage are not yet specified.~~
   **SPECIFIED 2026-07-25:** V_RWM ±5.5 V, V_BR 7 V min, **V_CLAMP 10.9 V at 1 A**
   (SLVSBQ8E Rev E). Residual overdrive is now computed rather than deferred:

   ```
   5.9 V beyond the rail / 5.11 kΩ = 1.15 mA     vs 10 mA abs-max  →  8.7× margin
   ```

   **Verifier IV-20 is CLOSED** (`06_verification.md` §6B). Note V_CLAMP is specified for
   8/20 µs surge, not DC, the margin is against ESD-class events, which is the TVS's job.
3. **The 5.11 kΩ itself**, which handles the residual and limits ordinary
   ESD/motion-artifact excursions.

`5.11 kΩ` is adopted on the noise/protection trade above, not on a mains-fault margin it
does not provide.

### Antialiasing - corrected

> The first issue asserted *"Antialiasing is not this network's job"*, citing §9.3.1.3.3.
> That is contradicted by **§9.3.2.1.1** (verifier **IV-12**): *"The input R-C antialiasing
> filters in the system should be chosen such that any interference in frequencies around
> multiples of fMOD are attenuated sufficiently."* The input RC **does** have an
> antialiasing role, for interference folded down from around `f_MOD`.

`f_MOD = 1.024 MHz`. First-order attenuation at that frequency:

```
differential (corner 1557 Hz):   20·log₁₀(1 048 576 / 1557)  = 56.6 dB
common-mode  (corner 55.6 kHz):  20·log₁₀(1 048 576 / 55 632) = 25.5 dB
```

The differential path is well attenuated. **The common-mode path is only 24 dB down at
`f_MOD`**, adequate for a first-order network but worth stating rather than glossing.
Increasing `C_cm` would improve it and simultaneously worsen CMRR by tightening the
matching requirement, so 560 pF is held and the residual is recorded.

### Filter corners

```
differential:  f = 1/(2π · (R_P+R_N) · C_diff) = 1/(2π · 10.22 kΩ · 10 nF)  = 1557 Hz
common-mode :  f = 1/(2π · R · C_cm)           = 1/(2π · 5.11 kΩ · 560 pF)  = 55.6 kHz
```
`C_cm` is **17.9× smaller** than `C_diff`, inside §10.2: *"the capacitors should be
10 or 20 times smaller than the differential capacitor to ensure their effect of CMRR
is minimized."* Both C0G/NP0, X5R/X7R are ferroelectric and piezoelectric, and this
board is worn on a moving face.

Antialiasing is **not** this network's job: §9.3.1.3.3 states the on-chip decimation
filters *"also provide antialias filtering."* The RC is for RF/EMI rejection.

---

## 4. Bias (RLD) drive - patient-contact

| Net | Class | Connected pins | Note |
|---|---|---|---|
| `BIASOUT` | A | `U1.63`, `R17.1`, `C20.1`, `R18.1`, `JP2.1` | Amplifier output |
| `BIASINV` | A | `U1.61`, `R17.2`, `C20.2` | Inverting input; feedback node |
| `BIASIN` | A | `U1.62`, `JP2.2` | Loop closed through JP2 per §9.3.2.4.1 |
| `BIASREF` | A | `U1.60`, `TP4`, `C45.1` **(DNP)** | Unused when `BIASREF_INT = 1`; §10.1.1 permits float or AVSS. `C45`'s footprint is kept as an option |

> ### DNP convention, **fixed 2026-07-26**
>
> **DNP is a KiCad attribute, not a value-string decoration.**
>
> `C45` previously carried value **`100n_DNP`** with the symbol flagged **`(dnp no)`**. That
> is backwards: KiCad's own DNP mechanism was unused (**zero** `(dnp yes)` in the whole
> schematic), so the exported BOM read `"C45","100n_DNP","1"`, **telling an assembler to fit
> one capacitor whose part value is the string "100n\_DNP".** A PCBA house working from that
> BOM would have populated it.
>
> Now: **value `100n`, attribute `(dnp yes)`**, and the BOM export carries a **`DNP` column**
> grouped by `Value,${DNP}` so a DNP part can never merge into a fitted group:
>
> ```
> "C1-C5,C7,C8,C10,C12,C14,C18,C49,C55","100n","13",""      <- fitted
> "C45","100n","1","DNP"                                     <- not fitted
> ```
>
> **The BOM now distinguishes 121 parts to fit from 1 DNP**, where before it claimed 122 to
> fit. `kicad-cli sch export bom --exclude-dnp` produces a stuffing-only BOM if the assembler
> wants one.
>
> **Rule for anything added later:** put build attributes in the attribute (`dnp`,
> `exclude_from_bom`, `on_board`); keep the Value field for the part value. *(`C15`'s
> `100u_X5R` is not an exception, a dielectric is part of the part value, and specifying the
> wrong one there is a real ordering error. DNP is not a value.)*
>
> Fixed in the schematic and in the schematic generator, which hardcoded `(dnp no)` for every
> part and now threads a real `dnp=` flag.
| `BIAS_ELEC` | **PC** | `R18.2`, **`D5.ch1`**, `J3.1` | To mastoid electrode |

**Feedback network: `R17 = 1 MΩ`, `C20 = 1.5 nF`.** Three sources agree -
TI Figures 33/34/68, OpenHardwareExG (`R33`/`C33`), and ads1298-breakout (`R65`/`C59`).

> WARNING: **CONTESTED 2026-07-25, conflict C18, decision D1.** TI's own ADS1299EEG-FE EVM uses
> **392 kΩ ∥ 0.01 µF** here (SLAU443B Fig. 58, `R8` ∥ `C20` between pins 61 and 63), giving a
> **40.6 Hz** pole instead of 106.1 Hz. The three sources above are **not** as independent as
> "three" suggests, both community boards trace to the same datasheet figure; the EVM is a
> genuinely separate TI implementation.
>
> **DECIDED 2026-07-25 (D1): the BOM default is now `R17` = 392 kΩ, `C20` = 0.01 µF.**
> 1 MΩ ∥ 1.5 nF is retained as the documented alternate on the same 3-pad footprint, and
> **Step 8B** of `10_bringup_plan.md` decides between them by measurement. The arithmetic
> below is left as written for the 1 MΩ case, recompute for 392 kΩ before using it:
> pole **40.6 Hz**, and DC gain `392 kΩ · N / R_sum` (N = 16 → 19.0 at 330 kΩ, 28.5 at
> 220 kΩ), i.e. **the loop gain falls by 2.55×**, which is the conservative direction for
> stability and the reason the 220 kΩ worst case remains covered.

```
pole      f = 1/(2π · 1 MΩ · 1.5 nF) = 106.1 Hz
DC gain   |Vout/Vin| = Rf · N / 330 kΩ          (§10.2, Equation 11)
          N = 12 sensed inputs (6 channels × 2 sides) → 1 MΩ · 12 / 330 kΩ = 36.4
          N = 16 sensed inputs (8 channels × 2 sides) → 1 MΩ · 16 / 330 kΩ = 48.5
```

> **Conflict logged, and the evidence is 3-to-2 against the value I first adopted.**
> The first issue presented this as "§10.2/Eq. 11 says 330 kΩ; Figure 38 draws 220 kΩ",
> i.e. one-vs-one. The independent verifier searched exhaustively and found (**IV-8**):
>
> | Value | Where |
> |---|---|
> | **220 kΩ** | Figure 38 (p. 33), **Figure 72 (p. 66)**, **Figure 73 (p. 67)**, and the last two are *inside §10.2 itself* |
> | **330 kΩ** | one sentence of §10.2 (p. 68) + Equation 11 |
>
> So it is **three figures against one sentence and one equation**, with §10.2 internally
> contradicting itself. I adopted the value that appears once. That was not wrong, Eq. 11
> is the only stated *gain expression*, but presenting it as a 1-vs-1 conflict understated
> the case for 220 kΩ.
>
> **Design response: compensate for the worst case, which is 220 kΩ** (highest loop gain,
> hardest to stabilise): `1 MΩ × 16 / 220 kΩ = 72.7`. `R17`/`C20` sit on a 3-pad footprint
> so the pole can be retuned at bring-up. Both gain figures are carried forward; neither
> is silently dropped. **This is a question worth putting to TI**, it is their document
> that disagrees with itself.

`R18 = 5.11 kΩ` patient-protection resistor in series with the bias electrode, matching
the input-path series resistance. Neither ads1298-breakout nor Cyton fits one; TI's
Figure 37 explicitly shows a *"Patient Protection Resistor"* in this position.

---

## 5. SRB1 / SRB2 - referential-montage routing

| Net | Class | Connected pins | Note |
|---|---|---|---|
| `SRB1` | **PC** | `U1.17`, `R19.1` | Global reference bus. *(`R42` removed 2026-07-26 - never emitted, and SRB1 is in use: it goes to an electrode via `J4`.)* |
| `SRB1_ELEC` | **PC** | `R19.2`, **`D5.ch2`**, `J4.1` | 5.11 kΩ series |
| `SRB2` | **PC** | `U1.18`, `R20.1` | Per-channel reference. *(`R43` removed 2026-07-26 - same reason as `R42`.)* |
| `SRB2_ELEC` | **PC** | `R20.2`, **`D5.ch3`**, `J4.2` | 5.11 kΩ series |

> **Three separate TVS channels, not one.** The first issue wrote `D5.ch` on all three of
> `BIAS_ELEC`, `SRB1_ELEC` and `SRB2_ELEC`, which, read literally, as a netlist must be -
> **shorted the bias and both reference electrodes together.** Verifier **IV-7**. D5 is a
> quad array; each of the three nets takes its own channel and the fourth is spare.

> **The designer's swap report is refuted, do not "fix" it.** SRB1 = pin 17, SRB2 = pin
> 18, agreed by four independent sources: the ADS1299 datasheet §6 pin diagram; the
> OpenBCI Cyton DesignSpark library (`CGatePinArray` offset 77594 pairing gate-index 19→pad 17
> and 18→pad 18 against the name list `.RESV1.SRB2.SRB1.VCAP4`); OpenHardwareExG
> `ads1299.lib` (`X SRB1 17 …` / `X SRB2 18 …`); and the KiCad 10 stock symbol.
> Residual caveat: DesignSpark stores net-to-pad connectivity in binary object
> references, so the Cyton *wire* routing could not be decoded, only its symbol mapping.
> There is no evidence of a swap anywhere.

~~`R42`/`R43` are DNP 0 Ω pads implementing §10.1.1 *"Tie SRB1 and SRB2 directly to AVSS
or leave them floating if unused."*~~ **Struck 2026-07-26, they were never emitted, and the
clause does not apply: both SRB pins go to electrodes at `J4`, so neither is unused.** §10.1.1
also permits leaving them floating, which is moot here for the same reason.

---

## 6. Reference and VCAP network

| Net | Class | Connected pins | Value | Source |
|---|---|---|---|---|
| `VREFP` | A | `U1.24`, `C13.1`, `C14.1` | 10 µF + 0.1 µF to AVSS | §6 *"Connect a minimum 10-µF capacitor to VREFN"* |
| `VCAP1` | A | `U1.28`, `C15.1` | **100 µF X5R ceramic**, 10 V, 1210. Schematic value is `100u_X5R` | §6 + §11, and decision **D6-C15** |

> ### `C15` = **100 µF X5R ceramic**. Not tantalum, not C0G. · decided 2026-07-26
>
> **Designer decision. This reverses the earlier C0G/tantalum call**, which is why the
> reasoning is recorded rather than quietly replaced.
>
> **The dielectric is now specified in the schematic itself**, `C15`'s Value is `100u_X5R`,
> not `100u`, so it reaches the BOM and the assembler. `C15` is the only capacitor carrying
> its dielectric in the Value field, deliberately: it is the only one where the wrong choice
> is either dangerous (a reversed tantalum under a non-polarised symbol) or a measurable
> performance loss.
>
> **What this buys.** The polarity trap is gone. `Device:C` is a **non-polarised** symbol and
> now correctly describes a non-polarised part; nothing about anode orientation has to reach
> the footprint or the silkscreen, because there is no anode. TI's own EVM populates exactly
> this part (SLAU443B `C9`: *CAP CER 100UF 10V X5R 1210*), and **100 µF in C0G is not a real
> part**, so "C0G or tantalum" in practice only ever meant tantalum.
>
> **What it costs, stated honestly.** ADS1299 §11, verbatim: *"in systems where the board is
> subjected to high- or low-frequency vibration, install a nonferroelectric capacitor, such as
> a tantalum or class 1 capacitor (C0G or NPO). EIA class 2 and class 3 dielectrics such as
> (X7R, X5R, X8R, and so forth) are ferroelectric. The piezoelectric property of these
> capacitors can appear as electrical noise coming from the capacitor. **When using internal
> reference, noise on the VCAP1 node results in performance degradation.**"*
>
> **CONVEY does use the internal reference** (`CONFIG3 = 0xE0`, `PD_REFBUF = 1`), so that last
> sentence applies. The residual risk is that mechanical excitation of a face-worn board
> injects piezoelectric noise into VCAP1 **in the 20-500 Hz sEMG band**, and an artifact
> driven by jaw and laryngeal movement would be **correlated with the very activity being
> decoded**, which is the failure mode that matters for a movement-correlated sEMG front end.
>
> **This is settled by measurement, not by argument**, see `10_bringup_plan.md` **Step 2b**,
> which is a two-minute test. If it fails, the fix is a drop-in tantalum **plus a symbol
> change to `Device:C_Polarized`**; do not fit one without that change.
>
> ###  LAYOUT CONSTRAINT, mark `C15` polarity on the silkscreen anyway
>
> **1210 MLCC and 1210 tantalum share the same land pattern.** Draw the `C15` footprint with a
> **polarity marker in silkscreen, pad 1 = positive (`VCAP1`), pad 2 = `AVSS`**, even though
> the part fitted is a non-polarised ceramic and the symbol is `Device:C`.
>
> **Why, when the fitted part has no polarity.** It makes the Step 2b fallback a **drop-in
> rework instead of a respin**, and it means a tantalum can never be fitted blind by someone
> who did not read this file. Costs nothing now; cannot be retrofitted without a new board.
>
> **Why the design is confident in X5R regardless** (recorded so this is not re-litigated):
> VCAP1 feeds *"To ADC Reference Inputs"*, it is in the **reference** chain, so its noise is
> **multiplicative on VREF, not additive to a channel**. At VREF = 4.5 V and gain 12, a
> piezoelectric artifact reaching even **1 µV** on a 500 µV signal would need
> ΔVREF/VREF ≈ 2 × 10⁻³ ≈ **9 mV** on VCAP1, orders of magnitude beyond a plausible MLCC
> piezo EMF, which is itself loaded by this same 100 µF and the internal regulator's low
> output impedance. **First-principles estimate, not a measurement**, which is exactly why
> Step 2b still runs.

| Net | Class | Connected pins | Value | Source |
|---|---|---|---|---|
| `VCAP2` | A | `U1.30`, `C16.1` | 1 µF | §6 |
| `VCAP3` | A | `U1.55`, `C17.1`, `C18.1` | 1 µF ∥ 0.1 µF | §6 |
| `VCAP4` | A | `U1.26`, `C19.1` | 1 µF | §6 |

**~~C15 dielectric is not optional here.~~ Superseded 2026-07-26, kept as the record of the
argument, because it is the argument the decision overrode.** §11: *"in systems where the
board is subjected to high- or low-frequency vibration, install a nonferroelectric capacitor,
such as a tantalum or class 1 capacitor (C0G or NPO) … The piezoelectric property of these
capacitors can appear as electrical noise coming from the capacitor. When using internal
reference, noise on the VCAP1 node results in performance degradation."* The reasoning was:
*a device worn on a talking face is subjected to vibration by definition.*

**That reasoning is not withdrawn, it is deferred to measurement.** `C15` is now **X5R**
(designer decision, see the box above), which removes the polarity hazard and matches TI's
own EVM. The vibration concern is real and untested either way, so it is now a **bring-up
check (Step 2b)** rather than a component choice made on argument. Two outcomes:

- **Test clean** → X5R stands, and the §11 clause did not apply at this scale of movement.
- **Test shows movement-correlated noise on VCAP1** → fit a 100 µF tantalum **and change the
  symbol to `Device:C_Polarized`**, because `Device:C` carries no polarity to the silkscreen.

Both reference designs get this wrong and are **not** followed: ads1298-breakout fits
22 µF (not 100 µF) and ties VCAP3 straight to the 5 V rail with no capacitor at all;
OpenHardwareExG carries a 120-pt schematic note reading *"VCAP capacitor values do not
match datasheet. (But seem to work fine for us.)"*

---

## 7. Clock block - the IMU synchronisation mechanism

| Net | Class | Connected pins | Note |
|---|---|---|---|
| `CLK_OSC` | D | **`Y1.3`** (OUT), `R50.1` | Oscillator output |
| `CLK_2M048` | D | `R50.2`, `U1.37`, **`U5.10`** (CLK) | **2.048 MHz** master, via `R50 = 100 Ω` series. *(Net was named `CLK_2M097` - a leftover from the superseded 2.097152 MHz clock. Renamed 2026-07-25.)* |
| `CLK_32K` | D | **`U5.2`** (Q_F, ÷64), **`U7.11`** (ISO7762 ch E input) | Crosses the barrier to `U7.6` → `R52` → `U8.9` (IMU CLKIN). **`R52`/`C51` are mandatory** - see §9 edge rate |

> ### WARNING: **DEFECT FOUND AND FIXED 2026-07-25, the ÷64 tap was on the wrong pin**
>
> This row previously read `U5.7 (Q6, ÷64)`. **Pin 7 is `Q_B`, the ÷4 output.** Verified
> against TI **SCLS160E** Rev E (SN74HC4040), Figure 4-1, rendered at 450 dpi:
>
> | Pin | 9 | 7 | 6 | 5 | 3 | **2** | 4 |
> |---|---|---|---|---|---|---|---|
> | Output | Q_A | Q_B | Q_C | Q_D | Q_E | **Q_F** | Q_G |
> | Divisor | ÷2 | ÷4 | ÷8 | ÷16 | ÷32 | **÷64** | ÷128 |
> | From 2.048 MHz | 1.024 M | **512 k** | 256 k | 128 k | 64 k | **32.000 k** | 16 k |
>
> Taking the clock from pin 7 would have delivered **512 kHz** to the IMU's CLKIN, **16×
> too fast, and an order of magnitude outside the 31-50 kHz `F_RTC` window**. The IMU would
> not have locked, and the whole ADC/IMU synchronisation mechanism, the reason this divider
> exists, would have silently failed at bring-up.
>
> The pin numbers the design *did* get right from memory were `CLK = 10`, `VCC = 16`,
> `GND = 8`, all three confirmed. It was the output tap that was wrong, and the "Q6" label
> masked it: TI letters these outputs `Q_A`-`Q_L`, so there is no pin called "Q6" to check
> against. **Open item 5 is closed, and it was not a false alarm.**

> ### WARNING: **Second defect, `CLR` (pin 11) was not connected**
>
> `U5.11` appeared nowhere in this net list. On the SN74HC4040 `CLR` is **active-HIGH**: left
> floating it is undefined, and if it drifts high the counter is held cleared and never
> counts. **`U5.11` is now tied to `DGND`.** Added to the `DGND` net above.
| `CLKSEL` | D | `U1.52`, `R21.1`, **`U7.14`** (`OUTB`) | 10 kΩ to DGND ⇒ **CLKSEL = 0 = external clock**, and host-drivable across the barrier |

> ### `JP1` struck 2026-07-26, a second phantom, alongside `J6`
>
> This row previously listed **`JP1.2`**. **`JP1` does not exist** in `CONVEY.kicad_sch`, the
> exported netlist or the BOM, the same class of error as `J6`, found in the same sweep.
>
> **What the board actually does is better than the documented jumper**, which is why this is
> struck rather than added:
>
> ```
> CLKSEL   ← R21 10 kΩ to DGND   (defined LOW at power-up, before anything runs)
>          ← U7.14 OUTB          (host-drivable through the isolator, J1.11 → U7.3 INB)
> ```
>
> A jumper would be **redundant against a host-driven line**, and the §11.1 requirement, a
> defined level at power-up before firmware runs, is already met **twice over**: by `R21`,
> and by the **F-suffix isolator defaulting its outputs LOW on power loss**. That silicon
> behaviour was a stated reason for choosing the `F` variant.
>
> Likely history: `JP1.1` appears in the §11 audit's list of eleven dangling pins that were
> *"placed, or deleted if they had no function"* (verifier IV-9). **`JP1` was deleted; the
> surrounding prose was never updated.**
| `PWR_GOOD` | D | **`U10.1`** (RESET, open-drain), **`Y1.1`** (tri-state/OE), `R51.1` | Gates the oscillator until DVDD is stable. **`R51` is now a pull-UP** - see the note below |

### 7a. Power-up state - required by §11.1, absent from the first issue

> **Verifier finding IV-4, and it is a real design gap.** §11.1 (p. 70): *"Before device
> power up, all digital and analog inputs must be low. At the time of power up, keep all
> of these signals low until the power supplies have stabilized"* and *"Allow time for the
> supply voltages to reach their final value, and then begin supplying the master clock
> signal to the CLK pin."* In the first issue, U1 pins 34-40 were driven **only** by
> isolator outputs of unspecified default state with no pull-downs, and `Y1` ran the
> instant DVDD came up. Neither clause was satisfied.

| Ref | Value | Function |
|---|---|---|
| **R44-R49** | 10 kΩ ×6 to `DGND` | Pull-downs on the ISO side of `SPI_DIN_ISO`, `nPWDN_ISO`, `nRESET_ISO`, `START_ISO`, `nCS_ISO`, `SPI_SCLK_ISO` - guarantees all digital inputs are **low** through power-up regardless of isolator default state |
| **U10** | **TPS3808G33DBV** - fixed 3.3 V threshold, SOT-23-6 | Asserts `PWR_GOOD` only after `DVDD_3V3` is stable. Pins: `RESET` 1, `GND` 2, `MR` 3, `CT` 4, `SENSE` 5, `VDD` 6 (SBVS050M Rev M) |
| **Y1.1** | tri-state input, driven by `PWR_GOOD` | **CLK is not supplied until the supplies have settled**, per §11.1. ASEM: logic `1` or open = output active; logic `0` = Hi-Z |
| **R51** | **100 kΩ `PWR_GOOD` → `DVDD_3V3` (PULL-UP)** | **CHANGED 2026-07-25.** Was a 100 kΩ pull-down to `DGND`, which is wrong for the selected part |
| **C54** | 100 pF, `U10.4` (`CT`) → `DGND` | Sets the reset delay: **1.25 s typ, 0.75 s min** (SBVS050M electrical table) |
| **C55** | 0.1 µF, `U10.6` (`VDD`) → `DGND` | Supervisor decoupling, per the datasheet's pin note |
| **C56** | 0.01 µF, `Y1.4` → `DGND` | Oscillator bypass - Abracon specifies this **between pins 2 and 4** |

> ### WARNING: **`R51` polarity was wrong for an open-drain supervisor, corrected**
>
> TPS3808's `RESET` is an **open-drain output** requiring a pull-up of 10 kΩ-1 MΩ. The
> original `R51` was a 100 kΩ **pull-down to `DGND`**, which would have fought the pull-up
> and held `PWR_GOOD` low permanently, **the oscillator would never have been enabled.**
>
> Correct behaviour with a pull-up: during start-up `RESET` is actively driven **low**, so
> `PWR_GOOD` is low and `Y1` is in Hi-Z, the §11.1 requirement is still met, and met more
> robustly than by a passive pull-down. After the delay expires `RESET` releases and `R51`
> pulls `PWR_GOOD` high, enabling the oscillator.
>
> **Delay budget.** `C54` = 100 pF gives **1.25 s typ / 0.75 s min**, comfortably over the
> ≥ 200 ms the design requires for `VCAP1` (100 µF) to charge past 1.1 V. Tying `CT` to
> `VDD` instead would give 300 ms typ but only **180 ms min**, below the 200 ms target, so
> the capacitor is the deliberate choice. The cost is ~1 s of start-up delay, which is
> irrelevant for a research harness.
>
> `MR` (pin 3) is tied to `DVDD_3V3` (it has an internal 90 kΩ pull-up, but tying it is
> explicit); `SENSE` (pin 5) monitors `DVDD_3V3` directly, no divider needed on the fixed
> 3.3 V variant.

The ≥200 ms supervisor delay also covers the `V(VCAP1) > 1.1 V` precondition, which with a
100 µF VCAP1 dominates `t_POR` (= 2¹⁸ `t_CLK` = 128.0 ms at 2.048 MHz).

> Note the `nPWDN_ISO` / `nRESET_ISO` pull-downs hold the device **in** power-down and
> reset at start-up, which is the wanted state. Firmware releases them after the
> supervisor deasserts.

### 7b. CLK contention on the internal-oscillator strap

> **Verifier finding IV-16.** §9.3.2.2 Table 6: with `CLKSEL = 1` and `CONFIG1.CLK_EN = 1`,
> the CLK pin status is *"Output: internal clock oscillator"*. With `Y1` hard-wired to pin
> 37, that strap would have the ADS1299 driving into the oscillator's output.

Two mitigations, both applied:
1. **`R50 = 100 Ω`** in series between `Y1` and pin 37 limits contention current to
   ≈33 mA worst case rather than a hard short.
2. ~~**`JP1` is documented as a bring-up/debug strap only.**~~ **Updated 2026-07-26, `JP1`
   does not exist; the mitigation is stronger without it.** CONVEY's operating configuration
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

> **This reverses an interim decision, and the reason is worth recording.** An earlier
> issue of this document specified **2.097152 MHz** so that ÷64 would give exactly
> 32.768 kHz, because **version 1.2** of the IMU datasheet states the FIFO timestamp scaling
> as a *fixed* `32.768/30`. **version 1.6 §12.7 replaces that with `32.768 / RTC Frequency`** -
> parameterised, and works its example at **32 kHz**. The constant that motivated the
> change does not exist in current silicon documentation. Reverting fixes verifier finding
> **IV-15** (off the characterization point), removes an oscillator sourcing risk
> (2.048 MHz is a common part; 2.097152 MHz is not), and puts the ADS1299 exactly on the
> tabulated 4000 SPS noise row with no √f scaling.

**Firmware note.** version 1.6 §12.7 also documents `TMST_RES`. With `TMST_RES = 1` the
timestamp resolution becomes one RTC clock period, so at ODR 1 kHz the FIFO value is
**exactly 32** and `1/32 kHz × 32 = 1000 µs`, **no fractional scaling in firmware at
all.** Prefer this mode.

`R21` implements the datasheet's own instruction for two-state mode pins: §6 footnote (1)
*"Set the two-state mode setting pins high to DVDD or low to DGND through 10-kΩ
resistors."* ~~JP1 allows strapping to DVDD for internal-oscillator mode.~~ **`JP1` does not
exist (struck 2026-07-26).** `R21` alone implements the footnote; the host can drive the pin
high through `U7.14` if internal-oscillator mode is ever wanted.

> **Defect not inherited from OpenHardwareExG:** that design leaves CLKSEL with *no* pull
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

> ### `J6` struck 2026-07-26, it was specified here but **never existed on the board**
>
> This table previously listed `J6.1`-`J6.4` on these four nets, and `04_schematic_spec.md`
> named `J6` as the mode-select header. **`J6` appears nowhere in `CONVEY.kicad_sch`, the
> exported netlist or the BOM**, the shipped design has only `J1`-`J5`. The exported netlist
> confirms each GPIO net carries exactly two nodes: the ADS1299 pin and its pull-down.
>
> **Struck from the documents rather than added to the board**, on the designer's decision.
> CONVEY is a single-purpose sEMG harness with electrodes at fixed facial sites; a
> mode-select jumper has no use here, the 58 × 38 mm board is tight, and the design's own
> hardware-vs-firmware analysis (`04_schematic_spec.md`) already concludes that mode
> selection is a **register write, not a jumper**.
>
> **This makes the design *more* datasheet-conformant, not less**, see the note below.

> **Citation corrected (verifier IV-11 and IV-14).** The first issue attributed the GPIO
> termination sentence to **§10.1.1**. It is not there, §10.1.1 covers analog inputs, the
> bias amplifier, BIASREF, SRB1/SRB2, unused digital inputs, DRDY and DAISY_IN, and does
> **not** mention GPIO. The sentence is from the **§6 Pin Functions table**, GPIO1-4 rows.
> The first issue also quoted *"10-kΩ"* where the datasheet reads **"≥10-kΩ"**.

Correct citations:
- **§6 Pin Functions** (GPIO1-4 rows): *"General-purpose input/output pin n. Connect to
  DGND with a ≥10-kΩ resistor if unused."*
- **§9.3.2.3**: *"If configured as inputs, these pins must be driven (do not float). The
  GPIO pins are set as inputs after power-on or after a reset."* and *"The pins should be
  shorted to DGND if not used."*

**Updated 2026-07-26, after `J6` was struck.** The datasheet conditions the pull-downs on
*"if unused"*, and with `J6` gone, **GPIO1-4 are unambiguously unused.** Both citations now
apply directly and unconditionally:

- §6 makes the ≥10 kΩ pull-down the plain datasheet case for an unused GPIO.
- §9.3.2.3 independently requires it regardless, because **the default state after every
  reset is *input*** and an input must be driven, not floated.

`R22`-`R25` are therefore **mandatory on two independent grounds**, with no conditional
attached. *(The earlier wording said `J6` "makes these pins potentially used", which softened
the first issue's blanket "mandatory, not optional" claim. With `J6` struck, that softening no
longer applies, the first issue's stronger reading turns out to be the correct one here, and
nothing about the fitted hardware changes.)*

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
| Clock select | `CLKSEL_HOST` | `CLKSEL_H` | HOST → ISO - **the only way to raise `CLKSEL`.** `R21` holds it low by default *(was "optional; JP1 straps by default" - `JP1` does not exist, struck 2026-07-26)* |
| SPI data out | `SPI_DOUT_ISO` | `SPI_MISO` | ISO → HOST - **must NOT be shared with the IMU, see below** |
| Data ready | `nDRDY_ISO` | `nDRDY` | ISO → HOST |
| **32.000 kHz clock** | `CLK_32K` | `CLK_32K_H` | **ISO → HOST** |

**Requirement: ≥7 forward + ≥3 reverse channels, 3.3 V both sides, reinforced rating.**

**SELECTED 2026-07-25: `U6` = ISO7761F-DW (5F/1R), `U7` = ISO7762F-DW (4F/2R) = 9F/3R**,
two spare forward channels. Reinforced per DIN EN IEC 60747-17, 5000 V_RMS in **DW**.
Pins below are read from TI **SLLSER1H** Rev H, Table 4-1 (`datasheets/`).

> WARNING: **DW, not DBQ.** The SSOP (DBQ-16) variant of the same die is rated **3000 V_RMS** and
> is not a drop-in substitute for a patient-connected barrier. Specify `ISO7761FDW` /
> `ISO7762FDW` explicitly in the BOM.
>
> WARNING: **F suffix is load-bearing.** Without it, outputs default **high** on power/signal loss.
> ADS1299 §11.1 requires all digital inputs low before power-up; the F variants deliver that
> in silicon (t_DO 0.3 µs max below V_CC = 1.7 V). `R44`-`R49` stay, they cover the window
> before the isolator's own supply is valid.

### `U6` - ISO7761F (5 forward, 1 reverse)

`VCC1` = 1 · `GND1` = 8 · `GND2` = 9 · `VCC2` = 16

| Ch | Host-side pin | Net (host) | ISO-side pin | Net (ISO) | Direction |
|---|---|---|---|---|---|
| A | **2** IN | `SPI_SCLK` | **15** OUT | `SPI_SCLK_ISO` | → |
| B | **3** IN | `SPI_MOSI` | **14** OUT | `SPI_DIN_ISO` | → |
| C | **4** IN | `nCS` | **13** OUT | `nCS_ISO` | → |
| D | **5** IN | `nRESET` | **12** OUT | `nRESET_ISO` | → |
| E | **6** IN | `nPWDN` | **11** OUT | `nPWDN_ISO` | → |
| F | **7** OUT | `nDRDY` | **10** IN | `nDRDY_ISO` | ← |

### `U7` - ISO7762F (4 forward, 2 reverse)

`VCC1` = 1 · `GND1` = 8 · `GND2` = 9 · `VCC2` = 16

| Ch | Host-side pin | Net (host) | ISO-side pin | Net (ISO) | Direction |
|---|---|---|---|---|---|
| A | **2** IN | `START` | **15** OUT | `START_ISO` | → |
| B | **3** IN | `CLKSEL_H` | **14** OUT | `CLKSEL_HOST` | → |
| C | **4** IN | **tie to `GND_HOST`** | **13** OUT | *(spare, leave open)* | → |
| D | **5** IN | **tie to `GND_HOST`** | **12** OUT | *(spare, leave open)* | → |
| E | **6** OUT | `CLK_32K_H` → `R52` | **11** IN | `CLK_32K` | ← |
| F | **7** OUT | `SPI_MISO` | **10** IN | `SPI_DOUT_ISO` | ← |

> **Spare inputs must be tied, not floated**, `U7.4` and `U7.5` to `GND_HOST`. Their
> outputs (13, 12) are left open.
>
> **`CLK_32K` is on channel E and `SPI_DOUT` on F, adjacent.** Channel-to-channel skew is
> 4.4 ns and the SPI is not sampled on the 32 kHz edge, so this is acceptable, but if
> layout allows, keeping a ground trace between the two output tracks costs nothing.

**Propagation-delay budget for the clock channel.** The 32.000 kHz CLKIN crosses one
isolator channel. Isolator propagation delay is a *fixed* offset, not jitter, so it
shifts the IMU sampling phase by a constant that calibrates out. **Now checked against the
selected part rather than bounded:** t_PD max **18.5 ns** at 3.3 V against the
**31.25 µs** CLKIN period = **0.059 % of one cycle**. Pulse-width distortion, the number
that actually matters, is **5.9 ns max** → duty shifts 50 % → 50.019 %.

> **Corrected 2026-07-25.** This paragraph previously computed against a **30.5 µs** period,
> which is 1/32.768 kHz, left over from the superseded 32.768 kHz clock plan. The design
> runs 2.048 MHz ÷ 64 = **32.000 kHz → 31.25 µs**. The conclusion was unaffected.

### WARNING: Edge rate - `R52`/`C51` are mandatory, not optional

ISO776x output rise/fall at 3.3 V is **1 ns typ, 3 ns max**. ICM-42688-P version 1.6 **§3.7**
specifies `tRiseRTC` **minimum 5 ns**. The isolator drives the IMU's CLKIN **1.7-5× faster
than its specified floor**, so the edge must be slowed at the IMU end:

```
U7.6 ──[ R52 1 kΩ ]──┬── U8.9  (IMU CLKIN)
                     │
                   [ C51 22 pF ]
                     │
                   GND_HOST
```

τ = 22 ns → 10-90 % rise ≈ **48 ns**, an order of magnitude inside the 5-500 ns window at
both ends. Duty-cycle error 0.31 %, so `tHIGHRTC` stays at ~15.6 µs against a 1 µs minimum.
**Place `R52`/`C51` at the IMU, not at the isolator.** Full derivation:
`11_part_selection.md` §6.

---

## 9B. Isolated LDOs `U3`, `U4` - TPS7A4901-DGN

Pins read from TI **SBVS121E** Rev E (`datasheets/`). 8-pin HVSSOP PowerPAD:

`OUT` = 1 · `FB` = 2 · `NC` = 3 · `GND` = 4 · `EN` = 5 · `NR/SS` = 6 · **`DNC` = 7** · `IN` = 8

> WARNING: **Pin 7 is DNC and TI means it literally:** *"Do not connect. Do not route this pin to
> any electrical net, not even GND or IN."* This is **not** the same as pin 3 (`NC`), which
> may be left open **or** tied to GND. A layout that grounds pin 7 out of habit is a defect.
> **PowerPAD** solders to the plane for thermal.

### The part is adjustable - a feedback divider is required

**This was missing from the design.** `U3`/`U4` were specified functionally, so no feedback
network existed in the BOM. TPS7A4901 has no fixed-voltage option; without the divider the
output is undefined. Added here.

TI's Equation 5: `R1 = R2 × (VOUT / VFB(nom) − 1)`, **VFB(nom) = 1.185 V**.
TI's Equation 4 constrains the lower resistor: `VREF(max) / R2 > 5 µA` → **R2 < 242.4 kΩ**.
`R2 = 100 kΩ` is TI's own worked-example value and is used for both rails.

| LDO | Rail | R1 (OUT→FB) | R2 (FB→GND) | V_OUT achieved | Error |
|---|---|---|---|---|---|
| `U3` | `AVDD_5V` | **`R53` = 324 kΩ 1 %** | **`R54` = 100 kΩ 1 %** | **5.024 V** | +0.49 % |
| `U4` | `DVDD_3V3` | **`R55` = 178 kΩ 1 %** | **`R56` = 100 kΩ 1 %** | **3.294 V** | −0.17 % |

Both inside spec: AVDD §7.3 range is 4.75-5.25 V; DVDD range is 1.8-3.6 V. Divider current
is 11.85 µA, comfortably above the 5 µA stability floor.

| Net | Connected pins | Note |
|---|---|---|
| `AVDD_5V` | `U3.1`, `R53.1` | plus the rail connections in §1 |
| `U3_FB` | `U3.2`, `R53.2`, `R54.1` | keep this node small - high impedance |
| `AVSS` | `U3.4`, `R54.2`, `C52.2` | |
| `U3_NRSS` | `U3.6`, `C52.1` | **`C52` = 10 nF** |
| `V_ISO_IN` | `U3.8`, `U3.5` (`EN` tied to `IN`) | `EN` may tie to `IN` if unused, per Table 4-1 |
| `DVDD_3V3` | `U4.1`, `R55.1` | plus §1 |
| `U4_FB` | `U4.2`, `R55.2`, `R56.1` | |
| `AVSS` | `U4.4`, `R56.2`, `C53.2` | |
| `U4_NRSS` | `U4.6`, `C53.1` | **`C53` = 10 nF** |
| `V_ISO_IN` | `U4.8`, `U4.5` | |
| - | `U3.3`, `U4.3` (`NC`) | open or GND |
| - | **`U3.7`, `U4.7` (`DNC`)** | **no net, no copper** |

> **`C52`/`C53` = 10 nF is what buys the 15.4 µV_RMS noise figure**, the NR/SS capacitor
> bypasses the internal band-gap. Fit it on **both** LDOs, the digital one included: DVDD
> noise reaches the analog domain through the ADC's own supply rejection. It also sets
> soft-start, t_SS = 1.4 × C_NR/SS = **14 ms**, which sits comfortably inside the ≥ 200 ms
> `U10` supervisor window that gates `Y1`, no interaction.

### Consequence for D4 - the DC-DC output voltage now has a hard floor

TI's rule: `VIN − VOUT − VDO(max) ≥ 1 V` for optimal performance, with VDO(max) = 600 mV at
150 mA. For `AVDD_5V`:

```
VIN ≥ 5.0 + 0.6 + 1.0 = 6.6 V     ← the isolated rail must clear this
```

**So `V_ISO_IN` ≥ 6.6 V, and the 9 V target in `11_part_selection.md` §5 is correct with
2.4 V to spare.** A 5 V→5 V isolated module is inadequate here; it is
unworkable.

---

## 10. Host-side blocks - functional specification

| Block | Nets | Note |
|---|---|---|
| MCU header `J1` | `SPI_SCLK`, `SPI_MOSI`, `SPI_MISO`, `nCS`, `nDRDY`, `nRESET`, `nPWDN`, `START`, `V3V3_HOST`, `GND_HOST` | 2.54 mm, MCU-agnostic. **Not wired to any specific dev-board footprint.** 3.3 V logic confirmed from §7.3: DVDD range **1.8-3.6 V**, so 3.3 V sits inside it. |
| IMU `U8` | `SPI_*` (own `nCS_IMU`), `IMU_INT1`, **`CLK_32K_H`**, `V3V3_HOST` | ICM-42688-P. Shares the host SPI bus with its own chip select. Placed **host-side** so its switching activity is outside the microvolt analog domain and its traffic never crosses the barrier. **Pin map below.** *(Net was written `CLK_32K768_H` - a leftover from the superseded 32.768 kHz plan. Corrected 2026-07-25.)* |

### `U8` - ICM-42688-P, LGA-14

Pins read from TDK **DS-000347 version 1.6 §4.1**, Table 10 (`datasheets/`).
VDD and VDDIO ranges are both **1.71-3.6 V** (§ *Features*), so 3.3 V is valid on both.

| Pin | Name | Net | Note |
|---|---|---|---|
| 1 | `AP_SDO / AP_AD0` | **`SPI_MISO_IMU`** | 4-wire SPI data out. **Its own net - see the bus-contention defect below** |
| 2 | `RESV` | open **or** `GND_HOST` | *"No Connect or Connect to GND"* |
| 3 | `RESV` | open **or** `GND_HOST` | as above |
| 4 | `INT1 / INT` | `IMU_INT1` | push-pull or open drain |
| 5 | `VDDIO` | `V3V3_HOST` | |
| 6 | `GND` | `GND_HOST` | **the only true ground pin** |
| **7** | `RESV` | **`GND_HOST` - mandatory** | §4.1 says *"Connect to GND"*, **not** the optional wording used for 2/3/10/11 |
| 8 | `VDD` | `V3V3_HOST` | |
| **9** | `INT2 / FSYNC / CLKIN` | **`CLK_32K_H` via `R52`** | see the edge-rate note in §9 |
| 10 | `RESV` | open **or** `GND_HOST` | |
| 11 | `RESV` | open **or** `GND_HOST` | |
| 12 | `AP_CS` | `nCS_IMU` | dedicated chip select |
| 13 | `AP_SCL / AP_SCLK` | `SPI_SCLK` | |
| 14 | `AP_SDA / AP_SDIO / AP_SDI` | `SPI_MOSI` | 4-wire SPI data in |

> **The design assumed two grounds; the part has one.** `U8.‹gnd›` and `U8.‹gnd-io›` in §1
> were placeholders for separate GND and IO-ground pins. The ICM-42688-P has a **single**
> `GND` (pin 6). Pin 7 is a reserved pin that TI/InvenSense require be tied to GND, so both
> placeholders resolve onto `GND_HOST`, but for different reasons, and pin 7 is not an
> optional tie.
>
> **Pin 9 is multiplexed.** Using it as `CLKIN` consumes `INT2` and `FSYNC`. The design uses
> `INT1` (pin 4) for the data-ready interrupt, so nothing is lost, but a later request for
> a second interrupt or frame-sync input has nowhere to go.

> ### WARNING: **DEFECT FOUND BY ERC 2026-07-25, the IMU could not share the MISO line**
>
> The design placed `U8.1` (`AP_SDO`) and `U7.7` (ISO7762 channel F output) on the **same
> `SPI_MISO` net**, on the stated basis that the IMU *"shares the host SPI bus with its own
> chip select."* **KiCad ERC flagged it: `Pins of type Output and Output are connected`.**
>
> **The reasoning was sound for a normal SPI slave and wrong for this one.** Bus sharing
> works because a de-selected slave tri-states its MISO. The ADS1299 does exactly that. But
> its `DOUT` reaches the host *through the isolator*, and **ISO776x has no output enable** -
> confirmed from its pin table, which carries only `INx`, `OUTx`, `VCC1/2` and `GND1/2`.
> Its output is push-pull and **always driving**. So whenever the host selected the IMU, the
> isolator would have been fighting the IMU's `AP_SDO` driver: two push-pull outputs shorted
> together, corrupting every IMU transaction and stressing both parts.
>
> **Fix applied:** the IMU gets its own return line, **`SPI_MISO_IMU`**, on `J1.14`. Zero
> extra components, the host header simply carries one more pin. `SPI_MISO` now has exactly
> two endpoints (`U7.7` → `J1.5`) and `SPI_MISO_IMU` two (`U8.1` → `J1.14`).
>
> **the host software consequence:** the host cannot read both devices on one SPI peripheral's MISO.
> Either use two SPI peripherals, or mux in firmware. Recorded here because
> `08_stage2_contract.md` describes a shared bus.
>
> **Second, related defect, `SPI_DOUT_ISO` floated.** `R44`-`R49` pull down the six
> *forward* isolator inputs, but nothing held `SPI_DOUT_ISO`, the isolator input fed by the
> ADS1299's `DOUT`. When the ADS1299 is de-selected that pin goes Hi-Z and the isolator
> input floats, undefined logic, and a CMOS input at mid-rail draws crossbar current.
> **`R57` = 10 kΩ to `DGND`** added.
| Power `U9`, `J5` | `V_IN`, `V3V3_HOST`, `GND_HOST` | Accepts AC-DC adaptor **or** battery - the barrier is what makes that safe. |

---

## 11. Check 6J - net sanity (performed by hand; ERC does not apply under a partial netlist)

**Issue 1 of this document reported PASS on four of these six checks and was wrong on
three of them.** An independent verifier, given only the datasheet and this table and none
of my reasoning, found the errors. Results below are post-correction; the full record is in
`06_verification.md`.

| Check | Issue 1 | **Issue 2 (now)** |
|---|---|---|
| Every net has ≥2 endpoints | claimed PASS | **PASS.** Issue 1 had **eleven** zero- or single-endpoint items: `NB1` (prose only), `JP3`, `TP1/2/3/5/6`, `Y1.gnd`, `D6.K`, `JP1.1`, `U6/U7.vdd2`, `R42.2`, `R43.2`, `C45.2`. All now placed, or deleted if they had no function. `BIASREF` remains a deliberate single electrical endpoint (§10.1.1 permits floating). **Which was which - clarified 2026-07-26, because the ambiguity is what produced two phantoms.** **PLACED:** `NB1`, `Y1.gnd`, `D6.K`, `U6/U7.vdd2`, `C45` (as `100n_DNP`). **DELETED:** `JP3`, `TP1/2/3/5/6`, **`JP1`**, **`R42`/`R43`**. The deletions were correct, but this document went on citing `JP1`, `R42` and `R43` for another day - see the `CLKSEL` and `SRB1`/`SRB2` rows. `J6` was never emitted at all and is struck separately. |
| **KiCad ERC** | not previously runnable | **PASS - 0 violations, 2026-07-25.** `kicad-cli 10.0.1`, `--severity-all`. Schematic emitted to `hardware/kicad/CONVEY.kicad_sch` from this table; netlist exported to `CONVEY.net` (**at that first emission: 120 net blocks, 126 symbols**. *Current, re-counted at the 2026-07-26 pre-layout audit: **121 net blocks = 93 real + 28 `unconnected-*`**, **134 symbols = 129 real components = 128 fitted + 1 DNP**. The growth is `F1`; the "126" was a symbol count, not a component count - see `12_late_verification.md` for the authoritative definitions.*). Every single-node net in the export is an intentional `no_connect`. **ERC found two real defects that this table's hand checks had missed** - the `SPI_MISO` output-vs-output contention and the floating `SPI_DOUT_ISO`; both fixed above. Two further ERC hits were artefacts of the first emission (`JP2`, `TP4`, `C45` omitted from the generator, not from the design). |
| No duplicate refdes | claimed PASS | **PASS - re-confirmed 2026-07-26 after the fuse addition.** Now **R1-R25, R44-R57, C1-C63**, U1-U10, plus Y1, D1-D6, **F1**, FB1, NB1, **J1-J5**, **JP2**, TP4. *(`C57`-`C63` added at the pre-layout audit - manufacturer-required host-side decoupling, see §5.)* `F1` is the only new designator since 2026-07-25 and collides with nothing (`FB1` is a distinct prefix). **Corrected 2026-07-26 - this line asserted three things that are not on the board.** It read *"J1-J6"* and *"JP1-JP2"*: **`J6` and `JP1` were specified in this document but never emitted** to the schematic, netlist or BOM. Both are now struck - the design has **five connectors and one jumper**. The resistor range also read "R1-R57" continuously, but **`R26`-`R43` do not exist either** (unused-input and SRB tie-off DNPs - CONVEY uses all 8 channels and both SRB pins, so they have no function). Verified by diffing every claimed refdes against the exported netlist. Added: `R52` (1 kΩ CLKIN edge), `R53`-`R56` (LDO feedback dividers), `C51` (22 pF CLKIN edge), `C52`/`C53` (10 nF LDO NR/SS), `C54` (100 pF supervisor delay), `C55` (0.1 µF supervisor decoupling), `C56` (0.01 µF oscillator bypass). **`R51` kept its number but changed function** - 100 kΩ pull-**up**, not pull-down. No overlap. |
| Every pin on exactly one net, or explicitly unconnected | claimed PASS for U1 | **PASS for U1 (64/64, verified twice - by me and cold by the verifier).** Still **NOT ESTABLISHED** for U2-U10: pin tables unread, by design (§0). |
| Net names used consistently | claimed PASS | **PASS - independently confirmed.** Every ISO-side digital net carries `_ISO`; no two nets differ only by case or separator. |
| **Power/ground nets terminate at a source** | claimed PASS | **Issue 1 FAILED this and reported PASS.** `AVDD_5V` listed no LDO output at all, while §1 put "U3/U4 out" on `DVDD_3V3` - the document contradicted itself. Worse, `U2`'s **isolated return was on no net**, so the entire patient-side ground had no path back to the DC-DC. Both fixed in §1. |
| Refdes collisions vs the prior document | PASS | **PASS.** The prior document's `R17`/`R18`-vs-`R13-R16` and `C36`-vs-`C37/C38` collisions are not reproduced. |
| **Power-up input state (§11.1)** | not checked | **Now checked and implemented** - see §7a. Issue 1 satisfied neither §11.1 clause. |

### Full-scale and LSB - added (verifier IV-19)

Issue 1 fixed gain-12 operation and cited the Table 3 noise figure without ever stating
the full-scale range or the LSB in this document. From §9.3.1.3.2 Equation 5, VREF = 4.5 V:

| Gain | Full scale | Span | LSB |
|---|---|---|---|
| **12** (sEMG default) | **±375 mV** | 750 mV | **44.703 nV** |
| 24 | ±187.5 mV | 375 mV | 22.352 nV |

Complete table for all seven gains is in `08_stage2_contract.md` §2.

---

## 12. What is not yet in this net list

*Updated 2026-07-25 after the pin-fill pass.*

1. ~~Pin numbers for U2, U3, U4, U5, U6, U7, U8, U9~~ → **CLOSED 2026-07-26. Nothing is
   outstanding.** `U3`, `U4`, `U6`, `U7`, `U8` were filled 2026-07-25; `U2`, `U5`, `U9`,
   `U10`, `Y1` were filled 2026-07-25/26 and then **re-verified against their own
   datasheets on 2026-07-26**, all five now held in `datasheets/`. Every pin was correct.
   See `12_late_verification.md`.
2. ~~`U5` (74HC4040) pin numbers are quoted from memory~~ → **CLOSED. Verified twice.**
   First against TI **SCLS160E** Rev E on 2026-07-25, which found the ÷64 tap on the wrong
   pin (`Q_B` pin 7 = ÷4 instead of `Q_F` pin 2 = ÷64) and `CLR` floating; both fixed in §7.
   Re-confirmed 2026-07-26 from Figure 4-1 rendered at 400 dpi, and cross-checked against
   the exported KiCad netlist (`U5` pin 2 → `CLK_32K`). **There is no from-memory pinout
   left in this document.**
3. ~~TVS array channel-to-pin mapping for D1-D5~~ → **done, §3.** Note the map is
   **DRL-package-specific**.
4. Electrode connector J2 pin order, ~~depends on the channel-map decision~~ **the map is
   decided (CONVEY-MAP-1.0)**, so J2's order can now be assigned; it has not been done here
   because it is a mechanical/harness question, not an electrical one.
5. ~~`Y1`'s pinout is inherited from TI's EVM convention and its own datasheet is not
   held~~ → **CLOSED 2026-07-26.** `Y1` = **ASEM1-2.048MHZ**; Abracon **ASEM** Rev P is in
   `datasheets/`. Its p. 4 pin table, rendered at 400 dpi, reads **1 = Standby, 2 = GND,
   3 = Output, 4 = Vdd**, the 4-pad convention was right, and it is now *read* rather than
   *inherited*. The datasheet also confirms `C56` (0.01 µF between pins 2 and 4) verbatim,
   and the tri-state polarity used at `Y1.1`. **`ASEM1` is not a series name: the `1` is the
   supply-voltage code for 3.3 V**, which closes checklist item 3 outright, see
   `12_late_verification.md`.

**Nothing on this list is open except item 4 (J2 pin order), which is a harness question.**
