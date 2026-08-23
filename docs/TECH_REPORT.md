# CONVEY - Technical Report

**An open, patient-isolated, 8-channel biosignal acquisition board (EEG · surface EMG · ECG)**

Reverie Hacks 2026 · Embedded Systems track
Design state: **fab-ready, 2026-08-23** · KiCad 10 · Repository: https://github.com/kennito2035/convey

> **Read this first.** CONVEY is a *design-verified, fabrication-ready* board. It has **not yet
> been fabricated**; every performance figure in this report is a datasheet value or a design
> calculation and is labelled as such. Section 11 explains why, and what we did instead of a
> physical prototype. Nothing here is a medical-device claim.

---

## 1. Abstract

CONVEY is a 64 × 64 mm, 4-layer, 146-component board built around the Texas Instruments
**ADS1299**, an 8-channel, 24-bit, simultaneous-sampling biopotential front end. The patient-side
analog domain (electrodes, ADC, reference, clock, low-noise regulators) is separated from the
host-side digital domain (MCU header, IMU, input protection) by an **8.000 mm creepage barrier
with no copper on any of the four layers**; power crosses it through a medical-grade isolated
DC/DC converter (RECOM REM1-0512S, 5.2 kVDC) and signals through reinforced digital isolators
(ISO7761F / ISO7762F, 5000 V_RMS). The same acquisition chain records EEG, surface EMG or ECG:
sample rate (250 SPS-4 kSPS), gain (1-24), reference routing and the active bias drive are all
register settings. A 6-axis IMU on the host side is clock-locked to the ADC's 2.048 MHz oscillator
(÷64 → 32.000 kHz CLKIN) so motion and biosignal share one time base. The board is MCU-agnostic
(15-pin SPI/control header) and is powered from a 5 V USB power bank through an eFuse with
over-voltage lock-out. The design passes KiCad DRC with zero errors, 56 project-specific automated
gates, a Gerber-level isolation-barrier check, and a two-pass adversarial design review;
the JLCPCB package (Gerbers, BOM with live-verified stock, pick-and-place) is ready to upload.

## 2. Problem and motivation

Biopotential acquisition (EEG, EMG, ECG) is the entry point to neuroscience, rehabilitation
engineering, human-computer interaction and physiology education. The research-grade hardware
that students and independent researchers actually reach for is the OpenBCI Cyton family, also
built on the ADS1299. In the Philippines an 8-channel Cyton lands at roughly **₱70 000+** and the
16-channel Cyton + Daisy at **₱140 000+**, before shipping, import duties, electrodes and
accessories. Source: the OpenBCI store (shop.openbci.com) viewed from the Philippines on 23 August
2026, which prices the Cyton 8-channel board at **₱78,200.00** and Cyton + Daisy 16-channel at
**₱156,500.00** (USD 1,249.00 and USD 2,499.00 in the US store view), so the round figures above are
conservative; store screenshots are in the submission gallery. For a student or a hobbyist that is not a purchase, it is a wall.

The Cyton is the right benchmark because it is built on the same front end. The table puts the two
side by side; the CONVEY column is design values, the Cyton column is what OpenBCI publishes
(docs.openbci.com, Cyton specifications and data-format pages, read 23 August 2026). The Cyton is a
shipping product with a mature software ecosystem; CONVEY is a verified design that has not been built.

| | CONVEY (design values) | OpenBCI Cyton (published) |
|---|---|---|
| Front end | TI ADS1299, 8 differential channels, 24-bit | TI ADS1299, 8 channels, 24-bit |
| 16 channels | two ADS1299 in daisy-chain on the same architecture (roadmap) | Daisy module (shipping) |
| Sample rate to the host | 250 SPS to 4 kSPS over wired SPI | 250 Hz default; faster rates limited by the RFduino wireless link |
| Host link | 15-pin SPI header, any microcontroller; reference ESP32-S3 firmware | on-board PIC32MX250F128B plus RFduino BLE radio to a USB dongle |
| Subject isolation | 8.000 mm copper-free barrier on all 4 layers, reinforced isolators 5000 V_RMS, isolated DC/DC; wired to a mains-free power bank | battery-only power and a wireless link, so no galvanic path to the host |
| Power input | 5 V USB power bank through an eFuse (OVLO 5.73 V, UVLO 4.17 V, 0.46 A limit, reverse diode) | 3 to 6 V DC battery only |
| Electrode protection | TPD4E1B06 TVS on all 19 electrode paths, 0.1 % matched 5.11 kΩ, C0G anti-alias network | not stated on the specification page |
| Motion sensing | ICM-42688-P, 6-axis (accelerometer + gyroscope), clock-locked to the ADC oscillator | LIS3DH 3-axis accelerometer, 25 Hz |
| On-board storage and radio | none; the host provides them | micro SD slot, BLE radio |
| Board | 64 × 64 mm, 4 layers | 2.41 in (61 mm) octagon |
| Licence | CERN-OHL-S v2 hardware, MIT firmware | open-source hardware, design files on GitHub |
| Status | fab-ready, DRC clean, barrier verified on the Gerbers; not yet fabricated | shipping product |
| Price | about USD 190 per assembled board at a quantity of two, before shipping (Section 10) | ₱78,200.00 (about USD 1,249) before shipping and import |

*Table 1: CONVEY against the OpenBCI Cyton. Where CONVEY adds something, it is isolation that does
not depend on a battery, a wired 4 kSPS path, a motion sensor on the same clock as the ADC, explicit
input protection, and a host-agnostic interface; where the Cyton is ahead, it exists, it is wireless,
and it logs to SD.*

CONVEY sets out to do two things:

1. **Make the first step accessible:** a single board, built from stock parts on a standard
   4-layer process with economic SMT assembly, that gives the same ADS1299 acquisition chain,
   proper patient isolation, and a wired-in motion reference.
2. **Make the instrument itself understandable:** every decision (part choice, value, layout
   rule, verification gate) is written down in the public design documents (schematic
   specification, net list, bring-up plan, design review), so the board can be studied, audited
   and modified rather than treated as a black box.

The name states the purpose. To convey is to carry something from one place to another and to
communicate a message or express what is felt. The brain, the heart and the muscles already produce
those messages as microvolt signals; the board's job is to carry them across the isolation barrier,
cleanly and safely, to where they can be read and understood.

The design is deliberately **general-purpose**: nothing in the chain is specific to one
modality. The facial sEMG montage in Section 4.6 is one example of
how eight channels map onto anatomy; a 10-20 EEG subset or a limb-plus-precordial ECG set maps
onto the same connector.

## 3. System architecture

![Block diagram](../hardware/images/block_diagram.png)

<details>
<summary>Block diagram source (Mermaid)</summary>

```mermaid
flowchart LR
  subgraph P["PATIENT DOMAIN (isolated)"]
    E["Electrodes: J2 16 inputs, J3 BIAS, J4 SRB1/SRB2"] --> T["TVS TPD4E1B06 x5"]
    T --> R["5.11 kOhm 0.1 % + 10 nF / 560 pF C0G"]
    R --> A["ADS1299: 8-ch 24-bit, gain 1-24, internal 4.5 V reference"]
    A --> B["Active bias drive 1 MOhm || 1 nF to BIAS electrode"]
    Y["ASEM1 2.048 MHz MEMS oscillator"] --> A
    Y --> D["SN74HC4040 divide by 64 = 32.000 kHz"]
    L["TPS7A49 x2: 5.0 V AVDD / 3.3 V DVDD, ultralow noise"] --> A
    S["TPS3808 supervisor gates the oscillator until DVDD is good"] --> Y
  end
  subgraph BAR["8 mm BARRIER: no copper on any of the 4 layers"]
    I1["ISO7761F: 5 channels to host, 1 to patient side"]
    I2["ISO7762F: 4 channels to host, 2 to patient side"]
    X["REM1-0512S: 5 V to 12 V isolated DC/DC, 5.2 kVDC"]
  end
  subgraph H["HOST DOMAIN"]
    J["J1 15-pin header: SPI, DRDY, RESET, PWDN, START, CLKSEL, IMU CS/INT/MISO, 3V3, GND"]
    M["ICM-42688-P IMU, CLKIN 32.000 kHz"]
    V["J5 5 V in: TPS2596 eFuse OVLO/UVLO/ILIM, reverse diode, TLV702 3.3 V"]
  end
  A <--> I1 <--> J
  A <--> I2 <--> J
  D --> I2 --> M --> J
  V --> X --> L
  V --> M
```

</details>

*Figure 1: Block diagram (`hardware/images/block_diagram.png`). Only two things cross the barrier: isolated
power (REM1) and isolated signals (ISO776x). Renders: `hardware/images/board_iso.png`, `zoom_barrier.png`.*

![Angled render](../hardware/images/board_iso.png)

The board identity chosen at the start of the project and kept throughout: **an MCU-agnostic
acquisition board with a self-contained, copy-pasteable analog front-end sub-block**. The MCU is
not in the signal chain, so it lives on a header; the host can be changed (ESP32-S3, STM32,
Teensy…) without a board respin. Full schematic: `hardware/docs/CONVEY_schematic.pdf`; per-block
crops in `hardware/images/sch/`.

## 4. Signal chain

### 4.1 Per-input front end (×16 inputs + BIAS, SRB1, SRB2)

Electrode → **TPD4E1B06** quad TVS (V_RWM ±5.5 V, C_L 0.95 pF max, I_LEAK 0.5 nA, ESD ±12 kV
contact / ±15 kV air) → **5.11 kΩ 0.1 %** series resistor → **10 nF C0G** differential +
**560 pF C0G** common-mode capacitors → ADS1299 input. The 0.1 % tolerance preserves the ADC's
common-mode rejection (CMRR is limited by source-impedance mismatch); the 10:1 differential-to-
common-mode capacitor ratio follows the ADS1299 datasheet's layout guidance. Class-1 **C0G**
dielectric is mandatory: class-2 ceramics (X7R/X5R) are piezoelectric and
generate charge under mechanical stress; on a body-worn board that is a noise source. For the
same reason the reference capacitor C15 is a **polymer tantalum** (Panasonic POSCAP 6TPE100MAZB,
100 µF / 6.3 V), per SBAS499C §11.

![Electrode input block](../hardware/images/sch/sch_01_electrode_input.png)

### 4.2 ADC configuration and rates

| Parameter | Value | Note |
|---|---|---|
| Master clock f_CLK | 2.048 MHz (on-board MEMS oscillator) | datasheet window 1.5-2.25 MHz |
| Modulator f_MOD | 1.024 MHz | f_CLK / 2 |
| Data rates | 250, 500, 1000, 2000, **4000** SPS (DR[2:0]) | |
| −3 dB bandwidth at 4000 SPS | 1048 Hz | 0.262 × f_DR, datasheet sinc tables |
| Why 4 kSPS for EMG | at 1 kSPS the sinc filter is already −3 dB at 262 Hz; a 20-500 Hz EMG band is unreachable regardless of Nyquist | contract §1 |
| Reference | internal 4.5 V, VCAP1 100 µF polymer tantalum, VREFP 10 µF | |

### 4.3 Resolution and noise (datasheet values)

LSB = (2 × V_REF / gain) / 2²⁴ with V_REF = 4.5 V.

| Gain | Full scale | LSB | Input-referred noise at 4 kSPS (SBAS499C Tables 1-4) |
|---|---|---|---|
| 1 | ±4.5 V | 536.4 nV | 4.33 µV_RMS |
| 6 | ±750 mV | 89.4 nV | 0.93 µV_RMS |
| **12** | **±375 mV** | **44.70 nV** | **0.65 µV_RMS** |
| 24 | ±187.5 mV | 22.35 nV | 0.56 µV_RMS |

Estimated total over a 20-500 Hz EMG band at gain 12, including the Johnson noise of the two
5.11 kΩ series resistors (0.291 µV_RMS): **≈ 0.53 µV_RMS** (white-noise scaling assumption,
flagged in the acquisition contract). CMRR −110 dB (datasheet). These are **design estimates**; the
bring-up plan's Step 4 (shorted-input noise floor) is the measurement that replaces them.

### 4.4 Bias drive and reference routing

The ADS1299's bias amplifier drives the BIAS electrode with the inverted common-mode of the
selected channels (right-leg-drive principle), cancelling mains pickup at the source. CONVEY's
feedback network is **1 MΩ ∥ 1 nF C0G** (R17 / C20; pole 159 Hz, the value TI's support engineers
named for this loop so that two or three mains harmonics stay inside it; the datasheet example of
1.5 nF, 106 Hz, is the documented alternate on the same pads, see the bring-up plan Step 8B), with a jumper
(JP2) to break the loop for testing and a test pad (TP4) on BIASREF. SRB1/SRB2 are brought to
their own connector (J4) so a single reference electrode can serve all channels (EEG style) or
the inputs can be fully differential (EMG/ECG style), selected in `MISC1`/`CHnSET`.

### 4.5 Lead-off detection

The ADS1299's current-source lead-off detection (6 nA / 24 nA, DC or AC) is available on every
channel; the bring-up plan defines its expected behaviour (Step 7).

### 4.6 Example montages

![Example montages](../hardware/images/electrode_placement.png)

*Figure 2: The same eight inputs as a facial/laryngeal sEMG montage (CONVEY-MAP-1.0), an ECG
limb + precordial set, and an EEG 10-20 subset, drawn on public-domain anatomical plates (Gray's
Anatomy 378 and 1220) and a CC0 10-20 map. Montage is a cable, not a board change.*

## 5. Isolation and patient safety

| Measure | Implementation | Source |
|---|---|---|
| Creepage / clearance | **8.000 mm** band (board y 60-68 mm) across the full width, **no tracks, vias, pads or pours on any of the 4 layers**; enforced by a KiCad rule area, checked in the netlist (every net single-sided) and on the Gerbers (Section 9) | design rule, `verify_gerber_barrier.py` |
| Signal isolation | ISO7761F (5 fwd / 1 rev) + ISO7762F (4 fwd / 2 rev), DW package = **reinforced, 5000 V_RMS** (DIN EN IEC 60747-17); F-suffix = outputs default **low** when the host side is unpowered, so the ADC is held in reset/power-down if the host is dark | SLLSER1H |
| Power isolation | RECOM **REM1-0512S**, 1 W, reinforced, 5.2 kVDC / 4 kVAC, 2×MOPP at 250 VAC, 25 pF typ coupling | REM1 datasheet p. 3 |
| Electrode ESD | TPD4E1B06 on all 19 electrode paths, ±12 kV contact / ±15 kV air (IEC 61000-4-2 level 4 exceeded) | SLVSBQ8E |
| Mechanical | Mounting holes H1-H4 **carry no net** - non-conductive standoffs only; a metal chassis can never bridge the domains | design rule, documented in the ordering README |
| Power-up sequencing | ADS1299 §11.1 sequencing satisfied by the isolator default-low state and a pull-down on the isolated side; the oscillator is gated by a TPS3808G30 supervisor until DVDD is valid (1.25 s delay) | netlist §7a |
| Bring-up gate | Step 0 of the bring-up plan: > 10 MΩ between every host and isolated net before the board is ever powered or touches skin | `10_bringup_plan.md` |

![Barrier on all layers](../hardware/images/barrier_all_layers.png)

*Figure 3: Where the barrier is. Top layout with the board's own design note, and all four copper
layers with the 8 mm band highlighted: no copper on any of them; only U2, U6 and U7 straddle it.*

![Barrier](../hardware/images/zoom_barrier.png)

*Figure 3b: The barrier: REM1 (left) and the two isolators straddle the copper-free band. The
band is also visible as the empty stripe on the inner ground plane (`layer_In1_Cu.png`).*

## 6. Power and input protection

Chain: **J5 (5 V, JST ZH) → TPS259631 eFuse → D6 reverse-polarity Schottky → V_IN_F** → (a)
TLV702 3.3 V host regulator, (b) REM1-0512S → **V_ISO_IN ≈ 12.6 V** → two **TPS7A4901**
ultralow-noise LDOs: **5.02 V AVDD** (324 k/100 k) and **3.29 V DVDD** (178 k/100 k), each with
NR/SS noise-reduction capacitors and 1 µF X7R/25 V input capacitors at the pins; TPS3808G30
supervises DVDD and gates the oscillator.

| Protection (TPS2596) | Value | Why |
|---|---|---|
| Over-voltage lock-out | **5.73 V** rising (5.50-5.92 V worst case), 5.25 V falling | TLV702 absolute max 6.0 V, REM1 max 5.5 V; a 9 V / 12 V adapter now simply locks out instead of destroying the regulators |
| Under-voltage lock-out | 4.17 V rising / 3.82 V falling | brown-out on a dying power bank |
| Current limit | **0.46 A** (R_ILM 2 kΩ) | worst-case board draw ≤ ~0.3 A |
| Inrush | dV/dt 4.2 mV/µs (10 nF) → ~92 mA into ~22 µF | power-bank friendly |
| Reverse polarity | D6 (the TPS2596 has none) | |

Current budget (from the design review): ADS1299 7.14 mA AVDD + 1 mA DVDD, isolators ≤ 7 mA per
side, oscillator ≤ 7 mA, REM1 input ≤ ~0.3 A including conversion overhead. Copper: power traces
0.45 mm (0.60 mm on the input chain); IPC-2221 external 1 oz at ΔT 10 °C gives 1.34 A for 0.45 mm,
**at least a 4× margin**; drop ≤ 15 mV over 50 mm. A 10 Ah power bank therefore runs the board for
well over a day; the isolated side never sees mains.

Two LEDs: **POWER** (red, the input survived the eFuse and reverse protection) and **STATUS** (blue, the whole
isolated chain, DC/DC → LDO → supervised rail, is alive).

## 7. Clocking and IMU synchronisation

A single **ASEM1-2.048MHZ-LR-T** MEMS oscillator (−40…+85 °C variant) drives the ADS1299 CLK pin
directly and an **SN74HC4040** counter whose Q_F output (÷64) yields **32.000 kHz**. That clock
crosses the barrier on an isolator channel, is edge-shaped (1 kΩ / 22 pF) and enters the
**ICM-42688-P** IMU's CLKIN pin (RTC mode), inside its 31-50 kHz CLKIN window. Consequence: the
IMU's ODR and FIFO timestamps are derived from the same crystal as the ADC sample clock, so the
two streams can be aligned exactly rather than by interpolation, and motion artefacts can be
regressed out of the biosignal.

One trap is documented for firmware authors: with `TMST_RES = 0` the IMU's timestamp register
assumes a 32.768 kHz RTC, so values must be scaled by 32.768/32.000 = 1.024 (DS-000347 §12.7);
with `TMST_RES = 1` the count is exactly 32 per millisecond with no scaling. The reference
firmware uses the latter. The board provides **separate MISO lines** for the ADC and the IMU
(J1 pins 5 and 14) because the ADS1299's DOUT is not tri-stated in RDATAC mode; the host must
read the IMU between DRDY frames.

## 8. PCB design

| | |
|---|---|
| Size / layers | 64 × 64 mm square, 4 layers: F.Cu signal · In1 ground (GND_HOST / AVSS, split at the barrier) · In2 power (V3V3_HOST / DGND, split) · B.Cu signal |
| Process | 1.6 mm FR-4, 1 oz outer / 0.5 oz inner, 0.127 mm (5 mil) minimum trace/space, 0.6/0.3 mm vias (0.8/0.4 mm on the power rails), 282 plated holes, no NPTH, no controlled impedance, black mask, ENIG recommended; a standard JLCPCB 4-layer job |
| Placement | Host strip (y 42.5-60): J1 header centred on the board, IMU + clock shaping, eFuse pocket under the header, POWER LED. Barrier band (y 60-68). Isolated section: ADS1299 centre with decoupling at the pins (0402 columns 1.5 mm from the supply pins, each AVSS on its own plane via), 8-channel input cells in rows toward J2 (bottom edge, right-angle 2×8), LDOs/oscillator/supervisor, BIAS/SRB connectors on the left edge aligned with the power input |
| Track-width convention (permanent gate) | power 0.45 mm target / 0.25 floor (0.60 on the input chain), ground stubs / electrode / analog 0.20, digital 0.15, ADC input fan-out 0.127; width changes only at pads or vias |
| Routing style | 45° geometry, no free 90° corners (census-checked), inner-layer pours only (no outer pours), every plane island verified stitched by connectivity rather than fill presence |

![Top](../hardware/images/board_top.png)
![Copper layers](../hardware/images/layer_In1_Cu.png)

*Figures 4-5: Top render; In1 ground plane showing the barrier as the empty band.*

## 9. Verification

The design is gated by tools that run in seconds and that a reviewer can re-run from the
repository; none of the claims below rests on a summary.

| Gate | What it proves | Result  |
|---|---|---|
| KiCad ERC | schematic connectivity / pin-type errors | **0 errors** |
| KiCad DRC (`kicad-cli pcb drc`) | clearance, copper, courtyard, connectivity | **0 errors, 0 unconnected**; 74 warnings, all catalogued (silkscreen overlaps on the hand-placed pin-digit labels, sub-0.8 mm text) |
| `verify_board.py` - **56 checks** | board outline and hole pattern; the 8 mm band empty on all layers; the rule area spans the full width; only the three isolation parts straddle the band and their pads are tangent at exactly 8.000 mm; netlist ↔ board footprint/pad/net counts; every footprint resolves and every 3D model exists; electrode-family copper on outer layers only; track-width convention per net class; no mid-trace width steps; DRC wrapper | **56 / 56** |
| `verify_gerber_barrier.py` | parses the *actual* Gerber X2 and Excellon files (apertures incl. macros, flashes, strokes with arcs, pour regions, drills) and asserts nothing lies in the band on any copper layer; a control band must contain copper or the checker aborts as blind | **CLEAN** on the uploaded zip (282 PTH, 0 in band) |
| BOM / CPL exactness | every designator's value + footprint vs the netlist; pick-and-place regenerated from board data | **140/140**, 133 rows |
| Adversarial design review, two passes | "assume everything is wrong": ADS1299 64/64 pins against rendered datasheet figures; barrier invariant at netlist level; isolator pin-exact; divide-by-64 tap; LDO dividers; input chain; ampacity; decoupling distances; input over-voltage; reference-capacitor dielectric | **Design passes**; six build-quality findings, all fixed and re-gated (`hardware/docs/DESIGN_REVIEW.md`) |

Traceability: the first schematic was **generated** from the canonical net-list table
(`hardware/docs/05_netlist_table.md`); every later hand edit
was gated by re-exporting `CONVEY.net` and re-running the board verifier against it, so the schematic,
the net list and the board are kept consistent by tooling rather than by eye.

## 10. Manufacturing package

`hardware/fab/` contains the exact upload: `CONVEY_gerbers.zip` (11 layers + PTH/NPTH
drills + job file),
`CONVEY_bom_jlcpcb.csv` (50 lines / 140 designators, LCSC part numbers **read live** on the order
day), `CONVEY_cpl_jlcpcb_top.csv` (133 rows,
regenerated from board data) and `README_ORDERING.md` (process parameters, rotation-review list,
polarity notes, the seven hand-solder THT parts and the six external-source lines: 5.11 kΩ 0.1 %,
560 pF C0G, TPD4E1B06**DRLR**, SN74HC4040PWR, ISO7761FDWR, ASEM1-2.048MHZ-**LR**-T, plus a genuine
TDK IMU).

**JLCPCB quote for this exact package (23 August 2026, `docs/jlc_quote.png`):** five bare
boards and two assembled units, **$339.75** before shipping. PCB $53.58 (4-layer, black, ENIG,
epoxy-filled vias, production-file review); Standard PCBA $286.17 (components for 37 lines
$189.05, setup $25.56, feeder loading $56.61, stencil $8.21, X-ray inspection of the PowerPAD
parts $3.28, the rest $2.93). Build time 3-4 days for the board and 3-4 days for assembly at no
surcharge. Per assembled board that is about $170 including the PCB, plus roughly $20 of
hand-sourced parts, so under one seventh of the ₱70 000+ commercial benchmark at a quantity of
two; the fixed fees (setup, feeders, stencil) fall away per unit at larger quantities. The parts
not placed by JLCPCB are the six external-source lines plus the IMU.

![JLCPCB quote](jlc_quote.png)

## 11. Why there is no physical prototype yet, and what we did instead

We asked the organizers whether a complete, fabrication-ready design would be accepted without a
physical board. Their answer: *"We may have to award points to those who create a physical
prototype as unfortunately it does show more realism in the project. If you can explain your
circumstances in your documentation … and instead try your best to account for different realism
factors, you may be able to make points up."*

**Circumstances.** The design reached fab-ready on **23 August 2026**. PCB fabrication
plus SMT assembly plus shipping to the Philippines takes **2-3 weeks**; the hackathon window is
shorter than the lead time. A first article cannot physically exist by the deadline.

**Realism factors we accounted for instead of a prototype:**

1. **Zero-error DRC and 56 project gates**, re-runnable by anyone from the repo (Section 9).
2. **Isolation verified on the Gerbers**, not on the CAD model, for the exact zip that will be uploaded.
3. **A two-pass adversarial design review** against rendered datasheet figures, every finding fixed and re-gated.
4. **Parts that exist**: every LCSC number checked live for stock; external-source lines named to the suffix (the `-LR-T` oscillator, the `DRLR` TVS) because the wrong suffix is a different part.
5. **A bring-up plan with the expected value for every measurement** (`hardware/docs/10_bringup_plan.md`): barrier resistance > 10 MΩ before power; eFuse thresholds; ID register `(ID & 0x1F) == 0x1E`; DRDY at 4000 ± 1 Hz; shorted-input noise ≤ 1.0 µV_RMS pass / > 2.0 fail against the datasheet's 0.65; internal test-signal amplitudes in codes; supply-monitor codes; lead-off behaviour; the IMU timestamp test that distinguishes a locked CLKIN (976/977 µs) from a silently free-running one (937/938 µs).
6. **Margins computed, not assumed**: ampacity ≥ 4×, OVLO set 0.27 V below the most fragile absolute maximum, creepage fixed at 8.000 mm with zero-margin tangency verified numerically.
7. **Reference host firmware that compiles** for an ESP32-S3 today (Section 12), written from the same register sequence the bring-up plan uses.
8. **Everything is public**: KiCad sources, Gerbers, BOM, CPL, the design review.

**Commitment.** The first article is ordered the week after the event; bring-up results (Steps
0-10) and the measured noise floor will be published in the repository.

## 12. Reference firmware and software

`firmware/convey_host_esp32s3/`, Arduino-ESP32 sketch for an ESP32-S3 wired to J1: drives the
power-up sequence (CLKSEL low → external oscillator; PWDN/RESET release; reset pulse), reads the
ID register, writes CONFIG3/1/2, CHnSET, BIAS_SENS, optionally MISC1 (SRB1) for EEG mode, issues
START + RDATAC, captures 27-byte frames on the DRDY interrupt into a ring buffer, brings up the
IMU (WHO_AM_I, RTC mode, CLKIN pin function, ODR) and streams CSV or CRC-protected binary frames
over USB serial; single-key commands switch between normal, shorted-input and test-signal modes.
It **compiles** (build log in `firmware/README.md`) and is explicitly **untested on hardware**.
`software/plot_serial.py` plots the eight channels and the IMU live and has a `--demo` synthetic
mode. Algorithm flowchart: `firmware/docs/FLOWCHART.md` / `hardware/images/flowchart_firmware.png`.

## 13. Sustainability, scalability and roadmap

- **Open:** CERN-OHL-S v2 hardware, MIT firmware: a university lab or a maker can fabricate,
  teach with and modify it; derivatives stay open.
- **Buildable:** stock parts, standard 4-layer process, no controlled impedance, economic SMT;
  seven hand-solder THT parts. No single-source exotic component except the ADS1299 itself.
- **Host-agnostic:** the MCU is a cable change; the firmware is a reference, not a lock-in.
- **Modular:** the analog front-end cell (TVS → R → C0G RC) is a copy-pasteable sub-block; a
  16-channel variant is two ADS1299 in daisy-chain on the same architecture.
- **Roadmap:** (1) first article + bring-up, measured noise floor published; (2) a follow-on board that
  folds in the review observations (decoupling placement notes) and whatever bring-up teaches;
  (3) enclosure and a host carrier (ESP32-S3 + battery) for an untethered wearable;
  (4) a classroom kit with the three montage cables.

## 14. Bill of materials (summary)

50 BOM lines, 140 placed designators (+ C45 DNP, 4 mounting holes, 1 test pad). Highlights:

| Ref | Part | Role |
|---|---|---|
| U1 | TI ADS1299IPAG (TQFP-64) | 8-ch 24-bit biopotential ADC |
| U2 | RECOM REM1-0512S | isolated 5→12 V DC/DC, 5.2 kVDC |
| U3, U4 | TI TPS7A4901 | 5.0 V / 3.3 V ultralow-noise LDOs |
| U5 | TI SN74HC4040PWR | ÷64 clock divider |
| U6, U7 | TI ISO7761FDWR / ISO7762FDWR | reinforced digital isolators |
| U8 | TDK ICM-42688-P | 6-axis IMU with CLKIN |
| U9 | TI TLV702 | host 3.3 V |
| U10 | TI TPS3808G30 | supervisor / oscillator gate |
| U11 | TI TPS259631DDAR | eFuse (OVLO/UVLO/ILIM) |
| Y1 | Abracon ASEM1-2.048MHZ-LR-T | MEMS oscillator |
| D1-D5 | TI TPD4E1B06DRLR | electrode ESD |
| R1-R16, R18-R20 | 5.11 kΩ 0.1 % 0805 | input series / bias & SRB series |
| R17, C20 | 1 MΩ ∥ 1 nF C0G | bias-drive feedback |
| C21-C44 | 10 nF / 560 pF C0G | anti-alias |
| C15 | Panasonic 6TPE100MAZB | VCAP1 polymer tantalum |
| J1, J2, J3-J5, JP2 | 1×15 header, 2×8 right-angle, JST ZH ×3, jumper | host, electrodes, bias/SRB/power |

Full list: `hardware/fab/CONVEY_bom_jlcpcb.csv`; provenance: `hardware/fab/SOURCING_NOTES.md`.

## 15. References

Datasheets (document numbers, revisions, URLs and SHA-256 of the copies used):
`hardware/docs/DATASHEETS.md`. Open-hardware prior art and standards referenced:
`hardware/docs/REFERENCES.md`. Primary: TI SBAS499C (ADS1299), SLLSER1H (ISO776x), SLVSET8A
(TPS2596), SBVS121E (TPS7A49), SCLS160E (SN74HC4040), SBVS050M (TPS3808), SLVSBQ8E
(TPD4E1B06), SLVSAG6D (TLV702); RECOM REM1 (6/2024); Abracon ASEM rev P; TDK DS-000347 v1.6;
Panasonic AAA8000C36.

## Appendix A - J1 host header pinout (2.54 mm, 1×15)

| Pin | Net | Dir (host view) | Pin | Net | Dir |
|---|---|---|---|---|---|
| 1 | V3V3_HOST | power | 9 | nPWDN | out |
| 2 | GND_HOST | - | 10 | START | out |
| 3 | SPI_SCLK | out | 11 | CLKSEL_H | out (low = on-board oscillator) |
| 4 | SPI_MOSI | out | 12 | nCS_IMU | out |
| 5 | SPI_MISO (ADS1299) | in | 13 | IMU_INT1 | in |
| 6 | nCS (ADS1299) | out | 14 | SPI_MISO_IMU | in |
| 7 | nDRDY | in (falling edge = frame ready) | 15 | GND_HOST | - |
| 8 | nRESET | out | | | |

J2 (2×8 right-angle): pins 1-16 = ELEC_1P/1N … ELEC_8P/8N. J3: BIAS electrode. J4: SRB1, SRB2.
J5: 5 V in, GND.

## Appendix B - Verifier transcript

```
=== 8. DRC (kicad-cli, run in the project directory) ===
        47  silk_overlap  [warning]
        19  text_height  [warning]
         8  silk_edge_clearance  [warning]
  [PASS] no DRC errors at all, 0 errors
  [PASS] no shorting_items / solder_mask_bridge, 0
  [PASS] no lib_footprint_mismatch, 0
      unconnected items: 0
========================================================================
  56 passed, 0 failed, of 56 checks
========================================================================

layer                   flash   draw  regn  barrier(60-68)  control(70-78)
CONVEY-F_Cu.gtl           717   1202     0  CLEAN           458 hits (checker sees copper OK)
CONVEY-In1_Cu.g1          282     61     2  CLEAN           96 hits (checker sees copper OK)
CONVEY-In2_Cu.g2          282     96     4  CLEAN           109 hits (checker sees copper OK)
CONVEY-B_Cu.gbl           285    130     0  CLEAN           77 hits (checker sees copper OK)
CONVEY-PTH.drl         holes:  282  CLEAN
CONVEY-NPTH.drl        holes:    0  CLEAN
BARRIER ON THE PLOTS: CLEAN - no copper and no holes in y 60-68 on any layer
```

## Appendix C - Schematic blocks

Full vector schematic: `hardware/docs/CONVEY_schematic.pdf`. Crops (`hardware/images/sch/`):
01 electrode input · 02 ADS1299 core · 03 bias/SRB drive · 04 clock · 05 isolation barrier ·
06 host side (header, IMU, CLKIN shaping) · 07a power chain · 07b input protection ·
08-11 power flags, host decoupling, isolated-side decoupling, mounting holes, design notes.

![ADS1299 core](../hardware/images/sch/sch_02_ads1299_core.png)
