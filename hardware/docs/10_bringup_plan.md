> [Rev 53 M8 acquisition contract](08_acquisition_contract.md): The default M8 firmware uses eight positive inputs, shared SRB1 and separate BIAS, with a 1 kHz IMU target and active lead-off disabled. This supersedes old acquisition defaults and body tests. Fixtures only until independent electrical safety review.

# CONVEY Board Bring-Up Plan

> **Design document, written before the board exists.** It uses facial sEMG as its worked use
> case. The acquisition chain it specifies is modality-agnostic: CONVEY records EEG, surface EMG
> or ECG by configuration and montage. The part values and expected values below are those of the
> current board (hardware Rev 53). The design is described in [`docs/TECH_REPORT.md`](../../docs/TECH_REPORT.md) and
> [`DESIGN_REVIEW.md`](DESIGN_REVIEW.md), and the KiCad files in `hardware/kicad/` are the authority.

How to bring up the CONVEY board once it is built. Nothing in this plan has been run yet: the board has
not been fabricated. Every step has an expected value, either traceable to a datasheet section or
calculated from the schematic values (marked "design value" or "estimate"), and a pass/fail criterion.
Run in order, later steps assume earlier ones passed.

Three things can only be settled on a real board: the stability of the bias loop with real electrodes,
the noise floor, and the stability of the two LDOs with their 10 nF feed-forward capacitors. The
regulation of the isolated DC/DC converter at light load is a fourth bench question (Step 0c). The board
carries five unfitted footprints for what only the bench can show (the 0402 capacitors `C71` to `C74`
and the 1206 dummy load `R66` on the isolated supply); the step that needs each one says when to fit it. The four layers are signal / planes AVSS and GND_HOST / planes
DGND and V3V3_HOST / signal: every signal runs on the top or the bottom layer, so every signal can be
probed, or cut and patched. Board
positions below are KiCad board coordinates in mm, as in `hardware/kicad/CONVEY.kicad_pcb`.

Assumed configuration: `f_CLK = 2.048 MHz`, `f_DR = 4000 SPS`, gain 12, DC-coupled. The reference
firmware in [`firmware/`](../../firmware/README.md) follows the power-up sequence of this plan.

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
| `J1.1` ↔ `V3V3_HOST` (across `JP3`) | **open** (`JP3` is a solder jumper, open by default) | A short means `JP3` was bridged: open it, unless the host has no 3.3 V supply of its own. Never feed a host 3V3 output into `J1.1` |
| Mounting hardware at `H1` to `H4` | nylon screws, standoffs and washers at least at the patient-side holes `H3`/`H4`; no metal path from a host-side hole (`H1`/`H2`) to a patient-side hole | Replace metal hardware before power. The holes are unplated, but metal hardware linking a host-side and a patient-side hole leaves only about 1 mm of creepage across the barrier |

> This is the check that makes "battery **or** AC-DC adaptor" safe. A board that fails it
> is a board that puts mains-referenced ground on a face. There is no workaround and no
> "probably fine".

**`JP2` (2-pin header with a shunt).** `JP2` joins `BIASOUT` to `BIASIN`, a multiplexer input of the
ADS1299. It is not part of the bias loop: the loop is closed by `R17`/`C20` and the electrodes. The
shunt only matters for the two `BIASIN` options of SBAS499C §9.3.2.4.1 and §9.3.2.4.2 (pp. 28-29):
routing the bias signal to an electrode (`MUX` = `110` or `111`), or measuring it on a channel
(`MUX` = `010` with `BIAS_MEAS` = 1). The reference firmware sets neither, so the shunt position has no
effect on normal acquisition or on any step of this plan. Leave the shunt off, or parked on one pin
(design choice): `BIASIN` may float when unused (SBAS499C §10.1.1, p. 61). Fit it only for a firmware
that uses one of those options.

### Step 0b - Input protection chain

Still unpowered, DMM on diode-test / continuity. A reversed `D6` is a fault that ERC cannot detect
and that would leave the board completely dead; this step catches that build error, and it costs
thirty seconds.

| Measurement | Expected | Fail action |
|---|---|---|
| `J5.1` ↔ `V_IN` (the connector pin to the `D6` anode) | **< 1 Ω** | An open here is a connector/solder fault. There is no fuse: `U11` (eFuse) limits current |
| `V_IN` → `V_IN_D`, diode test **red on `V_IN`** | **~0.2-0.4 V** (forward, Schottky) | - |
| `V_IN` → `V_IN_D`, diode test **reversed** | **OL / open** | **`D6` is backwards.** If both directions read open, `D6` is reversed or dead - **the board will not power up at all**. Rework before going further |
| `V_IN_D` ↔ `V_IN_F` (across `U11`, unpowered) | **open / high** (the eFuse FET is off) | A short means `U11` is damaged or a solder bridge across pins 4/5 |
| `V_IN_F` ↔ `GND_HOST` | **not a short** | Find the short before applying power |

`J5` is a JST PH 2-pin header (2.0 mm pitch). The electrode leads on `J3`/`J4` end in JST ZH plugs
(1.5 mm pitch), which cannot mate with it. Before the first power-up, check with a real ZH plug that it
does not seat on `J5`, even partly.

`J5` runs along the left board edge. Pin 1 (5 V) is the upper pin, toward the mounting hole `H1`;
pin 2 (GND) is the lower one. The silkscreen reads `5V` above the connector and `GND` below it. Check
the polarity of the power lead against this before the first power-up: `D6` blocks a reversed lead,
and the board then stays dark.

> **Orientation reminder, because it is genuinely counter-intuitive.** KiCad's
> `Device:D_Schottky` puts **`K` (cathode) on pin 1** and **`A` (anode) on pin 2**. Correct
> flow is **`J5` → `D6.A` (pin 2) → `D6.K` (pin 1) → `V_IN_D` → `U11` IN (pin 4) → `U11` OUT (pin 5) → `V_IN_F` → loads**. Check the
> package's cathode band points **toward the load**, not toward the connector.

Then power up on a **current-limited bench supply at 5 V, limit 300 mA**, before the adaptor
is ever used. Expect roughly 80-150 mA at idle (estimate: the isolated DC/DC converter `U2`, an XP
Power IMB0105S12, draws 50 mA with no load at 5 V, data sheet, plus the isolated loads through it and
the host-side loads; record the measured value). If it draws the full limit, stop. Keep the source at
5.0 V: a 4.75 V source leaves about 4.4 V at the `U2` input after `D6` and `U11` (estimate), below the
4.5 V minimum of `U2` (4.5-5.5 V, data sheet). The eFuse ramps `V_IN_F` at 4.2 mV/µs (`C67` = 10 nF on
dVdt, SLVSET8A §8.3.3.1, pp. 21-22), so charging the 32 µF on `V_IN_F` (`C46` 10 µF, `C66` 22 µF) takes
about 134 mA (calculated). `U2` starts at the same time and charges about 54 µF on its output, so the
input current may briefly pass the 300 mA supply limit and approach the 0.46 A limit of the eFuse
(calculated); Step 0c scopes this. Apart from that start-up peak, no step of this plan expects more
than 300 mA from the supply except the short-circuit row of the table below, which raises the limit
for that row only.

**Step 0b, `U11` eFuse thresholds.** With the supply current-limited to 300 mA, sweep the input
slowly and watch `V_IN_F` (or the red POWER LED `D7`):

| Sweep | Expected (SLVSET8A thresholds through the 51k/5.6k/15k divider, design values; `V_IN_D` is about 0.3 V below the connector because of `D6`) | Fail action |
|---|---|---|
| 0 → 5 V rising | `V_IN_F` appears when `V_IN_D` crosses **≈ 4.2 V** (UVLO rising, 1.2 V × 71.6 k / 20.6 k = 4.17 V) | no turn-on by 5 V: check `R60`-`R62` values / `U11` pin 3, and `R63`: with `R63` open the current limit is 0 A and an open ILM pin shuts the part down (SLVSET8A p. 6 and Table 3, p. 25) |
| 5 → 6.5 V rising | `V_IN_F` drops to 0 when `V_IN_D` crosses **5.58-5.83 V** (OVLO, 1.2 V × 71.6 k / 15 k = 5.73 V typical; the window is the 1.17-1.22 V threshold range with the 0.1 % divider) | no cut-off by 6.0 V at `V_IN_D`: **stop** - `U9`/`U2` are unprotected; check `R62` |
| back down | `V_IN_F` returns below **≈ 5.25 V** (OVLO falling threshold 1.1 V × 71.6 k / 15 k) | - |
| short `V_IN_F` to `GND_HOST` for about 1 s, with the source back at 5.0 V and its current limit raised to **0.8 A for this row only** (above the eFuse limit, below the 1 A rating of `D6`); set it back to 300 mA afterwards | the supply stays in constant-voltage mode: it never reaches its 0.8 A limit. `U11` holds the current at or below its limit, **0.46 A** (903 / `R63` + 0.0112 A with `R63` = 2.00 k, Equation 5, p. 22; about 0.43-0.50 A from the accuracy plot, Figure 21, p. 13; design values). With the output at 0 V the limit folds back to a lower current (Figure 50, p. 24; the data sheet plots the fold-back current only for other `R63` values, Figures 22 and 23, p. 13, so record what you see). If the junction reaches thermal shutdown (157 °C, p. 7), the output switches off and turns on again 95 ms (typical, p. 8) after the junction has cooled by 11.5 °C (pp. 7 and 24): current pulses on the scope. A steady fold-back current and a train of pulses are both a PASS | the supply reaches its 0.8 A limit (constant-current mode): `U11` is not limiting. Remove the short and check `R63` for a short or a low value: with the ILM pin shorted to ground the part only trips as a 1.5 A circuit breaker (I_CB, p. 6), above this supply limit |

Connect nothing but a 5 V source to `J5`. The eFuse locks out above about 5.6-5.8 V at DC, but
hot-plugging a 12 V adapter can ring well above 12 V (estimate) and past the 21 V absolute maximum of
the eFuse input (data sheet); the lock-out does not cover that overshoot, and there is no TVS on
`V_IN_D`.

### Step 0c - Isolated converter: start-up and light-load regulation

`U2` (XP Power IMB0105S12) is an unregulated converter. Its data sheet asks for at least 10 % load
(8.4 mA of its 84 mA) for regulation, gives no output voltage below that, and allows burst mode at 12
to 28 kHz at light load (IMB01 data sheet, 30 April 2026, p. 2). The isolated side draws about 24 to 32 mA
with the ADS1299 running (estimate, [`11_part_selection.md`](11_part_selection.md) §5), but much less while the ADS1299 is powered down. `R66`, an
unfitted 1206 footprint from `V_ISO_IN` to AVSS under `C48` (x 111.4, y 72.95), is a dummy load for
the case where this step finds the rail out of regulation. Bench supply at 5.0 V, limit 300 mA, no electrodes connected.

Use one probe ground at a time: on a scope whose channels share a ground, a probe ground on
`GND_HOST` and another on AVSS would join the two sides of the barrier through the scope.

| # | Do this | Expected | Fail action |
|---|---|---|---|
| 1 | Scope `V_IN_F` at `C66` pad 1 (x 110.35, y 58.45, beside `U2` pins 1 and 2; probe ground on `C66` pad 2, `GND_HOST`) during the first power-up | `V_IN_F` rises and stays up. The eFuse charges 32 µF on `V_IN_F` while `U2` starts into about 54 µF on `V_ISO_IN` (`C48`, `C64`, `C65`), so the start may be briefly current-limited (calculated, Step 0b). One short limited start that then completes is a PASS | `V_IN_F` collapsing and restarting again and again (about every 95 ms if the eFuse is cycling, SLVSET8A p. 8): switch off and record the waveform |
| 2 | With the ADS1299 powered down (`nPWDN` low; with no host connected, tie J1 pin 9 to J1 pin 2, `GND_HOST`), measure `V_ISO_IN` across `C48` (pad 1 `V_ISO_IN` at x 109.9, pad 2 AVSS at x 112.9, y 70.5) with the DMM, and its ripple on the scope at 20 MHz bandwidth, probe ground on the `C48` AVSS pad | about **12 V** (data-sheet nominal), a steady ripple near 60 kHz (typical switching frequency, data sheet). For scale, the data sheet gives at most 75 mV pk-pk ripple and noise at 20 MHz bandwidth with a 0.1 µF capacitor, from 10 % load | above **14 V**, or ripple in bursts (packets at 12 to 28 kHz instead of a steady waveform near 60 kHz): go to item 3 |
| 3 | Only if item 2 failed: fit `R66` = 2.4 kΩ, 1206, rated 0.25 W (5 mA and 60 mW at 12 V, calculated), then repeat item 2 | as item 2 | still above 14 V or bursting: record both readings before going on |
| 4 | After Step 1, with the ADS1299 running, measure `V_ISO_IN` and its ripple again in the same way | about 12 V, steady ripple | record both readings |

14 V marks a converter that is not regulating; it is not a damage limit. The capacitors on `V_ISO_IN`
are rated 25 V (`C48`, `C64`, `C65`), and the LDOs `U3`/`U4` accept up to 36 V at their input
(SBVS121E, p. 1).

---

## Step 1 - Power-up sequencing

Per **§11.1 "Power-Up Sequencing"**: *"Before device power up, all digital and analog
inputs must be low."* Then supply the clock, wait `t_POR`, then reset.

```
t_POR ≥ 2^18 × t_CLK = 262 144 / 2.048 MHz = 128.0 ms      (Table 30)
t_RST ≥ 2 × t_CLK     = 0.977 µs                              (Table 30)
after RESET release, wait 18 × t_CLK = 8.79 µs before commands
```

Reset must be issued after `t_POR` **or** after `V(VCAP1) > 1.1 V`, whichever is longer. VCAP1
charges through the 9.8 kΩ resistor of the internal reference (R1 in SBAS499C Figure 25) into `C15`
= 100 µF: a time constant of about 0.98 s (design estimate from the data-sheet resistor and the part
value). The charge is expected to start only when `nPWDN` is released, because in power-down all
on-chip circuitry is off (§9.4.3). So hold `nPWDN` and `nRESET` low at power-up, release `nPWDN`, then
wait **at least 4 s** before the reset pulse; the reference firmware does this
(`ads::POWERUP_WAIT_MS`). Measure the VCAP1 rise here: once that measurement exists, the wait can be
set to 1.5 times the measured time from `nPWDN` release to 1.1 V. The `U10` supervisor delay is only
0.75-1.75 ms (`C54` = 100 pF on `CT`, SBVS050M switching characteristics) and does not cover this wait.

| Measurement | Expected | Pass |
|---|---|---|
| AVDD_5V | **5.02 V** (design value: 1.185 V × (1 + 324 k / 100 k), `V_FB` from SBVS121E) | 4.75-5.25 V (§7.3) |
| DVDD_3V3 | **3.29 V** (design value: 1.185 V × (1 + 178 k / 100 k)) | 1.8-3.6 V (§7.3) |
| AVDD1_5V (after FB1) | same as AVDD_5V | within 50 mV of AVDD_5V |
| **V(VCAP1) rise to 1.1 V** | scope it from the `nPWDN` release (expect a time of the order of a second, not milliseconds) | **must exceed 1.1 V before RESET is released**; record the time for the firmware wait |
| VCAP2, VCAP3, VCAP4 DC | DMM at `C16`, `C17`/`C18`, `C19` to AVSS, after the device is out of power-down | record the three values; a value near 0 V or near AVDD points at a missing or shorted capacitor |
| LDO output stability | scope `AVDD_5V` at `U3` pin 1 and `DVDD_3V3` at `U4` pin 1, AC coupled, while switching a load step (for example `START`/`RDATAC` on and off) | no sustained ringing or oscillation. `C69`/`C70` (10 nF feed-forward across `R53`/`R55`, SBVS121E §9.1.4) are fitted, and `C11` (the `U4` output capacitor) returns to AVSS at `U4`. If an output rings, record it and repeat with that feed-forward capacitor removed: an experiment, not a known fix |
| `ISO676x-Q1` isolator ramp (`U6`/`U7`) | scope `nPWDN_ISO` and `nRESET_ISO` on the isolated side during power-up ramp through 1.05 to 2.25 V (`SLLSFK2C` Table 8-2 note 2) | clean low state once `DVDD_3V3` crosses 2.25 V (well before `U10` enables `Y1` at 2.79 V and before firmware releases `nPWDN` after `RAILS_SETTLE_MS`) |
| `V_ISO_IN` with the ADS1299 running | DMM and scope across `C48`, as in Step 0c item 2 | about 12 V, steady ripple; record both readings (Step 0c item 4) |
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

## Step 2b - `C15` piezoelectric check · takes two minutes · run it as a CONFIRMATION

**Why this exists.** ADS1299 §11 warns that class-2 ceramic capacitors (X7R, X5R and similar) are
ferroelectric and **piezoelectric**, that this can appear as electrical noise coming from the
capacitor, and that
*"when using internal reference, noise on the VCAP1 node results in performance degradation."*
**CONVEY does use the internal reference** (`CONFIG3 = 0xE0`). For that reason `C15` (VCAP1, 100 µF)
is a polymer tantalum (Panasonic POSCAP 6TPE100MAZB, 100 µF / 6.3 V), a non-ferroelectric part, as the
data sheet recommends for boards that see vibration. This step confirms that no motion couples into the
measurement through `C15` or any other part.

**The worry is specific:** a face-worn board is mechanically excited by the jaw, larynx and
head. Piezoelectric noise from that lands in the **20-500 Hz sEMG band** and would be
**correlated with articulation**, i.e. it could masquerade as signal to the decoder, which
is far worse than broadband noise.

**Setup.** Internal reference on, gain 12, 4000 SPS, **inputs shorted** (`CHnSET` = input
short, `0x51`, or physically short each pair) so anything recorded is board noise only.

| # | Do this | Expected - **PASS** | **FAIL** |
|---|---|---|---|
| 1 | Record 30 s, board completely still. This is the noise floor | Flat; matches the Step 4 noise figure | - |
| 2 | **Tap the PCB firmly near `C15`** with a fingernail, ~10 taps | No visible transient above the floor | Sharp spikes time-locked to each tap ⇒ **piezoelectric coupling confirmed** |
| 3 | Flex the board gently by hand (do not crack it) | No baseline shift | Baseline steps with flex |
| 4 | Mount on an isolated mechanical vibration fixture (hold all human/head mounting until independent electrical safety review), record 30 s of simulated motion on shorted inputs | Nothing above the floor on shorted inputs | Movement-correlated artifact ⇒ **the failure mode that matters** |

**Test 4 is the one that decides it.** Tests 2 and 3 are more severe than real use; passing 2
and 3 means 4 will pass. If 2 fails but 4 is clean, the coupling is acceptable for this application -
record that finding, because it is the useful result.

**Polarity:** the `+` silk beside pad 1 marks VCAP1 (positive). A reversed polymer tantalum on VCAP1
fails short: confirm the polarity in the JLC rotation preview. If this test fails with the tantalum
fitted, the coupling is not `C15`'s dielectric: look at the 1 µF X5R parts on VCAP2/3/4
(`C16`/`C17`/`C19`) and at cable microphonics. If a ceramic part turns out to be the source, a smaller
case size (less piezoelectric output), a soft-termination part, or a non-ferroelectric part in its
place are the remedies to try.

---

## Step 3 - Reference and clock

| Check | How | Expected | Pass criterion |
|---|---|---|---|
| Internal reference enabled | `WREG CONFIG3 0xE0`, wait 150 ms | - | §7.5 start-up time 150 ms |
| VREFP − VREFN | DMM across `C13` (pad 1 = VREFP, pad 2 = AVSS = VREFN); there is no VREFP test pad | **4.5 V**; §7.5 gives an accuracy of ±0.2 % as a typical value only (4.491-4.509 V), with no minimum or maximum | **4.455-4.545 V** (±1 %, a design choice for this check: five times the typical figure). Record the value: the reference sets the LSB size, so use it to scale the data. Outside ±1 %: check `C13`, AVDD and `CONFIG3` |
| VREFP cold and warm | DMM across `C13` within 1 min of power-up, then again after 30 min running | **4.5 V** both times; a drift of 35 ppm/°C (§7.5, typical) is about 0.16 mV/°C, so about 3 mV for a 20 °C warm-up (estimate) | both inside 4.455-4.545 V; record the drift |
| Master clock | Scope `U1.37` | **2.048 MHz** | ±100 ppm |
| Clock levels at `U1.37` | Scope, DC coupled, short ground spring | high **≥ 0.8 × DVDD** (2.64 V at 3.30 V), low **≤ 0.2 × DVDD** (0.66 V); never above DVDD + 0.1 V or below −0.1 V (§7.5, digital input levels) | outside these: check `R50` (330 Ω, in series from `Y1`) and that no second driver is on the clock net (`CONFIG1` bit 5, `CLK_EN`, must be 0; the reference firmware refuses it). Overshoot past the limits or ringing through the thresholds: fit `C74`, below |
| Clock high level at `U1.37` | Same scope view, flat top of the waveform | **near DVDD** (a CMOS output, typical; estimate) | **≥ 2.64 V**. On paper the margin is 0.1 × DVDD: the `Y1` V_OH minimum is 0.9 × V_DD at 15 pF (SCTF data sheet, p. 1) and the ADS1299 V_IH minimum is 0.8 × DVDD (§7.5), both on `DVDD_3V3`, about 0.33 V at 3.29 V (calculation); `R50` with `R64` lowers the high level by a further 0.3 % (330 Ω against 100 kΩ). Read the high level on the scope; do not assume it |
| **Divider output** | Scope **`U5.2`** (`Q_F`, TI naming; `Q5` in KiCad's) | **32.000 kHz** | must be exactly f_CLK/64. Do not probe `U5.7` by mistake: it is `Q_B` = f_CLK/4 = **512 kHz** |
| DRDY rate | Scope, after `START` + `RDATAC` | **4000 Hz** | 4000 ± 1 Hz |
| CLKSEL strap | DMM at `U1.52` | **0 V** | external-clock mode |

`CONFIG3 = 0xE0` decodes as `1110 0000`: `PD_REFBUF = 1` (enable internal reference
buffer), bits 6:5 = `11` (reserved, always write 3h), everything else 0. Per §9.3.1.3.4
the device *"wakes up in external reference mode"*, so this write is mandatory.

**Clock tuning footprint `C74`** (unfitted 0402, CLK_2M048 to DGND, at x 133.4, y 73.3, beside `U1`
pin 37). Fit it only if the clock-level check above fails on overshoot or ringing: **2.2 pF to 22 pF
C0G, starting with the smallest value**. The oscillator (`Y1`, SCTF SX3M2.048M20F30TNN) is rated for a
15 pF load at its output pin (SCTF data sheet, p. 1). `Y1` pin 3 drives only `R50`; `C74` and the clock inputs sit behind `R50` (330 Ω), which
limits the edge current to 3.3 V / 330 Ω = 10 mA (calculation). The net already carries the CLK input
of `U5` (3 pF typical, 10 pF maximum, SCLS160E p. 5), the CLK input of `U1` (not specified in SBAS499C)
and 30 mm of track with 4 vias (about 4 pF, estimate). With about 12 pF the time constant behind `R50`
is about 4 ns, and with 22 pF more about 11 ns (estimates), against a clock period of 488 ns. Re-check
both level rows after fitting. `R64` (100 kΩ to DGND, fitted) holds the clock net low while `Y1`'s
output is disabled (`PWR_GOOD` low; the data sheet does not state the level of a disabled output).

---

## Step 4 - Shorted-input noise floor  ← the headline measurement

```
WREG CONFIG1 0x92      // 4000 SPS
WREG CONFIG2 0xC0      // test signal off
WREG CONFIG3 0xE0      // internal reference
WREG CHnSET  0x51      // all channels: PD=0, GAIN=101(12), SRB2=0, MUX=001 input-short
START ; RDATAC ; capture ≥ 10 s
```

Expected, from **§8.1 Table 3, gain 12, 4000 SPS row** (typical values at T_A = +25 °C, inputs
shorted). §8.1 does not state the clock for the tables; its data-rate column (4000 SPS at `DR` = 010,
`f_MOD`/256) matches a 2.048 MHz `f_CLK`, the clock of this board and of the §7.5 test conditions, so
the row is used without scaling:

| Quantity | Datasheet | In codes (LSB = 44.70 nV) |
|---|---|---|
| Input-referred noise | **0.65 µV_RMS** | **14.5 codes RMS** |
| Peak-to-peak | **4.53 µV_PP** | 101 codes PP |

| Result | Verdict |
|---|---|
| ≤ 1.0 µV_RMS per channel | **PASS** - front end is quiet, within 1.5× of datasheet |
| 1.0-2.0 µV_RMS | **INVESTIGATE** - suspect VCAP or reference bypassing, or a switching supply coupling in |
| > 2.0 µV_RMS | **FAIL** |
| One channel much worse than the rest | Solder defect or damaged input on that channel |
| All channels correlated | Common-mode / reference / supply problem, not per-channel |

This measures the **ADC and its supplies only**, inputs are shorted internally, so the
front-end resistors and TVS are not in circuit. Step 8 measures the full path. The reference firmware
runs this test with its `s` command, with the bias amplifier off.

**SPI idle against streaming.** Repeat the shorted-input capture twice: once with the host SPI idle
between frame reads (only the minimum `RDATAC` reads), once while the host also streams IMU FIFO
traffic. `SPI_SCLK` and `SPI_MOSI` are shared between the ADS1299 and the IMU, so IMU traffic toggles
the isolator channels too. Record the RMS noise of both captures; a clear rise during streaming points
at digital coupling across the barrier or on the isolated ground.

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
frequency = f_CLK / 2^21 = 2 048 000 / 2 097 152 = 0.977 Hz
```

> At `CAL_FREQ = 01` the frequency is `f_CLK / 2^20` = 1.953 Hz. Both are slow enough to confirm by
> eye.
>
> A frequency worked out from sample counts cannot show a wrong master clock: one period is always
> 4096 samples at this data rate (2^21 clock periods against 512 per sample), whatever the clock
> frequency. Time the period against the host clock or a stopwatch, or rely on Step 3, where the
> clock is measured on a scope.

| Check | Expected | Pass |
|---|---|---|
| Square-wave amplitude | ±41 943 codes | ±20 % → 33 554-50 332 |
| Frequency | 0.977 Hz | ±2 % |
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
| `011` on ch 1,2,5,6,7,8 | (AVDD + AVSS)/2 | 2.512 V (design value, AVDD = 5.02 V) | 4 683 080 |
| `011` on ch 3,4 | DVDD / 4 | 0.824 V (design value, DVDD = 3.29 V) | 1 535 255 |
| `100` (temp) | temperature sensor | 145.3 mV @ 25 °C (§9.3.1.1.3, Equation 3; §7.5 rounds it to 145 mV) | 270 859 |

Pass: supply readings within **±2 %** (§7.5 "Reading error … 2 %") of the AVDD and DVDD values
measured in Step 1.

Temperature conversion, SBAS499C §9.3.1.1.3 Equation 3 (p. 21; 145 300 µV at +25 °C, 490 µV/°C):
```
T(°C) = (V_measured[µV] − 145 300) / 490 + 25
```
Pass: reads within ±5 °C of ambient. This is a functional check, not a calibrated
thermometer.

---

## Step 7 - Lead-off detection (optional fixture check; disabled in default M8)

> **Rev 53 M8 note:** Default `CONVEY-ACQ-3.0.0-M8` keeps `LOFF_SENSP = 0x00` and `LOFF_SENSN = 0x00` (active lead-off disabled, `MISC1 = 0x20` for shared `SRB1`). Run the register test below only on an isolated bench fixture with dummy loads when characterizing the comparator hardware itself; keep all human connections on hold until independent electrical safety review.

```
WREG LOFF     0x04     // COMP_TH=000 (95%/5%), ILEAD_OFF=01 (24 nA), FLEAD_OFF=00 (DC)
WREG CONFIG4  0x02     // PD_LOFF_COMP=1, enable comparators
WREG LOFF_SENSP 0xFF
WREG LOFF_SENSN 0xFF   // bipolar B8 fixture only; keep 0x00 in M8 (SRB1) mode
WREG CHnSET   0x50     // normal electrode input, gain 12
```

| Condition | `LOFF_STATP` / `LOFF_STATN` | Verdict |
|---|---|---|
| No fixture leads connected | **all bits set** | PASS |
| All fixture dummy loads connected | **all bits clear** | PASS |
| One fixture lead opened | only that channel's bit sets | PASS - proves per-channel resolution |
| Bits stay clear with nothing connected | **FAIL** - comparators not enabled, or `CONFIG4` not written |
| Bits stay set with good contact | Check skin prep and gel before suspecting the board; then check the 5.11 kΩ series resistors |

Status bits arrive in the 24-bit header of every `RDATAC` frame, no extra transaction.

Only the nA lead-off currents (6 nA or 24 nA) are used on this board. Never run the 6 µA or 24 µA
settings continuously on a subject; the reference firmware refuses them.

**Bias lead-off** (`CONFIG3.BIAS_STAT`, read-only) is only meaningful at power-up: §9.3.2.4.4
states *"During normal operation, the ADS1299-x BIAS lead-off at power-up function cannot
be used because the BIAS amplifier must be powered off."* Check it before enabling the
bias amplifier, not after.

---

## Step 8 - Full-path measurement on an isolated fixture (hold all human connections)

> **Rev 53 M8 hold:** Earlier on-skin checks in Steps 8 and 8B are superseded until independent electrical safety review and commissioning pass. Run full-path checks on an isolated disconnected fixture with calibrated stimulus and representative source impedances first. For default M8 (`CONVEY-ACQ-3.0.0-M8`), write `MISC1 = 0x20` (`SRB1`), `BIAS_SENSP = 0xFF`, and `BIAS_SENSN = 0x00` (P-only bias sensing is a bench hypothesis); use `MISC1 = 0x00` and `BIAS_SENSN = 0xFF` only for a separate `-DCONVEY_BIPOLAR_FIXTURE` B8 comparison.

The first measurement that exercises the TVS, the 5.11 kΩ series resistors, the RC network (4.7 nF
across each input pair, 470 pF from each input to AVSS) and the bias loop together. On every one of
the 19 patient lines the TVS pad sits between the connector pin and the series resistor.

```
WREG CONFIG3 0xEC      // internal ref + BIASREF_INT=1 + PD_BIAS=1 (bias amp ON)
WREG MISC1   0x20      // M8 default: shared SRB1 reference (0x00 for B8 bipolar fixture)
WREG BIAS_SENSP 0xFF   // active P channel mask
WREG BIAS_SENSN 0x00   // M8 P-only bias hypothesis (0xFF for B8 bipolar fixture)
WREG CHnSET  0x50      // normal input, gain 12
```

`CONFIG3 = 0xEC` = `1110 1100`: `PD_REFBUF=1`, reserved `11`, `BIAS_MEAS=0`,
`BIASREF_INT=1`, `PD_BIAS=1`, `BIAS_LOFF_SENS=0`, `BIAS_STAT=0` (read-only).

| Check | Expected | Notes |
|---|---|---|
| DC offset per channel | **< ±150 mV** | Electrode half-cell. > ±225 mV (60 % FS) means the host software will reject the window - see [`08_acquisition_contract.md`](08_acquisition_contract.md) §4 |
| Resting noise, electrodes on skin, subject still | 2-10 µV_RMS | Dominated by the skin, not the board. Much higher than Step 4 is normal |
| 50/60 Hz component | should **fall visibly** when the bias amp is enabled | This is the test that proves the bias loop is working. Toggle `PD_BIAS` and compare. |
| Jaw clench on a masseter channel | clear burst, well inside ±375 mV | Confirms polarity and gain |
| Bias loop stability | **no oscillation** on BIASOUT | Scope it at `R17`/`C20` (BIASOUT to BIASINV). If it rings, go to Step 8B |
| BIASOUT with the real electrodes | scope BIASOUT with the real electrodes and harness on a subject; apply a step (lift and reseat one electrode) | no visible ringing after the step. The phase margin of the bias loop with real electrodes and leads is uncertain (design estimate: low), which is why `C71` exists (Step 8B) |
| Bias fault cutoff | with the bias amplifier on, lift one electrode so that its channel goes to the rail: the firmware must switch the bias amplifier off (`PD_BIAS = 0`) | **Required before any use on a person.** With `R18` = 5.11 kΩ a single fault can drive up to about 1 mA of DC through the patient (5 V across 5.11 kΩ, design estimate; less through real skin). The firmware cutoff is the mitigation: a channel at 99 % of full scale or more for 250 ms, see [`firmware/README.md`](../../firmware/README.md) |
| BIASREF at `TP4` | DMM from `TP4` (x 117.8, y 84.2, beside `U1`, silk `B_REF`) to AVSS | record the value. With `BIASREF_INT = 1` the bias reference is generated inside the ADS1299 as (AVDD + AVSS)/2 (SBAS499C, CONFIG3 bit 3) and the `BIASREF` pin is not used. `TP4` gives probe access to that pin; `C45` (unfitted, 100 nF to AVSS) is the footprint for an external-reference experiment |

**SRB inputs and `C72`/`C73`.** Bipolar B8 sEMG does not use SRB1 or SRB2, whereas **default Rev 53 M8 (`CONVEY-ACQ-3.0.0-M8`, `MISC1 = 0x20`) and the EEG preset both use `SRB1` (`J4.1` via `R19`) as the shared reference input**. Both `C72` (SRB1 to AVSS, at x 105.0, y 91.7, beside `R19`) and `C73` (SRB2 to AVSS, at x 105.0, y 97.6, beside `R20`) ship unfitted. Leave `C72` unfitted for baseline M8 fixture characterization with unequal source impedances, then evaluate fitting 470 pF C0G 0402 on `C72` (matching `C29` to `C44`) as a controlled bench experiment and log the choice before freezing the configuration.

---

## Step 8B - Select the bias-loop feedback network

**As built, `R17`/`C20` are 1 MΩ ∥ 1 nF C0G** (pole 159 Hz, design value). That cut-off keeps the
first mains harmonics inside the loop. The ADS1299 datasheet's own example is 1 MΩ ∥ 1.5 nF
(SBAS499C Fig. 34, p. 29), 106 Hz; TI's EVM uses 392 kΩ ∥ 0.01 µF (SLAU443B Fig. 58), 40.6 Hz.
`R17` is a 0402 and `C20` a 0603. Next to them sits **`C71`**, an unfitted 0402 footprint from BIASOUT
to BIASINV in parallel with `C20` (at x 118.3, y 86.5): fitting it lowers the pole without removing a
part. Retuning means fitting `C71`, or swapping `C20` and `R17`.

```
Poles, f = 1/(2π·R17·C) (design values):
        1 MΩ  ∥ 1 nF                 → 159.2 Hz      (as built, C71 empty)
        1 MΩ  ∥ 1 nF + C71 1 nF      →  79.6 Hz
        1 MΩ  ∥ 1 nF + C71 2.2 nF    →  49.7 Hz
        1 MΩ  ∥ 1 nF + C71 3.3 nF    →  37.0 Hz
        1 MΩ  ∥ 1.5 nF               → 106.1 Hz      (datasheet example, by swapping C20)
        392 kΩ ∥ 0.01 µF             →  40.6 Hz      (EVM value, by swapping R17 and C20)
```

**Measure the load first, this step is a design calculation, not a coin-flip.**

Place the compensation zero `f = 1/(2π·R17·C)` **near the pole created by the cable and electrode
load**, because the body, the cable impedances and parasitics, and the input network become part of
the bias-amplifier feedback loop. Keep the bias-loop bandwidth under about 1 kHz (design guidance, not
a datasheet figure). Every candidate above complies, so the bound does not decide it, the load does.

| Measure first | How | Why |
|---|---|---|
| **Electrode + lead impedance at 10-100 Hz**, on the actual electrodes and lead length you will use | Lead-off current source (`LOFF` at 6 nA / 24 nA) and read the resulting offset, or an LCR meter across an electrode pair on skin | This sets the load pole. **Dry and gel electrodes differ by an order of magnitude** - dry can be hundreds of kΩ, gel a few kΩ |
| Lead capacitance | LCR on the harness, electrode end open | Adds to the load pole |

Then compute the load pole and pick the network whose zero sits nearest it. **If the load
pole lands well below 100 Hz, likely with dry electrodes and long leads, a lower pole (`C71` fitted,
or the 40.6 Hz network) is the principled choice as well as the conservative one.**

Run Step 8 to completion on the as-built network, then fit `C71` (or swap parts) and repeat, and use
the measurements below to confirm the calculation.

| Check | As built (1 M ∥ 1 n, 159 Hz) | `C71` fitted, or an alternate network | Decide on |
|---|---|---|---|
| Oscillation on BIASOUT | none | none | Any ringing **disqualifies** that network outright - stability beats every other criterion |
| 50/60 Hz rejection, `PD_BIAS` toggled | measure the drop in dB | measure the drop in dB | Larger drop wins |
| Settling after electrode disturbance (lift and reseat one electrode) | fastest: time constant 1.0 ms | slower: time constant 2.0-4.3 ms with `C71` = 1-3.3 nF, 3.92 ms with 392 k ∥ 10 n (design values) | **This is the trade.** Time to return within ±10 % of the resting DC offset |
| Recovery after jaw clench / large motion artifact | no rail-sticking | no rail-sticking | Either failing here disqualifies it |

**Pass criterion:** whichever network rejects mains at least as well *and* settles inside
the tolerance for re-seating delay. If several pass, **keep the as-built 1 MΩ ∥ 1 nF** with `C71`
empty. If BIASOUT rings with real electrodes, fit `C71` = 1 nF to 3.3 nF C0G 0402, the smallest value
that removes the ringing.

> **Record the result with the other bring-up results.** This is the one choice on the board that
> only a measurement with real electrodes can settle.

---

## Step 9 - IMU and clock synchronisation

| Check | Expected | Pass |
|---|---|---|
| `nCS_IMU` idle level | 3.3 V with the host pin left as an input | `R65` (10 kΩ to `V3V3_HOST`) holds the IMU chip select high while the host boots; 0 V means `R65` is missing or the host drives the line low |
| IMU responds | `WHO_AM_I` | `0x47` (DS-000347 v1.6, the copy listed in `DATASHEETS.md`); re-check against any newer datasheet before assuming |
| CLKIN present at the IMU | 32.000 kHz | scope it at the pin, after the isolator |
| `RTC_MODE` (bank 0, `0x4D`, bit 2) | set to 1 | §12.7 |
| `INTF_CONFIG5` (bank 1, `0x7B`) bits 2:1 `PIN9_FUNCTION` | `10` = CLKIN | §12.7 |
| **FIFO timestamp interval at ODR 1 kHz**, `TMST_RES = 0` | raw value toggles **976 / 977 µs**; `976.5 × 32.768/32 = 1000 µs` | version 1.6 §12.7, which gives the factor as `32.768 / RTC Frequency`. **If you instead see it toggling 937/938, CLKIN is not being used** - the device has fallen back to its internal oscillator and the sync scheme is silently not working |
| **FIFO timestamp with `TMST_RES = 1`** | **exactly 32 counts** per sample at ODR 1 kHz | version 1.6 §12.7: resolution becomes 1 RTC clock period, so `1/32 kHz × 32 = 1000 µs` with **no fractional scaling at all**. Prefer this mode. |
| Long-run drift | count IMU samples against ADS1299 frames over 10 min | ratio must stay constant to < 100 ppm; any linear drift means the shared clock is not shared |
| Clock state as the firmware reports it | send `k` on the serial console | `# IMUCLK locked`. `unlocked`: the 32 kHz clock was not confirmed at start-up. `lost`: it was locked and is no longer seen. `no_imu`: the IMU did not answer, or the firmware is in its fault state. The answer is the firmware's own once-a-second check of the IMU timestamp counter against the host clock; the two timestamp rows above remain the direct measurement |
| IMU range as the firmware reports it | first line of the answer to `k` | `# IMURANGE gyro_dps=500 accel_g=4`. It is the range the firmware wrote at start-up, taken from its own constants and not read back from the IMU. The line is absent when the clock answer is `no_imu` |

> That 976/977-vs-937/938 distinction is the single most useful diagnostic on this board:
> it tells you whether the IMU is genuinely locked to the ADS1299 clock domain or has
> quietly reverted to free-running. **Log it at every session start.**
> The reference firmware gives the same state in one line with its `k` command
> ([`firmware/README.md`](../../firmware/README.md)): do not start a recording unless it answers `locked`.

---

## Step 10 - Acquisition configuration freeze

Once Steps 0-9 pass, stamp and freeze:

1. Firmware reports `CONVEY-ACQ-3.0.0-M8` by default (`CONVEY-ACQ-3.0.0-B8` for `-DCONVEY_BIPOLAR_FIXTURE`) to a `VERSION` command.
2. Every recording header carries that string plus the register dump actually in force.
3. Photograph the fixture or harness setup and record all assembly, firmware, and lead identifiers (do not connect to a person until independent electrical safety review and commissioning pass).
4. **From this point the `major`-class parameters in [`08_acquisition_contract.md`](08_acquisition_contract.md) §9 are
   frozen.** Changing one means recollecting the corpus. Fitting `C71` to `C73` changes the bias loop
   or the reference-input network, so settle Steps 8 and 8B before this freeze.

---

## Instruments needed

- DMM with ≥10 MΩ input impedance (Step 0 is the reason for the impedance requirement)
- Oscilloscope, ≥10 MHz with a 20 MHz bandwidth limit, for the converter start-up and ripple, the
  clock chain, DRDY, LDO outputs and bias-loop stability
- Ag/AgCl electrodes and conductive gel
- A host running the acquisition firmware with raw-frame logging
- Non-conductive nylon mounting hardware for the 3.2 mm NPTH `H1` to `H4` holes (nylon M3 screws, standoffs and washers for open bench mounting, or PA66 nylon M2.5 pan-head screws and optional 0.80 mm nylon washers matching M2.5 enclosure inserts; never use metal hardware across the barrier) and a genuine JST `ZHR-2` plug for the `J5` non-mating check (Step 0b)
- A bench supply with an adjustable current limit (300 mA for power-up, 0.8 A for the one
  short-circuit row of Step 0b)
- C0G 0402 capacitors for the tuning footprints: 1 nF, 2.2 nF and 3.3 nF (`C71`), 470 pF (`C72`,
  `C73`), 2.2 pF, 4.7 pF, 10 pF and 22 pF (`C74`); a 2.4 kΩ 1206 resistor rated 0.25 W (`R66`,
  Step 0c)
- **Battery power for the host during Step 8 onward**, even though the barrier is designed for
  adaptor operation: belt and braces while the barrier is newly built and unproven
