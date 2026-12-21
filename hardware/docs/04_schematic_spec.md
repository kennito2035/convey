# CONVEY Schematic Specification

> **Design document.** It uses facial sEMG as its worked use case, so it speaks of facial
> electrode sites. The acquisition chain it specifies is modality-agnostic: CONVEY records EEG, surface EMG or ECG by configuration and montage. Part values and connections
> below follow the current KiCad files. The design is described in `docs/TECH_REPORT.md` and
> `DESIGN_REVIEW.md`, and the KiCad files are the authority.

Board **CONVEY**. Renders from `05_netlist_table.md`, which is
canonical. Where the two disagree, the net list wins.

**Board identity: MCU-agnostic acquisition board with a self-contained,
copy-pasteable AFE sub-block, in a wearable form factor.** No MCU on board. The signal
chain, electrode → harness → series R → coupling → PGA → reference/bias → register set
→ sample rate, is what the single-board constraint freezes. The MCU is not in that chain,
so putting it on a header lets the host change (the firmware in `firmware/` targets an
ESP32-S3; any 3.3 V SPI host works) without a respin and without recollecting the corpus.

---

## Block map

```
        ISOLATED PATIENT DOMAIN                │ BARRIER │        HOST DOMAIN
 ┌────────────────────────────────────────┐    │         │  ┌────────────────────────┐
 │ [1] AFE          [2] ADS1299 core      │    │  [6]    │  │ [8] MCU header J1      │
 │  TVS→5.11k→RC ──-> U1 (TQFP-64)         │◀SPI┤ digital ├──┤  SPI + control, 2.54mm │
 │                                        │    │isolators│  │                        │
 │ [3] Bias 1M∥1n ──-> mastoid             │    │         │  │ [9] IMU U8             │
 │ [4] Ref: internal 4.5 V, VCAP1 100 µF  │    │         │  │  ICM-42688-P           │
 │ [5] Clock: 2.048 MHz ──┬──-> U1.CLK  │    │  1 ch   │  │  ◀── CLKIN 32.000 kHz  │
 │                           └──÷64───────┼────┤─────────┼──┤                        │
 │ [7] Power: DC-DC, LDOs -> AVDD, DVDD    │    │  [7]    │  │ [10] Power in:         │
 │                                    ▲   │    │ iso DCDC│  │   5 V, eFuse U11       │
 └────────────────────────────────────┴───┘    │         │  └────────────────────────┘
```

---

## [1] Analog front end - per input, ×16

```
   J2.n          D1-D4            R1-R16                        U1.INnx
  electrode ──┬── TVS ──────────── 5.11k 0.1% ──┬──────────────── ADC pin
              │    │                            │
              │   AVSS                          ├── C29-C44  470 pF C0G ── AVSS
              │                                 │
              │                                 └── C21-C28  4.7 nF C0G ── INnN
              │                                        (differential, P to N)
```

> **There are no unused-input tie-offs (`R26`-`R43` do not exist).** §10.1.1 asks for them
> on unused inputs, but **CONVEY uses all 8 channels** under CONVEY-MAP-1.0
> (`08_acquisition_contract.md`), so no input is unused, and SRB1/SRB2 are wired to
> electrodes at `J4`.

| Ref | Value | Function | Dielectric / tol | Source |
|---|---|---|---|---|
| **D1-D5** | **TPD4E1B06-DRL**, quad TVS. V_RWM ±5.5 V, V_BR 7 V min, **V_CLAMP 10.9 V typ at 1 A** | Electrode ESD | **C_L 0.95 pF max, I_LEAK 0.5 nA - both at V_BIAS = 2.5 V** | **Verified** - SLVSBQ8E Rev E, `DATASHEETS.md`. **Five** devices (20 ch) for 19 paths: 16 inputs + BIAS + SRB1 + SRB2 |
| R1-R16 | **5.11 kΩ** | Series current limit + RC | **0.1 %** (CMRR depends on matching) | Derived - noise/fault arithmetic in net list §3 |
| C21-C28 | **4.7 nF** | Differential RC, corner **3.16 kHz** with the two 470 pF in series across the pair (4.935 nF); 3.31 kHz from the 4.7 nF alone (calculation, for a zero-impedance source; electrode impedance in series lowers it, see `05_netlist_table.md`) | **C0G/NP0**, 5 % | TI Figure 74 and the ADS1299EEG-FE EVM use 4.7 nF |
| C29-C44 | **470 pF** | Common-mode RC, corner 66.3 kHz (calculation) | **C0G/NP0**, 5 % | §10.2 ratio rule (10× smaller) |

**Layout order.** On each of the 19 patient lines the copper runs from the connector pin
through the TVS pad before it reaches the series resistor, so a surge meets the clamp first.
`hardware/kicad/check_tvs_inline.py` checks this on the board for all 19 lines.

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
      VCAP1   28 ── 100µF tantalum            60  ├───── BIASREF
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
| 17/18 SRB | 5.11 kΩ series to electrode (`R19`/`R20`). **Both SRB pins go to electrodes at `J4`, so neither is unused** - there is no tie-off to AVSS | §10.1.1 |

Decoupling per §11 (*"Bypass each device supply with 10-µF and 0.1-µF"*) and the §6 pin
table (1 µF per supply pin): AVDD 0.1 µF (C1-C3) and 1 µF (C4, C5, C7), 10 µF (C6) at the
`U3` output; AVDD1 0.1 µF + 10 µF (C8/C9); DVDD 0.1 µF (C10) and 1 µF (C12), 10 µF (C11)
at the `U4` output, returned to `AVSS`. Distances on the board, from the capacitor's
non-ground pad to the nearest `U1` pin on the same net, pad centre to pad centre: supply
capacitors C1, C2, C3, C5 and C8 about 1.5 mm, C10 1.9 mm (pin 48), C4 1.9 mm, C7 2.7 mm,
C9 4.2 mm, and **C12, the only 1 µF on DVDD, 5.5 mm from pin 50**; reference and VCAP
capacitors C16 and C19 about 1.5 mm, C14 2.2 mm, C17 4.0 mm, C18 4.1 mm, C15 4.4 mm and
C13 4.9 mm.

**Host-side and isolator decoupling - `C57`-`C63`.** **TI SLLSER1H Table 8-1**
requires **0.1 µF on each ISO776x `VCC1` and `VCC2`** (`C57`-`C60`), and **TDK DS-000347
Table 11** requires **0.1 µF + 2.2 µF on `U8.VDD` and 10 nF on `U8.VDDIO`** (`C61`-`C63`).
Detail in `05_netlist_table.md` §1a.

> **§6 says 1 µF, §11 says 10 µF + 0.1 µF.** Both are TI, in one document. §11 governs -
> it is the dedicated power-supply section and distinguishes bulk from HF - and the board
> fits the §6 1 µF per supply pin as well.

---

## [3] Bias / RLD drive - patient-contact

```
        ┌──────── R17 1M ────────┐
        │                        │
        ├──────── C20 1nF ───────┤        (pole = 159.2 Hz)
        │                        │
        ├──────── C71 DNP ───────┤        (tuning position, not fitted)
        │                        │
  U1.63 ┴ BIASOUT        BIASINV ┴ U1.61
        │
        ├── JP2 ──-> U1.62 BIASIN        (reroute / measure option, §9.3.2.4.1)
        │
        └── R18 5.11k ── D5 TVS ── J3 ──-> mastoid electrode
                                             (bony, low EMG)
  U1.60 BIASREF ── TP4, C45 100n **DNP**     (unused when BIASREF_INT=1; footprint kept,
                                              flagged (dnp yes), value is plain "100n")
```

`R17 = 1 MΩ`, `C20 = 1 nF` C0G: a pole of 159 Hz keeps two or three mains harmonics inside
the loop's bandwidth (calculation). The data-sheet example (TI
Figures 33/34/68, also used by OpenHardwareExG `R33`/`C33` and ads1298-breakout `R65`/`C59`)
is 1 MΩ ∥ 1.5 nF, pole 106.1 Hz. `JP2` joins `BIASOUT` to `BIASIN` for the §9.3.2.4.1
options (rerouting the bias drive, or measuring it); the loop itself is closed by `R17`/`C20`
and the electrodes.

```
pole    f = 1/(2π · 1 MΩ · 1 nF) = 159.2 Hz
DC gain = Rf · N / R_sum                       (§10.2, Equation 11)
   R_sum = 330 kΩ (§10.2 text + Eq. 11):  N=12 → 36.4   N=16 → 48.5
   R_sum = 220 kΩ (Figures 38, 72, 73):   N=12 → 54.5   N=16 → 72.7  ← worst case
```

`C20` and the unfitted `C71` in parallel with it, plus a swappable `R17`, let the pole be
retuned at bring-up without a new board. Loop stability with real electrodes can only be
confirmed on hardware. Retuning matters because the datasheet contradicts itself on the internal summing
resistance: **220 kΩ appears in three figures (38, 72, 73, the latter two inside §10.2
itself), 330 kΩ in one §10.2 sentence and Equation 11.** **Compensation is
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
| VCAP1 | **100 µF polymer tantalum**, 6.3 V (C15, Panasonic POSCAP 6TPE100MAZB, B case on the 1210 land) - schematic value `100u_TANT`, symbol `Device:C_Polarized`, **pad 1 (+) = VCAP1** | §6 value; §11 asks for a nonferroelectric part (tantalum or C0G) on VCAP1 when the board can vibrate, and 100 µF does not exist in C0G. Bring-up Step 2b confirms it |
| VCAP2 | 1 µF (C16) | §6 |
| VCAP3 | 1 µF ∥ 0.1 µF (C17/C18) | §6 |
| VCAP4 | 1 µF (C19) | §6 |

**C15 is the one capacitor on this board where the dielectric and the polarity are load-bearing**, and both
reference designs get it wrong: ads1298-breakout fits 22 µF; OpenHardwareExG carries a
120-pt schematic note reading *"VCAP capacitor values do not match datasheet. (But seem to
work fine for us.)"* CONVEY follows the datasheet.

---

## [5] Clock - the synchronisation mechanism

```
   Y1  2.048 MHz  ── R50 330 ──┬─────────────────-> U1.37  CLK
   (3.3V CMOS osc)             │
                               ├── R64 100k ── DGND      (holds CLK low while Y1 is disabled)
                               ├── C74 10p DNP ── DGND   (tuning position, not fitted)
                               └──-> U5 74HC4040 ──[Q_F pin 2, ÷64]──-> 32.000 kHz ──-> [barrier] ──-> IMU CLKIN

   U1.52 CLKSEL ── R21 10k ── DGND        (= 0 → external clock, default at power-up)
                └── U7.14 OUTB            (host-drivable: J1.11 → U7.3 INB → barrier)
                                          (no CLKSEL jumper: JP1 does not exist)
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

Bonus: at `f_CLK = 2.048 MHz` the internal test signal lands on **0.977 Hz**
(`f_CLK / 2²¹`, calculation), close enough to 1 Hz to make the bring-up check easy to eyeball.

> **CLKSEL is strapped in hardware.** OpenHardwareExG leaves it with no pull resistor on
> either side of its barrier, so the pin is undefined from power-up until firmware runs.
> Not inherited.

> **Oscillator load and clock levels, for the builder.**
>
> - **`C74`** (unfitted, `CLK_2M048` to `DGND`): **2.2 pF to 22 pF C0G**, starting with the
>   smallest value, only if the clock at `U1` pin 37 rings. The 10 pF in the netlist is the
>   footprint's nominal value. The oscillator (`Y1`, SCTF SX3M2.048M20F30TNN) is rated for a
>   **15 pF load at its output pin** (SCTF data sheet, p. 1). `Y1.3` drives only `R50` (net `CLK_OSC`); `C74`, `U1.37`,
>   `U5.10` and `R64` are on `CLK_2M048` behind `R50` (330 Ω), which limits the edge current
>   to 3.3 V / 330 Ω = 10 mA (calculation). After fitting it, check the levels and edges at
>   `U1` pin 37 as in `10_bringup_plan.md` Step 3.
> - **Levels.** The oscillator's `V_OH` minimum is 0.9 × V_DD (SCTF p. 1, at 15 pF) and the
>   ADS1299 `CLK` `V_IH` minimum is 0.8 × DVDD (SBAS499C p. 10). `Y1` and `U1` share
>   `DVDD_3V3`, so the guaranteed margin is 0.1 × DVDD, about 0.33 V at 3.29 V (calculation).
>   `10_bringup_plan.md` Step 3 (*Reference and clock*, row *Clock levels at `U1.37`*) checks
>   the high and low levels on the scope.

---

## [6] Isolation barrier

Requirement: **≥7 forward + ≥3 reverse channels, 3.3 V both sides, reinforced.** Two
6-channel devices (4F/2R + 5F/1R) = 9F/3R.

| Direction | Signals |
|---|---|
| HOST → ISO (7) | `SCLK`, `DIN`, `nCS`, `nRESET`, `nPWDN`, `START`, `CLKSEL` (optional) |
| ISO → HOST (3) | `DOUT`, `nDRDY`, **`CLK_32K`** |

**Selected (updated 2026-12-21): `U6` = ISO6761FQDWRQ1 (5F/1R), `U7` = ISO6762FQDWRQ1 (4F/2R), pin-for-pin drop-in AEC-Q100 replacements for ISO7761F-DW / ISO7762F-DW (SLLSFK2C; same DW-16 package, > 8 mm creepage, F fail-safe low, 5,000 Vrms, 2 MOPP at 250 Vrms).**
Reinforced per DIN EN IEC 60747-17, **5000 V_RMS in the DW-16 package** (`SLLSFK2C` Rev C; `> 8 mm` creepage and clearance; DBQ-16 SSOP variants of the predecessor ISO776x family are 3000 V_RMS and are **not** substitutes for a patient-connected barrier). The **F suffix** defaults outputs LOW on power/signal loss, which satisfies ADS1299 §11.1 in silicon. Full pin map: `05_netlist_table.md` §9; reasoning: `11_part_selection.md` §2. Datasheet: TI **SLLSFK2C** Rev C (historical baseline: SLLSER1H Rev H, `DATASHEETS.md`).

**Key spec to check when selecting:** pulse-width distortion, not propagation delay. Delay
is a fixed offset that calibrates out; distortion on the 32.000 kHz channel directly
corrupts the IMU's clock. For the selected ISO676x-Q1 part at 3.3 V (`SLLSFK2C` §6.18): t_PD **11 ns typ, 18 ns max** and PWD **7 ns max**, against a **31.25 µs** CLKIN period (2.048 MHz ÷ 64 = 32.000 kHz), 0.058 % and 0.022 % respectively.

> WARNING: **Edge rate.** ISO676x-Q1 output rise/fall at 3.3 V is **3.2 ns max** (`SLLSFK2C` §6.18; predecessor ISO776x was 1 ns typ, 3 ns max); ICM-42688-P version 1.6 §3.7 specifies `tRiseRTC` **minimum 5 ns**. Unfiltered, the isolator would drive the IMU's CLKIN faster than its minimum edge-time floor. `R52` (1 kΩ) + `C51` (22 pF) at the **IMU end** slows the edge to ~48 ns. On the board `C51` sits 1.1 mm from `U8.9` and `R52` between the two parts (7.5 mm from `U8.9`, 9.3 mm from `U7.6`, pad centre to pad centre). See `11_part_selection.md` §6.

### Barrier keep-out - binding layout rule

**This is the one rule that can void the isolation without changing a single schematic
connection.**

The parts supply the isolation (data-sheet ratings): `U2` **XP Power IMB0105S12** is
reinforced, 4 kVAC for 60 s, **2 x MOPP at 300 Vrms**; `U6`/`U7` **ISO6761FQDWRQ1 / ISO6762FQDWRQ1**
are reinforced per DIN EN IEC 60747-17 (VDE 0884-17) and rated 2 MOPP at 250 Vrms (CSA IEC 60601-1) in the **DW-16** body. **A PCB layout can throw all of
that away.**

```
        HOST SIDE                 ‖ BARRIER ‖                ISOLATED / PATIENT SIDE
  J5 D6 U11 U9 U8 J1 D7           ‖  keep-  ‖         U1  U3  U4  U5  U10  Y1  D1-D5  D8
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
   (the star bond beside `U1`, about 5 mm off the right edge of the package body near its
   upper-right corner, at x 139.3, y 74.4), and to the host side **not at all**. `NB1` is on the isolated
   side; it is not a barrier crossing.
3. **Only `U2`, `U6` and `U7` sit across the line.** Every other part is wholly on one side.
   `U8` (IMU) is **host-side**, it is not patient-connected and must not drift across.
4. **Board creepage must be at least what the parts provide**, measured pin-to-pin across
   the gap on the finished board. When the package body is not wide enough on its own, the
   standard remedy is a **milled slot in the gap under the part**. No slot is needed here: the
   DW isolators span 8 mm on their own, the copper of `U2`'s pin 2 and pin 6 pads is 8.65 mm
   apart (calculated from the footprint: 10.16 mm between pad centres less half of each 1.508 mm
   pad), and the band
   holds no copper and no hole on any layer (`hardware/kicad/verify_gerber_barrier.py`).

> **The exact millimetre figure depends on what you are claiming.** As a research harness,
> match the components' own creepage and keep the keep-out clean. If IEC 60601-1 compliance
> is ever claimed, the 2×MOPP figures for 250 V working voltage are materially larger than
> an eyeballed gap.
>
> **The fab will build whatever you draw**, this is a layout rule, not a fab question, and
> no stackup choice substitutes for it.

### The figure, and the exception count

**The gap is ≥ 8 mm.** The isolators set it; the converter's data sheet states no figure:

| Part | Source | Creepage | Clearance |
|---|---|---|---|
| `U6`/`U7` ISO6761FQDWRQ1 / ISO6762FQDWRQ1 **DW-16** | SLLSFK2C Rev C | **> 8 mm** | **> 8 mm** |
| *(ISO776x **DBQ-16**, contrast)* | SLLSER1H Rev H §5.6 | > 3.7 mm | > 3.7 mm |
| `U2` IMB0105S12 | XP Power IMB01 data sheet, 30 April 2026, p. 2 | not stated | not stated |

For `U2` the data sheet gives 4000 VAC for 60 s (reinforced, 2 x MOPP at 300 Vrms), an
isolation capacitance of 20 pF typ (100 kHz, 1 V) and an isolation resistance of at least
10⁹ Ω at 500 VDC. The board keeps the same 8 mm band under it; its own pad copper is 8.65 mm
apart across the band (calculated, rule 4 above).

Rule 4 above is therefore a number: **8 mm, pin-to-pin across the gap, on the finished
board.** On the 64 mm board that is **12.5 % of its length**, an 8.000 mm band across the
full width. The DBQ row shows that the **DW** package choice is load-bearing.

**And the rule has NO EXCEPTIONS.** The EMC posture is *research harness, no claim*: no
capacitor is fitted across the barrier, and no input filter for the converter's surge and
EFT ratings is fitted either (see [7]). Rule 1 stands in its strictest form: **nothing
crosses, anywhere, on any layer.** The posture is recorded as a `DESIGN NOTE - EMC POSTURE`
block in `CONVEY.kicad_sch`.

> **Inference, flagged as inference.** TI rating the DW-16 isolators 2 MOPP at 250 Vrms
> *and* specifying more than 8 mm creepage and clearance is corroborating evidence that 8 mm
> is the right order for that condition. It is **not** a substitute for reading IEC 60601-1's
> own table if a compliance claim is ever made.

### What the board claims, and the mounting holes

**Isolation: 2 MOPP at 250 Vrms by component ratings** (IMB0105S12 at 300 Vrms, ISO776x
DW-16 at 250 Vrms, data sheets), limited by the lower of the two. The board is **not certified** and makes **no IEC 60601 claim**. The board
keeps an 8.000 mm copper-free band across its full 64 mm width on all four layers, checked
on the gerber plots by `hardware/kicad/verify_gerber_barrier.py`.

`H1`-`H4` are **unplated** M3 holes with a 4.0 mm copper keepout on all layers; they carry no
net. Unplated holes alone are not enough: if metal hardware linked a host-side and a
patient-side hole, about 1 mm of creepage would remain (design estimate). **Nylon screws,
standoffs and washers are required, at least at the patient-side holes `H3`/`H4`.**

---

## [7] Power

```
  J5 (JST PH, 2-pin) ──-> [5 V: USB power bank or 5 V adaptor]
     │
     ▼  V_IN            ← the only copper ahead of the protection; keep it short
    D6  A(pin2) ──-> K(pin1)     ← reverse protection. NOTE THE PIN ORDER, see below
     │
     ▼  V_IN_D
    U11 TPS259631 eFuse  ← current limit, UVLO/OVLO, inrush slope
     │
     ▼  V_IN_F  (reverse-protected, eFuse-switched)
     ├──────────────────────────────-> U9 ──-> V3V3_HOST      (host domain)
     │
     └──────────────────────────────-> U2 isolated DC-DC (pin 1, +Vin)
                                              │
                                              ▼  V_ISO_IN  (≥ 6.6 V, see below)
                                    ┌─────────┴─────────┐
                              U3 TPS7A4901-DGN     U4 TPS7A4901-DGN
                               R53/R54 324k/100k    R55/R56 178k/100k
                                    ▼                   ▼
                              AVDD_5V (5.024 V)    DVDD_3V3 (3.294 V)
```

### Input protection - `D6` and the `U11` eFuse

**There is no fuse; `U11` (TI TPS259631, SLVSET8A) does that job and more.** Design values
from the data-sheet equations (calculation): current limit **0.46 A** (`R63` = 2 kΩ),
under-voltage lock-out **4.17 V** rising and over-voltage lock-out **5.73 V** rising
(`R60`/`R61`/`R62` = 51 k / 5.6 k / 15 k, all 0.1 %), inrush slope 4.2 mV/µs (`C67` =
10 nF). The inrush slope charges `C46` + `C66` (32 µF on `V_IN_F`) at about 134 mA
(calculation, 32 µF × 4.2 mV/µs), while `U2` starts into its own output capacitors; the two
together may briefly reach the 0.46 A limit (calculation, not tested; to be scoped at the
first power-up, `10_bringup_plan.md`). A 9 V or 12 V adaptor therefore locks out instead of reaching `U9` (TLV702, 6 V
absolute maximum on `IN`) or `U2` (IMB0105S12, input range 4.5 V to 5.5 V; input surge 9 V
for 100 ms maximum, IMB01 p. 2). **Worst case, the OVLO trips at 5.83 V** (threshold range 1.17 V to
1.22 V, SLVSET8A p. 7; calculation), above the TLV702's recommended maximum input of 5.5 V
(absolute maximum 6 V, SLVSAG6D p. 4) and the IMB0105S12's input range of 4.5 V to 5.5 V (IMB01 p. 2): a voltage at `U11` between
5.5 V and the OVLO trip passes to `V_IN_F`, leaving `U9` and `U2` outside their recommended
conditions but inside the TLV702's absolute maximum. Use a 5 V supply. `D6` sits **ahead of
`U11`** because the TPS2596 has no reverse-polarity
protection of its own (its `IN` pin is rated down to −0.3 V only, SLVSET8A absolute maximum). `J5` is a JST **PH** header (2.0 mm pitch), a different series from the ZH patient
connectors `J3`/`J4` (1.5 mm), so that a patient plug does not fit the power input; that a ZH
plug cannot seat on the PH header is to be confirmed with real parts before ordering. The POWER LED
`D7` (red, via `R58`) shows `V_IN_F`; the STATUS LED `D8` (blue, via `R59`, on the isolated
side) shows that `DVDD_3V3` is up.

> ### WARNING: `D6` pin order
>
> **KiCad's `Device:D_Schottky` puts `K` on pin 1 and `A` on pin 2**, not the intuitive
> anode-first order. With the **cathode on the input** the diode blocks forward current
> entirely: **no power reaches the board.** The correct order, and the one in
> `CONVEY.net`, is **input → `A` (pin 2) → `K` (pin 1) → load** (`V_IN` → `D6.2`,
> `D6.1` → `V_IN_D`); the cathode band faces `U11`. Bring-up Step 0b
> (`10_bringup_plan.md`) checks it with a diode test.

**LDOs: `U3`/`U4` = TPS7A4901-DGN.** 3-36 V in, 150 mA, dropout 260 mV
at 100 mA, **15.4 µV_RMS** (10 Hz-100 kHz, at V_OUT = V_REF with C_NR/SS = 10 nF; 21.15 µV_RMS
at V_OUT = 5 V with C_NR/SS = C_FF = 10 nF), PSRR 72 dB at 120 Hz, all data-sheet figures.
Datasheet: SBVS121E Rev E (`DATASHEETS.md`).

> **The part is adjustable.** TPS7A4901 has no fixed-voltage option, so each isolated rail is
> set by a feedback divider per TI Eq. 5 (`R1 = R2 × (VOUT/VFB − 1)`, V_FB(nom) = 1.185 V) with Eq. 4's 5 µA
> stability floor met at 11.85 µA. `R54` is a 0.1 % part; `R53`, `R55` and `R56` are 1 %.
> `C52`/`C53` = 10 nF on `NR/SS` are the noise-reduction capacitors and set soft-start
> t_SS = 14 ms. `C69`/`C70` = 10 nF are the feed-forward capacitors across `R53`/`R55`
> (SBVS121E §9.1.4); they lower noise and raise low-frequency PSRR, and LDO stability with
> them fitted is confirmed only at bring-up. `C64`/`C65` (22 µF, 25 V, 0805) are the input
> capacitors; the data sheet asks for at least 2.2 µF at `IN`, and a 10 µF 0805 part keeps
> less than that at the 12 V nominal of `V_ISO_IN`. **Pin 7 is `DNC` and must not
> be routed to any net, including GND**, not the same as pin 3 (`NC`), which may be grounded.

**`V_ISO_IN` has a floor for optimal LDO performance.** SBVS121E: dropout headroom
`VIN − VOUT − VDO(max)` *"for optimal performance must be at least 1 V"*, VDO(max) = 600 mV at
150 mA:

```
V_ISO_IN ≥ 5.0 + 0.6 + 1.0 = 6.6 V
```

So `U2` **cannot** be a 5 V→5 V module, there is no headroom to regulate AVDD. `U2` is the
**XP Power IMB0105S12**: 5 V in, 12 V and 84 mA out nominal, unregulated (IMB01 data sheet,
30 April 2026). Its data sheet gives an initial set accuracy of ±3 % max, line regulation
of ±1.5 % max over the 4.5 V to 5.5 V input range and load regulation of ±10 % max from 10 %
to full load. Added as worst cases, `V_ISO_IN` stays between **about 10.3 V and 13.7 V**
(calculation, 12 V ± 14.5 %) while the load is at least 10 % (8.4 mA); the board's
estimated 24 to 32 mA (`11_part_selection.md` §5) is about 28 to 38 % of the rating. The `U2` input is `V_IN_F`,
below 5 V by the `D6` drop (about 4.65 V, estimate), which is inside the converter's input
range.

**Below 10 % load the data sheet gives no output voltage.** It states a minimum load of 10 %
*"required for regulation"* and that the converter *"may enter burst mode"* at 12 to 28 kHz
at light load (IMB01 p. 2). That condition exists at power-up, before the LDOs and the
ADS1299 draw current. `R66` (2.4 kΩ, 1206, `V_ISO_IN` to `AVSS`, **not fitted**) is a dummy
load for that case: fitted, it draws 5 mA and dissipates 60 mW at 12 V (calculation). `10_bringup_plan.md` Step 0c (*Isolated converter: start-up and light-load regulation*)
measures `V_ISO_IN` with the ADS1299 powered down and decides whether to fit it. The capacitors on `V_ISO_IN` are rated 25 V and the LDOs accept up to 36 V; the light-load
voltage itself is known only once the board is built. The capacitance on the rail (`C48`,
`C64`, `C65`: 54 µF nominal) is inside the converter's 220 µF maximum capacitive load
(IMB01 p. 1).

**The barrier is populated by default, not a DNP variant.** That is what makes a 5 V
adaptor acceptable as well as a power bank: an adaptor is mains-referenced, so a procedural
"power bank only during wear" control cannot deliver the requested flexibility.

Current budget, from §7.5 (ADS1299, normal mode, bias off):
```
I_AVDD  = 7.14 mA @ 5 V   = 35.7 mW
I_DVDD  = 1.00 mA @ 3.3 V =  3.3 mW
                            ───────
ADS1299 total               39.0 mW   (matches §7.5 "Power dissipation … 39 mW typ")
+ bias amplifier, oscillator, divider, isolators, IMU, host regulator → budget ≥ 250 mW
```
> This is a first-order estimate. The isolated DC-DC dominates the input-side figure and is
> not included here: the IMB0105S12 data sheet gives 80 % typical efficiency, and an input
> current of 50 mA at no load and 252 mA at full load, at 5 V in (IMB01 p. 1). At this board's
> light load its efficiency is not stated.

OpenHardwareExG puts a resettable fuse, an over-voltage crowbar and a Zener clamp on its
patient rails. CONVEY protects the input instead (`D6`, `U11`), and the patient rails are fed
only through `U2` and the two LDOs.

---

## [8] Generic digital interface

2.54 mm header `J1`, **not wired to any specific dev board's footprint**.

1×15, pin 1 to 15: `J1_3V3` · `GND_HOST` · `SPI_SCLK` · `SPI_MOSI` · `SPI_MISO` · `nCS` ·
`nDRDY` · `nRESET` · `nPWDN` · `START` · `CLKSEL_H` · `nCS_IMU` · `IMU_INT1` ·
`SPI_MISO_IMU` · `GND_HOST`

Pin 1 reaches `V3V3_HOST` only through the solder jumper `JP3`, **open by default**: the board
powers itself from `J5`, and a host 3.3 V output must not be tied onto the `U9` output. Only
signals and ground are shared with the host.

3.3 V logic compatibility is **confirmed, not assumed**: §7.3 "Recommended Operating
Conditions" gives **DVDD = 1.8 V min / 3.6 V max**; 3.3 V sits inside. `V_IH ≥ 0.8 × DVDD`,
`V_IL ≤ 0.2 × DVDD` (§7.5).

---

## [9] IMU

**ICM-42688-P**, host side. Shares `SPI_SCLK`/`SPI_MOSI` with the ADS1299, with its own
`nCS_IMU` (pulled up to `V3V3_HOST` by `R65`, so the IMU stays deselected until the host
drives the line) and its own data-out line `SPI_MISO_IMU`; `IMU_INT1` brought out.

**Why host side rather than with the ADS1299:** it keeps a switching digital device and its
supply currents out of the microvolt analog domain (an explicit requirement), and costs only
one isolator channel for the clock. Its SPI clock and data-in are the same host lines that
feed `U6`, so IMU transfers do toggle two isolator channels (with the ADS1299 deselected). It
is on the same PCB either way, so it still measures head motion.

Supply: `V3V3_HOST` (the `U9` LDO) with local 0.1 µF + 2.2 µF on VDD and 10 nF on VDDIO,
per DS-000347 version 1.6 §4.3 Table 11.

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
| **Coupling AC/DC** | **Neither** | CONVEY is DC-coupled throughout, so there is nothing to switch. An AC-coupling network would also need a DC-return path for each input. |
| **CLKSEL int/ext clock** | **Hardware pull-down + host line** - `R21` and `U7.14` | There is no CLKSEL jumper (`JP1` does not exist). The datasheet's requirement (a defined level at power-up, before firmware runs) is met **twice over**: `R21` 10 kΩ to `DGND`, and the **F-suffix isolator defaulting outputs LOW on power loss**. The host can raise it through `J1.11` if ever needed. A jumper would be redundant against a driven line |
| **Bias reroute / measure** | **Hardware** - `JP2` | Joins BIASOUT to BIASIN for the §9.3.2.4.1 options (bias drive rerouted to an input, or measured). The loop itself is closed by `R17`/`C20` and the electrodes. `BIASIN` may float when unused (SBAS499C §10.1.1, p. 61), and the reference firmware never sets `BIAS_MEAS` or selects a `BIASIN` multiplexer setting, so the shunt position has no effect on normal acquisition. Fit the shunt only to use those options |
| **Unused-input AVDD tie** | **None** (`R26`-`R41` do not exist) | §10.1.1 applies to *unused* inputs; **CONVEY uses all 8 channels** under CONVEY-MAP-1.0, so there are none |
| **SRB1/SRB2 unused tie** | **None** (`R42`/`R43` do not exist) | Both SRB pins are wired to electrodes (`J4`), so they are in use |
| **BIASREF bypass** | **Hardware** - `C45`, **DNP** | Footprint kept as an option; `BIASREF` is unused while `BIASREF_INT = 1`. Flagged with KiCad's `(dnp yes)` attribute, absent from the BOM, no solder paste. Four more unfitted footprints are bench-tuning positions: `C71` (bias loop), `C72`/`C73` (SRB1/SRB2), `C74` (clock); a fifth, `R66`, is the optional dummy load on `V_ISO_IN` ([7]) |
| Mode select (sEMG/EEG/ECG) | **Firmware - register sets only** | There is no mode-select header (`J6` does not exist): the electrodes sit at fixed sites, so a mode jumper has no use, and this table's own conclusion is that mode select is a register write. **GPIO1-4 are unused and pulled down**, which is the plain datasheet case (`05_netlist_table.md` §8). |

**One mode jumper: `JP2`.** (`JP3` is a solder jumper on the `J1` 3.3 V pin, open by default;
it selects nothing.) Designators a reader might look for:

| Designator | On the board |
|---|---|
| `JP1` CLKSEL strap | **Does not exist.** `R21` pull-down + host line via `U7.14`, which a person cannot leave in the wrong position |
| `JP2` BIASOUT-to-BIASIN link (value `BIAS_LOOP`) | **Present.** The one mode jumper; it joins BIASOUT to BIASIN and does not open or close the bias loop |
| `J6` GPIO/mode header | **Does not exist.** GPIO1-4 are unused and pulled down |
| `R26`-`R41`, `R42`/`R43` ties | **Do not exist.** All 8 channels and both SRB pins are used, so nothing is unused to tie off |

GPIO1-4 being unused means §6's ≥10 kΩ pull-down applies plainly, and `CLKSEL` has a defined
power-up level from two independent mechanisms.

---

## Design authority

The KiCad files in `hardware/kicad/` are the design: `CONVEY.kicad_sch` (schematic),
`CONVEY.net` (exported netlist: **156 components, 100 connected nets in 129 net entries**),
`CONVEY.kicad_pcb` (board) and the project libraries `CONVEY.pretty` / `CONVEY.3dshapes`. The
fabrication outputs are in `hardware/fab/`. `hardware/kicad/verify_board.py --gate` checks the
board against the schematic and runs DRC and ERC.

This specification gives the reasoning block by block; `05_netlist_table.md` mirrors
`CONVEY.net` pin by pin and is checked against it. **No part has a guessed pin**: every
pin was read from the part's own datasheet (`DATASHEETS.md`), including the isolated
DC-DC `U2` (XP Power IMB0105S12), whose SIP-7 pinout is not standardised between vendors.

> **`U10` is the TPS3808G30, not the G33.** Its threshold is the only difference; pinout,
> package and footprint are the same. The lowest `DVDD_3V3` the LDO accuracy (−2.5 %) and the
> 1 % divider allow is 3.171 V (design calculation). The G33's release level, V_IT + V_HYS
> (V_IT 3.07 V, threshold accuracy up to ±2 %, hysteresis up to 3 %, SBVS050M), can sit
> above that, so the board might never leave reset; the G30 (V_IT 2.79 V) keeps about 0.24 V
> of margin even at the worst-case threshold and hysteresis (calculation).
