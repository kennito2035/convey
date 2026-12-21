> [Rev 53 M8 acquisition contract](hardware/docs/08_acquisition_contract.md): The default M8 firmware uses eight positive inputs, shared SRB1 and separate BIAS, with a 1 kHz IMU target and active lead-off disabled. This supersedes old acquisition defaults and body tests. Fixtures only until independent electrical safety review.

# CONVEY (open 8-channel EEG · sEMG · ECG acquisition board)

![CONVEY, angled render](hardware/images/board_iso.png)

**CONVEY** is an independent open-hardware project: a patient-isolated, general-purpose biosignal
front end with eight 24-bit differential channels around the TI **ADS1299**, on a 64 × 64 mm 4-layer
board that records **EEG, surface EMG or ECG** depending only on configuration and electrode montage.
It runs from a 5 V USB power bank, separates the subject from the host across an 8 mm copper-free
barrier (isolation rated **2 MOPP at 250 V_RMS by the ratings of its isolation components**, not
certified), cancels mains interference in hardware with an active bias drive, and carries a 6-axis
IMU **clock-locked to the ADC's oscillator** so motion and biosignal share one time base. Any
microcontroller drives it over a 15-pin SPI header; a reference ESP32-S3 firmware is included.

It exists because an 8-channel OpenBCI Cyton costs ≈ ₱70 000+ (16 channels ≈ ₱140 000+) in the
Philippines before shipping, import and electrodes (the store's own peso prices on 23 August 2026 were
₱78,200.00 and ₱156,500.00; a feature-by-feature comparison is in the tech report §2, Table 1). CONVEY is the accessible alternative, and a fully documented
instrument, so the acquisition chain itself can be studied as well as used.

The name is the job: to convey is to carry something from one place to another and to communicate
what is felt. The body produces its messages as microvolt signals in the brain, heart and muscles;
this board carries them across the isolation barrier, cleanly and safely, to where they can be read.

> **Status: design complete and checked; not fabricated.** The files in this repository describe
> hardware Rev 53. No board has been built, powered or measured.
> Board gate 107 of 107 checks passed (strict DRC with schematic parity: 0 errors, 0 unconnected;
> ERC 0) · isolation barrier clean on the Gerber and drill files · every one of the 19 patient lines
> passes through its TVS before its series resistor · design review in
> [`hardware/docs/DESIGN_REVIEW.md`](hardware/docs/DESIGN_REVIEW.md).
> Still to settle before ordering: whether the 64 × 64 mm board needs edge rails for
> assembly (confirm in the quote tool); a JST ZH plug must not seat on the JST PH power header; electrode positions on a real
> face; pin 1 of D1 to D5 in the assembly preview.
> Only a built board can settle bias-loop stability with real electrodes, the noise floor and LDO
> stability with the feed-forward capacitors, and the isolated converter's regulation at light load;
> unfitted tuning footprints are on the board for that.
> Details: [`docs/TECH_REPORT.md` §11](docs/TECH_REPORT.md#11-status-and-open-items).
> All performance figures below are **data-sheet or design values, not measurements.**

An earlier version of this design was submitted to Reverie Hacks 2026 (Embedded Systems track).

## Where the isolation barrier is

![Isolation barrier on all four copper layers](hardware/images/barrier_all_layers.png)

The highlighted band (board y 60 to 68 mm) is a rule area that forbids tracks, vias, pads and pours on every layer. The host side (J1 header, IMU, input protection) sits above it, the patient side (ADS1299, electrodes, reference, clock, regulators) below it, and only the isolated DC/DC converter and the two digital isolators straddle it. The band is checked twice. On the board, `verify_board.py --gate` checks the rule area (all four layers, full width), that only U2, U6 and U7 straddle the band with their pads at least 8 mm apart across it, that the supply and ground nets of each side stay on that side, and, by geometry, that no track, via, pad or plane fill lies in the band. On the Gerber and drill files, `verify_gerber_barrier.py` checks that no copper or hole lies in the band on any layer. The board's own design note on the comments layer marks it: [`hardware/images/layout_top_annotated.png`](hardware/images/layout_top_annotated.png) shows the top copper, the front silkscreen and that note, plotted from the current board; the circles around the four mounting holes are their 4.0 mm copper keepouts.

The mounting holes H1 to H4 are unplated and carry no copper within 4.0 mm, but that alone does not make metal hardware safe: metal linking a host-side hole (H1, H2) and a patient-side hole (H3, H4) would leave only about 1 mm of creepage across the barrier (estimate). Use nylon screws, standoffs and washers, at least at H3 and H4. What is still open before ordering, and what only a built board can confirm: [`docs/TECH_REPORT.md` §11](docs/TECH_REPORT.md#11-status-and-open-items).

## Key specifications (design values)

| | |
|---|---|
| Channels | 8 differential, 24-bit ΔΣ (ADS1299), programmable gain 1-24 |
| Sample rate | The ADS1299 offers 250 SPS to 16 kSPS; this design and its firmware use 250 SPS to 4 kSPS (sEMG default 4000 SPS, −3 dB at 1048 Hz, enough for a 20-500 Hz sEMG band) |
| Input-referred noise | 0.65 µV_RMS at gain 12 and 4 kSPS (data sheet); ≈ 0.53 µV_RMS estimated 20-500 Hz incl. front end |
| Resolution at gain 12 | 44.70 nV/LSB, ±375 mV full scale |
| CMRR | −110 dB minimum for the bare ADS1299 at 50/60 Hz (data sheet); the input network (0.1 % matched 5.11 kΩ resistors) and electrode-impedance mismatch lower it on a real board and are not included |
| Input protection | TPD4E1B06 TVS in line on all 19 patient lines, ahead of the series resistor (±12 kV contact / ±15 kV air, data sheet); C0G anti-alias network: 5.11 kΩ per leg, 4.7 nF differential, 470 pF common mode, corners about 3.2 kHz differential and 66 kHz common mode (design values for a zero-impedance source) |
| Bias / reference | Active bias drive (right-leg-drive style), SRB1/SRB2 reference routing, lead-off detection; unfitted footprints to tune the bias loop, the SRB inputs and the clock edge on the bench |
| Isolation | 8.000 mm barrier band with **no copper on any of the 4 layers**; rated 2 MOPP at 250 V_RMS by component ratings (ISO6761FQDWRQ1/ISO6762FQDWRQ1 digital isolators; IMB0105S12 isolated DC/DC: 2 x MOPP at 300 V_RMS, data sheets): component-limited, not certified, no IEC 60601 claim; unplated mounting holes with a 4.0 mm copper keepout, nylon hardware required at least at the patient-side holes |
| Motion | ICM-42688-P IMU, CLKIN = 2.048 MHz ÷ 64 = 32.000 kHz from the ADC's own oscillator |
| Power | 5 V USB power bank into J5 (JST PH 2-pin, a different connector family from the JST ZH electrode plugs); reverse-polarity diode, then TPS2596 eFuse: OVLO 5.73 V (5.58 to 5.83 V worst case), UVLO 4.17 V, 0.46 A current limit (design values from the data-sheet equations and a 0.1 % divider); XP Power IMB0105S12 isolated DC/DC (5 V to 12 V, unregulated, at least 10 % load for regulation, data sheet; an unfitted dummy-load footprint and bring-up Step 0c cover light load); ultralow-noise TPS7A49 LDOs with feed-forward capacitors on the isolated side |
| Host | 15-pin 2.54 mm header: SPI (shared SCLK/MOSI, separate MISO for ADC and IMU), DRDY, RESET, PWDN, START, CLKSEL, IMU INT; 3.3 V logic; the host shares ground and signals only (pin 1 is connected only if solder jumper JP3, open by default, is closed) |
| Board | 64 × 64 mm, 4 layers (signal / planes AVSS and GND_HOST / planes DGND and V3V3_HOST / signal, no tracks on the two inner layers), 156 schematic components plus 3 board-only fiducials (159 footprints; 6 components are unfitted footprints), 0.127 mm min track and clearance, 174 vias (157 of 0.6/0.3 mm, 13 of 0.8/0.4 mm on supply nets, 4 of 0.56/0.3 mm), 231 plated and 4 unplated holes, black mask, ENIG; a standard JLCPCB 4-layer job with SMT assembly |

## Repository map

| Path | Contents |
|---|---|
| [`hardware/kicad/`](hardware/kicad/) | KiCad 10 project: `CONVEY.kicad_pro/.kicad_sch/.kicad_pcb`, netlist `CONVEY.net`, project symbol/footprint libs, vendor STEP models, the three verification scripts |
| [`hardware/fab/`](hardware/fab/) | `CONVEY_gerbers.zip` (the upload), unzipped Gerbers/drills, JLC BOM + CPL, [`README_ORDERING.md`](hardware/fab/README_ORDERING.md), [sourcing notes](hardware/fab/SOURCING_NOTES.md) |
| [`hardware/images/`](hardware/images/) | Renders, copper-layer plots, schematic block crops, electrode-placement figures, firmware flowchart |
| [`hardware/docs/`](hardware/docs/) | [Schematic PDF](hardware/docs/CONVEY_schematic.pdf) · [schematic spec](hardware/docs/04_schematic_spec.md) · [canonical net list](hardware/docs/05_netlist_table.md) · [acquisition contract](hardware/docs/08_acquisition_contract.md) · [bring-up plan](hardware/docs/10_bringup_plan.md) · [part selection](hardware/docs/11_part_selection.md) · [footprint assignment](hardware/docs/13_footprint_assignment.md) · [design review](hardware/docs/DESIGN_REVIEW.md) · [datasheets](hardware/docs/DATASHEETS.md) · [references](hardware/docs/REFERENCES.md) |
| [`firmware/`](firmware/) | Reference ESP32-S3 host firmware for this board (ADS1299 + IMU bring-up, safety interlocks, streaming), with algorithm flowchart; it compiles and **has not run on hardware** |
| [`software/`](software/) | `plot_serial.py` live plotter (`--demo` mode runs without hardware) |
| [`docs/`](docs/) | [Tech report](docs/TECH_REPORT.md) ([PDF](docs/TECH_REPORT.pdf)), JLCPCB quote of 23 August 2026 (for an earlier version of the package) |

## Open it

1. Install **KiCad 10** (10.0.1 or later). Open `hardware/kicad/CONVEY.kicad_pro`. Project libraries resolve through `${KIPRJMOD}`; stock symbols/footprints/3D models come from the KiCad installation.
2. If KiCad 10.0.1 shows a "Library … not found in library table" dialog on open, click OK, it is a known cosmetic race in that release; nothing is missing.
3. 3D view: PCB editor → **Alt+3**.

## Verify it (the gates the design ships with)

From `hardware/kicad/`, using KiCad's Python (Windows path shown; adjust for your OS):

```bash
"C:/Program Files/KiCad/10.0/bin/python.exe" verify_board.py --gate
```
→ 107 checks: file hygiene and title-block revision; structure (159 footprints, 156 netlist components, the unfitted parts, BOM and placement file against the netlist); connectivity and pad-by-pad net parity with the netlist; outline; the 8 mm barrier on all layers; footprint and 3D-model resolution; design rules and net classes; the track-width convention; no track on either inner layer; strict KiCad DRC with schematic parity and ERC; plane fills (each of the four planes in one piece) and the copper keepouts around the barrier and the mounting holes, by geometry. Expect `107 passed, 0 failed`, with DRC 0 errors and 0 unconnected items, ERC 0, and the 73 accepted silkscreen-only DRC warnings (47 silk overlap, 18 text height, 8 silk edge clearance).

```bash
"C:/Program Files/KiCad/10.0/bin/python.exe" verify_gerber_barrier.py
```
→ parses the actual Gerber/Excellon files in `hardware/fab/gerbers/` (any Python 3 will do; KiCad is not needed), proves that no copper, pour or hole lies in the barrier band on any layer and that `CONVEY_gerbers.zip` holds the same files, expect `BARRIER ON THE PLOTS: CLEAN`.

```bash
"C:/Program Files/KiCad/10.0/bin/python.exe" check_tvs_inline.py CONVEY.kicad_pcb
```
→ follows the copper of each of the 19 patient lines and proves that it reaches its TVS pad before its series resistor, and that every TVS ground pin reaches an AVSS plane via within 1.0 mm of copper, expect `RESULT: PASS (19 of 19 lines in line ...)`.

## Order it

[`hardware/fab/README_ORDERING.md`](hardware/fab/README_ORDERING.md): JLCPCB 4-layer, 64 × 64 mm, 1.6 mm, black mask, ENIG, Standard PCB assembly on the top side (three fiducials are on the board; at 64 × 64 mm it may be below the assembly line's minimum size without edge rails, so confirm in the quote tool, and never put rails on the bottom edge, where J2 overhangs); upload `CONVEY_gerbers.zip`, `CONVEY_bom_jlcpcb.csv` (51 lines, 144 designators) and `CONVEY_cpl_jlcpcb_top.csv` (137 rows). Two BOM lines are generic headers (J2, JP2) without a part number; seven through-hole parts are hand-soldered, among them the isolated DC/DC converter U2, which is bought separately (all listed there); the six unfitted footprints (C45, C71 to C74, R66) are not in the BOM or the placement file and get no solder paste. Settle the items in the status note at the top of this page before ordering, and have the nylon mounting hardware ready. Then follow [`hardware/docs/10_bringup_plan.md`](hardware/docs/10_bringup_plan.md); every step has an expected value.

## Reference firmware

[`firmware/README.md`](firmware/README.md): ESP32-S3 (Arduino-ESP32 core 3.3), wiring table for J1 (pin 1 left open), the bring-up sequence (safe start → IMU reset with its I2C interface off → PWDN/RESET released, 4 s wait → reset → `(ID & 0x1F) == 0x1E`, a failed check stops with a fault and nothing is streamed → CONFIG3/1/2 → CHnSET → START → RDATAC), DRDY-driven 27-byte frames, IMU on the 32 kHz CLKIN (checked against the host clock), CSV/binary serial output, and safety rules (no clock contention, nA lead-off currents only, bias amplifier cut off when a channel sits at the rail, DRDY watchdog). It reports `CONVEY-ACQ-3.0.0-M8` by default (`CONVEY-ACQ-3.0.0-B8` with `-DCONVEY_BIPOLAR_FIXTURE`) for the input network and montage of this board. It compiles and passed host simulation; it has not run on hardware because the hardware does not exist yet. Flowchart: `firmware/docs/FLOWCHART.md`.

## What is not in this repo

Third-party data sheets are not redistributed; they are listed with their SHA-256 in `hardware/docs/DATASHEETS.md`. Reference projects are linked in `hardware/docs/REFERENCES.md`, not copied. KiCad's stock symbol, footprint and 3D-model libraries come with KiCad.

## Licenses

Hardware: **CERN-OHL-S v2** (`LICENSE`). Firmware, software and scripts: **MIT** (`LICENSE-MIT`). See `LICENSING.md`. CONVEY is a research/educational design, not a medical device.
