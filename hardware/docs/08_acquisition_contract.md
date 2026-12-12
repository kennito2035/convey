# CONVEY - hardware-to-software Interface Contract

> **Historical design document.** Written during the sEMG-first phase of the project, so it speaks of
> facial electrode sites as the use case. The acquisition chain it specifies is modality-agnostic -
> CONVEY records EEG, surface EMG or ECG by configuration and montage. Component counts, board
> dimensions and a few part values quoted here belong to that phase; the shipped design is described in
> `docs/TECH_REPORT.md` and `DESIGN_REVIEW.md`, and the KiCad files are the authority. Cross-references to
> documents not included in this repository point to internal working notes.

**Steps 8 and 8B are deliberately one document.** Anyone told to "inherit the Step 8
contract" must receive the compute envelope too; splitting them is how that gets missed.

Acquisition configuration version: **`CONVEY-ACQ-2.0.0-A`** (format defined in §9)
Board revision: **CONVEY-S1-A** · AFE: ADS1299IPAG · Date: 2026-07-25

---

# PART 1 - THE SIGNAL AND ITS TRANSPORT (Step 8)

## 1. Sample rate

**Chosen: `f_DR` = 4000 SPS.** `CONFIG1 = 0x92` (`DR[2:0] = 010` → `fMOD/256`).

```
f_CLK  = 2.048 MHz            (single on-board oscillator, §7.3 window 1.5-2.25 MHz)
f_MOD  = f_CLK / 2 = 1.024 MHz
f_DR   = f_MOD / 256 = 4000 SPS
Nyquist = f_DR / 2 = 2048 Hz
−3 dB   = 0.262 × f_DR = 1048 Hz     (ratio taken from datasheet Tables 1-4)
```

**Why not 1 kSPS, which three prior documents assume.** The binding constraint is not
Nyquist, it is the ADS1299's own sinc decimation filter:

| f_DR | sinc −3 dB | Nyquist | 20-500 Hz sEMG band achievable? |
|---|---|---|---|
| 1 kSPS | 262 Hz | 500 Hz | **No.** Already 3 dB down at 262 Hz. The 500 Hz corner is unreachable *regardless* of Nyquist. |
| 2 kSPS | 524 Hz | 1000 Hz | Marginal - 500 Hz sits at 0.95 × BW, on the roll-off |
| **4000 SPS** | **1048 Hz** | 2048 Hz | **Yes.** 500 Hz at 0.47 × BW, flat. |

`PROJECT_NOD_ADS1299_v2.1.md` line 1091 justifies 1 kSPS with *"Nyquist = 500 Hz, matches
band."* That reasoning is wrong twice: an upper corner **at** Nyquist is not achievable,
and the part's own filter stops 238 Hz short of it.

## 2. Bit depth, full scale, and µV per LSB - every gain

```
Full-scale range = ±VREF / gain        (§9.3.1.3.2, Equation 5)
LSB              = (2 × VREF / gain) / 2^24,  VREF = 4.5 V, 2^24 = 16 777 216
```

| Gain | `CHnSET[6:4]` | Full scale | Span | **LSB (nV)** | Input-ref. noise @4 kSPS |
|---|---|---|---|---|---|
| 1 | 000 | ±4.5 V | 9.0 V | 536.44 | 4.33 µV |
| 2 | 001 | ±2.25 V | 4.5 V | 268.22 | 2.28 µV |
| 4 | 010 | ±1.125 V | 2.25 V | 134.11 | 1.24 µV |
| 6 | 011 | ±750 mV | 1.5 V | 89.41 | 0.93 µV |
| 8 | 100 | ±562.5 mV | 1.125 V | 67.06 | 0.79 µV |
| **12** | **101** | **±375 mV** | **750 mV** | **44.70** | **0.65 µV** |
| 24 | 110 | ±187.5 mV | 375 mV | 22.35 | 0.56 µV |

Worked, for the sEMG default: `LSB = 0.750 V ÷ 16 777 216 = 4.4703 × 10⁻⁸ V = 44.70 nV`.

> **Corrects prior defect 9.5.** `PROJECT_NOD_ADS1299_v2.1.md` states full scale at
> gain 12 as **±375 µV** at lines 182 and 1090, and **±375 mV** at line 1252. The mV
> figure is correct; the µV figure is wrong by 1000×. Every conclusion resting on it -
> including the claim that gain 12 "fits most contractions", must be re-derived.

Noise figures are Tables 1-4 at 4 kSPS. Our 4000 SPS is 2.4 % higher; white noise scales
as √f, so the true value is `0.65 × √1.024 = 0.658 µV`, within the table's precision.

## 3. Noise floor and SNR

At **gain 12, 4000 SPS**: `0.65 µV_RMS` over the full 1048 Hz sinc bandwidth
(Table 3, inputs shorted, ≥1000 readings, T_A = +25 °C).

Adding the front-end series resistance (`2 × 5.11 kΩ`, Johnson noise `0.291 µV_RMS`
over 500 Hz):
```
band-limited ADC noise ≈ 0.65 × √(480/1048) = 0.440 µV_RMS      [white-noise assumption, FLAGGED]
total  = √(0.435² + 0.291²) = 0.528 µV_RMS  over 20-500 Hz
```

| Facial sEMG amplitude | SNR = 20·log₁₀(V / 0.528 µV) |
|---|---|
| 10 µV | **25.5 dB** |
| 50 µV | **39.5 dB** |
| 500 µV | **59.5 dB** |

> **Assumption flagged:** the 10-500 µV facial-sEMG range is asserted by
> `PROJECT_NOD_ADS1299_v2.1.md` line 1089 **with no source**. It is not a datasheet
> figure and I have not verified it against a Tier 1/2 publication. the host software should treat
> it as provisional and measure the actual distribution during bring-up.

## 4. The DC-coupling headroom constraint - the host software must enforce this

The front end is **DC-coupled** (no series capacitor anywhere, see net list §3). That
avoids prior defect 9.3 entirely, because there is no coupling capacitor and therefore no
missing DC-return path. But it has a consequence the host software owns:

**Electrode half-cell offset consumes full-scale headroom.** At gain 12 the FSR is
±375 mV. An Ag/AgCl pair with a 50 mV differential offset consumes 13 % of full scale; a
degraded or mismatched pair at 300 mV consumes 80 %.

**the host software must reject windows whose DC level exceeds ±60 % of full scale**
(`|code| > 0.6 × 2²³ = 5 033 165`), because the channel is approaching saturation and
its linearity is no longer trustworthy. This is a cheap check on data you already have.

## 5. Frame format

```
frame = 24 status bits + (24 bits × 8 channels) = 216 bits = 27 bytes
```

| Field | Bytes | Contents |
|---|---|---|
| Status | 3 | `1100` + `LOFF_STATP[7:0]` + `LOFF_STATN[7:0]` + `GPIO[3:0]` |
| CH1…CH8 | 3 each | 24-bit two's complement, MSB first |

A powered-down channel (`CHnSET = 0xE1`: `PD = 1`, `MUX = 001` input-short) still emits a
full 3-byte word, approximately `0x000000` plus its own noise floor, **not** exactly
zero. the host software parses all 27 bytes and discards the inactive channel slots; the frame
length does not change with the channel map.

## 6. Timestamping and jitter

- **DRDY is the master time base.** Every frame is captured on the DRDY falling edge.
- `t_DR = 1 / 4000 = 250.0 µs` *(the divisor read `4096` until 2026-07-25, a leftover from
  the superseded 4096 SPS plan. 1/4096 is 244.1 µs, so the stated 250.0 µs was already the
  correct 4000 SPS value; only the expression was stale.)*
- SPI read of 216 bits at SCLK = 4 MHz takes `216 / 4×10⁶ = 54 µs` → **21.6 % duty cycle**,
  leaving **196 µs** of the frame period for inference. At 8 MHz it is 27 µs / 10.8 %.
  *(Was "190 µs", 250 − 54 = 196.)*
- Datasheet `t_SCLK` min 50 ns ⇒ SCLK ≤ 20 MHz at DVDD 2.7-3.6 V. Ample headroom.
- **Sample instant is set by the ADC's own clock, not by when the MCU reads.** Host-side
  read latency contributes to *delivery* jitter, not to *sampling* jitter. Windowed
  feature extraction is therefore insensitive to MCU scheduling as long as no frame is
  dropped.
- **Required:** firmware maintains a monotonic frame counter and stamps it into every
  record. A dropped frame must be detectable, a gap in the counter is the only reliable
  indicator, since the DRDY edge itself carries no identity.

## 7. Status bits the host software must read

| Source | Use |
|---|---|
| `LOFF_STATP[n]` / `LOFF_STATN[n]` | Electrode-off on channel n. **Reject the window.** |
| `CONFIG3.BIAS_STAT` | Bias electrode disconnected - the common-mode loop is open, so *every* channel is suspect. **Reject the window across all channels.** |
| Frame-counter gap | Dropped frame. Reject any window spanning the gap. |
| DC level > 60 % FS (§4) | Saturation risk. Reject. |

Lead-off is configured `LOFF = 0x04` → `COMP_TH = 000` (95 %/5 %), `ILEAD_OFF = 01`
(**24 nA**), `FLEAD_OFF = 00` (**DC**). DC lead-off is valid here **only because the
front end is DC-coupled**, see the resolution of defect 9.4.

## 8. Transport bandwidth

```
8 channels: 27 B × 4000 = 108 000 B/s = 108.0 kB/s = 864 000 bit/s ≈ 864 kbit/s
6 channels: 21 B × 4000 =  84 000 B/s =  84.0 kB/s = 672 000 bit/s ≈ 672 kbit/s
```

| Link | Capacity | 8 ch @ 4000 SPS | Verdict |
|---|---|---|---|
| USB CDC full-speed | 12 Mbit/s raw | 864 kbit/s = **7.4 %** | **Ample** |
| USB high-speed | 480 Mbit/s | 0.2 % | Ample |
| **BLE 5.0, 2 Mbit/s PHY** | ~0.2-1.4 Mbit/s sustained in practice | 864 kbit/s | **Not viable.** Even 6 channels at 672 kbit/s is marginal. |
| WiFi (ESP32-S3) | ≫ | trivial | Viable, at a power and latency cost |

> **This is a hard constraint on the wearable.** `PROJECT_NOD_ADS1299_v2.1.md` line 1320
> concludes BLE is *"feasible with DLE enabled"*, but that was computed for 6 channels at
> 1 kSPS (144 kbit/s), a configuration ruled out by §1. At the sample rate the sEMG
> passband actually requires, **raw streaming over BLE does not close.** Either the link
> is wired during collection, or on-device feature extraction/decoding reduces what has
> to leave the board. That is a the host software architecture input, not a the hardware design defect.

## 9. Acquisition configuration version string

```
CONVEY-ACQ-<major>.<minor>.<patch>-<board-rev>
                │       │       │        └── PCB revision letter, e.g. A
                │       │       └── non-signal-affecting change (docs, firmware refactor)
                │       └── recoverable-by-reprocessing change (gain, sample rate)
                └── corpus-invalidating change (harness geometry, electrode, coupling, AFE)
```

Current: **`CONVEY-ACQ-2.0.0-A`**. The major number went from 1 to 2 at hardware Rev 51, when the input RC network changed (stages 3 and 4 of the filter chain in §17). Data recorded as 1.x and as 2.x must not be pooled.

Firmware reports it in response to a `VERSION` command and stamps it into the header of
every recording. **the host software refuses to pool sessions whose *major* field differs**, and
warns on a differing *minor* field.

### What may not change after bulk collection begins

| Parameter | If it changes anyway | Version field |
|---|---|---|
| Harness geometry, electrode positions | **Corpus invalid.** Not recoverable - the spatial mixing of motor units changes. | major |
| Electrode material / area / gel | **Corpus invalid.** Changes the electrode-skin transfer function. | major |
| Inter-electrode distance | **Corpus invalid.** Changes the spatial filter. | major |
| Coupling (DC ↔ AC) | **Corpus invalid.** | major |
| Bias/reference electrode site | **Corpus invalid.** Changes common-mode rejection. | major |
| Series resistance, RC network | **Corpus invalid** (changes the transfer function). | major |
| **PGA gain** | Recoverable - rescale by the gain ratio, provided no clipping occurred | minor |
| **Sample rate** | Recoverable - resample, provided the new rate's sinc BW ≥ the old | minor |
| Lead-off current / thresholds | Recoverable - affects rejection only | minor |
| **Power domain (battery vs adaptor)** | **Treat as major.** It alters the common-mode environment and mains coupling even though the MCU does not. | major |
| MCU / inference host | **No effect.** Not in the signal chain. This is the whole point of the MCU-agnostic header. | patch |

### Safe to vary per session
Anything that does not alter the transfer function: MCU choice, host OS, recording
software, session ordering, designer, ambient temperature within spec, battery state of
charge (while regulated). **Nothing in the AFE, harness, or register set.**

## 10. Channel-to-anatomy map - **DECIDED**

**CONVEY-MAP-1.0, 8 channels, unilateral (right) + midline.** Neither prior map survives
as written. This is v3.0's articulator selection extended with the two regions the only
systematic study of this task ranked 2nd and 3rd.

| Ch | Site | Side | IED | Role |
|---|---|---|---|---|
| 1 | Masseter | R | 20 mm | Jaw closure - stop consonants /p b t d k g/, speech gating |
| 2 | Zygomaticus major | R | 20 mm | Lip-corner retraction - /i e/, fricatives /s ʃ/ |
| 3 | Levator anguli oris | R | 15 mm | Lip-corner elevation; **named explicitly in AlterEgo** |
| 4 | Depressor anguli oris | R | 15 mm | Lip-corner depression - open vowels /a ɔ/, labials |
| 5 | Mentalis | M | 20 mm | Bilabials /p b m/, labiodentals /f v/, /u o/ - **AlterEgo rank 1** |
| 6 | Ant. belly of digastric | M | 20 mm | Jaw opening, tongue depression - **AlterEgo rank 4 region** |
| **7** | **Inner laryngeal** | R | 20 mm | **AlterEgo rank 2** - absent from both prior maps |
| **8** | **Outer laryngeal / hyoid** | R | 20 mm | **AlterEgo rank 3** - absent from both prior maps |

Bias/reference: mastoid (bony, low EMG), 5.11 kΩ series.
`BIAS_SENSP` / `BIAS_SENSN` = `0xFF` · `LOFF_SENSP` / `LOFF_SENSN` = `0xFF` ·
FPC = 18-pin (16 signals + AGND + SHIELD) · **the host software input dimensionality = 8**

### Why unilateral, and why these sites

The decisive evidence is Kapur et al., *AlterEgo: A Personalized Wearable Silent Speech
Interface* (IUI 2018), an ADS1299-based (OpenBCI, gain 24) silent-speech interface, and
the only source available that **tested** electrode siting rather than asserting it. They
reduced a **30-point grid** to 7 sites by feature ranking, and state verbatim:

> *"Symmetrical equivalents of target locations across the craniocaudal axis were ignored
> in order to avoid feature repetition."*

That is a deliberate, tested rejection of bilateral placement, mirrored sites were
discarded as redundant features, not overlooked. Their resulting ranking:

| Rank | Region | | Rank | Region |
|---|---|---|---|---|
| 1 | **Mental** | | 5 | Inner infra-orbital |
| 2 | **Inner laryngeal** | | 6 | Outer infra-orbital |
| 3 | **Outer laryngeal** | | 7 | Buccal |
| 4 | **Hyoid** | | | |

**Neck and chin outrank cheek.** Both prior CONVEY maps are cheek-weighted, v2.0 spends
6 of 8 channels on masseter/zygomaticus/temporalis, v3.0 spends 4 of 6 on cheek, and
**neither has a single laryngeal or hyoid channel.** Channels 7 and 8 close that gap using
capacity the board populates anyway.

### What this supersedes

| Map | Status |
|---|---|
| `NOD HARNESS.txt`, 5 ch | **SUPERSEDED** - coordinate-identical to v2.0's first five rows; no independent geometry; predicated on the ADS1293 |
| v2.0, 8 ch bilateral | **SUPERSEDED** - bilateral rejected on AlterEgo's tested finding; coordinates incoherent (defect 9.10) |
| v3.0, 6 ch unilateral | **SUPERSEDED as a map**, but its articulator *selection* is retained wholesale as channels 1-6 |

**Coordinates are NOT inherited from either prior map.** Both are geometrically incoherent
under the frame their own documents declare (defect 9.10), the midline channels land
inside the neck, off by 60-76 mm. Positions come from the placement study
and **require confirmation against a real face before fabrication.**

### The one thing that could reverse this

AlterEgo decodes **true subvocalization**, no visible facial movement. If CONVEY asks
subjects to visibly **mouth** words, as the prior documents describe, the facial
articulators carry far more signal and the laryngeal channels matter proportionally less.
The task definition is a the host software input that feeds back into the hardware design geometry, and it is
**unresolved**. Channels 7/8 are the ones at risk; channels 1-6 are robust either way.

### Also raised by AlterEgo, not acted on

They sampled at **250 Hz**, a 65 Hz effective bandwidth after the ADS1299 sinc, and
still reported usable accuracy. That is a genuine challenge to the 20-500 Hz passband the
prior documents assume, and hence to §1's sample-rate argument. **4000 SPS is retained
regardless**, on the principle that you can always decimate but cannot recover what was
never sampled. Whether the information actually lives above 65 Hz is now an explicit
the host software question rather than a the hardware design assumption.


## 11. Acquisition parameters in physical units

For pooling CONVEY recordings with public sEMG corpora:

| Parameter | Value |
|---|---|
| µV per LSB | **0.04470 µV** at gain 12 (full table in §2) |
| Realized analog band | **DC - 1048 Hz** |
| Input-referred noise | **0.528 µV_RMS** over 20-500 Hz (incl. front-end resistance) |
| Electrode configuration | **Bipolar**, differential pairs |
| Inter-electrode distance | **Determined by CONVEY-MAP-1.0 (§10, decided):** **20 mm** on Ch1, 2, 5, 6, 7, 8 · **15 mm** on Ch3, 4. *(Was "map-dependent, pending §10" - the map is decided; corrected at the 2026-07-26 pre-layout audit.)* Subject to the item-1 confirmation on a real face |
| Electrode material | Ag/AgCl, wet gel - **area TBD, is a `major` version field** |
| Reference / bias | Driven bias (RLD) at mastoid, 5.11 kΩ series |

### Complete filter chain, in order

| # | Stage | Type | Corner | Domain |
|---|---|---|---|---|
| 1 | Electrode-skin interface | - | not modelled | analog |
| 2 | TVS array shunt capacitance | 1st-order LP | ≫ band | analog |
| 3 | Common-mode RC (`5.11 kΩ`, `470 pF`; was `560 pF`, 55.6 kHz, before Rev 51) | 1st-order LP | **66.3 kHz** (calculated) | analog |
| 4 | Differential RC (`10.22 kΩ`, `4.7 nF`; was `10 nF`, 1557 Hz, before Rev 51) | 1st-order LP | **3313 Hz** (calculated) | analog |
| 5 | PGA small-signal BW at gain 12 | 1st-order LP | **55 kHz** (Table 5) | analog |
| 6 | ΔΣ modulator | 2nd-order noise shaping | `f_MOD` = 1.024 MHz | mixed |
| 7 | **On-chip sinc decimation** | sinc³ | **−3 dB at 1048 Hz** | digital |
| 8 | *(the host software bandpass)* | the host software's choice | - | digital |

**Stage 7 dominates the upper corner.** There is no high-pass anywhere: the chain is
DC-coupled, so the lower corner is **DC** and electrode offset appears directly in the
data (see §4). the host software can forward-model this chain onto another dataset, or invert
stages 3-7 to match CONVEY data to a differently-filtered corpus.

---

# PART 2 - COMPUTE AND DEPLOYMENT ENVELOPE (Step 8B)

**Architecture is a the host software output, not a the hardware design input.** Nothing below presupposes a
model architecture. The architectures named in the prior NOD documents are `STALE`-class
proposals and are not decided. What the hardware design owes the host software is this envelope.

## 12. Tiers

| Tier | Host | When | Purpose |
|---|---|---|---|
| 1 - Development | Laptop with discrete NVIDIA GPU (reference: Lenovo LOQ 15IRX10) | Now | All training, evaluation, full-fidelity inference |
| 2 - Deployment | SBC (Pi 5 class, Orange Pi 5, Jetson Orin Nano) | Once accuracy targets are met | Untethered operation |
| 3 - Embedded | 32-bit MCU (Teensy 4.1 / STM32H7 / ESP32-S3) | Endgame, model frozen | Self-contained device |

> **Tier 1 spec not confirmed.** The reference machine's actual CPU, RAM, GPU and VRAM
> were **not** measured yet. Do not design against them until recorded, in
> particular VRAM, which decides whether training runs locally at all.

## 13. Windowing memory - the number that actually binds

```
200 ms window at 4000 SPS = 800 samples exactly
8 ch × 800 × 4 B (int32) = 25 600 B = 25.0 kB     ; double-buffered 50.0 kB
6 ch × 800 × 4 B         = 19 200 B = 18.75 kB    ; double-buffered 37.5 kB
```

| Host | On-chip SRAM | 8 ch double-buffered | Fraction |
|---|---|---|---|
| ESP32-S3 | 512 kB (+ optional 8 MB PSRAM) | 50.0 kB | **10.0 %** |
| Teensy 4.1 | 1 MB (512 kB TCM + 512 kB OCRAM) | 50.0 kB | **5.0 %** |
| STM32H743 | 1 MB | 50.0 kB | **5.0 %** |

**The sample-rate choice does not bind the Tier 3 RAM budget.** Even at 4000 SPS and
8 channels, windowing costs 5-10 % of on-chip SRAM on all three candidates. Model
activations are the real constraint, and those are a the host software output.

For comparison, at the 1 kSPS the prior documents assumed, the buffer would be 12.5 kB -
a saving of 39 kB on a device with 512-1024 kB. **That is not a reason to accept a
sample rate that cannot represent the signal.**

## 14. Budgets per tier

| Budget | Tier 1 (laptop) | Tier 2 (SBC) | Tier 3 (MCU) |
|---|---|---|---|
| Weight storage | Not binding | GB-scale, SD/eMMC | **~6 MB of 8 MB flash** after firmware |
| Working RAM (activations) | Not binding - **record VRAM** | GB-scale | **~400 kB** of on-chip SRAM, net of the 51 kB window buffer and stack |
| Latency per decision | End-to-end target below; identical at every tier | ← same | ← same |
| Concurrent load | Not binding | Stream ADC + infer | Stream ADC + infer, 22 % of every frame period already spent on SPI |
| Numeric format | float32 | **undecided** | int8 - implied by the flash and RAM budgets above, not assumed a priori |

**End-to-end latency target: ≤ 300 ms** from end-of-gesture to emitted token, divided as
acquisition ≤ 50 ms (window fill and transfer) · inference ≤ 200 ms · output ≤ 50 ms.
The same target applies at every tier; only the headroom changes.

## 15. The scale boundary - computed, not asserted

A compact on-device classifier is a realistic Tier 3 target. A multi-billion-parameter
generative model is not, and no quantization scheme closes the gap:

```
Llama-3.2-3B at 4-bit : 3.0e9 params × 0.5 B/param = 1.50 GB
SeaLLM-v3-7B at 4-bit : 7.0e9 params × 0.5 B/param = 3.50 GB
Tier 3 flash budget                                = 6 MB

ratio 3B  : 1.50e9 / 6e6 = 250×   over budget
ratio 7B  : 3.50e9 / 6e6 = 583×   over budget
```

Both prior documents name exactly these two models (`NOD FULL ARCHITECTURE &
TRAINING.txt` Phase 4). **This is a category difference, not a tuning problem.**

A quantized classifier of ~2 MB int8 fits the 6 MB budget with room for firmware.

**Resolution, option (a):** the generative stage stays on a paired phone or SBC while
the MCU handles only the classifier and token buffer. Tier 3 is therefore *in scope for
classification only*. Option (b), a deterministic grammar/template expander over the
token buffer, is the fallback if the pairing is unacceptable, and is bounded by the same
6 MB envelope. No architecture is named for either; that is the host software's search.

## 16. What the hardware design hardware does about all this

- **The inference host is undecided, and the board does not care.** SPI + control on a
  2.54 mm header; no MCU on board. Changing host is a cable change, not a respin, and
  under the single-board constraint a respin would mean recollecting the corpus.
  **One constraint is now binding on host choice, see §17.**
- **Sustained SPI throughput is settled** (§6): 21.6 % frame duty at 4 MHz. Assumes DMA
  with double-buffering on the host; without DMA, a 216-bit programmed transfer every
  **250 µs** will dominate a small MCU. *(Was "244 µs", the 4096 SPS figure.)*
- **Tier-1-only features**, droppable in a cost-reduced respin: USB, ~~the GPIO/test header
  `J6`,~~ test points TP1-TP6, and the SRB1/SRB2 electrode paths if EEG mode is abandoned.
  *(`J6` struck 2026-07-26, it was specified in `05_netlist_table.md` §8 but never emitted
  to the schematic or BOM, and was deliberately not added. Nothing to drop. GPIO1-4 are
  unused and pulled down to `DGND` through `R22`-`R25`.)*
- **Not droppable at any tier:** the isolation barrier, while the device can be powered
  from a mains-derived adaptor.

---

## 17. The ADC and the IMU do NOT share a MISO line - **binding on host selection**

Added 2026-07-25, after KiCad ERC caught the defect on the emitted schematic.

Earlier drafts of this contract and of `05_netlist_table.md` described the IMU as *"sharing
the host SPI bus with its own chip select."* **That is no longer true, and it was never
workable.**

### Why it does not work

Bus sharing relies on a de-selected slave releasing MISO to high-impedance. The ADS1299 does
that correctly. But its `DOUT` reaches the host **through the isolation barrier**, and the
**ISO7762 has no output-enable**, its pin list is only `INx`, `OUTx`, `VCC1/2`, `GND1/2`.
Its output is push-pull and **drives continuously whenever it is powered**, regardless of
what the ADS1299 is doing.

So every IMU transaction would have put the isolator's output driver in direct contention
with the IMU's `AP_SDO` driver, corrupted reads at best, damaged drivers at worst.

### What the board now provides

| Net | Endpoints | Header pin |
|---|---|---|
| `SPI_MISO` | `U7.7` (ADS1299 data, via the barrier) → `J1.5` | **J1.5** |
| `SPI_MISO_IMU` | `U8.1` (`AP_SDO`) → `J1.14` | **J1.14** |

`SPI_SCLK`, `SPI_MOSI` and the two chip selects (`nCS`, `nCS_IMU`) remain shared. Only the
return path is split. `J1` is now **15-pin** (was 14).

### What the host must therefore do

Pick **one**:

1. **Two SPI peripherals**, ADC on one, IMU on the other. Cleanest, and most candidate
   hosts have ≥2 (ESP32, STM32, RP2040, most Linux SBCs).
2. **One peripheral, muxed MISO**, an external 2:1 mux selected by the same line that
   drives the chip selects. One extra part, off-board.
3. **One peripheral, bit-banged IMU**, the IMU is read at a low rate (it is a
   synchronisation reference, not a signal source), so a software SPI on GPIO is tolerable.
   Do **not** bit-bang the ADC path: that is 4000 frames/s.

> **This is the only place where the hardware design hardware constrains the host choice.** Everything
> else in §16 still holds, changing host is a cable change. But a host with exactly one
> usable SPI peripheral and no spare GPIO for option 2 or 3 is now ruled out, and that
> should be checked *before* a host is committed to, because the corpus cannot be recollected.

### Consequence for timestamping (§6)

None. The IMU is sampled on its own schedule against the shared 32.000 kHz `CLKIN`, and the
ADC frame counter remains the master time base. Splitting the return path changes *how* the
host reads the IMU, not *when* either device samples.
