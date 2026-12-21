> **Rev 53 training rig** ([reference firmware](../../firmware/README.md)): The default M8 firmware uses eight positive inputs, shared SRB1 and separate BIAS, with a 1 kHz IMU target and active lead-off disabled. This supersedes old acquisition defaults and body tests. Fixtures only until independent electrical safety review.

# CONVEY - hardware-to-software Interface Contract

> **Design document, written before the board exists.** It uses facial sEMG as its worked use
> case. The acquisition chain it specifies is modality-agnostic: CONVEY records EEG, surface EMG
> or ECG by configuration and montage. The acquisition values below (sample rate, gain, input network, version string) are those of the
> current board and of the reference firmware. The design is described in
> [`docs/TECH_REPORT.md`](../../docs/TECH_REPORT.md) and [`DESIGN_REVIEW.md`](DESIGN_REVIEW.md), and the
> KiCad files in `hardware/kicad/` are the authority.

Part 1 covers the signal and its transport, Part 2 the compute envelope the host has to meet. A host
design needs both.

Acquisition configuration version: **`CONVEY-ACQ-3.0.0-M8`** default Rev 53 M8 profile (`CONVEY-ACQ-3.0.0-B8` for the separate `-DCONVEY_BIPOLAR_FIXTURE` build; supersedes `CONVEY-ACQ-2.0.0-A`; format defined in §9)
Board: **CONVEY hardware Rev 53** · AFE: ADS1299IPAG ·
Date: 2026-12-13, reconciled 2026-12-21 for Rev 53 M8/B8 reference firmware

---

# PART 1 - THE SIGNAL AND ITS TRANSPORT

## 1. Sample rate

**Chosen: `f_DR` = 4000 SPS.** `CONFIG1 = 0x92` (`DR[2:0] = 010` → `fMOD/256`).

```
f_CLK  = 2.048 MHz            (single on-board oscillator, §7.3 window 1.5-2.25 MHz)
f_MOD  = f_CLK / 2 = 1.024 MHz
f_DR   = f_MOD / 256 = 4000 SPS
Nyquist = f_DR / 2 = 2000 Hz
−3 dB   = 0.262 × f_DR = 1048 Hz     (ratio taken from datasheet Tables 1-4)
```

**Why not 1 kSPS.** The binding constraint is not Nyquist, it is the ADS1299's own sinc
decimation filter:

| f_DR | sinc −3 dB | Nyquist | 20-500 Hz sEMG band achievable? |
|---|---|---|---|
| 1 kSPS | 262 Hz | 500 Hz | **No.** Already 3 dB down at 262 Hz. The 500 Hz corner is unreachable *regardless* of Nyquist. |
| 2 kSPS | 524 Hz | 1000 Hz | Marginal - 500 Hz sits at 0.95 × BW, on the roll-off |
| **4000 SPS** | **1048 Hz** | 2000 Hz | **Yes.** 500 Hz at 0.48 × BW, flat. |

1 kSPS would put Nyquist at 500 Hz, exactly the top of the sEMG band, and that does not work for
two reasons: an upper corner **at** Nyquist is not achievable, and the part's own filter is
already 3 dB down at 262 Hz, 238 Hz short of it.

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

> **Units matter here.** Full scale at gain 12 is **±375 mV**, not ±375 µV: a figure in µV is
> wrong by 1000×. Whether gain 12 "fits most contractions" has to be checked against ±375 mV,
> together with the electrode offset of §4.

Noise figures are the 4000 SPS rows of Tables 1-4 (data sheet §8.1, typical values at +25 °C).
§8.1 does not state the clock for the tables; their data-rate column (4000 SPS at `DR` = 010,
`f_MOD`/256) matches a 2.048 MHz `f_CLK`, which is this board's clock and the §7.5 test condition, so
those rows are used without scaling.

## 3. Noise floor and SNR

At **gain 12, 4000 SPS**: `0.65 µV_RMS` over the full 1048 Hz sinc bandwidth
(Table 3, inputs shorted, ≥1000 readings, T_A = +25 °C).

Adding the front-end series resistance (`2 × 5.11 kΩ`, Johnson noise `0.291 µV_RMS`
over 500 Hz at 300 K):
```
band-limited ADC noise ≈ 0.65 × √(480/1048) = 0.440 µV_RMS      [white-noise assumption, FLAGGED]
total  = √(0.440² + 0.291²) = 0.528 µV_RMS  over 20-500 Hz
```

These are estimates: the 0.65 µV is the data-sheet figure, the band-limiting and the resistor noise are
calculated, and nothing here is measured (bring-up Step 4 measures the first part). The input RC
network does not change the estimate for a low-impedance source: its corners (§11, 3.16 kHz differential,
66.3 kHz common mode) lie well above the 20-500 Hz band. Electrode impedance lowers the differential
corner (§11).

| Facial sEMG amplitude | SNR = 20·log₁₀(V / 0.528 µV) |
|---|---|
| 10 µV | **25.5 dB** |
| 50 µV | **39.5 dB** |
| 500 µV | **59.5 dB** |

> **Assumption flagged:** the 10-500 µV facial-sEMG range is a working assumption **with no
> source**. It is not a datasheet figure and has not been checked against a peer-reviewed
> publication. The host software should treat it as provisional and measure the actual
> distribution during bring-up.

## 4. The DC-coupling headroom constraint - the host software must enforce this

The front end is **DC-coupled** (no series capacitor anywhere, see
[`05_netlist_table.md`](05_netlist_table.md) §3). With no coupling capacitor there is no DC-return
path to get wrong. But it has a consequence the host software owns:

**Electrode half-cell offset consumes full-scale headroom.** At gain 12 the FSR is
±375 mV. An Ag/AgCl pair with a 50 mV differential offset consumes 13 % of full scale; a
degraded or mismatched pair at 300 mV consumes 80 %.

**The host software must reject windows whose DC level exceeds ±60 % of full scale**
(`|code| > 0.6 × 2²³ = 5 033 165`), because the channel is approaching saturation and
its linearity is no longer trustworthy. This is a cheap check on data you already have.

## 5. Frame format

```
frame = 24 status bits + (24 bits × 8 channels) = 216 bits = 27 bytes
```

| Field | Bytes | Contents |
|---|---|---|
| Status | 3 | `1100` + `LOFF_STATP[7:0]` + `LOFF_STATN[7:0]` + bits 7:4 of the `GPIO` register (`GPIOD[4:1]`, the levels of the four GPIO pins) |
| CH1…CH8 | 3 each | 24-bit two's complement, MSB first |

The status format is SBAS499C §9.4.4.2 (p. 36): "1100 + LOFF_STATP + LOFF_STATN + bits[4:7] of the
GPIO register"; bits 7:4 of that register are `GPIOD[4:1]` (Table 25, p. 58). On this board the four
GPIO pins are pulled down, so those bits read `0000`.

A powered-down channel (`CHnSET = 0xE1`: `PD = 1`, `MUX = 001` input-short) still emits a full
3-byte word, and its output is set to 0 (SBAS499C §9.4.4.2, p. 36); the channel order stays the same.
The host software parses all 27 bytes and discards the inactive channel slots; the frame length does
not change with the channel map.

## 6. Timestamping and jitter

- **DRDY is the master time base.** Every frame is captured on the DRDY falling edge.
- `t_DR = 1 / 4000 = 250.0 µs`.
- SPI read of 216 bits at SCLK = 4 MHz takes `216 / 4×10⁶ = 54 µs` → **21.6 % duty cycle**,
  leaving **196 µs** of the frame period for inference. At 8 MHz it is 27 µs / 10.8 %. The
  reference firmware runs SCLK at 2 MHz: 108 µs, 43.2 % of the frame period.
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
| `LOFF_STATP[n]` / `LOFF_STATN[n]` | Electrode-off on channel n when optional DC lead-off is enabled. **In default M8 (`CONVEY-ACQ-3.0.0-M8`) active lead-off is disabled (`LOFF = 0x00`, `LOFF_SENSP/N = 0x00`), so clean status bits do NOT prove electrode contact or shared SRB1 integrity.** |
| `CONFIG3.BIAS_STAT` | Bias electrode disconnected - the common-mode loop is open, so *every* channel is suspect. **Reject the window across all channels.** In M8, also treat any suspect shared `SRB1` reference (common jump, open, persistent hum) as a whole-session fault. |
| Frame-counter gap | Dropped frame (`seq16` gap on accepted DRDY edges). Reject any window spanning the gap. |
| DC level > 60 % FS (§4) | Saturation risk. Reject. |

In the default Rev 53 M8 reference firmware (`ads1299.h`), active lead-off is disabled (`LOFF = 0x00`,
`LOFF_SENSP = 0x00`, `LOFF_SENSN = 0x00`). Earlier bipolar drafts enabled `LOFF = 0x04` (`COMP_TH = 000`
95 %/5 %, `ILEAD_OFF = 01` **24 nA**, `FLEAD_OFF = 00` **DC**); optional nA DC lead-off remains valid
electrically only because the front end is DC-coupled (§4), while microamp lead-off currents (6 uA / 24 uA)
are forbidden by the firmware register guard.

## 8. Transport bandwidth

```
Raw ADS1299 SPI frames:
  8 channels: 27 B × 4000 = 108 000 B/s = 108.0 kB/s = 864 000 bit/s ≈ 864 kbit/s
  6 channels: 21 B × 4000 =  84 000 B/s =  84.0 kB/s = 672 000 bit/s ≈ 672 kbit/s

Rev 53 M8/B8 binary USB wire packet (46 B with CRC8, seq16, and six-axis IMU polled every 4th accepted DRDY edge at 1 kHz ODR):
  8 channels + IMU: 46 B × 4000 = 184 000 payload B/s = 184.0 kB/s = 1 472 000 bit/s ≈ 1.47 Mbit/s
```

| Link | Capacity | Raw 27 B / Wire 46 B @ 4000 SPS | Verdict |
|---|---|---|---|
| Native USB CDC full-speed | 12 Mbit/s raw | 864 kbit/s (7.2 %) / **1.47 Mbit/s (12.3 %)** | **Required for 4 kSPS binary streaming** (test host backpressure on hardware) |
| USB high-speed | 480 Mbit/s | 0.2 % / 0.3 % | Ample |
| UART 921600 baud 8N1 | ~92.2 kB/s max | 184.0 kB/s | **Insufficient** for 4 kSPS binary wire packets |
| **BLE 5.0, 2 Mbit/s PHY** | ~0.2-1.4 Mbit/s sustained in practice | 864 kbit/s raw / 1.47 Mbit/s wire | **Not viable.** Even 6 channels at 672 kbit/s is marginal. |
| WiFi (ESP32-S3) | ≫ | trivial | Viable, at a power and latency cost |

No IMU FIFO timestamps or independent IMU sequence numbers travel in the 46-byte wire packet; scheduled polling on `seq16 % 4 == 0` must be checked for sample freshness and timing on physical hardware.

> **This is a hard constraint on the wearable.** BLE with Data Length Extension would carry
> 6 channels at 1 kSPS (21 B × 1000 = 168 kbit/s), but that configuration is ruled out by §1.
> At the sample rate the sEMG passband actually requires, **raw streaming over BLE does not
> close.** Either the link
> is wired during collection, or on-device feature extraction/decoding reduces what has
> to leave the board. That is an input to the host-software architecture, not a hardware defect.

## 9. Acquisition configuration version string

```
CONVEY-ACQ-<major>.<minor>.<patch>-<board-rev>
                │       │       │        └── PCB revision letter, e.g. A
                │       │       └── non-signal-affecting change (docs, firmware refactor)
                │       └── recoverable-by-reprocessing change (gain, sample rate)
                └── corpus-invalidating change (harness geometry, electrode, coupling, AFE, input network)
```

Current: **`CONVEY-ACQ-3.0.0-M8`** (default Rev 53 M8 build: eight positive `J2` odd-pin inputs referenced against shared `J4.1 SRB1`, separate `J3.1 BIAS`, `MISC1 = 0x20`, `BIAS_SENSP/N = 0xFF/0x00`, active lead-off disabled, 1 kHz IMU poll every 4th accepted DRDY edge). A separate compile-time build (`-DCONVEY_BIPOLAR_FIXTURE`) reports **`CONVEY-ACQ-3.0.0-B8`** for eight local P-N bipolar pairs (`MISC1 = 0x00`, `BIAS_SENSP/N = 0xFF/0xFF`, `J4` disconnected) for fixture comparison only. Major 3 carries the Rev 51-53 input RC network (5.11 kΩ per leg, 4.7 nF differential, 470 pF common mode, stages 3 and 4 of §11) and separates the M8/B8 montages and 46-byte / 1 kHz IMU framing from earlier `CONVEY-ACQ-2.0.0-A` (prior Rev 51-53 bipolar 100 Hz IMU default) and 1.x definitions. Never pool across major versions or across M8 and B8 profiles.

Firmware reports it in response to a `VERSION` command and stamps it into the header of
every recording. **The host software refuses to pool sessions whose *major* field differs**, and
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
| IMU full-scale range and ODR (gyroscope ±500 dps, accelerometer ±4 g, 1000 Hz ODR polled every 4th accepted DRDY edge in M8/B8 reference firmware; 100 Hz compatibility view in host Studio) | Range is recoverable by converting to physical units with the scale factor of the range in force (65.5 LSB per dps and 8192 LSB per g), provided no clipping occurred | minor |
| **Power domain (battery vs adaptor)** | **Treat as major.** It alters the common-mode environment and mains coupling even though the MCU does not. | major |
| MCU / inference host | **No effect.** Not in the signal chain. This is the whole point of the MCU-agnostic header. | patch |

### Safe to vary per session
Anything that does not alter the transfer function: MCU choice, host OS, recording
software, session ordering, designer, ambient temperature within spec, battery state of
charge (while regulated). **Nothing in the AFE, harness, or register set.**

## 10. Channel-to-anatomy map - **CONVEY-MAP-2.0-M8 (default) and CONVEY-MAP-1.0 (B8 fixture comparison)**

**Active default: `CONVEY-MAP-2.0-M8` (Rev 53 training rig), 8 referential channels, unilateral (right) + midline, 10 contacts total.** Channels 1-8 sit on the eight placement landmarks below using `J2` odd pins `1, 3, 5, 7, 9, 11, 13, 15` (`ELEC_1P` to `ELEC_8P`) referenced against a shared reference on `J4.1` (`SRB1`) plus a separate driven bias electrode on `J3.1` (`BIAS`). Leave `J2` even harness positions unpopulated for M8 (`J3.2` and `J4.2` unused). Surface recordings mix sources across neighboring muscles.

**Superseded default kept for fixture comparison only: `CONVEY-MAP-1.0` (`CONVEY-ACQ-3.0.0-B8`), 8 bipolar P-N pairs (16 pads + BIAS).** The IED column below applies to B8 bipolar pairs only; M8 uses one sensing pad per channel landmark against shared `SRB1`.

| Ch | Landmark site | Side | B8 fixture IED (not used in M8) | Role |
|---|---|---|---|---|
| 1 | Masseter | R | 20 mm | Jaw closure - stop consonants /p b t d k g/, speech gating |
| 2 | Zygomaticus major | R | 20 mm | Lip-corner retraction - /i e/, fricatives /s ʃ/ |
| 3 | Levator anguli oris | R | 15 mm | Lip-corner elevation; **named explicitly in AlterEgo** |
| 4 | Depressor anguli oris | R | 15 mm | Lip-corner depression - open vowels /a ɔ/, labials |
| 5 | Mentalis | M | 20 mm | Bilabials /p b m/, labiodentals /f v/, /u o/ - **AlterEgo rank 1** |
| 6 | Ant. belly of digastric | M | 20 mm | Jaw opening, tongue depression - **AlterEgo rank 4 region** |
| **7** | **Inner laryngeal** | R | 20 mm | **AlterEgo rank 2** |
| **8** | **Outer laryngeal / hyoid** | R | 20 mm | **AlterEgo rank 3** |

- **M8 default (`CONVEY-ACQ-3.0.0-M8`, `CONVEY-MAP-2.0-M8`):** `MISC1 = 0x20` (`SRB1` routed to all negative inputs), `BIAS_SENSP = 0xFF`, `BIAS_SENSN = 0x00` (P-only bias derivation, bench hypothesis to validate on fixtures), `LOFF = 0x00`, `LOFF_SENSP/N = 0x00`. Sensing leads on `J2` odd pins `1, 3, 5, 7, 9, 11, 13, 15`, shared `REF` on `J4.1` (`SRB1`), driven `BIAS` on `J3.1` (5.11 kΩ series on every input, REF and BIAS). **Host-software input dimensionality = 8.**
- **B8 fixture comparison (`CONVEY-ACQ-3.0.0-B8`, `CONVEY-MAP-1.0`):** `MISC1 = 0x00`, `BIAS_SENSP/N = 0xFF/0xFF`, `LOFF_SENSP/N = 0x00`, all 16 `J2` pins populated as 8 P-N pairs (`1/2` to `15/16`), `J4` disconnected, driven `BIAS` on `J3.1`.
- **Single-ADC limit:** one ADS1299 digitizes 8 simultaneous differences; never treat `J2` P and N pins as 16 independent sites.

### Why unilateral, and why these sites

The decisive evidence is Kapur et al., *AlterEgo: A Personalized Wearable Silent Speech
Interface* (IUI 2018), an ADS1299-based (OpenBCI, gain 24) silent-speech interface, and
the only source available that **ranked** electrode sites by data rather than asserting them. They
reduced a **30-point grid** to 7 sites by feature ranking, and state verbatim:

> *"Symmetrical equivalents of target locations across the craniocaudal axis were ignored
> in order to avoid feature repetition."*

That is a deliberate rejection of bilateral placement: mirrored sites were
discarded as redundant features, not overlooked. Their resulting ranking:

| Rank | Region | | Rank | Region |
|---|---|---|---|---|
| 1 | **Mental** | | 5 | Inner infra-orbital |
| 2 | **Inner laryngeal** | | 6 | Outer infra-orbital |
| 3 | **Outer laryngeal** | | 7 | Buccal |
| 4 | **Hyoid** | | | |

**Neck and chin outrank cheek.** A cheek-weighted map, with most channels on masseter,
zygomaticus and temporalis, has **no laryngeal or hyoid channel** and misses the regions ranked
2 to 4. Channels 7 and 8 close that gap using capacity the board populates anyway.

### Electrode positions

The table gives sites and inter-electrode distances, not coordinates. The site positions
**require confirmation against a real face before fabrication.**

### The one thing that could reverse this

AlterEgo decodes **true subvocalization**, no visible facial movement. If CONVEY asks
subjects to visibly **mouth** words instead, the facial
articulators carry far more signal and the laryngeal channels matter proportionally less.
The task definition is a host-software input that feeds back into the electrode geometry, and it is
**unresolved**. Channels 7/8 are the ones at risk; channels 1-6 are robust either way.

### Also raised by AlterEgo, not acted on

They sampled at **250 Hz**, a 65 Hz effective bandwidth after the ADS1299 sinc, and
still reported usable accuracy. That is a genuine challenge to the 20-500 Hz passband this
contract assumes, and hence to §1's sample-rate argument. **4000 SPS stands regardless**, on
the principle that you can always decimate but cannot recover what was never sampled. Whether
the information actually lives above 65 Hz is a host-software question rather than a hardware
assumption.


## 11. Acquisition parameters in physical units

For pooling CONVEY recordings with public sEMG corpora:

| Parameter | Value |
|---|---|
| µV per LSB | **0.04470 µV** at gain 12 (full table in §2) |
| Realized analog band | **DC to about 978 Hz** (−3 dB point of the whole chain, calculated for a zero-impedance source: the sinc³ filter alone is 1048 Hz and the 3.16 kHz input network lowers the combined point to 978 Hz; electrode impedance lowers it further) |
| Input-referred noise | **0.528 µV_RMS** over 20-500 Hz (incl. front-end resistance) |
| Electrode configuration | **Default M8 (`CONVEY-MAP-2.0-M8`):** 8 referential channels (`J2` odd pins vs shared `J4.1 SRB1`, separate `J3.1 BIAS`, 10 contacts). **B8 fixture comparison (`CONVEY-MAP-1.0`):** 8 bipolar P-N pairs (16 pads + BIAS) |
| Inter-electrode distance | **M8:** single contact per site landmark against shared `SRB1` (physical pad footprint and spacing require measurement on real electrodes). **B8 fixture (`CONVEY-MAP-1.0`):** 20 mm on Ch1, 2, 5, 6, 7, 8 · 15 mm on Ch3, 4 |
| Electrode material | Ag/AgCl, wet gel - **part, collar diameter and active area TBD (is a `major` version field)** |
| Reference / bias | **M8:** separate shared `REF` on `J4.1` (`SRB1`) and driven `BIAS` (RLD) on `J3.1`, 5.11 kΩ series each. **B8 fixture:** driven `BIAS` on `J3.1`, `J4` disconnected |

### Complete filter chain, in order

| # | Stage | Type | Corner | Domain |
|---|---|---|---|---|
| 1 | Electrode-skin interface | - | not modelled | analog |
| 2 | TVS array shunt capacitance (at the connector side of each series resistor) | 1st-order LP | ≫ band | analog |
| 3 | Common-mode RC (`5.11 kΩ` in series, `470 pF` from each input to AVSS) | 1st-order LP | **66.3 kHz** (design value) | analog |
| 4 | Differential RC (`2 × 5.11 kΩ`, `4.7 nF` across each input pair, plus the two `470 pF` in series) | 1st-order LP | **3.16 kHz** (design value; 3.31 kHz from the 4.7 nF alone) | analog |
| 5 | PGA small-signal BW at gain 12 | 1st-order LP | **55 kHz** (Table 5) | analog |
| 6 | ΔΣ modulator | 2nd-order noise shaping | `f_MOD` = 1.024 MHz | mixed |
| 7 | **On-chip sinc decimation** | sinc³ | **−3 dB at 1048 Hz** | digital |
| 8 | *(host-software bandpass)* | the host software's choice | - | digital |

Derivation of stages 3 and 4 (design values from the part values, not measured):

```
common mode   f = 1 / (2π × 5.11 kΩ × 470 pF)                     = 66.3 kHz    τ = 2.40 µs
differential  f = 1 / (2π × 10.22 kΩ × (4.7 nF + 470 pF / 2))      = 3.16 kHz    τ = 50.4 µs
settling to 0.1 % (6.9 τ): differential 0.35 ms, common mode 17 µs
```

Both corners lie above the 20-500 Hz band. At 500 Hz the differential stage attenuates by 0.11 dB
and shifts the phase by 9.0 degrees (design values); a corpus-matching model should include it.

These values are for a zero-impedance source. The electrode-skin impedance is in series with the
5.11 kΩ resistors: taken as a plain resistance per electrode, 10 kΩ lowers the differential corner to
about 1.07 kHz (0.9 dB at 500 Hz), 20 kΩ to about 640 Hz (2.1 dB) and 50 kΩ to about 290 Hz (5.9 dB);
calculation. A real electrode's impedance depends on frequency, so these figures are indicative only.
Measure the impedance of the electrodes in use (bring-up plan) before relying on the band above.

**Stage 7 dominates the upper corner.** There is no high-pass anywhere: the chain is
DC-coupled, so the lower corner is **DC** and electrode offset appears directly in the
data (see §4). The host software can forward-model this chain onto another dataset, or invert
stages 3-7 to match CONVEY data to a differently-filtered corpus.

---

# PART 2 - COMPUTE AND DEPLOYMENT ENVELOPE

**Architecture is a host-software output, not a hardware input.** Nothing below presupposes a
model architecture, and none is decided. What the hardware owes the host software is this
envelope.

## 12. Tiers

| Tier | Host | When | Purpose |
|---|---|---|---|
| 1 - Development | Laptop-class machine: multi-core x86-64 CPU, 16 GB of RAM or more, discrete NVIDIA GPU (class description, not a confirmed specification) | Now | All training, evaluation, full-fidelity inference |
| 2 - Deployment | SBC (Pi 5 class, Orange Pi 5, Jetson Orin Nano) | Once accuracy targets are met | Untethered operation |
| 3 - Embedded | 32-bit MCU (Teensy 4.1 / STM32H7 / ESP32-S3) | Endgame, model frozen | Self-contained device |

> **Open item:** the exact CPU, RAM, GPU and GPU memory (VRAM) of the development machine are not
> recorded here. Record them before designing against Tier 1, VRAM first: it decides whether
> training runs locally at all.

## 13. Windowing memory - the number that actually binds

```
200 ms window at 4000 SPS = 800 samples exactly
8 ch × 800 × 4 B (int32) = 25 600 B = 25.0 kB     ; double-buffered 50.0 kB
6 ch × 800 × 4 B         = 19 200 B = 18.75 kB    ; double-buffered 37.5 kB
```

| Host | On-chip SRAM | 8 ch double-buffered | Fraction |
|---|---|---|---|
| ESP32-S3 | 512 kB (+ optional 8 MB PSRAM) | 50.0 kB | **9.8 %** |
| Teensy 4.1 | 1 MB (512 kB TCM + 512 kB OCRAM) | 50.0 kB | **4.9 %** |
| STM32H743 | 1 MB | 50.0 kB | **4.9 %** |

**The sample-rate choice does not bind the Tier 3 RAM budget.** Even at 4000 SPS and
8 channels, windowing costs 5-10 % of on-chip SRAM on all three candidates. Model
activations are the real constraint, and those are a host-software output.

For comparison, at 1 kSPS the double-buffered window would be 8 × 200 × 4 B × 2 = 12 800 B
= 12.5 kB, a saving of 37.5 kB on a device with 512-1024 kB. **That is not a reason to accept
a sample rate that cannot represent the signal.**

## 14. Budgets per tier

| Budget | Tier 1 (laptop) | Tier 2 (SBC) | Tier 3 (MCU) |
|---|---|---|---|
| Weight storage | Not binding | GB-scale, SD/eMMC | **~6 MB of 8 MB flash** after firmware |
| Working RAM (activations) | Not binding - **record VRAM** | GB-scale | **~400 kB** of on-chip SRAM, net of the 50.0 kB window buffer and stack |
| Latency per decision | End-to-end target below; identical at every tier | ← same | ← same |
| Concurrent load | Not binding | Stream ADC + infer | Stream ADC + infer, 21.6 % of every frame period already spent on SPI at 4 MHz SCLK (43.2 % at the reference firmware's 2 MHz, §6) |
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

Parameter counts are the nominal model sizes (estimate). **This is a category difference,
not a tuning problem.**

A quantized classifier of ~2 MB int8 fits the 6 MB budget with room for firmware.

**Resolution, option (a):** the generative stage stays on a paired phone or SBC while
the MCU handles only the classifier and token buffer. Tier 3 is therefore *in scope for
classification only*. Option (b), a deterministic grammar/template expander over the
token buffer, is the fallback if the pairing is unacceptable, and is bounded by the same
6 MB envelope. No architecture is named for either; that is the host software's search.

## 16. What the hardware does about all this

- **The inference host is undecided, and the board does not care.** SPI + control on a
  2.54 mm header; no MCU on board. Changing host is a cable change, not a respin, and
  under the single-board constraint a respin would mean recollecting the corpus.
  **One constraint is binding on host choice, see §17.**
- **Sustained SPI throughput is settled** (§6): 21.6 % frame duty at 4 MHz. Assumes DMA
  with double-buffering on the host; without DMA, a 216-bit programmed transfer every
  **250 µs** will dominate a small MCU.
- **Tier-1-only features**, droppable in a cost-reduced respin: the BIASREF test pad `TP4`, the
  unfitted tuning footprints `C71` to `C74` once the bench has settled them, and the SRB1/SRB2
  electrode paths if EEG mode is abandoned. There is no GPIO or test header; the ADS1299 GPIO1-4 are
  unused and pulled down to `DGND` through `R22`-`R25`.
- **Not droppable at any tier:** the isolation barrier, while the device can be powered
  from a mains-derived adaptor.

---

## 17. The ADC and the IMU do NOT share a MISO line - **binding on host selection**

An IMU on the same SPI bus would normally share MISO with the ADC, using its own chip select.
**On this board that is not workable**, and the board does not do it.

### Why it does not work

Bus sharing relies on a de-selected slave releasing MISO to high-impedance. The ADS1299 does
that correctly. But its `DOUT` reaches the host **through the isolation barrier**, and the
**ISO6762F-Q1 (like the baseline ISO7762) has no output-enable**, its pin list is only `INx`, `OUTx`, `VCC1/2`, `GND1/2`.
Its output is push-pull and **drives continuously whenever it is powered**, regardless of
what the ADS1299 is doing.

So every IMU transaction on a shared MISO would put the isolator's output driver in direct
contention with the IMU's `AP_SDO` driver, corrupted reads at best, damaged drivers at worst.

### What the board provides

| Net | Endpoints | Header pin |
|---|---|---|
| `SPI_MISO` | `U7.7` (ADS1299 data, via the barrier) → `J1.5` | **J1.5** |
| `SPI_MISO_IMU` | `U8.1` (`AP_SDO`) → `J1.14` | **J1.14** |

`SPI_SCLK`, `SPI_MOSI` and the two chip selects (`nCS`, `nCS_IMU`) remain shared. Only the
return path is split. `J1` has **15 pins**.

### What the host must therefore do

Pick **one**:

1. **Two SPI peripherals**, ADC on one, IMU on the other. Cleanest, and most candidate
   hosts have ≥2 (ESP32, STM32, RP2040, most Linux SBCs).
2. **One peripheral, muxed MISO**, an external 2:1 mux selected by the same line that
   drives the chip selects. One extra part, off-board.
3. **One peripheral, bit-banged IMU**, the IMU is read at a low rate (it is a
   synchronisation reference, not a signal source), so a software SPI on GPIO is tolerable.
   Do **not** bit-bang the ADC path: that is 4000 frames/s.

> **This is the only place where the hardware constrains the host choice.** Everything
> else in §16 still holds, changing host is a cable change. But a host with exactly one
> usable SPI peripheral and no spare GPIO for option 2 or 3 is ruled out, and that
> should be checked *before* a host is committed to, because the corpus cannot be recollected.

### Consequence for timestamping (§6)

None. The IMU is sampled on its own schedule against the shared 32.000 kHz `CLKIN`, and the
ADC frame counter remains the master time base. Splitting the return path changes *how* the
host reads the IMU, not *when* either device samples.
