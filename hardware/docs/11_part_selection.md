# CONVEY Isolation, Power and Protection Part Selection

> **Historical design document.** Written during the sEMG-first phase of the project, so it speaks of
> facial electrode sites as the use case. The acquisition chain it specifies is modality-agnostic -
> CONVEY records EEG, surface EMG or ECG by configuration and montage. Component counts, board
> dimensions and a few part values quoted here belong to that phase; the shipped design is described in
> `docs/TECH_REPORT.md` and `DESIGN_REVIEW.md`, and the KiCad files are the authority. Cross-references to
> documents not included in this repository point to internal working notes.

2026-07-25. Closes most of open item 4 in `07_confidence_and_conflicts.md` §3, the item
that has been the sole blocker on KiCad **Option 2**.

**Three of four part classes are now selected with pin numbers read from the manufacturer's
own datasheet**, which is what the block was waiting on. The fourth (isolated DC-DC) is
narrowed to a shortlist and a decision, and is the only remaining blocker.

Every datasheet cited here is now in `datasheets/` with a SHA-256 in
`downloads/provenance.md`. No pin number below was written from memory.

---

## Summary

| Block | Part | Status | Pins |
|---|---|---|---|
| Digital isolators `U6`, `U7` | **ISO7761F-DW + ISO7762F-DW** | **SELECTED** | Read - §2 |
| Electrode TVS `D1`-`D5` | **TPD4E1B06-DRL** | **SELECTED** | Read - §3 |
| Isolated LDOs `U3`, `U4` | **TPS7A4901-DGN ×2** | **SELECTED** | Read - §4 |
| Isolated DC-DC `U2` | shortlist of 3 | **OPEN - decision D4** | Not assignable until chosen |

**One new defect was found while doing this, see §6. It would have shipped.**

---

## 1. What has to cross the barrier

From `05_netlist_table.md`: **7 forward** (host → isolated) and **3 reverse**.

| Direction | Signals |
|---|---|
| **Forward ×7** | `SPI_SCLK`, `SPI_DIN`, `nCS`, `nRESET`, `nPWDN`, `START`, `CLKSEL` *(optional)* |
| **Reverse ×3** | `SPI_DOUT`, `nDRDY`, **`CLK_32K`** |

---

## 2. Digital isolators - ISO7761F + ISO7762F

**Source:** `datasheets/sllser1h-iso776x-rev-h.pdf`, TI **SLLSER1H**, ISO776x, Rev H.

### Why this pair

The ISO776x family is one die with four pin-out variants. Decoded from the Rev H pin table
(pins 1-8 = side 1, pins 9-16 = side 2):

| Device | Forward | Reverse |
|---|---|---|
| ISO7760 | 6 | 0 |
| **ISO7761** | **5** | **1** |
| **ISO7762** | **4** | **2** |
| ISO7763 | 3 | 3 |

**ISO7761 (5F/1R) + ISO7762 (4F/2R) = 9 forward + 3 reverse.** Covers 7F + 3R with two
forward channels spare and reverse exactly filled. This is the split the design predicted.

### Verified against requirements

| Requirement | Datasheet | Verdict |
|---|---|---|
| Reinforced | *"Reinforced insulation per DIN EN IEC 60747-17"*; up to 5000 V_RMS | PASS **use DW (SOIC-16) = 5000 V_RMS**; DBQ (SSOP-16) is 3000 V_RMS |
| 3.3 V both sides | §5.16 characterises V_CC1 = V_CC2 = 3.3 V ±10 % | PASS |
| Propagation delay | **6 / 12 / 18.5 ns** (min/typ/max) at 3.3 V | PASS 18.5 ns = **0.059 %** of the 31.25 µs CLKIN period |
| Pulse-width distortion | **0.5 ns typ, 5.9 ns max** | PASS duty shifts 50 % → 50.019 % worst case |
| Channel-to-channel skew | 4.4 ns | PASS |

### The F suffix is not optional

*"the default output is high for devices without suffix F and low for devices with suffix
F"*, with default-output delay t_DO = **0.2 µs typ / 0.3 µs max** after V_CC falls below
1.7 V.

ADS1299 §11.1 requires *"Before device power up, all digital and analog inputs must be
low."* **The F variants deliver that in silicon.** `R44`-`R49` (added on verifier IV-4)
stay, they cover the window before the isolator's own supply is valid, but the F suffix
removes the failure mode where a powered host drives a floating barrier high.

### Pin map - read from SLLSER1H Rev H, Table 4-1

Both parts, 16-pin: `VCC1` = 1, `GND1` = 8, `GND2` = 9, `VCC2` = 16.

| Channel | ISO7761 IN | ISO7761 OUT | ISO7762 IN | ISO7762 OUT |
|---|---|---|---|---|
| A | 2 | 15 | 2 | 15 |
| B | 3 | 14 | 3 | 14 |
| C | 4 | 13 | 4 | 13 |
| D | 5 | 12 | 5 | 12 |
| E | 6 | 11 | **11** | **6** |
| F | **10** | **7** | **10** | **7** |

Bold = reverse channel (input on side 2, output on side 1).

### Suggested assignment

| Part | Channel | Signal | Direction |
|---|---|---|---|
| `U6` ISO7761F | A-E | `SPI_SCLK`, `SPI_DIN`, `nCS`, `nRESET`, `nPWDN` | forward |
| `U6` ISO7761F | F | `nDRDY` | reverse |
| `U7` ISO7762F | A-D | `START`, `CLKSEL`, *(2 spare - tie inputs low)* | forward |
| `U7` ISO7762F | E, F | **`CLK_32K`**, `SPI_DOUT` | reverse |

> Put `CLK_32K` on `U7` channel E or F and **keep it away from `SPI_DOUT`'s neighbour
> position if layout allows**, a continuously toggling 32 kHz channel next to the SPI
> return path is the one crosstalk case worth pre-empting. Spare inputs must be tied, not
> floated.

---

## 3. Electrode TVS - TPD4E1B06

**Source:** `datasheets/slvsbq8e-tpd4e1b06-rev-e.pdf`, TI **SLVSBQ8E**, Rev E.

This is the part Cyton uses, and it is the right one for a different reason than Cyton's:
TI characterises it **at our exact operating point**.

| Parameter | Value | Why it matters here |
|---|---|---|
| Line capacitance | **0.7 pF typ, 0.95 pF max** - at *f* = 1 MHz, **V_BIAS = 2.5 V** | 2.5 V **is** our electrode common mode (mid-supply of unipolar 5 V). Not extrapolated. |
| Leakage | **0.5 nA max at V_IO = 2.5 V** | Across `R1`-`R16` = 5.11 kΩ this is **2.6 µV** of offset - negligible against a 10-500 µV signal |
| V_RWM | **±5.5 V** | Inputs swing 0-5 V about AVSS PASS |
| V_BR | 7 V min, 9.5 V max at 1 mA | Above the rail, so no conduction in normal operation |
| V_CLAMP | 10.9 V at 1 A; 14.5 V at 3 A | **This is the number that feeds the residual-overdrive question in C5/IV-6** |
| ESD | ±12 kV contact, ±15 kV air (IEC 61000-4-2) | Exceeds level 4 |

**The CMRR concern is answered.** The worry was that channel-capacitance *mismatch* across a
differential pair degrades CMRR. At 0.95 pF max the whole-channel capacitance is **0.17 %**
of the 560 pF common-mode capacitor it sits beside, so even a *worst-case total* mismatch,
one leg at 0.95 pF and the other at 0 pF, perturbs the pair by under a fifth of one percent
of a capacitance that is itself deliberately matched. The TVS is not the CMRR limit here;
the 560 pF C0G tolerance is.

**Residual overdrive, finally computable.** C5 recorded that residual overdrive at the ADC
pin *"cannot currently be evaluated"* because no TVS was chosen. It now can: a clamp at
**10.9 V** with AVDD = 5 V leaves **5.9 V** beyond the rail, and 5.9 V / 5.11 kΩ = **1.15 mA**
into the ADS1299's input clamp, inside the 10 mA absolute-maximum limit with 8.7× margin.
**This closes the evaluation IV-6 asked for.**

### Pin map - read from Figures 4-1/4-2 and Table 4-1

| Package | IO1 | IO2 | IO3 | IO4 | GND | NC |
|---|---|---|---|---|---|---|
| **DRL (SOT-6)** | 1 | 3 | 4 | 6 | **2** | 5 |
| DCK (SC70-6) | 1 | 2 | 4 | 5 | **3** | 6 |

> **The two packages have different pinouts.** The text layer of the datasheet interleaves
> the two figures and reads as if they were identical, they are not. Pins above were read
> from the rendered figures and cross-checked against Table 4-1. **Choose one package and
> put it in the BOM explicitly.** DRL (SOT-6) is recommended: larger, hand-solderable,
> ground on a corner pin.

**Quantity:** 16 electrode inputs + BIAS + SRB1 + SRB2 = 19 channels → **5 devices**
(`D1`-`D5`, 20 channels, one spare).

---

## 4. Isolated LDOs - TPS7A4901 ×2

**Source:** `datasheets/sbvs121e-tps7a49-rev-e.pdf`, TI **SBVS121E**, Rev E.

Same part OpenHardwareExG uses, now verified rather than inherited.

| Parameter | Value |
|---|---|
| Input range | **3 V to 36 V** |
| Output range | 1.194 V to 33 V, adjustable |
| Output current | **150 mA** |
| Dropout | **260 mV at 100 mA** |
| Noise | **15.4 µV_RMS** (10 Hz-100 kHz); 12.7 µV_RMS (20 Hz-20 kHz) |
| PSRR | 72 dB at 120 Hz; ≥ 52 dB, 10 Hz-400 kHz |
| Stability | ceramic **≥ 2.2 µF** in and out |

> WARNING: **A second-hand summary of this datasheet returned 2.5-6 V input, 1 A, SOT-23-6, all
> wrong.** The values above were read from the PDF directly. Recorded because it is a live
> example of exactly the failure the Tier 1 rule exists to prevent.

### Pin map - read from SBVS121E Rev E, Pin Functions

**DGN (8-pin HVSSOP PowerPAD)** or DRB (VSON-8):

| Pin | 1 | 2 | 3 | 4 | 5 | 6 | **7** | 8 |
|---|---|---|---|---|---|---|---|---|
| Name | OUT | FB | NC | GND | EN | NR/SS | **DNC** | IN |

> **Pin 7 is DNC, and TI means it literally:** *"Do not connect. Do not route this pin to any
> electrical net, not even GND or IN."* Not the same as pin 3 (NC), which may be left open
> **or** tied to GND. A layout that grounds pin 7 out of habit is a defect. PowerPAD solders
> to the plane for thermal.
>
> `NR/SS` (pin 6) is what buys the 15.4 µV_RMS figure, fit the noise-reduction capacitor on
> **both** LDOs, the digital one included.

---

## 5. Isolated DC-DC - OPEN, decision D4

Not selected. No datasheet was retrieved at the time, so **no pin numbers are assignable** -
and module pinouts differ between vendors even at the same footprint, so this cannot be
guessed.

### The constraint that drives the choice

AVDD must be **5.0 V**, and an LDO needs headroom. With 260 mV dropout at 100 mA, a 5 V→5 V
isolated module **cannot** feed a 5.0 V LDO. So the module must output **higher than 5 V** -
target **9 V**, giving 4 V of headroom on AVDD and 5.7 V on DVDD.

Load estimate: ADS1299 ~6 mA (AVDD, 8 ch) + ~2 mA DVDD + 74HC4040 + oscillator + supervisor
≈ **15-20 mA**, i.e. **~180 mW at 9 V**, comfortably inside 1 W.

### Shortlist

| Candidate | Notes |
|---|---|
| **Murata MEV1S0509SC** | 1 W, 5 V→9 V, 3 kV isolation, SIP |
| **MEAN WELL MDS01M-09** | 1 W, medical grade, 6 kVDC / 4.2 kVAC, SIP-7 |
| **RECOM REM3.5E / REM5E** | medical-grade family, industry-standard pinout |

### The trap to check before ordering

All three shortlisted families are **unregulated** modules. An unregulated converter's output
rises sharply at light load, often **1.3-1.5× nominal near no-load**. At ~20 mA drawn from a
111 mA-rated part we are at **~18 % load**, squarely in that region: a "9 V" module may
deliver **12-13 V**.

That is survivable, TPS7A4901 takes 36 V, but it must be deliberate, because it changes LDO
dissipation: at 13 V in, 5 V out, 10 mA, the AVDD LDO burns 80 mW in an HVSSOP.

**Recommendation:** prefer a **regulated** module, or confirm the light-load output curve from
the datasheet before committing. **Retrieve the datasheet and read the pins, do not infer
them from the SIP-7 footprint.**

---

## 6. NEW DEFECT - isolator edge rate violates the IMU CLKIN spec

Found while checking the isolator against the clock path. **This would have shipped.**

| Source | Parameter | Value |
|---|---|---|
| ISO776x SLLSER1H §5.16 (3.3 V) | Output rise time `tr`, fall time `tf` | **1 ns typ, 3 ns max** |
| ICM-42688-P version 1.6 **§3.7** | `tRiseRTC`, RTC clock rise time | **min 5 ns**, max 500 ns |

`CLK_32K` crosses the barrier **ISO → HOST** and lands directly on the IMU's CLKIN pin
(`U8` is on the host side). **The isolator's edge is 1.7-5× faster than the IMU's specified
minimum.** The 5 ns figure is a *minimum*, not a maximum, TI/InvenSense are specifying a
floor on edge rate, and driving it faster is out-of-spec operation.

Everything else on that path passes: `tHIGHRTC` needs ≥ 1 µs and gets 15.625 µs;
`F_RTC` needs 31-50 kHz and gets 32.000 kHz exactly.

### Fix - one R and one C

Slow the edge at the **IMU end** of the net:

```
U7.6 (ISO7762 OUTE) ──[ R52 1 kΩ ]──┬── U8.9  (IMU CLKIN)
                                    │
                                  [ C51 22 pF ]
                                    │
                                  GND_HOST
```

> **Designators: `R52` and `C51`.** The existing allocation is R1-R51, C1-C50, `R51` is
> already the 100 kΩ `PWR_GOOD` pulldown, so the next free numbers are R52 and C51.

```
τ = 1 kΩ × 22 pF = 22 ns
10-90 % rise ≈ 2.2τ ≈ 48 ns          → inside the 5-500 ns window, 10× off each end
duty-cycle error ≈ 48 ns / 15.625 µs = 0.3 %   → tHIGH stays ≫ 1 µs
```

Place `R51`/`C51` **at the IMU**, not at the isolator, the point is to control the edge the
IMU sees, and a series R at the source with a long trace after it does the opposite.

> **Also correct a stale figure.** `05_netlist_table.md` §"Propagation-delay budget" computes
> against a **30.5 µs** CLKIN period. That is 1/32.768 kHz, left over from the superseded
> 32.768 kHz plan. The design runs **32.000 kHz → 31.25 µs**. The conclusion does not change
> (the margin is enormous either way), but the number is wrong.

---

## 7. What this unblocks, and what it does not

**Unblocked, and DONE, same day.** `U3`, `U4`, `U6`, `U7`, `U8` and `D1`-`D5` are filled in
at pin level in `05_netlist_table.md`; the *"FUNCTIONAL ONLY"* note is superseded. `U8` (IMU)
went in too, its datasheet was already on disk.

**The transcription was not mechanical.** Four things it surfaced:

- **The LDO feedback divider did not exist.** TPS7A4901 is adjustable with no fixed-voltage
  option, so `U3`/`U4` had no defined output at all. Added `R53`/`R54` = 324 k/100 k →
  **5.024 V** and `R55`/`R56` = 178 k/100 k → **3.294 V** (TI Eq. 5, V_FB(nom) = 1.185 V;
  Eq. 4's 5 µA floor met at 11.85 µA). Plus `C52`/`C53` = 10 nF on `NR/SS`, the capacitor
  that buys the 15.4 µV_RMS figure. t_SS = 14 ms, inside `U10`'s ≥ 200 ms window.
- **`R51` was already the `PWR_GOOD` pulldown**, so the CLKIN edge resistor is **`R52`**.
  Allocation is now **R1-R56, C1-C53**.
- **The IMU has one ground, not two.** `U8.‹gnd›`/`U8.‹gnd-io›` assumed separate GND and
  IO-ground pins. The LGA-14 has a single `GND` (pin 6); pin 7 is `RESV` which DS-000347
  §4.1 requires be tied to GND, **mandatory**, unlike the optional wording on pins
  2/3/10/11. Both placeholders land on `GND_HOST`, for different reasons.
- **`V_ISO_IN` has a hard floor of 6.6 V**, well above the nominal 5 V, from TI's own headroom
  rule `VIN − VOUT − VDO(max) ≥ 1 V`. Confirms the 9 V target in §5 with 2.4 V spare.

Two stale 32.768 kHz leftovers were corrected in passing: the propagation-delay budget
computed against 30.5 µs (now **31.25 µs**), and the net named `CLK_32K768_H` (now
`CLK_32K_H`).

**Still blocking KiCad Option 2.** `U2`, the isolated DC-DC, decision **D4**, above. One
part, one datasheet, one decision.

**Unchanged.** The ADS1299 core, AFE, bias, reference and clock blocks. Nothing in this
document touches a verified analog value.

### Open items after this pass

| Was | Now |
|---|---|
| 4. Isolator / DC-DC / LDO / TVS selection | **¾ closed.** Only the DC-DC remains → **D4** |
| C5 residual overdrive *"cannot be evaluated"* | **Evaluated** - 1.15 mA, 8.7× margin (§3) |
| - | **NEW:** CLKIN edge rate → fix in §6 |
| - | **NEW:** D4, isolated DC-DC selection |
