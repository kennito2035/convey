# CONVEY Isolation, Power and Protection Part Selection

> **Design document.** It uses facial sEMG as its worked use case, so it speaks of facial
> electrode sites. The acquisition chain it specifies is modality-agnostic: CONVEY records EEG, surface EMG or ECG by configuration and montage. Part values below follow the
> current KiCad files. The design is described in `docs/TECH_REPORT.md` and
> `DESIGN_REVIEW.md`, and the KiCad files are the authority.

Selects the parts that cross or feed the isolation barrier, and the electrode
protection.

**All four part classes are selected with pin numbers read from the manufacturer's own
datasheet.**

Every datasheet cited here is listed with its SHA-256 in `DATASHEETS.md`. Every pin number
below is taken from the data sheet of the part.

---

## Summary

| Block | Part | Status | Pins |
|---|---|---|---|
| Digital isolators `U6`, `U7` | **ISO7761F-DW + ISO7762F-DW** | **SELECTED** | Read - §2 |
| Electrode TVS `D1`-`D5` | **TPD4E1B06-DRL** | **SELECTED** | Read - §3 |
| Isolated LDOs `U3`, `U4` | **TPS7A4901-DGN ×2** | **SELECTED** | Read - §4 |
| Isolated DC-DC `U2` | **RECOM REM1-0512S** | **SELECTED** | Read - §5 |
| Input protection `D6`, `U11` | **B5819W** Schottky + **TPS259631** eFuse | **SELECTED** | `05_netlist_table.md` §1, §1b |

**One interface constraint needs two extra parts: the isolator's clock edge is too fast for the IMU, see §6.**

---

## 1. What has to cross the barrier

From `05_netlist_table.md`: **7 forward** (host → isolated) and **3 reverse**.

| Direction | Signals |
|---|---|
| **Forward ×7** | `SPI_SCLK`, `SPI_DIN`, `nCS`, `nRESET`, `nPWDN`, `START`, `CLKSEL` *(optional)* |
| **Reverse ×3** | `SPI_DOUT`, `nDRDY`, **`CLK_32K`** |

---

## 2. Digital isolators - ISO7761F + ISO7762F

**Source:** TI **SLLSER1H**, ISO776x, Rev H (`DATASHEETS.md`).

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
forward channels spare and reverse exactly filled.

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
low."* **The F variants deliver that in silicon.** `R44`-`R49` (10 kΩ pull-downs on the
isolated side) cover the window before the isolator's own supply is valid, but the F suffix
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

### Assignment (as fitted, `05_netlist_table.md` §9)

| Part | Channel | Signal | Direction |
|---|---|---|---|
| `U6` ISO7761F | A-E | `SPI_SCLK`, `SPI_DIN`, `nCS`, `nRESET`, `nPWDN` | forward |
| `U6` ISO7761F | F | `nDRDY` | reverse |
| `U7` ISO7762F | A-D | `START`, `CLKSEL`, *(2 spare, inputs tied to `GND_HOST`)* | forward |
| `U7` ISO7762F | E, F | **`CLK_32K`**, `SPI_DOUT` | reverse |

> `CLK_32K` is on `U7` channel E and `SPI_DOUT` on F, adjacent: a continuously toggling
> 32 kHz channel next to the SPI return path is the one crosstalk case worth watching, and
> `05_netlist_table.md` §9 explains why it is acceptable here. Spare inputs are tied, not
> floated.

---

## 3. Electrode TVS - TPD4E1B06

**Source:** TI **SLVSBQ8E**, Rev E (`DATASHEETS.md`).

This is the part Cyton uses, and it is the right one for a different reason than Cyton's:
TI characterises it **at our exact operating point**.

| Parameter | Value | Why it matters here |
|---|---|---|
| Line capacitance | **0.7 pF typ, 0.95 pF max** - at *f* = 1 MHz, **V_BIAS = 2.5 V** | 2.5 V **is** our electrode common mode (mid-supply of unipolar 5 V). Not extrapolated. |
| Leakage | **0.5 nA max at V_IO = 2.5 V** | Across `R1`-`R16` = 5.11 kΩ this is **2.6 µV** of offset - negligible against a 10-500 µV signal |
| V_RWM | **±5.5 V** | Inputs swing 0-5 V about AVSS PASS |
| V_BR | 7 V min, 9.5 V max at 1 mA | Above the rail, so no conduction in normal operation |
| V_CLAMP | 10.9 V typ at 1 A; 14.5 V typ at 3 A (8/20 µs; no maximum given) | **This is the number that sets the residual overdrive (below)** |
| ESD | ±12 kV contact, ±15 kV air (IEC 61000-4-2) | Exceeds level 4 |

**The CMRR concern is answered.** The worry was that channel-capacitance *mismatch* across a
differential pair degrades CMRR. At 0.95 pF max the whole-channel capacitance is **0.20 %**
of the 470 pF common-mode capacitor it sits beside, so even a *worst-case total* mismatch,
one leg at 0.95 pF and the other at 0 pF, perturbs the pair by about a fifth of one percent
of a capacitance that is itself deliberately matched. The TVS is not the CMRR limit here;
the 470 pF C0G tolerance is.

**Residual overdrive at the ADC pin.** Using the **typical** clamp voltage at 1 A (the data
sheet gives no maximum), a clamp at **10.9 V** with AVDD = 5 V leaves **5.9 V** beyond the
rail, and 5.9 V / 5.11 kΩ = **1.15 mA** into the ADS1299's input clamp, inside the 10 mA
absolute-maximum limit with 8.7× margin (calculation, at the typical clamp voltage).

### Pin map - read from Figures 4-1/4-2 and Table 4-1

| Package | IO1 | IO2 | IO3 | IO4 | GND | NC |
|---|---|---|---|---|---|---|
| **DRL (SOT-6)** | 1 | 3 | 4 | 6 | **2** | 5 |
| DCK (SC70-6) | 1 | 2 | 4 | 5 | **3** | 6 |

> **The two packages have different pinouts.** The text layer of the datasheet interleaves
> the two figures and reads as if they were identical, they are not. Pins above were read
> from the rendered figures and cross-checked against Table 4-1. **The package must be named
> in the BOM explicitly.** The board uses **DRL** (SOT, 6 pins, 1.6 mm × 1.6 mm, the smaller
> of the two; DCK is 2 mm × 2.1 mm, SLVSBQ8E p. 1), footprint `SOT-563`. Its ground is
> **pin 2**, the middle pin of one row.

**Quantity:** 16 electrode inputs + BIAS + SRB1 + SRB2 = 19 channels → **5 devices**
(`D1`-`D5`, 20 channels, one spare).

---

## 4. Isolated LDOs - TPS7A4901 ×2

**Source:** TI **SBVS121E**, Rev E (`DATASHEETS.md`).

Same part OpenHardwareExG uses; the values below are read from the TI data sheet.

| Parameter | Value |
|---|---|
| Input range | **3 V to 36 V** |
| Output range | 1.194 V to 33 V, adjustable |
| Output current | **150 mA** |
| Dropout | **260 mV at 100 mA** |
| Noise | **15.4 µV_RMS** (10 Hz-100 kHz, V_OUT = V_REF, C_NR/SS = 10 nF); 12.7 µV_RMS (20 Hz-20 kHz); 21.15 µV_RMS at V_OUT = 5 V with C_NR/SS = C_FF = 10 nF |
| PSRR | 72 dB at 120 Hz; ≥ 52 dB, 10 Hz-400 kHz |
| Stability | ceramic **≥ 2.2 µF** in and out |

### Pin map - read from SBVS121E Rev E, Pin Functions

**DGN (8-pin HVSSOP PowerPAD)** or DRB (VSON-8):

| Pin | 1 | 2 | 3 | 4 | 5 | 6 | **7** | 8 |
|---|---|---|---|---|---|---|---|---|
| Name | OUT | FB | NC | GND | EN | NR/SS | **DNC** | IN |

> **Pin 7 is DNC, and TI means it literally:** *"Do not connect. Do not route this pin to any
> electrical net, not even GND or IN."* Not the same as pin 3 (NC), which may be left open
> **or** tied to GND. A layout that grounds pin 7 out of habit is wrong. PowerPAD solders
> to the plane for thermal.
>
> `NR/SS` (pin 6) is what buys the low-noise figures, fit the noise-reduction capacitor on
> **both** LDOs, the digital one included (`C52`/`C53`, 10 nF). The board also fits the
> feed-forward capacitor across the upper feedback resistor (`C69`/`C70`, 10 nF, SBVS121E
> §9.1.4), which lowers output noise and raises low-frequency PSRR; LDO stability with it
> fitted is confirmed only at bring-up. Input capacitors `C64`/`C65` are 22 µF 25 V 0805, so
> that more than the required 2.2 µF survives DC bias at the 11 to 12.5 V of `V_ISO_IN`.

---

## 5. Isolated DC-DC - RECOM REM1-0512S

**Source:** RECOM **REM1** series, 6/2024 (`DATASHEETS.md`). Module pinouts differ between
vendors even at the same footprint, so the pins were read from this data sheet: SIP-7 with
only pins **1** (`+Vin`), **2** (`−Vin`), **6** (`−Vout`) and **7** (`+Vout`) present.

| Parameter | Data-sheet value |
|---|---|
| Input / output | 5 V nominal in, 12 V out, unregulated, 1 W |
| Isolation | 5.2 kVDC for 1 minute, 4 kVAC; reinforced; **2 MOPP at 250 VAC working** |
| Creepage and clearance | ≥ 8 mm |
| Isolation capacitance | 25 pF typ |
| Load regulation (12 V output) | 5 % typ, 8 % max, 10-100 % load |

The board claims isolation **by component ratings only**: it is not certified and makes no
IEC 60601 claim.

### The constraint that drives the choice

AVDD must be **5.0 V**, and an LDO needs headroom. With 260 mV dropout at 100 mA, a 5 V→5 V
isolated module **cannot** feed a 5.0 V LDO. So the module must output **higher than 5 V**.
The 12 V REM1-0512S gives about 7 V of headroom on AVDD and 8.7 V on DVDD.

Load estimate on `V_ISO_IN` (typical figures; the LDOs pass their load current through):

```
ADS1299 AVDD, normal mode, bias off      7.14 mA   SBAS499C p. 11
ADS1299 DVDD at 3.3 V                    1.00 mA   SBAS499C p. 11
Y1 oscillator, no load                   7 mA      ASEM1 p. 1 (15 mA max)
U6, U7 isolated side (VCC2), each        2.5-5 mA  SLLSER1H §5.12 (DC and 1 Mbps rows)
STATUS LED D8, 330 Ω from DVDD           0.6-2 mA  estimate (V_F 3.1 V to 2.65 V)
pull-downs, dividers, U5, U10, LDO GND   < 2 mA    estimate
                                         ────────
total                                    about 21-29 mA  (estimate)
```

That is **about 0.3 W at 12.3 V** (estimate), 25 to 35 % of the module's 84 mA rating and
comfortably inside 1 W.

### Candidates considered

| Candidate | Notes |
|---|---|
| **Murata MEV1S0509SC** | 1 W, 5 V→9 V, 3 kV isolation, SIP |
| **MEAN WELL MDS01M-09** | 1 W, medical grade, 6 kVDC / 4.2 kVAC, SIP-7 |
| **RECOM REM3.5E / REM5E** | medical-grade family, industry-standard pinout |
| **RECOM REM1-0512S** | **fitted**; 1 W medical-grade family, reinforced, 2 MOPP |

### The light-load trap, checked

These are **unregulated** modules, and an unregulated converter's output rises at light load.
For the REM1-xx12S the data sheet's *Deviation vs. Load* curve shows about **+24 % at no load**,
falling to about +4 % by 10 % load. At the estimated 25 to 35 % load the curve reads about
+2.5 % to +3 % at 5 V in, so `V_ISO_IN` sits at **about 12.3 to 12.4 V at this board's load**
(read from the REM1 deviation-versus-load curve). With 4.65 V at the REM1 input (5 V less
about 0.35 V across `D6`, estimate) the line regulation of 1.2 % typ per 1 % of V_in (REM1
p. 3) gives about **11.3 V** (calculation). It rises toward +24 % (about 14.9 V) at no load,
before the load draws current.

That is survivable, TPS7A4901 takes 36 V, but it is deliberate: every capacitor on
`V_ISO_IN` is rated 25 V (`C48` 10 µF 1206, `C64`/`C65` 22 µF 0805), and LDO dissipation
rises with it: at 13 V in, 5 V out, 10 mA, the AVDD LDO burns 80 mW in an HVSSOP.

---

## 6. Isolator edge rate against the IMU CLKIN spec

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

```
τ = 1 kΩ × 22 pF = 22 ns
10-90 % rise ≈ 2.2τ ≈ 48 ns          → inside the 5-500 ns window, 10× off each end
duty-cycle error ≈ 48 ns / 15.625 µs = 0.3 %   → tHIGH stays ≫ 1 µs
```

Place `R52`/`C51` **at the IMU**, not at the isolator, the point is to control the edge the
IMU sees, and a series R at the source with a long trace after it does the opposite. On the
board `C51` is 1.1 mm from `U8.9`; `R52` is 7.5 mm from `U8.9` and 9.3 mm from `U7.6` (pad
centre to pad centre).

The CLKIN period is **31.25 µs** (32.000 kHz); `05_netlist_table.md` §9 computes the
propagation-delay budget against it.

---

## 7. Consequences for the net list

These parts set four things in `05_netlist_table.md`:

- **The LDO feedback dividers.** TPS7A4901 is adjustable with no fixed-voltage option, so
  each rail needs a divider: `R53`/`R54` = 324 k/100 k → **5.024 V** and `R55`/`R56` =
  178 k/100 k → **3.294 V** (TI Eq. 5, V_FB(nom) = 1.185 V; Eq. 4's 5 µA floor met at
  11.85 µA). Plus `C52`/`C53` = 10 nF on `NR/SS`, the noise-reduction capacitor;
  t_SS = 1.4 ms/nF × 10 nF = 14 ms (calculation). `R54` is a 0.1 % part,
  `R53`, `R55` and `R56` 1 %.
- **`R51` is the `PWR_GOOD` pull-up**, and the CLKIN edge resistor is **`R52`**. The full
  designator list is in `05_netlist_table.md` §13.
- **The IMU has one ground.** The LGA-14 has a single `GND` (pin 6); pin 7 is `RESV`, which
  DS-000347 §4.1 says to connect to GND (unlike pins 2/3/10/11, *"No Connect or Connect to
  GND"*). All of them are on `GND_HOST`.
- **`V_ISO_IN` must be at least 6.6 V for optimal LDO performance**, well above the nominal
  5 V: SBVS121E (p. 16) states the dropout headroom `VIN − VOUT − VDO(max)` *"for optimal
  performance must be at least 1 V"*. It is a condition for optimal performance, not an
  operating limit. The REM1-0512S output (about 11.3 V to 12.4 V, see §5) clears it by more
  than 4.5 V.

The CLKIN period used throughout is **31.25 µs** (32.000 kHz), and the host-side clock net is
`CLK_32K_H`.
