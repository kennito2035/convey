# CONVEY Board Bring-Up Plan (check 6H)

> **Historical design document.** Written during the sEMG-first phase of the project, so it speaks of
> facial electrode sites as the use case. The acquisition chain it specifies is modality-agnostic -
> CONVEY records EEG, surface EMG or ECG by configuration and montage. Component counts, board
> dimensions and a few part values quoted here belong to that phase; the shipped design is described in
> `docs/TECH_REPORT.md` and `DESIGN_REVIEW.md`, and the KiCad files are the authority. Cross-references to
> documents not included in this repository point to internal working notes.

How to bring up CONVEY-S1-A when the boards arrive. Every step has an expected
value traceable to a datasheet section and a pass/fail criterion. Run in order, later
steps assume earlier ones passed.

Assumed configuration: `f_CLK = 2.048 MHz`, `f_DR = 4000 SPS`, gain 12, DC-coupled.

---

## Step 0 - Safety first: prove the isolation barrier exists

**Do this before any electrode touches skin, and before the board is ever connected to a
mains-derived adaptor.** Board unpowered, DMM on resistance / continuity.

| Measurement | Expected | Fail action |
|---|---|---|
| `GND_HOST` ↔ `AVSS` | **> 10 MΩ (open)** | **STOP.** The barrier is shorted. Do not power. Find the bridge. |
| `GND_HOST` ↔ `DGND` | **> 10 MΩ (open)** | **STOP.** |
| `V3V3_HOST` ↔ `DVDD_3V3` | **> 10 MΩ (open)** | **STOP.** |
| `AVSS` ↔ `DGND` | **< 1 Ω** (bonded at NB1, by design) | Missing star bond - fit NB1 |

> This is the check that makes "battery **or** AC-DC adaptor" safe. A board that fails it
> is a board that puts mains-referenced ground on a face. There is no workaround and no
> "probably fine".

### Step 0b - Input protection chain · **added 2026-07-26**

Still unpowered, DMM on diode-test / continuity. Added because **`D6` was found reversed in
the schematic** on 2026-07-26 (`12_late_verification.md` **D5**), a fault that ERC cannot
detect and that would have left every board completely dead. It is fixed in the design; this
step catches a **build** error of the same kind, and it costs thirty seconds.

| Measurement | Expected | Fail action |
|---|---|---|
| `J5.1` ↔ `V_IN` (the connector pin to the `D6` anode) | **< 1 Ω** | There is no fuse any more - `U11` (eFuse) limits current. An open here is a connector/solder fault |
| `V_IN` → `V_IN_D`, diode test **red on `V_IN`** | **~0.2-0.4 V** (forward, Schottky) | - |
| `V_IN` → `V_IN_D`, diode test **reversed** | **OL / open** | **`D6` is backwards.** If both directions read open, `D6` is reversed or dead - **the board will not power up at all**. Rework before going further |
| `V_IN_D` ↔ `V_IN_F` (across `U11`, unpowered) | **open / high** (the eFuse FET is off) | A short means `U11` is damaged or a solder bridge across pins 4/5 |
| `V_IN_F` ↔ `GND_HOST` | **not a short** | Find the short before applying power |

> **Orientation reminder, because it is genuinely counter-intuitive.** KiCad's
> `Device:D_Schottky` puts **`K` (cathode) on pin 1** and **`A` (anode) on pin 2**. Correct
> flow is **`J5` → `D6.A` (pin 2) → `D6.K` (pin 1) → `V_IN_D` → `U11` IN (pin 4) → `U11` OUT (pin 5) → `V_IN_F` → loads** . Check the
> package's cathode band points **toward the load**, not toward the connector.

Then power up on a **current-limited bench supply at 5 V, limit 300 mA**, before the adaptor
is ever used. Expect roughly 40-60 mA at idle. If it draws the full limit, stop.

**Step 0b, `U11` eFuse thresholds .** With the supply
current-limited to 300 mA, sweep the input slowly and watch `V_IN_F` (or the red POWER LED `D7`):

| Sweep | Expected (SLVSET8A thresholds through the 51k/5.6k/15k divider, after `D6`'s ~0.3 V drop at the connector) | Fail action |
|---|---|---|
| 0 → 5 V rising | `V_IN_F` appears when `V_IN_D` crosses **≈ 4.2 V** (UVLO rising 4.17 V) | no turn-on by 5 V: check `R60`-`R62` values / `U11` pin 3 |
| 5 → 6.5 V rising | `V_IN_F` drops to 0 when `V_IN_D` crosses **5.5-5.9 V** (OVLO, 5.73 V typ.) | no cut-off by 6.0 V at `V_IN_D`: **stop** - `U9`/`U2` are unprotected; check `R62` |
| back down | `V_IN_F` returns below **≈ 5.25 V** (95 mV hysteresis on the 1.2 V pin) | - |
| short `V_IN_F` to `GND_HOST` briefly | current limits at **≈ 0.46 A** (R63 = 2k), then thermal auto-retry every ~95 ms | no limiting: `R63` open → the ILM-open fault shuts the part down (that is also a PASS of a kind) |

A 9 V or 12 V adapter on `J5` is now survivable (input abs max 21 V), but do not make a habit of it, the
divider was sized for a 5 V supply and nothing downstream of `U11` sees more than the lock-out threshold.

---

## Step 1 - Power-up sequencing

Per **§11.1 "Power-Up Sequencing"**: *"Before device power up, all digital and analog
inputs must be low."* Then supply the clock, wait `t_POR`, then reset.

```
t_POR ≥ 2^18 × t_CLK = 262 144 / 2.048 MHz = 125.0 ms      (Table 30)
t_RST ≥ 2 × t_CLK     = 0.954 µs                              (Table 30)
after RESET release, wait 18 × t_CLK = 8.58 µs before commands
```

Reset must be issued after `t_POR` **or** after `V(VCAP1) > 1.1 V`, whichever is longer.
With a 100 µF VCAP1 the RC charge time dominates, **budget ≥ 150 ms** and verify:

| Measurement | Expected | Pass |
|---|---|---|
| AVDD_5V | 5.00 V | 4.75-5.25 V (§7.3) |
| DVDD_3V3 | 3.30 V | 1.8-3.6 V (§7.3) |
| AVDD1_5V (after FB1) | 5.00 V | within 50 mV of AVDD_5V |
| **V(VCAP1) rise to 1.1 V** | scope it | **must exceed 1.1 V before RESET is released** |
| VREFP − VREFN | - | see Step 3 |

---

## Step 2 - Device identity (proves SPI works before anything else)

Send `SDATAC`, then `RREG 0x00`.

```
ID register bit map (§9.6.1.1):
  [7:5] REV_ID, varies by die revision, MUST be masked off
  [4]   always 1
  [3:2] DEV_ID  = 11  → ADS1299-x
  [1:0] NU_CH   = 10  → 8-channel ADS1299

PASS:  (ID & 0x1F) == 0x1E
```

| Result | Meaning |
|---|---|
| `(ID & 0x1F) == 0x1E` | **PASS** - 8-channel ADS1299 responding |
| `(ID & 0x1F) == 0x1D` | An ADS1299-6 is fitted (NU_CH = 01) |
| `(ID & 0x1F) == 0x1C` | An ADS1299-4 is fitted (NU_CH = 00) |
| `0x00` or `0xFF` | SPI dead - check CS, SCLK, DIN/DOUT, and that `SDATAC` was sent first |

> Do **not** compare the whole byte against a literal. `REV_ID` is documented as *"subject
> to change without notice"*, so a full-byte compare will spuriously fail on a new die.

---

## Step 2b - `C15` piezoelectric check · **added 2026-07-26, takes two minutes** · **`C15` IS A POLYMER TANTALUM (Panasonic POSCAP 6TPE100MAZB, 100 µF / 6.3 V) - run this as a CONFIRMATION, not a decision**

**Why this exists.** `C15` (VCAP1, 100 µF) is **X5R** by decision on 2026-07-26, a class-2
ferroelectric dielectric. ADS1299 §11 warns that such capacitors are **piezoelectric**, that
the resulting noise appears on VCAP1, and that *"when using internal reference, noise on the
VCAP1 node results in performance degradation."* **CONVEY does use the internal reference**
(`CONFIG3 = 0xE0`). The earlier design call was C0G/tantalum for exactly this reason; the
decision reversed it and **deferred the question to this measurement.** Settle it here rather
than arguing it.

**The worry is specific:** a face-worn board is mechanically excited by the jaw, larynx and
head. Piezoelectric noise from that lands in the **20-500 Hz sEMG band** and would be
**correlated with articulation**, i.e. it could masquerade as signal to the decoder, which
is far worse than broadband noise.

**Setup.** Internal reference on, gain 12, 4000 SPS, **inputs shorted** (`CHnSET` = input
short, `0x51`, or physically short each pair) so anything recorded is board noise only.

| # | Do this | Expected - **PASS** | **FAIL** |
|---|---|---|---|
| 1 | Record 30 s, board completely still. This is the noise floor | Flat; matches the Step 5 noise figure | - |
| 2 | **Tap the PCB firmly near `C15`** with a fingernail, ~10 taps | No visible transient above the floor | Sharp spikes time-locked to each tap ⇒ **piezoelectric coupling confirmed** |
| 3 | Flex the board gently by hand (do not crack it) | No baseline shift | Baseline steps with flex |
| 4 | Mount on a head, record 30 s of **silent** articulation of the target vocabulary | Nothing above the floor on shorted inputs | Movement-correlated artifact ⇒ **the failure mode that matters** |

**Test 4 is the one that decides it.** Tests 2 and 3 are more severe than real use; passing 2
and 3 means 4 will pass. If 2 fails but 4 is clean, X5R is acceptable for this application -
record that finding, because it is the useful result.

**Status:** the board ships with the polymer tantalum fitted (BOM line `C15`, LCSC C79109);
the `+` silk beside pad 1 marks VCAP1 (positive). A reversed polymer tantalum on VCAP1 fails
short, confirm the polarity in the JLC rotation preview. If this test still fails with the
tantalum fitted, the coupling is not `C15`'s dielectric: look at the 1 µF X5R parts on VCAP2/3/4
(`C16`/`C17`/`C19`) and at cable microphonics.

Cheaper mitigations to try first if the artifact is marginal: a smaller case size (less
piezoelectric output), two 47 µF in parallel, soft-termination parts, or placing `C15` away
from board edges and flex zones.

---

## Step 3 - Reference and clock

| Check | How | Expected | Pass criterion |
|---|---|---|---|
| Internal reference enabled | `WREG CONFIG3 0xE0`, wait 150 ms | - | §7.5 start-up time 150 ms |
| VREFP − VREFN | DMM at the test point | **4.5 V** | ±0.2 % → 4.491-4.509 V (§7.5) |
| Master clock | Scope `U1.37` | **2.048 MHz** | ±100 ppm |
| **Divider output** | Scope **`U5.2`** (`Q_F`, TI naming; `Q5` in KiCad's) | **32.000 kHz** | must be exactly f_CLK/64. **This probe point was wrong** - it read `U5.7`, which is `Q_B` = f_CLK/4 = **512 kHz**. See the defect note in `05_netlist_table.md` §7 |
| DRDY rate | Scope, after `START` + `RDATAC` | **4000 Hz** | 4000 ± 1 Hz. **Was written 4096 Hz** - the superseded rate. A board behaving correctly would have *failed* this check |
| CLKSEL strap | DMM at `U1.52` | **0 V** | external-clock mode |

`CONFIG3 = 0xE0` decodes as `1110 0000`: `PD_REFBUF = 1` (enable internal reference
buffer), bits 6:5 = `11` (reserved, always write 3h), everything else 0. Per §9.3.1.3.4
the device *"wakes up in external reference mode"*, so this write is mandatory.

---

## Step 4 - Shorted-input noise floor  ← the headline measurement

```
WREG CONFIG1 0x92      // 4000 SPS
WREG CONFIG2 0xC0      // test signal off
WREG CONFIG3 0xE0      // internal reference
WREG CHnSET  0x51      // all channels: PD=0, GAIN=101(12), SRB2=0, MUX=001 input-short
START ; RDATAC ; capture ≥ 10 s
```

Expected, from **§8.1 Table 3, gain 12, 4 kSPS row** (our 4000 SPS is 2.4 % higher; white
noise scales as √f, so multiply by √1.024 = 1.012):

| Quantity | Datasheet | At 4000 SPS | In codes (LSB = 44.70 nV) |
|---|---|---|---|
| Input-referred noise | **0.65 µV_RMS** | 0.658 µV_RMS | **14.7 codes RMS** |
| Peak-to-peak | **4.53 µV_PP** | 4.58 µV_PP | 102 codes PP |

| Result | Verdict |
|---|---|
| ≤ 1.0 µV_RMS per channel | **PASS** - front end is quiet, within 1.5× of datasheet |
| 1.0-2.0 µV_RMS | **INVESTIGATE** - suspect VCAP1 dielectric, reference bypassing, or a switching supply coupling in |
| > 2.0 µV_RMS | **FAIL** |
| One channel much worse than the rest | Solder defect or damaged input on that channel |
| All channels correlated | Common-mode / reference / supply problem, not per-channel |

This measures the **ADC and its supplies only**, inputs are shorted internally, so the
front-end resistors and TVS are not in circuit. Step 8 measures the full path.

---

## Step 5 - Internal test signal

```
SDATAC
WREG CONFIG2 0xD0      // INT_CAL=1, CAL_AMP=0, CAL_FREQ=00
WREG CHnSET  0x55      // gain 12, MUX=101 test signal
RDATAC
```

`CONFIG2 = 0xD0` = `1101 0000`: bits 7:5 = `110` = 6h (always write 6h PASS), `INT_CAL = 1`,
`CAL_AMP = 0`, `CAL_FREQ = 00`.

```
amplitude = 1 × (VREFP − VREFN)/2400 = 4.5 / 2400 = 1.875 mV
codes     = (1.875 mV / 375 mV) × 2^23 = 0.005 × 8 388 608 = ±41 943 codes
frequency = f_CLK / 2^21 = 2 048 000 / 2 048 000 = 1.000 Hz exactly
```

> A pleasant consequence of choosing `f_CLK = 2.048 MHz`: the test signal lands on
> **exactly 1.000 Hz**, and at `CAL_FREQ = 01` exactly 2.000 Hz. Easy to confirm by eye.

| Check | Expected | Pass |
|---|---|---|
| Square-wave amplitude | ±41 943 codes | ±20 % → 33 554-50 332 |
| Frequency | 1.000 Hz | ±2 % |
| All 8 channels agree | - | spread < 5 % (§7.5 gain match between channels 0.2 %) |

At `CAL_AMP = 1` (`CONFIG2 = 0xD4`) the amplitude doubles to 3.75 mV → ±83 886 codes.

> **§7.5 lists the test signal as "±1, ±2 mV" and that is not what you will measure.**
> Those figures correspond to a 2.4 V reference (2.4/2400 = 1 mV) carried over from the
> ADS1298 family. The parameterised formula in §9.6.1.3 governs. Do not "fix" the board.

---

## Step 6 - Supply monitor and temperature sensor

**Gain must be 1** for both, the measured voltages far exceed the gain-12 full scale of
±375 mV and would saturate.

```
WREG CHnSET 0x03      // PD=0, GAIN=000(1), MUX=011 supply measurement
```

| MUX | Measures | Expected voltage | Expected codes (gain 1, FSR ±4.5 V) |
|---|---|---|---|
| `011` on ch 1,2,5,6,7,8 | (AVDD + AVSS)/2 | 2.500 V | 4 660 338 |
| `011` on ch 3,4 | DVDD / 4 | 0.825 V | 1 537 911 |
| `100` (temp) | temperature sensor | 145 mV @ 25 °C | 270 299 |

Pass: supply readings within **±2 %** (§7.5 "Reading error … 2 %").

Temperature conversion, from §7.5 (145 mV at T_A = +25 °C, coefficient 490 µV/°C):
```
T(°C) = (V_measured[µV] − 145 000) / 490 + 25
```
Pass: reads within ±5 °C of ambient. This is a functional check, not a calibrated
thermometer.

---

## Step 7 - Lead-off detection

```
WREG LOFF     0x04     // COMP_TH=000 (95%/5%), ILEAD_OFF=01 (24 nA), FLEAD_OFF=00 (DC)
WREG CONFIG4  0x02     // PD_LOFF_COMP=1, enable comparators
WREG LOFF_SENSP 0xFF
WREG LOFF_SENSN 0xFF
WREG CHnSET   0x50     // normal electrode input, gain 12
```

| Condition | `LOFF_STATP` / `LOFF_STATN` | Verdict |
|---|---|---|
| No electrodes connected | **all bits set** | PASS |
| All electrodes on skin, good prep | **all bits clear** | PASS |
| One electrode lifted | only that channel's bit sets | PASS - proves per-channel resolution |
| Bits stay clear with nothing connected | **FAIL** - comparators not enabled, or `CONFIG4` not written |
| Bits stay set with good contact | Check skin prep and gel before suspecting the board; then check the 5.11 kΩ series resistors |

Status bits arrive in the 24-bit header of every `RDATAC` frame, no extra transaction.

**Bias lead-off** (`CONFIG3.BIAS_STAT`, read-only) is only meaningful at power-up: §9.3.2.4.4
states *"During normal operation, the ADS1299-x BIAS lead-off at power-up function cannot
be used because the BIAS amplifier must be powered off."* Check it before enabling the
bias amplifier, not after.

---

## Step 8 - Full-path measurement with electrodes

The first measurement that exercises the TVS, the 5.11 kΩ series resistors, the RC
network, and the bias loop together.

```
WREG CONFIG3 0xEC      // internal ref + BIASREF_INT=1 + PD_BIAS=1 (bias amp ON)
WREG BIAS_SENSP <active channel mask>
WREG BIAS_SENSN <active channel mask>
WREG CHnSET  0x50      // normal input, gain 12
```

`CONFIG3 = 0xEC` = `1110 1100`: `PD_REFBUF=1`, reserved `11`, `BIAS_MEAS=0`,
`BIASREF_INT=1`, `PD_BIAS=1`, `BIAS_LOFF_SENS=0`, `BIAS_STAT=0` (read-only).

| Check | Expected | Notes |
|---|---|---|
| DC offset per channel | **< ±150 mV** | Electrode half-cell. > ±225 mV (60 % FS) means the host software will reject the window - see `08_stage2_contract.md` §4 |
| Resting noise, electrodes on skin, subject still | 2-10 µV_RMS | Dominated by the skin, not the board. Much higher than Step 4 is normal |
| 50/60 Hz component | should **fall visibly** when the bias amp is enabled | This is the test that proves the bias loop is working. Toggle `PD_BIAS` and compare. |
| Jaw clench on a masseter channel | clear burst, well inside ±375 mV | Confirms polarity and gain |
| Bias loop stability | **no oscillation** on BIASOUT | Scope it. If it rings, move the pole via `R17`/`C20` - see the conflict on 220 kΩ vs 330 kΩ in `07_confidence_and_conflicts.md` C2 |

---

## Step 8B - Select the bias-loop feedback network (decision D1)

Added 2026-07-25; **CORRECTED 2026-08-22 **, this passage was stale since
Decision D1 was reversed. **As built, `R17`/`C20` ship as 1 MΩ ∥ 1 nF C0G**
(pole 159 Hz), the value TI named in the E2E answers (`ti_e2e_answers_2026-08-04.md`:
cutoff ≤ ~180 Hz so 2-3 mains harmonics stay inside the loop; the EVM's 40 Hz was called
*"less effective at cancelling powerline interference"*). Tier-1 neighbour: the ADS1299
datasheet's own example is 1 MΩ ∥ 1.5 nF, SBAS499C Fig. 34 (p. 29), 106 Hz. Alternates if
the loop rings: 1 MΩ ∥ 1.5 nF (106 Hz) or the EVM's 392 kΩ ∥ 0.01 µF (40.6 Hz, SLAU443B
Fig. 58). **The "3-pad footprint" never existed on the board**, R17 is a 2-pad 0402 and
C20 a 2-pad 0603; retuning is a part swap. Conflict C18 / decision D1 history in
`05_netlist_table.md` §BIAS.

```
Poles:  1 MΩ  ∥ 1 nF     → 159.2 Hz      (as-shipped)
        1 MΩ  ∥ 1.5 nF   → 106.1 Hz      (datasheet example, alternate)
        392 kΩ ∥ 0.01 µF →  40.6 Hz      (EVM value, conservative alternate)
```

**Measure the load first, this step is a design calculation, not a coin-flip.**

TI's stated method is to place the compensation zero `f = 1/(2π·R17·C20)` **near the pole
created by the cable and electrode load**, because *"the body, cable impedances and
parasitics, and input signal chain become part of the BIAS amplifier feedback loop."* TI
also bounds the loop: **keep bias-loop bandwidth under 1 kHz.** Both candidate networks
comply (106 Hz and 40.6 Hz), so the bound does not decide it, the load does.

| Measure first | How | Why |
|---|---|---|
| **Electrode + lead impedance at 10-100 Hz**, on the actual electrodes and lead length you will use | Lead-off current source (`LOFF` at 6 nA / 24 nA) and read the resulting offset, or an LCR meter across an electrode pair on skin | This sets the load pole. **Dry and gel electrodes differ by an order of magnitude** - dry can be hundreds of kΩ, gel a few kΩ |
| Lead capacitance | LCR on the harness, electrode end open | Adds to the load pole |

Then compute the load pole and pick the network whose zero sits nearest it. **If the load
pole lands well below 100 Hz, likely with dry electrodes and long leads, the 40.6 Hz
network is the principled choice as well as the conservative one.**

Run Step 8 to completion on the as-shipped network, then swap and repeat, and use the
measurements below to confirm the calculation.

| Check | As-shipped (392 k ∥ 10 n) | Alternate (1 M ∥ 1.5 n) | Decide on |
|---|---|---|---|
| Oscillation on BIASOUT | none | none | Any ringing **disqualifies** that network outright - stability beats every other criterion |
| 50/60 Hz rejection, `PD_BIAS` toggled | measure the drop in dB | measure the drop in dB | Larger drop wins |
| Settling after electrode disturbance (lift and reseat one electrode) | expect ≈ 2.6× slower | faster | **This is the trade.** Time to return within ±10 % of the resting DC offset |
| Recovery after jaw clench / large motion artifact | no rail-sticking | no rail-sticking | Either failing here disqualifies it |

**Pass criterion:** whichever network rejects mains at least as well *and* settles inside
the designer's tolerance for re-seating delay. If both pass, **keep 392 kΩ ∥ 0.01 µF** -
it is the value on TI's own board and the more conservative stability target.

> **Record the result in `07_confidence_and_conflicts.md` C18 and close it.** This is the
> only conflict in the register that a measurement on your own board can settle, C2 cannot
> be, because those resistors are inside the chip.

---

## Step 9 - IMU and clock synchronisation

| Check | Expected | Pass |
|---|---|---|
| IMU responds | `WHO_AM_I` | `0x47` (DS-000347 v1.6, the copy listed in `DATASHEETS.md`); re-check against any newer datasheet before assuming |
| CLKIN present at the IMU | 32.000 kHz | scope it at the pin, after the isolator |
| `RTC_MODE` (bank 0, `0x4D`, bit 2) | set to 1 | §12.7 |
| `INTF_CONFIG5` (bank 1, `0x7B`) bits 2:1 `PIN9_FUNCTION` | `10` = CLKIN | §12.7 |
| **FIFO timestamp interval at ODR 1 kHz**, `TMST_RES = 0` | raw value toggles **976 / 977 µs**; `976.5 × 32.768/32 = 1000 µs` | version 1.6 §12.7, which gives the factor as `32.768 / RTC Frequency`. **If you instead see it toggling 937/938, CLKIN is not being used** - the device has fallen back to its internal oscillator and the sync scheme is silently not working |
| **FIFO timestamp with `TMST_RES = 1`** | **exactly 32 counts** per sample at ODR 1 kHz | version 1.6 §12.7: resolution becomes 1 RTC clock period, so `1/32 kHz × 32 = 1000 µs` with **no fractional scaling at all**. Prefer this mode. |
| Long-run drift | count IMU samples against ADS1299 frames over 10 min | ratio must stay constant to < 100 ppm; any linear drift means the shared clock is not shared |

> That 976/977-vs-937/938 distinction is the single most useful diagnostic on this board:
> it tells you whether the IMU is genuinely locked to the ADS1299 clock domain or has
> quietly reverted to free-running. **Log it at every session start.**

---

## Step 10 - Acquisition configuration freeze

Once Steps 0-9 pass, stamp and freeze:

1. Firmware reports `CONVEY-ACQ-2.0.0-A` to a `VERSION` command.
2. Every recording header carries that string plus the register dump actually in force.
3. Photograph the harness on the subject and record electrode positions.
4. **From this point the `major`-class parameters in `08_stage2_contract.md` §9 are
   frozen.** Changing one means recollecting the corpus.

---

## Instruments needed

- DMM with ≥10 MΩ input impedance (Step 0 is the reason for the impedance requirement)
- Oscilloscope, ≥10 MHz, for the clock chain, DRDY, and bias-loop stability
- Ag/AgCl electrodes and conductive gel
- A host running the acquisition firmware with raw-frame logging
- **Battery power for the host during Step 8 onward**, even though the barrier makes
  adaptor operation safe, belt and braces while the barrier is newly built and unproven
