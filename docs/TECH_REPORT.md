# CONVEY - Technical Report

**An open, patient-isolated, 8-channel biosignal acquisition board (EEG · surface EMG · ECG)**

Independent open-hardware project · Hardware Rev 53 · KiCad 10 · Report state: 21 December 2026

> **Read this first.** CONVEY is a complete design that passes its automated checks and has **not
> been fabricated**: no board has been built, powered or measured. Every performance figure in this
> report is a data-sheet value, a design value or an estimate, and is labelled as such. Section 11
> lists what is still open before ordering and what only a built board can confirm. Nothing here is
> a medical-device claim.

---

## 1. Abstract

CONVEY is a 64 × 64 mm, 4-layer board with 156 schematic components (plus three board-only
fiducials) built around the Texas Instruments
**ADS1299**, an 8-channel, 24-bit, simultaneous-sampling biopotential front end. The patient-side
analog domain (electrodes, ADC, reference, clock, low-noise regulators) is separated from the
host-side digital domain (MCU header, IMU, input protection) by an **8.000 mm barrier band
with no copper on any of the four layers**; power crosses it through an isolated DC/DC converter
sold for medical use (XP Power IMB0105S12, 4000 VAC for 60 s, reinforced, per its data sheet) and signals through
reinforced digital isolators (ISO6761FQDWRQ1 / ISO6762FQDWRQ1, 5000 V_RMS isolation rating per their data sheet).
By these component ratings the isolation is 2 MOPP at 250 V_RMS; it is component-limited and not
certified. The same acquisition chain records EEG, surface EMG or ECG:
sample rate (the ADS1299 offers 250 SPS to 16 kSPS; this design and its firmware use up to
4 kSPS), gain (1-24), reference routing and the active bias drive are all register settings. A 6-axis IMU on the host side is clock-locked to the ADC's 2.048 MHz oscillator
(÷64 → 32.000 kHz CLKIN) so motion and biosignal share one time base. The board is MCU-agnostic
(15-pin SPI/control header) and is powered from a 5 V USB power bank through a reverse-polarity
diode and an eFuse with over-voltage lock-out. The design passes a 107-check board gate (strict
KiCad DRC with schematic parity: 0 errors, 0 unconnected; ERC 0), a Gerber-level isolation-barrier
check and a check that all 19 patient lines pass through their TVS before their series resistor;
the JLCPCB package (Gerbers, BOM, pick-and-place) is in the repository. Unfitted footprints let the
bias loop, the SRB inputs and the clock edge be tuned on the bench once a board exists.

## 2. Problem and motivation

Biopotential acquisition (EEG, EMG, ECG) is the entry point to neuroscience, rehabilitation
engineering, human-computer interaction and physiology education. The research-grade hardware
that students and independent researchers actually reach for is the OpenBCI Cyton family, also
built on the ADS1299. In the Philippines an 8-channel Cyton lands at roughly **₱70 000+** and the
16-channel Cyton + Daisy at **₱140 000+**, before shipping, import duties, electrodes and
accessories. Source: the OpenBCI store (shop.openbci.com) viewed from the Philippines on 23 August
2026, which prices the Cyton 8-channel board at **₱78,200.00** and Cyton + Daisy 16-channel at
**₱156,500.00** (USD 1,249.00 and USD 2,499.00 in the US store view), so the round figures above are
conservative. For a student or a hobbyist that is not a purchase, it is a wall.

The Cyton is the right benchmark because it is built on the same front end. The table puts the two
side by side; the CONVEY column is design values, the Cyton column is what OpenBCI publishes
(docs.openbci.com, Cyton specifications and data-format pages, read 23 August 2026). The Cyton is a
shipping product with a mature software ecosystem; CONVEY is a checked design that has not been built.

| | CONVEY (design values) | OpenBCI Cyton (published) |
|---|---|---|
| Front end | TI ADS1299, 8 differential channels, 24-bit | TI ADS1299, 8 channels, 24-bit |
| 16 channels | two ADS1299 in daisy-chain on the same architecture (roadmap) | Daisy module (shipping) |
| Sample rate to the host | 250 SPS to 4 kSPS over wired SPI (the ADS1299 itself reaches 16 kSPS) | 250 Hz default; faster rates limited by the RFduino wireless link |
| Host link | 15-pin SPI header, any microcontroller; reference ESP32-S3 firmware | on-board PIC32MX250F128B plus RFduino BLE radio to a USB dongle |
| Subject isolation | 8.000 mm copper-free barrier on all 4 layers; isolators rated 2 MOPP at 250 V_RMS and isolated DC/DC 2 x MOPP at 300 V_RMS (data sheets), so the board is rated 2 MOPP at 250 V_RMS by component ratings, not certified; wired to a mains-free power bank | battery-only power and a wireless link, so no galvanic path to the host |
| Power input | 5 V USB power bank on a JST PH header, through a reverse diode and an eFuse (OVLO 5.73 V, UVLO 4.17 V, 0.46 A limit) | 3 to 6 V DC battery only |
| Electrode protection | TPD4E1B06 TVS in line on all 19 patient lines, ahead of 0.1 % matched 5.11 kΩ resistors, C0G anti-alias network | not stated on the specification page |
| Motion sensing | ICM-42688-P, 6-axis (accelerometer + gyroscope), clock-locked to the ADC oscillator | LIS3DH 3-axis accelerometer, 25 Hz |
| On-board storage and radio | none; the host provides them | micro SD slot, BLE radio |
| Board | 64 × 64 mm, 4 layers | 2.41 in (61 mm) octagon |
| Licence | CERN-OHL-S v2 hardware, MIT firmware | open-source hardware, design files on GitHub |
| Status | design complete, DRC clean, barrier checked on the Gerbers; not fabricated | shipping product |
| Price | about USD 190 per assembled board at a quantity of two, before shipping (JLCPCB quote of 23 August 2026 for an earlier version of the package, Section 10) | ₱78,200.00 (about USD 1,249) before shipping and import |

*Table 1: CONVEY against the OpenBCI Cyton. Where CONVEY adds something, it is isolation that does
not depend on a battery, a wired 4 kSPS path, a motion sensor on the same clock as the ADC, explicit
input protection, and a host-agnostic interface; where the Cyton is ahead, it exists, it is wireless,
and it logs to SD.*

CONVEY sets out to do two things:

1. **Make the first step accessible:** a single board, built from stock parts on a standard
   4-layer process with standard SMT assembly, that gives the same ADS1299 acquisition chain,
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
    E["Electrodes: J2 16 inputs, J3 BIAS, J4 SRB1/SRB2"] --> T["TVS TPD4E1B06 x5, in line on all 19 lines"]
    T --> R["5.11 kOhm 0.1 % + 4.7 nF / 470 pF C0G"]
    R --> A["ADS1299: 8-ch 24-bit, gain 1-24, internal 4.5 V reference"]
    A --> B["Active bias drive 1 MOhm || 1 nF to BIAS electrode"]
    Y["SX3M2.048M 2.048 MHz crystal oscillator"] --> A
    Y --> D["SN74HC4040 divide by 64 = 32.000 kHz"]
    L["TPS7A49 x2: 5.0 V AVDD / 3.3 V DVDD, ultralow noise"] --> A
    S["TPS3808 supervisor gates the oscillator until DVDD is good"] --> Y
  end
  subgraph BAR["8 mm BARRIER: no copper on any of the 4 layers"]
    I1["ISO6761F-Q1: 5 channels to the patient side, 1 to the host"]
    I2["ISO6762F-Q1: 4 channels to the patient side (2 used), 2 to the host"]
    X["IMB0105S12: 5 V to 12 V isolated DC/DC, 4 kVAC"]
  end
  subgraph H["HOST DOMAIN"]
    J["J1 15-pin header: SPI, DRDY, RESET, PWDN, START, CLKSEL, IMU CS/INT/MISO, GND; pin 1 only via JP3 (open)"]
    M["ICM-42688-P IMU, CLKIN 32.000 kHz"]
    V["J5 5 V in (JST PH): reverse diode, TPS2596 eFuse OVLO/UVLO/ILIM, TLV702 3.3 V"]
  end
  A <--> I1 <--> J
  A <--> I2 <--> J
  D --> I2 --> M --> J
  V --> X --> L
  V --> M
```

</details>

*Figure 1: Block diagram (`hardware/images/block_diagram.png`). Only two things cross the barrier: isolated
power (IMB0105S12) and isolated signals (ISO676xF-Q1). Renders: `hardware/images/board_iso.png`, `zoom_barrier.png`.*

![Angled render](../hardware/images/board_iso.png)

The board identity chosen at the start of the project and kept throughout: **an MCU-agnostic
acquisition board with a self-contained, copy-pasteable analog front-end sub-block**. The MCU is
not in the signal chain, so it lives on a header; the host can be changed (ESP32-S3, STM32,
Teensy…) without a board respin. Full schematic: `hardware/docs/CONVEY_schematic.pdf`; per-block
crops in `hardware/images/sch/`.

## 4. Signal chain

### 4.1 Per-input front end (×16 inputs + BIAS, SRB1, SRB2)

Electrode → **TPD4E1B06** quad TVS (V_RWM ±5.5 V, C_L 0.95 pF max, I_LEAK 0.5 nA max, ESD ±12 kV
contact / ±15 kV air, data sheet) → **5.11 kΩ 0.1 %** series resistor → **4.7 nF C0G** differential +
**470 pF C0G** common-mode capacitors → ADS1299 input. On all 19 patient lines (16 inputs, BIAS,
SRB1, SRB2) the copper runs from the connector pin through the TVS pad and only then to the series
resistor, so a transient reaches the clamp first; `check_tvs_inline.py` proves this on the board
file, and each TVS ground pin reaches an AVSS plane via within 1 mm. The 0.1 % tolerance preserves the ADC's
common-mode rejection (CMRR is limited by source-impedance mismatch); the 10:1 differential-to-
common-mode capacitor ratio follows the ADS1299 data sheet's application guidance (common-mode
capacitors 10 to 20 times smaller than the differential one). With 5.11 kΩ per leg the
differential-mode corner is 1 / (2π · 2 · 5.11 kΩ · (4.7 nF + 470 pF / 2)) ≈ 3.2 kHz and the
common-mode corner 1 / (2π · 5.11 kΩ · 470 pF) ≈ 66 kHz (design values for a zero-impedance source), above the 1048 Hz ADC
bandwidth at 4 kSPS and far below the 1.024 MHz modulator frequency. Electrode impedance is in series
and lowers the differential corner: about 1.07 kHz with 10 kΩ per electrode and about 290 Hz with
50 kΩ (calculation, taking it as a plain resistance), so low-impedance gel electrodes matter for the
upper part of the sEMG band. SRB1 and SRB2 have no filter
capacitor fitted; unfitted 0402 footprints (C72, C73, next to their series resistors) take 470 pF
if either is used as a reference input. Class-1 **C0G**
dielectric is mandatory: class-2 ceramics (X7R/X5R) are piezoelectric and
generate charge under mechanical stress; on a body-worn board that is a noise source. For the
same reason the reference capacitor C15 is a **polymer tantalum** (Panasonic POSCAP 6TPE100MAZB,
100 µF / 6.3 V), per SBAS499C §11.

![Electrode input block](../hardware/images/sch/sch_01_electrode_input.png)

### 4.2 ADC configuration and rates

| Parameter | Value | Note |
|---|---|---|
| Master clock f_CLK | 2.048 MHz (on-board crystal oscillator, CMOS output) | datasheet window 1.5-2.25 MHz |
| Modulator f_MOD | 1.024 MHz | f_CLK / 2 |
| Data rates | device: 250 SPS to 16 kSPS (DR[2:0]); this design: 250, 500, 1000, 2000, **4000** SPS | 4 kSPS covers a 20-500 Hz sEMG band (row below) with 8-channel frames at about 864 kbit/s (contract §8) |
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
5.11 kΩ series resistors (0.291 µV_RMS at 300 K over 500 Hz): **≈ 0.53 µV_RMS** (white-noise scaling assumption,
flagged in the acquisition contract). CMRR is −110 dB minimum, −120 dB typical, for the bare
ADS1299 at a 50 Hz or 60 Hz common-mode signal (data sheet, minimum of the eight channels); the
mismatch of the input network and of the electrode impedances lowers it on a real board and is not
included. These are **design estimates**; the
bring-up plan's Step 4 (shorted-input noise floor) is the measurement that replaces them.

### 4.4 Bias drive and reference routing

The ADS1299's bias amplifier drives the BIAS electrode with the inverted common-mode of the
selected channels (right-leg-drive principle), cancelling mains pickup at the source. CONVEY's
feedback network is **1 MΩ ∥ 1 nF C0G** (R17 / C20; pole 1 / (2π · 1 MΩ · 1 nF) ≈ 159 Hz, chosen
so that the mains fundamental and its second harmonic, and the third as well at 50 Hz mains, lie
below it; the data-sheet example uses 1 MΩ with 1.5 nF, 106 Hz), with a test pad (TP4) on BIASREF
next to the ADS1299. R17/C20 and the electrodes close the loop. The 2-pin header JP2 joins BIASOUT to
BIASIN, a multiplexer input, for the data sheet's options in SBAS499C §9.3.2.4.1 and §9.3.2.4.2:
routing the bias signal to another electrode, or measuring it on a channel. It does not open or close
the loop. The reference firmware never selects BIASIN, so the shunt position has no effect on normal
acquisition; fit the shunt only to use those options (with it off, BIASIN floats, which the data
sheet allows for an unused BIASIN, §10.1.1). An unfitted 0402 footprint (C71, BIASOUT to BIASINV) sits in parallel
with C20 and R17: if BIASOUT rings with real electrodes, 1 nF to 3.3 nF C0G there adds to C20
without removing a part, which lowers the pole to between about 80 Hz and 37 Hz (bring-up plan
Steps 8 and 8B). Loop stability with real electrodes and
cables depends on their impedance and is one of the things only a built board can settle
(Section 11). The bias electrode line has 5.11 kΩ in series (R18), inside the loop; with 5 V across
it, a single fault could drive about 1 mA DC into the bias electrode (estimate). The hardware does not
limit this further; the reference firmware switches the bias amplifier off when a channel sits at the
rail (Section 12). SRB1/SRB2 are brought to
their own connector (J4) so a single reference electrode can serve all channels (EEG style) or
the inputs can be fully differential (EMG/ECG style), selected in `MISC1`/`CHnSET`.

### 4.5 Lead-off detection

The ADS1299's current-source lead-off detection (6 nA / 24 nA, DC or AC) is available on every
channel; the bring-up plan defines its expected behaviour (Step 7). The reference firmware writes
only these nA settings and refuses the µA ones.

### 4.6 Example montages

![Example montages](../hardware/images/electrode_placement.png)

*Figure 2: The same eight inputs as a facial/laryngeal sEMG montage (CONVEY-MAP-1.0), an ECG
limb + precordial set, and an EEG 10-20 subset, drawn on public-domain anatomical plates (Gray's
Anatomy 378 and 1220) and a CC0 10-20 map. Montage is a cable, not a board change.*

## 5. Isolation and patient safety

| Measure | Implementation | Source |
|---|---|---|
| Creepage / clearance | **8.000 mm** band (board y 60-68 mm) across the full width, **no tracks, vias, pads or pours on any of the 4 layers**; enforced by a KiCad rule area and checked twice (Section 9): on the board by geometry (the rule area on all four layers across the full width; only U2, U6 and U7 straddle the band, the isolator pads facing each other across exactly 8.000 mm and the DC/DC pads across 8.652 mm; the supply and ground nets of each side stay on that side; no track, via or plane fill in the band) and on the Gerber and drill files | design rule, `verify_board.py --gate`, `verify_gerber_barrier.py` |
| Signal isolation | ISO6761FQDWRQ1 (5 forward / 1 reverse) + ISO6762FQDWRQ1 (4 forward / 2 reverse), DW-16 package = **reinforced** insulation (DIN EN IEC 60747-17), **5000 V_RMS** isolation rating, 2 MOPP at 250 V_RMS working voltage per CSA/IEC 60601-1 (component certifications listed in the data sheet); F-suffix = outputs default **low** when the host side is unpowered, so the ADC is held in reset/power-down if the host is dark | SLLSFK2C |
| Power isolation | XP Power **IMB0105S12**, 1 W, reinforced, 4000 VAC for 60 s, 2 x MOPP at 300 V_RMS, 20 pF typ isolation capacitance; emissions EN55011 Class A only with the input filter of its application note, which is not fully fitted here (22 µF at the input against 47 µF, no surge filter), so no EMC claim is made | XP Power IMB01 data sheet (30 April 2026) pp. 2-4 |
| Rating of the board | **2 MOPP at 250 V_RMS by component ratings** (IMB0105S12: 2 x MOPP at 300 V_RMS; ISO676xF-Q1): component-limited, not certified, no IEC 60601 claim | design statement |
| Electrode ESD | TPD4E1B06 in line on all 19 patient lines, ahead of the series resistors, ±12 kV contact / ±15 kV air (IEC 61000-4-2 level 4 exceeded) | SLVSBQ8E, `check_tvs_inline.py` |
| Mechanical | Mounting holes H1-H4 are **unplated**, with a 4.0 mm copper keepout on all layers. Unplated holes alone do not make metal hardware safe: metal linking a host-side hole (H1, H2) and a patient-side hole (H3, H4) would leave only about 1 mm of creepage (estimate). Nylon screws, standoffs and washers are required at least at H3/H4; never join a host-side and a patient-side hole through metal | design rule, keepouts checked by `verify_board.py --gate`; ordering README |
| Connectors | The 5 V input J5 is a JST PH 2-pin header (2.0 mm pitch), the bias and SRB electrodes use JST ZH (1.5 mm pitch), so an electrode plug is not meant to fit the power input (to be confirmed with a real plug before ordering). J1 (host) and J2 (electrodes) are both 2.54 mm headers: never plug the electrode housing onto J1 | design rule, ordering README |
| Host supply link | J1 pin 1 reaches the host-side 3.3 V only through solder jumper JP3, open by default: the host shares ground and signals only | netlist |
| Patient fault current | the bias electrode is driven through R18 (5.11 kΩ) only; a single fault can push about 1 mA DC (5 V across R18, estimate). Mitigated in firmware, not in hardware (Section 4.4) | design value |
| Power-up sequencing | ADS1299 §11.1 sequencing satisfied by the isolator default-low state and a pull-down on the isolated side; the oscillator is gated by a TPS3808G30 supervisor until DVDD is valid (1.25 ms typical delay with C54 = 100 pF), and R64 (100 kΩ) holds the clock net low meanwhile. VCAP1 charges far more slowly, so the reference firmware waits 4 s after releasing PWDN before the reset pulse | netlist §7a, SBVS050M, `firmware/README.md` |
| Bring-up gate | Step 0 of the bring-up plan: > 10 MΩ between every host and isolated net before the board is ever powered or touches skin | `10_bringup_plan.md` |

![Barrier on all layers](../hardware/images/barrier_all_layers.png)

*Figure 3: Where the barrier is. Top layout with the board's own design note, and all four copper
layers with the 8 mm band highlighted: no copper on any of them; only U2, U6 and U7 straddle it.*

![Barrier](../hardware/images/zoom_barrier.png)

*Figure 3b: The barrier: the isolated DC/DC converter U2 (left) and the two isolators straddle the copper-free band. The
band is also visible as the empty stripe on the inner ground plane (`layer_In1_Cu.png`).*

## 6. Power and input protection

Chain: **J5 (5 V, JST PH 2-pin) → D6 reverse-polarity Schottky → TPS259631 eFuse → V_IN_F** → (a)
TLV702 3.3 V host regulator, (b) XP Power IMB0105S12 → **V_ISO_IN about 12 V** (data-sheet nominal;
the converter is unregulated: 3 % set accuracy, 1.5 % line regulation over its 4.5 to 5.5 V input
and up to 10 % load regulation from 10 % to full load, data sheet. It needs at least 10 % load
(8.4 mA) to regulate and may run in bursts at 12 to 28 kHz at light load; the data sheet gives no
output voltage below 10 % load. The isolated side draws about 24 to 32 mA with the ADS1299 running
(estimate, `hardware/docs/11_part_selection.md` §5) and less while it is powered down, so an unfitted 1206 footprint, R66 from V_ISO_IN to
AVSS, takes a 2.4 kΩ dummy load if bring-up Step 0c finds the rail above 14 V or bursting) → two **TPS7A4901** ultralow-noise LDOs: **5.02 V AVDD** (324 k 1 %/100 k 0.1 %) and
**3.29 V DVDD** (178 k/100 k) with V_FB = 1.185 V typical, each with its NR/SS noise-reduction
capacitor at pin 6, a 10 nF feed-forward capacitor across the upper feedback resistor (C69, C70;
SBVS121E §9.1.4) and a 22 µF 25 V 0805 input capacitor at the IN pins (C64, C65; the data sheet asks
for at least 2.2 µF, and about 3.8 µF of the 22 µF remains at 12.4 V of DC bias, the nominal 12 V
plus the 3 % set accuracy, and about 3.1 µF at 15 V, above the 13.7 V worst case from 10 % load up,
on the capacitor maker's typical curve); TPS3808G30 supervises DVDD and gates the oscillator. J1 pin 1 is
not part of the chain: the host-side 3.3 V reaches it only through the open solder jumper JP3.

| Protection (TPS2596) | Value | Why |
|---|---|---|
| Over-voltage lock-out | **5.73 V** rising (5.58-5.83 V worst case from the data-sheet threshold limits 1.17-1.22 V and the 0.1 % divider R60/R61/R62), 5.25 V falling | TLV702 absolute max 6.0 V, IMB0105S12 input range 4.5-5.5 V. At DC a higher input simply locks out; hot-plugging a 9 V or 12 V adapter can still ring above the 21 V absolute maximum of the eFuse input, so only a 5 V source belongs on J5 |
| Under-voltage lock-out | 4.17 V rising / 3.82 V falling | brown-out on a dying power bank |
| Current limit | **0.46 A** (R_ILM 2 kΩ, data-sheet equation) | worst-case board draw ≤ ~0.3 A (estimate) |
| Inrush | dV/dt 4.2 mV/µs (10 nF, data-sheet equation) → about 134 mA into the 32 µF of C46 (10 µF) and C66 (22 µF, beside the converter's input pins), calculated; the converter starts into about 54 µF at the same time, so the start may briefly come near the current limit (calculated, scoped in bring-up Step 0c) | power-bank friendly |
| Reverse polarity | D6 (the TPS2596 has none) | |

Current budget (estimate from data-sheet figures): ADS1299 7.14 mA AVDD + 1 mA DVDD (typical, bias
amplifier off), isolators about 2 to 7 mA per side at 3.3 V, oscillator 10 mA maximum (the data sheet
gives no typical figure), about 24 to 32 mA on the isolated side in all (`hardware/docs/11_part_selection.md` §5); with the
converter and LDO overhead the input current stays well below the eFuse limit, ≤ ~0.3 A in the worst
case. Copper: power traces 0.45 mm target, many runs at 0.60 mm, short necks of at least 0.25 mm at
fine-pitch pads; the input chain (V_IN, V_IN_D, V_IN_F) that carries the whole board current is at
least 0.45 mm everywhere. IPC-2221 external 1 oz at ΔT 10 °C gives 1.34 A for 0.45 mm,
**at least a 4× margin**; a 0.45 mm, 1 oz track has about 55 mΩ per 50 mm, so 0.3 A drops about 16 mV
over that length (estimate). A 10 Ah power bank therefore runs the board for well over a day
(estimate); the isolated side never sees mains.

Two LEDs: **POWER** (red, the input survived the eFuse and reverse protection) and **STATUS** (blue, the whole
isolated chain, DC/DC → LDO → supervised rail, is alive).

## 7. Clocking and IMU synchronisation

A single **SCTF SX3M2.048M20F30TNN** crystal oscillator (2.048 MHz, CMOS output, 3.2 × 2.5 mm,
1.62 V to 3.63 V supply, ±20 ppm at 25 °C and ±30 ppm over −40 to +85 °C, 15 pF rated load; data
sheet) drives, through R50
(330 Ω, about 2 mm from the oscillator output), the ADS1299 CLK pin and an **SN74HC4040** counter whose
Q_F output (÷64) yields **32.000 kHz**. Its output high level is at least 0.9 × V_DD (data sheet)
and the ADS1299 clock input needs at least 0.8 × DVDD; both run from DVDD_3V3, so the margin is
about 0.33 V at 3.29 V (calculated). R50 limits the current to about 10 mA (3.3 V / 330 Ω) if the
ADS1299's own clock output were ever enabled against the oscillator; the reference firmware refuses
that register setting. The supervisor holds the oscillator's tri-state pin low until DVDD is valid,
which disables its output (the data sheet does not state the level of a disabled output); R64
(100 kΩ) holds the clock net low meanwhile, and an unfitted 0402 footprint next to the ADS1299 clock pin (C74) takes 2.2 pF to
22 pF, smallest value first, if the edge rings on the bench. That clock
crosses the barrier on an isolator channel, is edge-shaped (1 kΩ / 22 pF) and enters the
**ICM-42688-P** IMU's CLKIN pin (RTC mode), inside its 31-50 kHz CLKIN window. Consequence: the
IMU's ODR and FIFO timestamps are derived from the same oscillator as the ADC sample clock, so the
two streams can be aligned exactly rather than by interpolation, and motion artefacts can be
regressed out of the biosignal.

One trap is documented for firmware authors: with `TMST_RES = 0` the IMU's timestamp register
assumes a 32.768 kHz RTC, so values must be scaled by 32.768/32.000 = 1.024 (DS-000347 §12.7);
with `TMST_RES = 1` the count is exactly 32 per millisecond with no scaling. The reference
firmware uses the latter. The board provides **separate MISO lines** for the ADC and the IMU
(J1 pins 5 and 14). The ADS1299 itself releases DOUT to high impedance whenever its CS is high
(SBAS499C §9.5.2), but DOUT reaches J1 through an ISO6762FQDWRQ1 output, which is push-pull and has no
enable: that line is driven all the time, so the IMU's SDO cannot share it. SCLK and MOSI are shared,
so the host reads the IMU between DRDY frames. R65 (10 kΩ) pulls the IMU chip select up to the host-side 3.3 V,
so the IMU stays deselected while the host pin is still an input.

## 8. PCB design

| | |
|---|---|
| Size / layers | 64 × 64 mm square, 4 layers: signal (F.Cu) / planes AVSS and GND_HOST (In1) / planes DGND and V3V3_HOST (In2) / signal (B.Cu). On each inner layer the patient-side plane (AVSS, DGND) and the host-side plane (GND_HOST, V3V3_HOST) are split at the barrier; V3V3_HOST is the only supply plane. The two inner layers carry no tracks at all, only these four planes, and each plane fills as one piece |
| Process | 1.6 mm FR-4, 1 oz outer / 0.5 oz inner, 0.127 mm (5 mil) minimum track and clearance, 174 vias (157 of 0.6/0.3 mm, 13 of 0.8/0.4 mm on supply nets, 4 of 0.56/0.3 mm at the TVS ground pins of D1 to D4), all tented, no via hole inside an SMD pad opening, no via filling needed; 231 plated holes and 4 unplated (the mounting holes); no controlled impedance; black mask, ENIG; a standard JLCPCB 4-layer job with three fiducials for assembly |
| Placement | Host strip (y 42.5-60): J1 header centred on the board, solder jumper JP3 near its pin 1, IMU + clock shaping, eFuse pocket under the header, POWER LED. Barrier band (y 60-68). Isolated section: ADS1299 centre with its decoupling around it (0402 capacitors, pad centre to the centre of their U1 pin: seven at about 1.5 mm, C10, C4, C14 and C7 at 1.9 to 2.7 mm, C17/C18 on VCAP3 at about 4 mm, and C12, the only 1 µF on DVDD, at about 5.5 mm; every 0402 AVSS pad within 0.75 mm of an AVSS plane via), BIASREF test pad TP4 beside it, 8-channel input cells in rows toward J2 (bottom edge, right-angle 2×8) with each TVS between the connector and its series resistors, LDOs with their noise-reduction capacitors at the pins and their feedback dividers nearby, oscillator with R50 beside its output, supervisor, BIAS/SRB connectors on the left edge aligned with the power input J5, which runs along that edge (pin 1, 5 V, toward H1); the isolated DC/DC converter U2 across the band with its input capacitor C66 beside pins 1 and 2, and the U3 feedback divider beside the converter rather than under it; four unfitted 0402 tuning footprints (C71 to C74) and the unfitted 1206 dummy-load footprint R66, all without solder paste |
| Track-width convention (permanent gate) | power 0.45 mm target / 0.25 floor (0.60 on much of the supply copper), ground stubs / electrode / analog 0.20, digital 0.15, ADC input fan-out 0.127; width changes only at pads or vias |
| Routing style | 45° geometry (every segment at 0°, 45° or 90°), outer-layer tracks only, inner-layer pours only (no outer pours); every plane checked by its fill geometry rather than by fill presence |

![Top](../hardware/images/board_top.png)
![Copper layers](../hardware/images/layer_In1_Cu.png)

*Figures 4-5: Top render; In1 ground plane showing the barrier as the empty band.*

## 9. Verification

The design is gated by tools that run in seconds and that a reviewer can re-run from the
repository; none of the claims below rests on a summary.

| Gate | What it proves | Result  |
|---|---|---|
| KiCad ERC (inside the gate) | schematic connectivity / pin-type errors | **0 violations** |
| KiCad DRC (`kicad-cli pcb drc`, strict, with schematic parity, inside the gate) | clearance, copper, courtyard, connectivity, board against schematic | **0 errors, 0 unconnected, 0 parity items**; 73 warnings, all on the front silkscreen and pinned as the accepted baseline (47 silk overlaps at the J2 pin digits and outline, 18 hand-placed labels below KiCad's default minimum text height, 8 silk lines of J2 at the board edge) |
| `verify_board.py --gate` - **107 checks** | title-block revision; 159 footprints, 156 netlist components, board-only and unfitted parts; BOM and placement file against the netlist; real nets, pads and pad-by-pad net parity with the netlist; board outline; the 8 mm band empty on all layers, the rule area spanning the full width, only the three isolation parts straddling the band with their pads at least 8.000 mm apart across it; every footprint resolves and every 3D model exists; design rules, net classes and pinned DRC severities; track-width convention per net class; no track on either inner layer; DRC and ERC above; by pcbnew geometry: no zone fill in the band, the four planes in one piece each, no copper within 4 mm of any mounting hole, every rule area free of forbidden copper, closed paste on unfitted parts | **107 passed, 0 failed** |
| `verify_gerber_barrier.py` | parses the *actual* Gerber X2 and Excellon files (apertures incl. macros, flashes, strokes with arcs, pour regions, drill holes with their radius) and asserts nothing lies in the band on any copper layer; a control band must contain copper or the checker fails as blind; the fab zip must hold the same files | **CLEAN** (231 plated and 4 unplated holes, 0 in the band) |
| `check_tvs_inline.py` | traces the copper of each of the 19 patient lines from the connector pin to the series resistor and requires the TVS pad on that path, and an AVSS plane via within 1 mm of copper at every TVS ground pin | **PASS, 19 of 19** |
| BOM / CPL exactness (inside the gate) | BOM designators = netlist components minus the unfitted and never-placed ones; placement rows = BOM minus the seven hand-solder parts | **144 designators**, 137 rows |
| Design review | "assume everything is wrong": ADS1299 64/64 pins against data-sheet figures; barrier invariant at netlist level; isolator pin-exact; divide-by-64 tap; LDO dividers; input chain; ampacity; decoupling distances; input over-voltage; reference-capacitor dielectric; patient-side protection order; mounting hardware and connector mis-mating | no known electrical defect; accepted layout compromises and open items listed (`hardware/docs/DESIGN_REVIEW.md`) |

Traceability: the canonical net-list table (`hardware/docs/05_netlist_table.md`) describes every
net; the gate runs DRC with schematic parity and compares every board pad's net with `CONVEY.net`,
so the schematic, the net list and the board are kept consistent by tooling rather than by eye.

## 10. Manufacturing package

`hardware/fab/` contains the exact upload: `CONVEY_gerbers.zip` (11 layers + PTH/NPTH
drills + job file, the same 14 files as `hardware/fab/gerbers/`; the plots and the job file carry
the board revision),
`CONVEY_bom_jlcpcb.csv` (51 lines / 144 designators, LCSC part numbers on 49 lines; stock is to be
re-checked in the assembly preview when ordering), `CONVEY_cpl_jlcpcb_top.csv` (137 rows,
regenerated from board data) and `README_ORDERING.md` (process parameters, rotation-review list,
polarity notes and the seven hand-solder THT parts, among them the isolated DC/DC converter U2,
which is bought separately). The two lines without an LCSC number are the generic headers J2
and JP2. The six unfitted footprints (C45, C71 to C74, R66) are in neither the BOM nor the placement
file, and their pads have no paste opening. The board carries three fiducials for assembly. At 64 × 64 mm
it may be below the assembly line's minimum size without edge rails: confirm in the quote tool when
ordering, with rails only on the left, right or top edge (J2 overhangs the bottom edge).

**JLCPCB quote of 23 August 2026 (`docs/jlc_quote.png`), for an earlier version of this package:**
five bare boards and two assembled units, **$339.75** before shipping. PCB $53.58 (4-layer, black, ENIG,
epoxy-filled vias, production-file review); Standard PCBA $286.17 (components for 37 lines
$189.05, setup $25.56, feeder loading $56.61, stencil $8.21, X-ray inspection of the PowerPAD
parts $3.28, the rest $3.47). Build time 3-4 days for the board and 3-4 days for assembly at no
surcharge. Per assembled board that is about $170 including the PCB, plus roughly $20 of
hand-sourced parts, so less than one sixth of the Cyton's USD 1,249 store price at a quantity of
two; the fixed fees (setup, feeders, stencil) fall away per unit at larger quantities. The current
package differs in its parts list and assembly options, so these figures indicate the order of
cost only; a new quote is part of ordering.

![JLCPCB quote](jlc_quote.png)

## 11. Status and open items

**Status.** The design is complete and the board has **not been fabricated**: nothing has been
built, powered or measured. Every figure in this report is a data-sheet value, a design value or
an estimate. PCB fabrication plus SMT assembly plus shipping to the Philippines takes about
**2-3 weeks** once an order is placed; no order date is set.

**What the design checks cover, without a board:**

1. **Zero-error strict DRC with schematic parity, ERC 0 and a 107-check board gate**, re-runnable by anyone from the repo (Section 9).
2. **Isolation checked on the Gerbers**, not on the CAD model, for the exact zip that is uploaded.
3. **Protection order checked on the copper**: all 19 patient lines reach their TVS before their series resistor.
4. **A design review** against data-sheet figures read from the data sheets themselves (`hardware/docs/DESIGN_REVIEW.md`).
5. **Parts that exist**: LCSC numbers on 49 of 51 BOM lines (the other two are generic headers); parts named to the suffix (the `DRLR` TVS, the `F` isolators) because the wrong suffix is a different part.
6. **A bring-up plan with the expected value for every measurement** (`hardware/docs/10_bringup_plan.md`): barrier resistance > 10 MΩ before power; eFuse thresholds; ID register `(ID & 0x1F) == 0x1E`; DRDY at 4000 ± 1 Hz; shorted-input noise ≤ 1.0 µV_RMS pass / > 2.0 fail against the data sheet's 0.65; internal test-signal amplitudes in codes; supply-monitor codes; lead-off behaviour; the IMU timestamp test that distinguishes a locked CLKIN (976/977 µs) from a silently free-running one (937/938 µs).
7. **Margins computed, not assumed**: ampacity ≥ 4× on the input chain; OVLO 0.27 V below the most fragile absolute maximum at its nominal threshold (0.17 V at its worst-case 5.83 V); creepage fixed at 8.000 mm, with the isolator pads exactly 8.000 mm apart across the band, checked numerically.
8. **Reference host firmware that compiles** for an ESP32-S3 (Section 12), written from the same register sequence the bring-up plan uses, with the safety rules this board needs.
9. **Everything is public**: KiCad sources, Gerbers, BOM, CPL, the design review.

**Open before ordering:**

- Confirm in the quote tool whether the 64 × 64 mm board needs edge rails for top-side assembly; if it does, rails on the left, right or top edge only (never on the bottom edge, where J2 overhangs).
- Check with a real JST ZH plug that it cannot seat, even partly, on the JST PH power header J5.
- Confirm the electrode positions of the chosen montage on a real face.
- In the assembly preview, check pin 1 of D1 to D5 (and the other polarity marks listed in the ordering README).
- Have non-conductive nylon mounting hardware for `H1` to `H4` (nylon M3 standoffs/screws/washers for open bench mounting, or PA66 nylon M2.5 pan-head screws and optional 0.80 mm nylon washers for enclosure inserts; never metal hardware linking host-side and patient-side holes).

**What only a built board can confirm**, and what is on the board for it:

- **Bias-loop stability with real electrodes and cables.** Scope BIASOUT at bring-up (Steps 8 and 8B); C71 (unfitted, parallel to C20) takes 1 nF to 3.3 nF if it rings.
- **The noise floor.** The shorted-input test (Step 4) replaces the estimate in Section 4.3.
- **LDO stability with the 10 nF feed-forward capacitors** C69/C70: if an LDO output oscillates, the capacitor can be removed as an experiment.
- **Clock edge quality at the ADS1299** (C74, unfitted, 2.2 pF to 22 pF) and the **SRB input filter** if SRB1/SRB2 are used as references (C72/C73, unfitted, 470 pF).
- **The VCAP1 charge time**, which sets the firmware's power-up wait (4 s until a board has been scoped).
- **The isolated converter at light load and at start-up.** The IMB0105S12 needs 10 % load to regulate; bring-up Step 0c measures V_ISO_IN with the ADS1299 powered down and scopes the start-up against the eFuse limit. R66 (unfitted, 1206) takes a 2.4 kΩ dummy load if the rail sits above 14 V or bursts.
- **The power draw**, the eFuse thresholds and the isolation resistance, all in the bring-up plan with expected values.

The bring-up results (Steps 0-10) and the noise floor will be published in the repository once a
board exists.

## 12. Reference firmware and software

`firmware/convey_host_esp32s3/`, Arduino-ESP32 sketch for an ESP32-S3 wired to J1 (pin 1 left
open): starts with every J1 output low and waits until the board's own pull-up on the IMU chip
select reads high; resets the IMU and switches its I2C interface off before the first ADS1299 byte
(the two share SCLK and MOSI); drives the power-up sequence (CLKSEL low → external oscillator;
PWDN/RESET released, then 4 s for VCAP1; reset pulse), reads the ID register and stops with a fault
(nothing is streamed) if the ID check fails, checks the bias
electrode, writes CONFIG3/1/2, CHnSET, BIAS_SENS, LOFF and MISC1 (default `CONVEY-ACQ-3.0.0-M8` sets
`MISC1 = 0x20` for shared SRB1, `BIAS_SENSP/N = 0xFF/0x00` and `LOFF = 0x00`; a separate
`-DCONVEY_BIPOLAR_FIXTURE` build selects `CONVEY-ACQ-3.0.0-B8` with `MISC1 = 0x00` and `BIAS_SENSP/N = 0xFF/0xFF`),
switches the IMU to RTC mode on CLKIN (1 kHz ODR, polled every 4th accepted DRDY edge) and keeps it only if the IMU's timestamp counter runs at
32 kHz against the host clock, issues START + RDATAC, captures 27-byte frames on the DRDY interrupt into a ring buffer and
streams CSV or 46-byte CRC8 binary frames over native USB CDC; single-key commands switch between
normal, shorted-input and test-signal modes. Register writes are guarded and read back: a CONFIG1
value that enables the ADS1299's clock output is refused, and so is any µA lead-off current; a
channel at the rail switches the bias amplifier off, and a lost DRDY stops acquisition. It reports
`CONVEY-ACQ-3.0.0-M8` by default (`CONVEY-ACQ-3.0.0-B8` in the bipolar fixture build), superseding
`CONVEY-ACQ-2.0.0-A`. It **compiles and passed 27 host simulator scenarios per profile**
(record in `firmware/README.md`) and **has not run on hardware** (isolated fixtures only pending independent electrical safety review).
`software/plot_serial.py` plots the eight channels and the IMU live and has a `--demo` synthetic
mode. Algorithm flowchart: `firmware/docs/FLOWCHART.md` / `hardware/images/flowchart_firmware.png`.

## 13. Sustainability, scalability and roadmap

- **Open:** CERN-OHL-S v2 hardware, MIT firmware: a university lab or a maker can fabricate,
  teach with and modify it; derivatives stay open.
- **Buildable:** stock parts, standard 4-layer process, no controlled impedance, standard SMT assembly;
  seven hand-solder THT parts. No single-source exotic component except the ADS1299 itself.
- **Host-agnostic:** the MCU is a cable change; the firmware is a reference, not a lock-in.
- **Modular:** the analog front-end cell (TVS → R → C0G RC) is a copy-pasteable sub-block; a
  16-channel variant is two ADS1299 in daisy-chain on the same architecture.
- **Roadmap:** (1) first article + bring-up, with the noise floor and the bias-loop behaviour
  published; (2) a follow-on board that folds in whatever bring-up teaches (the tuning footprints
  show where the values may move);
  (3) enclosure and a host carrier (ESP32-S3 + battery) for an untethered wearable;
  (4) a classroom kit with the three montage cables.

## 14. Bill of materials (summary)

51 BOM lines, 144 designators (137 placed by the assembler, 7 hand-soldered). Not in the BOM: the
six unfitted footprints (C45, C71 to C74, R66), the test pad TP4, the solder jumper JP3, the mounting
holes H1 to H4 and the fiducials FID1 to FID3. Highlights:

| Ref | Part | Role |
|---|---|---|
| U1 | TI ADS1299IPAG (TQFP-64) | 8-ch 24-bit biopotential ADC |
| U2 | XP Power IMB0105S12 (SIP-7, hand-soldered) | isolated 5→12 V DC/DC, 4 kVAC reinforced, 2 x MOPP at 300 V_RMS |
| U3, U4 | TI TPS7A4901 | 5.0 V / 3.3 V ultralow-noise LDOs |
| C69, C70 | 10 nF | LDO feed-forward capacitors |
| C64, C65, C66 | 22 µF 25 V 0805 | LDO input capacitors; DC/DC input capacitor |
| U5 | TI SN74HC4040PWR | ÷64 clock divider |
| U6, U7 | TI ISO6761FQDWRQ1 / ISO6762FQDWRQ1 | AEC-Q100 reinforced digital isolators (50 Mbps, 5 kV_RMS, 2 MOPP at 250 V_RMS) |
| U8 | TDK ICM-42688-P | 6-axis IMU with CLKIN |
| U9 | TI TLV702 | host 3.3 V |
| U10 | TI TPS3808G30 | supervisor / oscillator gate |
| U11 | TI TPS259631DDAR | eFuse (OVLO/UVLO/ILIM) |
| Y1 | SCTF SX3M2.048M20F30TNN | 2.048 MHz crystal oscillator, CMOS output |
| D1-D5 | TI TPD4E1B06DRLR | electrode ESD |
| R1-R16, R18-R20 | 5.11 kΩ 0.1 % 0805 | input series / bias & SRB series |
| R17, C20 | 1 MΩ ∥ 1 nF C0G | bias-drive feedback |
| C21-C28, C29-C44 | 4.7 nF / 470 pF C0G | anti-alias, differential / common mode |
| C15 | Panasonic 6TPE100MAZB | VCAP1 polymer tantalum |
| R50, R64 | 330 Ω, 100 kΩ | clock series resistor, clock pull-down |
| R60-R62 | 51 k / 5.6 k / 15 k, 0.1 % | eFuse UVLO/OVLO divider |
| R65 | 10 kΩ | IMU chip-select pull-up |
| J1, J2, J3/J4, J5, JP2 | 1×15 header, 2×8 right-angle header, JST ZH 2-pin ×2 (3.4 mm solder tail), JST PH 2-pin, 1×2 header + shunt | host, electrodes, bias/SRB, 5 V power, BIASOUT-to-BIASIN link (optional, Section 4.4) |
| C71-C74 (not fitted) | 0402 footprints | bench tuning: bias loop, SRB1/SRB2 filter, clock edge |
| R66 (not fitted) | 1206 footprint, 2.4 kΩ if fitted | dummy load on V_ISO_IN (bring-up Step 0c) |

Full list: `hardware/fab/CONVEY_bom_jlcpcb.csv`; provenance: `hardware/fab/SOURCING_NOTES.md`.

## 15. References

Datasheets (document numbers, revisions, URLs and SHA-256 of the copies used):
`hardware/docs/DATASHEETS.md`. Open-hardware prior art and standards referenced:
`hardware/docs/REFERENCES.md`. Primary: TI SBAS499C (ADS1299), SLLSFK2C (ISO676x-Q1; SLLSER1H historical baseline), SLVSET8A
(TPS2596), SBVS121E (TPS7A49), SCLS160E (SN74HC4040), SBVS050M (TPS3808), SLVSBQ8E
(TPD4E1B06), SLVSAG6D (TLV702); XP Power IMB01 series (30 April 2026); SCTF Multi Voltage MHz Crystal Oscillator (revision
05/12/2026); TDK DS-000347 v1.6;
Panasonic AAA8000C36.

## Appendix A - J1 host header pinout (2.54 mm, 1×15)

| Pin | Net | Dir (host view) | Pin | Net | Dir |
|---|---|---|---|---|---|
| 1 | J1_3V3: not connected while JP3 is open (default); never feed a host 3V3 output into it | - | 9 | nPWDN | out |
| 2 | GND_HOST | - | 10 | START | out |
| 3 | SPI_SCLK | out | 11 | CLKSEL_H | out (low = on-board oscillator) |
| 4 | SPI_MOSI | out | 12 | nCS_IMU | out |
| 5 | SPI_MISO (ADS1299) | in | 13 | IMU_INT1 | in |
| 6 | nCS (ADS1299) | out | 14 | SPI_MISO_IMU | in |
| 7 | nDRDY | in (falling edge = frame ready) | 15 | GND_HOST | - |
| 8 | nRESET | out | | | |

J2 (2×8 right-angle): pins 1-16 = ELEC_1P/1N … ELEC_8P/8N. J3 (JST ZH): BIAS electrode. J4 (JST ZH):
SRB1, SRB2. J5 (JST PH, along the left edge): pin 1 5 V in (the upper pin, toward H1), pin 2 GND.

## Appendix B - Verifier transcript

Excerpts of the three commands run on the files in this repository (`verify_board.py --gate`,
`verify_gerber_barrier.py`, `check_tvs_inline.py CONVEY.kicad_pcb`):

```
=== 8. DRC (kicad-cli, run in the project directory) ===
        47  silk_overlap  [warning]
        18  text_height  [warning]
         8  silk_edge_clearance  [warning]
  [PASS] no DRC errors at all, 0 errors
  [PASS] no shorting_items / solder_mask_bridge, 0
  [PASS] no lib_footprint_mismatch, 0 (a pad-angle defect also shows up here)
  [PASS] no unconnected items (DRC), 0 []
  [PASS] no schematic parity items (DRC --schematic-parity), 0:
  [PASS] DRC warnings == accepted baseline {'silk_edge_clearance': 8, 'silk_overlap': 47, 'text_height': 18}, 73 warnings

=== 8b. ERC (kicad-cli, run in the project directory) ===
  [PASS] ERC: 0 violations (all severities), 0 violations on 1 sheet(s)
...
========================================================================
  107 passed, 0 failed, of 107 checks
========================================================================

layer                   flash   draw  regn  barrier(60-68)  control(70-78)
CONVEY-F_Cu.gtl           689   1018     0  CLEAN           425 hits (checker sees copper OK)
CONVEY-In1_Cu.g1          231      0     2  CLEAN           63 hits (checker sees copper OK)
CONVEY-In2_Cu.g2          231      0     2  CLEAN           63 hits (checker sees copper OK)
CONVEY-B_Cu.gbl           234    191     0  CLEAN           125 hits (checker sees copper OK)
CONVEY-PTH.drl         holes:  231  tools: 7  CLEAN
CONVEY-NPTH.drl        holes:    4  tools: 1  CLEAN
BARRIER ON THE PLOTS: CLEAN - no copper and no holes in y 60-68 on any layer

RESULT: PASS (19 of 19 lines in line, stubs <= 1.0 mm, 5 of 5 ground vias <= 1.0 mm)
```

## Appendix C - Schematic blocks

Full vector schematic: `hardware/docs/CONVEY_schematic.pdf`, in thirteen framed blocks. Crops
(`hardware/images/sch/`): 01 electrode input · 02 ADS1299 core · 03 bias/SRB drive · 04 clock ·
05 isolation barrier · 06 host side (MCU header, IMU, CLKIN shaping) · 07a power chain · 07b input
protection · 08-12 power flags, host-side decoupling, isolated-side decoupling, mounting holes,
design notes (one crop, `sch_08_11_misc_and_notes.png`).

![ADS1299 core](../hardware/images/sch/sch_02_ads1299_core.png)
