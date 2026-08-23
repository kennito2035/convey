# CONVEY Schematic Specification (Step 5)

> **Historical design document.** Written during the sEMG-first phase of the project, so it speaks of
> facial electrode sites as the use case. The acquisition chain it specifies is modality-agnostic -
> CONVEY records EEG, surface EMG or ECG by configuration and montage. Component counts, board
> dimensions and a few part values quoted here belong to that phase; the shipped design is described in
> `docs/TECH_REPORT.md` and `DESIGN_REVIEW.md`, and the KiCad files are the authority. Cross-references to
> documents not included in this repository point to internal working notes.

Board **CONVEY-S1-A** · 2026-07-25. Renders from `05_netlist_table.md`, which is
canonical. Where the two disagree, the net list wins.

**Board identity (Step 0): MCU-agnostic acquisition board with a self-contained,
copy-pasteable AFE sub-block, in a wearable form factor.** No MCU on board. The signal
chain, electrode → harness → series R → coupling → PGA → reference/bias → register set
→ sample rate, is what the single-board constraint freezes. The MCU is not in that chain,
so putting it on a header lets the inference host change (Teensy / STM32 / ESP32-S3, all
still undecided per Step 8B) without a respin and without recollecting the corpus.

---

## Block map

```
        ISOLATED PATIENT DOMAIN                │ BARRIER │        HOST DOMAIN
 ┌────────────────────────────────────────┐    │         │  ┌────────────────────────┐
 │ [1] AFE          [2] ADS1299 core      │    │  [6]    │  │ [8] MCU header J1      │
 │  TVS→5.11k→RC ──-> U1 (TQFP-64)         │◀SPI┤ digital ├──┤  SPI + control, 2.54mm │
 │                                        │    │isolators│  │                        │
 │ [3] Bias 1M∥1.5n ──-> mastoid           │    │         │  │ [9] IMU U8             │
 │ [4] Ref: internal 4.5 V, VCAP1 100 µF  │    │         │  │  ICM-42688-P           │
 │ [5] Clock: 2.048 MHz ──┬──-> U1.CLK  │    │  1 ch   │  │  ◀── CLKIN 32.000 kHz  │
 │                           └──÷64───────┼────┤─────────┼──┤                        │
 │ [7] Power: DC-DC -> 5V_ISO / 3V3_ISO    │    │  [7]    │  │ [10] Power in:         │
 │                                    ▲   │    │ iso DCDC│  │   battery OR AC-DC     │
 └────────────────────────────────────┴───┘    │         │  └────────────────────────┘
```

---

## [1] Analog front end - per input, ×16

```
   J2.n          D1-D4            R1-R16                        U1.INnx
  electrode ──┬── TVS ──────────── 5.11k 0.1% ──┬──────────────── ADC pin
              │    │                            │
              │   AVSS                          ├── C29-C44  560 pF C0G ── AVSS
              │                                 │
              │                                 └── C21-C28  10 nF C0G ─── INnN
              │                                        (differential, P to N)
```

> **`R26`-`R41` were removed (2026-07-26 audit).** They were unused-input tie-offs per
> §10.1.1, but **CONVEY uses all 8 channels** under CONVEY-MAP-1.0, so no input is unused and
> they had no function. They were never emitted to the schematic either. Same for `R42`/`R43`
> on SRB1/SRB2, which are wired to electrodes at `J4`.

| Ref | Value | Function | Dielectric / tol | Source |
|---|---|---|---|---|
| **D1-D5** | **TPD4E1B06-DRL**, quad TVS. V_RWM ±5.5 V, V_BR 7 V min, **V_CLAMP 10.9 V at 1 A** | Electrode ESD | **C_L 0.95 pF max, I_LEAK 0.5 nA - both at V_BIAS = 2.5 V** | **Verified** - SLVSBQ8E Rev E, `datasheets/`. **Five** devices (20 ch) for 19 paths: 16 inputs + BIAS + SRB1 + SRB2 |
| R1-R16 | **5.11 kΩ** | Series current limit + RC | **0.1 %** (CMRR depends on matching) | Derived - noise/fault arithmetic in net list §3 |
| C21-C28 | **10 nF** | Differential RC | **C0G/NP0**, 5 % | Adapted |
| C29-C44 | **560 pF** | Common-mode RC | **C0G/NP0**, 5 % | §10.2 ratio rule (17.9× smaller) |

**C0G is mandatory.** §11 states class-2/3 dielectrics (X7R, X5R, X8R) are
ferroelectric and their piezoelectric property *"can appear as electrical noise coming
from the capacitor."* This board is worn on a talking face.

**R1-R16 must be 0.1 %.** Mismatch between the P and N series resistors converts
common-mode to differential and directly degrades the 110 dB CMRR the part offers.
The same applies to C29-C44.

---

## [2] ADS1299 core

Complete 64-pin connection list is in `05_netlist_table.md` §2, all 64 pins, each exactly
once, three intentionally unconnected with the datasheet quotation for each.

```
                       ┌──────────────────────────┐
   IN1P..IN8N  16 ─────┤1-16                 33-51├───── DGND / DVDD / SPI
        SRB1   17 ─────┤17                    52  ├───── CLKSEL ── 10k ── DGND
        SRB2   18 ─────┤18                        │
   AVDD_5V  19,21,22 ──┤       ADS1299IPAG     53 ├───── AVSS1 ─┐ star
                       │       TQFP-64 PAG        │            │ at U1
       AVSS  20,23,32 ─┤    body 10x10, 0.5mm  54 ├── AVDD1 ◀── FB1 ◀── AVDD_5V
      VREFP   24 ──────┤24                    55  ├───── VCAP3  1µF ∥ 0.1µF
      VREFN   25 ── AVSS                          │
      VCAP4   26 ── 1µF                    56,59  ├───── AVDD_5V
         NC   27 ── open                   57,58  ├───── AVSS
      VCAP1   28 ── 100µF C0G/Ta              60  ├───── BIASREF
         NC   29 ── open                      61  ├───── BIASINV ─┐
      VCAP2   30 ── 1µF                       62  ├───── BIASIN   │ see [3]
      RESV1   31 ── DGND  (§6: "connect       63  ├───── BIASOUT ─┘
                          directly to DGND")  64  ├───── RESERVED (open)
                       └──────────────────────────┘
```

Terminations, each traceable to a datasheet instruction:

| Pin(s) | Termination | Source |
|---|---|---|
| unused IN | **n/a - no input is unused.** All 8 channels are in CONVEY-MAP-1.0, so this instruction does not apply and no tie-off resistors are fitted | §10.1.1 *"Power down unused analog inputs and connect them directly to AVDD"* |
| 31 RESV1 | directly to DGND | §6 Pin Functions |
| 64 RESERVED, 27/29 NC | open circuit | §6 Pin Functions |
| 41 DAISY_IN | directly to DGND | §10.1.1 |
| 42/44/45/46 GPIO | ≥10 kΩ to DGND | **§6 Pin Functions** (not §10.1.1) + §9.3.2.3 (*"must be driven (do not float)"*) |
| 52 CLKSEL | ≥10 kΩ to DGND | §6 footnote (1) |
| 25 VREFN | to AVSS | §9.3.1.3.4 |
| 17/18 SRB | 5.11 kΩ series to electrode (`R19`/`R20`). **Both SRB pins go to electrodes at `J4`, so neither is unused** - the DNP tie-offs to AVSS are not fitted | §10.1.1 |

Decoupling per §11 (*"Bypass each device supply with 10-µF and 0.1-µF"*): 0.1 µF at every
AVDD pin (C1-C5), 10 µF bulk ×2 (C6/C7); AVDD1 0.1 µF + 10 µF (C8/C9); DVDD 0.1 µF ×2 +
10 µF (C10-C12).

**Host-side and isolator decoupling - `C57`-`C63`, added at the 2026-07-26 pre-layout audit.**
The host 3.3 V rail previously carried a single 1 µF for four ICs. **TI SLLSER1H Table 8-1**
requires **0.1 µF on each ISO776x `VCC1` and `VCC2`** (`C57`-`C60`), and **TDK DS-000347
Table 11** requires **0.1 µF + 2.2 µF on `U8.VDD` and 10 nF on `U8.VDDIO`** (`C61`-`C63`).
Detail in `05_netlist_table.md` §5.

> **§6 says 1 µF, §11 says 10 µF + 0.1 µF.** Both are TI, in one document. §11 governs -
> it is the dedicated power-supply section and distinguishes bulk from HF. Logged as
> conflict C1.

---

## [3] Bias / RLD drive - patient-contact

```
        ┌──────── R17 1M ────────┐
        │                        │
        ├──────── C20 1.5nF ─────┤        (pole = 106.1 Hz)
        │                        │
  U1.63 ┴ BIASOUT        BIASINV ┴ U1.61
        │
        ├── JP2 ──-> U1.62 BIASIN        (closes the loop, §9.3.2.4.1)
        │
        └── R18 5.11k ── D5 TVS ── J3 ──-> mastoid electrode
                                             (bony, low EMG)
  U1.60 BIASREF ── TP4, C45 100n **DNP**     (unused when BIASREF_INT=1; footprint kept,
                                              flagged (dnp yes), value is plain "100n")
```

`R17 = 1 MΩ`, `C20 = 1.5 nF`, **three independent sources agree**: TI Figures 33/34/68,
OpenHardwareExG `R33`/`C33`, ads1298-breakout `R65`/`C59`.

```
pole    f = 1/(2π · 1 MΩ · 1.5 nF) = 106.1 Hz
DC gain = Rf · N / R_sum                       (§10.2, Equation 11)
   R_sum = 330 kΩ (§10.2 text + Eq. 11):  N=12 → 36.4   N=16 → 48.5
   R_sum = 220 kΩ (Figures 38, 72, 73):   N=12 → 54.5   N=16 → 72.7  ← worst case
```

`R17`/`C20` sit on a **3-pad footprint** so the pole can be retuned at bring-up without a
respin. This is necessary because the datasheet contradicts itself on the internal summing
resistance: **220 kΩ appears in three figures (38, 72, 73, the latter two inside §10.2
itself), 330 kΩ in one §10.2 sentence and Equation 11.** Conflict C2. **Compensation is
designed for the 220 kΩ worst case (gain 72.7)**, which is the harder loop to stabilise.

`R18 = 5.11 kΩ` patient-protection resistor, matching the input paths. TI Figure 37 shows
one in this position; **neither ads1298-breakout nor Cyton fits one.**

---

## [4] Reference

Internal 4.5 V, `PD_REFBUF = 1`. §9.3.1.3.4: *"When using the internal voltage reference,
connect VREFN to AVSS"* and the device *"wakes up in external reference mode"*, so the
`CONFIG3` write is mandatory, not optional.

| Node | Capacitor | Source |
|---|---|---|
| VREFP-VREFN | 10 µF (C13) + 0.1 µF (C14) | §6 *"Connect a minimum 10-µF capacitor to VREFN"* |
| VCAP1 | **100 µF X5R ceramic**, 10 V 1210 (C15) - schematic value `100u_X5R` | §6 value; **dielectric decided 2026-07-26**, reversing the earlier C0G/tantalum call. Removes the polarity hazard and matches TI's own EVM. §11's ferroelectric/vibration concern is real and **deferred to bring-up Step 2b**, not dismissed |
| VCAP2 | 1 µF (C16) | §6 |
| VCAP3 | 1 µF ∥ 0.1 µF (C17/C18) | §6 |
| VCAP4 | 1 µF (C19) | §6 |

**C15 is the one capacitor on this board where the dielectric is load-bearing**, and both
reference designs get it wrong: ads1298-breakout fits 22 µF; OpenHardwareExG carries a
120-pt schematic note reading *"VCAP capacitor values do not match datasheet. (But seem to
work fine for us.)"* CONVEY follows the datasheet.

---

## [5] Clock - the synchronisation mechanism

```
   Y1  2.048 MHz  ──┬────────────────────────────-> U1.37  CLK
   (3.3V CMOS osc)     │
                       └──-> U5 74HC4040 ──[Q6, ÷64]──-> 32.000 kHz ──-> [barrier] ──-> IMU CLKIN

   U1.52 CLKSEL ── R21 10k ── DGND        (= 0 → external clock, default at power-up)
                └── U7.14 OUTB            (host-drivable: J1.11 → U7.3 INB → barrier)
                                          (JP1 struck 2026-07-26, it never existed)
```

```
ADS1299 :  f_CLK = 2.048 MHz  ∈ [1.5, 2.25] MHz          §7.3  PASS
           f_MOD = f_CLK/2 = 1.024 MHz
           f_DR  = f_MOD/256 = 4000 SPS         (CONFIG1 = 0x92, DR=010)
           −3 dB = 0.262 × 4000 = 1048 Hz
IMU     :  CLKIN = 2.048 MHz / 64 = 32.000 kHz  ∈ [31, 50] kHz   PASS
           and exactly the TYP value in version 1.6 §3.7 Table 8 (min 31 / typ 32 / max 50)
```

**One oscillator drives both parts, so relative frequency error is zero by construction** -
not ±50 ppm, which is what you would get from two independent crystals. TDK's own text
endorses this: *"When using CLKIN, the accelerometer and gyroscope are on the same clock
as the host. There is no need to continually re-synchronize the sensor data as the sensor
sample points and period are known to be in exact alignment with the common system clock."*

Residual IMU-to-EMG offset is a **fixed, calibratable** term (IMU filter group delay +
isolator propagation delay) plus ±½ IMU sample period of sampling phase, **±0.5 ms at
1 kHz ODR, with no accumulation over session length.**

Bonus: at `f_CLK = 2.048 MHz` the internal test signal lands on exactly **1.000 Hz**
(`f_CLK / 2²¹`), which makes the bring-up check trivial to eyeball.

> **CLKSEL is strapped in hardware.** OpenHardwareExG leaves it with no pull resistor on
> either side of its barrier, so the pin is undefined from power-up until firmware runs.
> Not inherited.

---

## [6] Isolation barrier

Requirement: **≥7 forward + ≥3 reverse channels, 3.3 V both sides, reinforced.** Two
6-channel devices (4F/2R + 5F/1R) = 9F/3R.

| Direction | Signals |
|---|---|
| HOST → ISO (7) | `SCLK`, `DIN`, `nCS`, `nRESET`, `nPWDN`, `START`, `CLKSEL` (optional) |
| ISO → HOST (3) | `DOUT`, `nDRDY`, **`CLK_32K`** *(was `CLK_32K768` - leftover from the superseded 32.768 kHz plan; corrected 2026-07-25)* |

**SELECTED 2026-07-25: `U6` = ISO7761F-DW (5F/1R), `U7` = ISO7762F-DW (4F/2R).**
Reinforced per DIN EN IEC 60747-17, **5000 V_RMS in the DW package**, the DBQ (SSOP)
variant of the same die is 3000 V_RMS and is **not** a substitute for a patient-connected
barrier. The **F suffix** defaults outputs LOW on power/signal loss, which satisfies ADS1299
§11.1 in silicon. Full pin map: `05_netlist_table.md` §9; reasoning: `11_part_selection.md`
§2. Datasheet: `datasheets/sllser1h-iso776x-rev-h.pdf` (SLLSER1H Rev H).

**Key spec to check when selecting:** pulse-width distortion, not propagation delay. Delay
is a fixed offset that calibrates out; distortion on the 32.000 kHz channel directly
corrupts the IMU's clock. **Now checked against the selected part:** t_PD **18.5 ns max**
and PWD **5.9 ns max** at 3.3 V, against a **31.25 µs** CLKIN period, 0.059 % and 0.019 %
respectively. *(This paragraph previously said 30.5 µs, which is 1/32.768 kHz. The design
runs 2.048 MHz ÷ 64 = 32.000 kHz. Conclusion unaffected.)*

> WARNING: **The edge rate was a defect, now fixed.** ISO776x output rise/fall is **1 ns typ,
> 3 ns max**; ICM-42688-P version 1.6 §3.7 specifies `tRiseRTC` **minimum 5 ns**. The isolator
> drove the IMU's CLKIN 1.7-5× faster than its floor. `R52` (1 kΩ) + `C51` (22 pF) at the
> **IMU end** slows the edge to ~48 ns. See `11_part_selection.md` §6.

### Barrier keep-out - binding layout rule

Added 2026-07-25. **This was specified nowhere before and it is the one rule that can void
the isolation without changing a single schematic connection.**

The parts supply the isolation: `U2` **REM1-0512S** is reinforced 5.2 kVDC / **2×MOPP at
250 VAC working**; `U6`/`U7` **ISO7761FDW / ISO7762FDW** are reinforced per DIN EN
IEC 60747-17 in the **DW** body. **A PCB layout can throw all of that away.**

```
        HOST SIDE                 ‖ BARRIER ‖                ISOLATED / PATIENT SIDE
  J5  D6  U9  U8  J1              ‖  keep-  ‖         U1  U3  U4  U5  U10  Y1  D1-D5
  GND_HOST · V3V3_HOST · V_IN_F   ‖   out   ‖   AVSS · DGND · AVDD_5V · DVDD_3V3 · V_ISO_IN
                                  ‖         ‖
              only U2, U6, U7 straddle this line, nothing else, ever
```

**The rules, in priority order:**

1. **No copper crosses the barrier on any layer.** Not a trace, not a via, not a plane, not
   a thermal fill, not a stitching via, not silkscreen-adjacent copper. **On a 4-layer board
   the inner planes are where this gets violated without anyone noticing**, a ground pour
   set to "fill whole layer" will happily bridge the gap. Draw the keep-out on **all four
   layers** and check it on the gerbers, not the schematic.
2. **`AVSS`/`DGND` never touch `GND_HOST`.** They are joined to each other at `NB1` only
   (the star bond under `U1`), and to the host side **not at all**. `NB1` is on the isolated
   side; it is not a barrier crossing.
3. **Only `U2`, `U6` and `U7` sit across the line.** Every other part is wholly on one side.
   `U8` (IMU) is **host-side**, it is not patient-connected and must not drift across.
4. **Board creepage must be at least what the parts provide**, measured pin-to-pin across
   the gap on the finished board. When the package body is not wide enough on its own, the
   standard remedy is a **milled slot in the gap under the part**. Decide this before layout:
   it sets board width in the dimension already tight at **58 mm**.

> **The exact millimetre figure depends on what you are claiming.** As a research harness,
> match the components' own creepage and keep the keep-out clean. If IEC 60601-1 compliance
> is ever claimed, the 2×MOPP figures for 250 V working voltage are materially larger than
> an eyeballed gap. **That is a decision for before layout, not after.**
>
> **The fab will build whatever you draw**, this is a layout rule, not a fab question, and
> no stackup choice substitutes for it. Tracked as `open_questions.md` **#8b**.

### PASS The figure, and the exception count · resolved 2026-07-26

**The gap is ≥ 8 mm.** Both barrier-straddling part families specify it independently:

| Part | Source | Creepage | Clearance |
|---|---|---|---|
| `U2` REM1-0512S | REM1 current/2024 p. 3 PROTECTIONS | **≥ 8 mm** | **≥ 8 mm** |
| `U6`/`U7` ISO7761F/ISO7762F **DW-16** | SLLSER1H Rev H §5.6 | **> 8 mm** | **> 8 mm** |
| *(ISO776x **DBQ-16**, contrast)* | SLLSER1H Rev H §5.6 | > 3.7 mm | > 3.7 mm |

Rule 4 above is therefore now a number: **8 mm, pin-to-pin across the gap, on the finished
board.** At the 58 mm width target that is **13.8 % of the board**, allocate it before
placement. The DBQ row is a third independent confirmation that the **DW** package choice
was load-bearing.

**And the rule has NO EXCEPTIONS.** The EMC posture was decided 2026-07-26, *research
harness, no claim*, so the REM1 filter's `C2` (470 pF / 6 kVDC), the one component that
would have crossed the barrier deliberately, is **not fitted**. Rule 1 stands in its
strictest form: **nothing crosses, anywhere, on any layer.** That decision is recorded as a
`DESIGN NOTE - EMC POSTURE` block in `CONVEY.kicad_sch` and in `12_late_verification.md`
**D2**.

> **Inference, flagged as inference.** RECOM certifying 2×MOPP at 250 VAC *and* specifying
> ≥ 8 mm is corroborating evidence that 8 mm is the right order for that condition. It is
> **not** a substitute for reading IEC 60601-1's own table if a compliance claim is ever
> made. Tier 3, do not promote it.

---

## [7] Power

```
  J5 ──-> [battery OR AC-DC adaptor, 5 V]
     │
     ▼  V_IN            ← the ONLY unfused copper on the board; keep it short
    F1  T1A slow-blow   ← REM1 datasheet Note 5
     │
     ▼  V_FUSED
    D6  A(pin2) ──-> K(pin1)     ← reverse protection. NOTE THE PIN ORDER, see below
     │
     ▼  V_IN_F  (fused + reverse-protected)
     ├──────────────────────────────-> U9 ──-> V3V3_HOST      (host domain)
                                              │
                                              ▼
                                        U2 isolated DC-DC
                                              │
                                              ▼  V_ISO_IN  (≥ 6.6 V, see below)
                                    ┌─────────┴─────────┐
                              U3 TPS7A4901-DGN     U4 TPS7A4901-DGN
                               R53/R54 324k/100k    R55/R56 178k/100k
                                    ▼                   ▼
                              AVDD_5V (5.024 V)    DVDD_3V3 (3.294 V)
```

### Input protection - `F1` added, `D6` orientation corrected · 2026-07-26

**`F1` = T1A slow-blow**, added on the designer's decision. REM1 datasheet **Note 5**,
verbatim: *"Refer to local safety regulations if input over-current protection is also
required. **Recommended fuse: T1A slow blow type**."* At 5 V the 1 W module draws ~250 mA at
full load, so T1A is RECOM's own headroom choice. `F1` sits **upstream of `D6`** so it also
covers a fault in the diode itself.

> ### WARNING: `D6` was reversed in the emitted schematic, and it would have killed the board
>
> **KiCad's `Device:D_Schottky` puts `K` on pin 1 and `A` on pin 2**, not the intuitive
> anode-first order. The generator mapped `{"1": "V_IN", "2": "V_IN_F"}`, putting the
> **cathode on the input**. The diode would then block forward current entirely: **no power
> reaches the board, on every unit built.**
>
> `05_netlist_table.md` specified it correctly throughout (`V_IN → D6.A`). The canonical
> document was right and the emitted artifact contradicted it, **the same failure mode as
> the 74HC4040 `Q_F`/pin-7 defect and the `U10` threshold defect: a pin or option assumed
> rather than read.**
>
> Fixed 2026-07-26 in the schematic and in the schematic generator, the latter with a comment
> so it cannot recur. Correct order is **input → `A` (pin 2) → `K` (pin 1) → load**.

**LDOs SELECTED 2026-07-25: `U3`/`U4` = TPS7A4901-DGN.** 3-36 V in, 150 mA, dropout 260 mV
at 100 mA, **15.4 µV_RMS** (10 Hz-100 kHz), PSRR 72 dB at 120 Hz. Datasheet:
`datasheets/sbvs121e-tps7a49-rev-e.pdf` (SBVS121E Rev E).

> **The part is adjustable and the design had no feedback network.** TPS7A4901 has no
> fixed-voltage option, so both isolated rails were undefined until the pin-fill caught it.
> Added per TI Eq. 5 (`R1 = R2 × (VOUT/VFB − 1)`, V_FB(nom) = 1.185 V) with Eq. 4's 5 µA
> stability floor met at 11.85 µA. `C52`/`C53` = 10 nF on `NR/SS`, that capacitor is what
> buys the 15.4 µV_RMS figure, and it sets soft-start t_SS = 14 ms, comfortably inside the
> `U10` supervisor's ≥ 200 ms window. **Pin 7 is `DNC` and must not be routed to any net,
> including GND**, not the same as pin 3 (`NC`), which may be grounded.

**`V_ISO_IN` has a hard floor.** TI's rule is `VIN − VOUT − VDO(max) ≥ 1 V` for optimal
performance, VDO(max) = 600 mV at 150 mA:

```
V_ISO_IN ≥ 5.0 + 0.6 + 1.0 = 6.6 V
```

So `U2` **cannot** be a 5 V→5 V module, there is no headroom to regulate AVDD. Target 9 V.
`U2` is the last unselected part (**decision D4**, `open_questions.md` #14) and the only
remaining blocker on KiCad Option 2.

**The barrier is populated by default, not a DNP variant.** That is what makes "battery
**or** AC-DC adaptor" safe: an adaptor is mains-referenced, so a procedural "battery only
during wear" control cannot deliver the requested flexibility.

Current budget, from §7.5 (ADS1299, normal mode, bias off):
```
I_AVDD  = 7.14 mA @ 5 V   = 35.7 mW
I_DVDD  = 1.00 mA @ 3.3 V =  3.3 mW
                            ───────
ADS1299 total               39.0 mW   (matches §7.5 "Power dissipation … 39 mW typ")
+ bias amplifier, oscillator, divider, isolators, IMU, host regulator → budget ≥ 250 mW
```
> The prior documents contain **no power budget at all**, searched exhaustively. This is
> built from scratch and is a first-order estimate; the isolated DC-DC's efficiency
> (typically 75-85 %) dominates the input-side figure and must be added once selected.

Adopted from OpenHardwareExG as good practice on the patient rails: resettable fuse,
over-voltage crowbar, and a Zener clamp.

---

## [8] Generic digital interface

2.54 mm header `J1`, **not wired to any specific dev board's footprint**.

`SPI_SCLK` · `SPI_MOSI` · `SPI_MISO` · `nCS` · `nDRDY` · `nRESET` · `nPWDN` · `START` ·
`V3V3_HOST` · `GND_HOST`

3.3 V logic compatibility is **confirmed, not assumed**: §7.3 "Recommended Operating
Conditions" gives **DVDD = 1.8 V min / 3.6 V max**; 3.3 V sits inside. `V_IH ≥ 0.8 × DVDD`,
`V_IL ≤ 0.2 × DVDD` (§7.5).

---

## [9] IMU

**ICM-42688-P**, host side. Shares the host SPI bus with its own `nCS_IMU`; `IMU_INT1`
brought out.

**Why host side rather than with the ADS1299:** it keeps a switching digital device out of
the microvolt analog domain (an explicit requirement), keeps its SPI traffic off the
isolated link, and costs only one isolator channel for the clock. It is on the same PCB
either way, so it still measures head motion.

Supply: `V3V3_HOST` with local 0.1 µF + 2.2 µF. version 1.2 notes the part has minimal
internal filtering and wants a clean LDO rail, **RE-VERIFY against version 1.9.**

---

## [10] Mode-select: hardware vs firmware

The design rule, *"do not add a jumper for something that is a register write"* -
applied honestly. **Almost everything is a register write.**

| Parameter | Hardware or firmware | Why |
|---|---|---|
| PGA gain (1…24) | **Firmware** - `CHnSET[6:4]` | The ADS1299 has no external gain resistor. A gain jumper would be meaningless. |
| Sample rate | **Firmware** - `CONFIG1[2:0]` | Register only |
| Channel power-down | **Firmware** - `CHnSET[7]` | Register only |
| Lead-off current / threshold / DC-AC | **Firmware** - `LOFF` | Register only |
| Bias derivation channels | **Firmware** - `BIAS_SENSP/N` | Register only |
| SRB1 global routing | **Firmware** - `MISC1[5]` | Register only |
| SRB2 per-channel | **Firmware** - `CHnSET[3]` | Register only |
| Test signal | **Firmware** - `CONFIG2` | Register only |
| Internal vs external reference | **Firmware** - `CONFIG3[7]` | Register only |
| **Coupling AC/DC** | **Neither - removed** | CONVEY is DC-coupled throughout. The prior design's AC jumper switched in a network that had no DC-return path (defect 9.3). |
| **CLKSEL int/ext clock** | **Hardware pull-down + host line** - `R21` and `U7.14` | ~~`JP1`~~ **struck 2026-07-26 - it never existed.** The datasheet's requirement (a defined level at power-up, before firmware runs) is met **twice over**: `R21` 10 kΩ to `DGND`, and the **F-suffix isolator defaulting outputs LOW on power loss**. The host can raise it through `J1.11` if ever needed. A jumper would be redundant against a driven line |
| **Bias loop close** | **Hardware** - `JP2` | Physically routes BIASOUT→BIASIN through the external network (§9.3.2.4.1) |
| ~~**Unused-input AVDD tie**~~ | ~~`R26-R41` DNP~~ | **Not on the board (2026-07-26 audit).** §10.1.1 applies to *unused* inputs; **CONVEY uses all 8 channels** under CONVEY-MAP-1.0, so there are none and these have no function. See the note below |
| ~~**SRB1/SRB2 unused tie**~~ | ~~`R42/R43` DNP~~ | **Not on the board.** Both SRB pins are wired to electrodes (`J4`), so they are in use |
| **BIASREF bypass** | **Hardware** - `C45`, **genuinely DNP** | The one real DNP part. Footprint kept as an option; `BIASREF` is unused while `BIASREF_INT = 1`. Flagged with KiCad's `(dnp yes)` attribute and a `DNP` BOM column - **not** by decorating the value string, which is how it was until 2026-07-26 |
| Mode select (sEMG/EEG/ECG) | **Firmware - register sets only** | ~~A mode-select jumper *read by firmware* is legitimate; `J6` exposes GPIO1-4 for this.~~ **Struck 2026-07-26: `J6` never existed on the board** (specified in `05_netlist_table.md` §8, absent from the schematic, netlist and BOM). Not added, on the designer's decision - CONVEY is single-purpose with electrodes at fixed facial sites, so a mode jumper has no use, and this table's own conclusion is that mode select is a register write. **GPIO1-4 are unused and pulled down**, which is the plain datasheet case. |

~~**Three jumpers survive.**~~ **Corrected 2026-07-26, ONE jumper survives: `JP2`.** The
prior design had ten, most of which duplicated register writes, including a 3×8 ganged
coupling header for a network that is now deleted. The count then drifted:

| Was claimed | Actually on the board |
|---|---|
| `JP1` CLKSEL strap | **Does not exist.** `R21` pull-down + host line via `U7.14` - better, since a driven line cannot be left in the wrong position |
| `JP2` bias-loop close | PASS **Present.** The one real jumper |
| `J6` GPIO/mode header | **Does not exist.** Struck; GPIO1-4 unused and pulled down |
| `R26`-`R41`, `R42`/`R43` DNP ties | **Do not exist.** All 8 channels and both SRB pins are used, so nothing is unused to tie off |

> **This is a documentation drift, not a design change.** Every item above was verified by
> diffing the claimed refdes against the exported netlist. **No fitted hardware changed**, and
> the board is *more* datasheet-conformant than the old wording implied, GPIO1-4 are
> unambiguously unused (so §6's ≥10 kΩ pull-down applies plainly), and `CLKSEL` has a defined
> power-up level from two independent mechanisms.

---

## Handoff format (Step 5) - reassessed

Phase A chose **Option 2** (spec + KiCad files) on two verified grounds: `kicad-cli`
10.0.1 is installed, and KiCad 10 ships an ADS1299 symbol whose 64 pins I diffed against
the datasheet with zero mismatches.

**That reassessment now stands corrected: Option 1 ships, Option 2 does not.** Not because
the toolchain failed, but because I could not retrieve datasheets for the isolators,
isolated DC-DC, LDOs, TVS arrays or the current IMU revision. A `.kicad_sch` containing
guessed pin numbers for those parts would pass ERC and pass the net list diff, both are
downstream of the same wrong symbol, and would look more finished than it is. That is
precisely the failure mode this project exists to prevent.

**What unblocks Option 2:** answer items 3-6 in `open_questions.md`. The ADS1299 core,
AFE, bias, reference and clock blocks are already complete and pin-verified, so the
remaining work is the digital/power section only.

---

### Step 5 reassessed again - 2026-07-25

**The premise above has largely expired.** Of the five datasheet classes that forced
Option 1, **four have since been retrieved and read**:

| Blocked on | Status |
|---|---|
| Isolators | **Retrieved** - SLLSER1H Rev H; `U6`/`U7` selected, all 16 pins read |
| LDOs | **Retrieved** - SBVS121E Rev E; `U3`/`U4` selected, all 8 pins read |
| TVS arrays | **Retrieved** - SLVSBQ8E Rev E; `D1`-`D5` selected, DRL pinout read from the figures |
| Current IMU revision | **Resolved earlier** - version 1.6 supplied by the designer; `U8`'s 14 pins read from §4.1 |
| **Isolated DC-DC** | **STILL OPEN - decision D4.** The only one left |

`05_netlist_table.md` now carries real pin numbers for `U3`, `U4`, `U6`, `U7`, `U8` and
`D1`-`D5`. The remaining `‹TBD›` pins are `U2` (D4, contested), plus `U9`, `U10` and `Y1` -
three ordinary parts whose selection was never in dispute and which need only to be named.

**So the decision is now a genuine choice rather than a constraint.** Option 1 remains
defensible and complete as it stands. Option 2 needs: D4 answered, `U9`/`U10`/`Y1` named,
and the `U5` 74HC4040 pinout verified, then emit, run ERC, export netlist and BOM.

**The original reasoning still governs the parts that remain unresolved.** A `.kicad_sch`
with a guessed SIP-7 DC-DC footprint would pass ERC and pass the net list diff for exactly
the reason given above. Whichever option ships, `U2` does not get guessed pins.

---

### Step 5 - RESOLVED. **Option 2 shipped.** (2026-07-25/26)

Everything above this line is preserved as the reasoning at the time; it is superseded here,
not edited. All five conditions were met and **Option 2 was emitted, not Option 1**:

| Was blocking | Outcome |
|---|---|
| **Isolated DC-DC (D4)** | **`U2` = RECOM REM1-0512S.** TI's DCH010512S was rejected - its datasheet forbids use in safety-isolation circuits |
| `U9` / `U10` / `Y1` named | **TLV70233 · TPS3808G33 · ASEM1-2.048MHZ** - *`U10` corrected to **TPS3808G30** on 2026-07-26, see below* |
| `U5` 74HC4040 pinout | Verified against SCLS160E Rev E - **and it was wrong.** ÷64 is `Q_F` pin 2, not pin 7; `CLR` was floating. Both fixed |
| Emit / ERC / netlist / BOM | `hardware/kicad/CONVEY.kicad_sch` - **0 ERC violations**, **129 real components** (of which **128 fitted + 1 DNP**), **93 real nets**, `CONVEY.net` + `CONVEY_bom.csv` exported. *(Updated at the pre-layout audit: was "121 components, 92 real nets", which predated `F1`. Authoritative definitions of all four count figures: `12_late_verification.md`.)* |

**No part in the shipped schematic has a guessed pin.** All five late parts were re-read
against their own datasheets on 2026-07-26, every pin confirmed correct, and all five
documents are now held in `datasheets/` and hashed in `downloads/provenance.md`. The
principle stated above, *`U2` does not get guessed pins*, was honoured.

> **One defect came out of that verification pass, and it is fixed.** `U10` was
> **TPS3808G33**, whose V_IT is 3.07 V, worst-case margin against this board's `DVDD_3V3`
> was **−22.7 mV**, a possible no-boot. Now **TPS3808G30** (+268.6 mV). Threshold option
> only: pinout, package, footprint and connectivity unchanged. Applied to the schematic and
> `sym-lib-table`, netlist/BOM/ERC **regenerated with `kicad-cli` 10.0.1, ERC still 0**, and
> the change proved value-only by diff against the pre-fix snapshot. See
> `12_late_verification.md` **D1**.
