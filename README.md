> **Safety hold (Rev 53 M8):** This board has **not been fabricated or measured**. All numbers below are datasheet or design values. Default firmware (`CONVEY-ACQ-3.0.0-M8`) uses eight positive inputs against shared `SRB1` plus separate `BIAS`, with active lead-off disabled and a 1 kHz IMU target. Run all initial tests on **isolated bench fixtures only** until independent electrical safety review passes. Not a medical device.

# CONVEY

An open, patient-isolated, 8-channel biosignal acquisition board (**EEG, surface EMG, ECG**) built around the TI **ADS1299** on a 64 x 64 mm, 4-layer PCB.

![CONVEY angled 3D render](hardware/images/board_iso.png)

## Why CONVEY exists

An 8-channel OpenBCI Cyton costs over PHP 70,000 in the Philippines before shipping and import duties (PHP 78,200 on shop.openbci.com on 23 August 2026). CONVEY provides the same 24-bit ADS1299 front end using standard 4-layer fabrication, stock SMT parts, an 8.000 mm copper-free isolation barrier, and a 6-axis IMU clock-locked to the ADC oscillator. Any host microcontroller connects over a 15-pin SPI header; reference ESP32-S3 firmware is included.

## Key specifications (datasheet / design values)

| Subsystem | Specification |
|---|---|
| Analog front end | TI **ADS1299IPAG**, 8 simultaneous 24-bit channels, gain 1 to 24 (sEMG default: gain 12, 4 kSPS, 44.70 nV/LSB, +/-375 mV FS) |
| Noise floor (estimate) | 0.65 uV_RMS at gain 12 / 4 kSPS (datasheet); ~0.53 uV_RMS over 20 to 500 Hz incl. 5.11 kOhm series resistors |
| Input protection | Inline **TPD4E1B06DRLR** ESD TVS on all 19 patient lines ahead of 0.1 % 5.11 kOhm resistors + C0G RC (4.7 nF diff / 470 pF CM; 3.2 kHz / 66 kHz corners) |
| Isolation barrier | **8.000 mm** copper-free band (y = 60 to 68 mm) on all 4 layers; **ISO6761FQDWRQ1** / **ISO6762FQDWRQ1** (5 kVrms, 2 MOPP at 250 Vrms) + **IMB0105S12** (4 kVAC, 2 x MOPP at 300 Vrms). Component-rated only, not certified |
| Clock & IMU sync | Single **2.048 MHz** oscillator drives ADS1299 and SN74HC4040 (/64 = **32.000 kHz**) across the barrier into **ICM-42688-P** `CLKIN` |
| Power & protection | 5 V USB power bank on JST PH `J5` -> reverse diode `D6` -> **TPS259631** eFuse (UVLO 4.17 V, OVLO 5.73 V, 0.46 A limit) -> host 3.3 V LDO + isolated 12 V DC/DC -> dual **TPS7A4901** LDOs (5.02 V AVDD, 3.29 V DVDD) |
| Host interface | 15-pin 2.54 mm header `J1` (shared SCLK/MOSI, separate MISO for ADC and IMU; `J1.1` disconnected while `JP3` is open) |
| PCB | 64 x 64 mm, 4 layers (signal / AVSS + GND_HOST / DGND + V3V3_HOST / signal), 1.6 mm FR-4, black mask, ENIG, 156 components + 3 fiducials |

## Isolation barrier & schematic

![Isolation barrier on all four copper layers](hardware/images/barrier_all_layers.png)

Only three parts straddle the 8.000 mm copper-free band: `U2` (isolated DC/DC) and `U6`/`U7` (digital isolators). Mounting holes `H1` to `H4` are unplated with a 4.0 mm copper keepout, **and still require non-conductive nylon hardware** (never link host-side `H1`/`H2` to patient-side `H3`/`H4` with metal).

Full wired single-sheet schematic: [CONVEY_schematic.pdf](hardware/docs/CONVEY_schematic.pdf) (see also [annotated top layout](hardware/images/layout_top_annotated.png)).

![CONVEY full single-sheet schematic](hardware/images/sch/sch_full.png)

## Repository guide

| Path | Contents |
|---|---|
| [hardware/kicad/](hardware/kicad/) | KiCad 10 project (`CONVEY.kicad_pro/.kicad_sch/.kicad_pcb/.kicad_sym/.net`), libraries, 3D STEP models, and the 3 verification scripts (`verify_board.py`, `verify_gerber_barrier.py`, `check_tvs_inline.py`) |
| [hardware/fab/](hardware/fab/) | JLCPCB upload (`CONVEY_gerbers.zip`, BOM, CPL), [ordering guide](hardware/fab/README_ORDERING.md), and [sourcing provenance](hardware/fab/SOURCING_NOTES.md) |
| [hardware/docs/](hardware/docs/) | [Schematic PDF](hardware/docs/CONVEY_schematic.pdf), [schematic spec](hardware/docs/04_schematic_spec.md), [netlist reference](hardware/docs/05_netlist_table.md), [acquisition contract](hardware/docs/08_acquisition_contract.md), [bring-up plan](hardware/docs/10_bringup_plan.md), [part selection](hardware/docs/11_part_selection.md), [footprints](hardware/docs/13_footprint_assignment.md), [design review](hardware/docs/DESIGN_REVIEW.md), [datasheets](hardware/docs/DATASHEETS.md), [references](hardware/docs/REFERENCES.md) |
| [hardware/images/](hardware/images/) | 3D renders, copper plots, schematic block crops, electrode montages, firmware flowchart |
| [firmware/](firmware/README.md) | Reference ESP32-S3 host firmware (`CONVEY-ACQ-3.0.0-M8` / `B8`; compiles and passes 27 host simulator scenarios per profile; not yet run on hardware) |
| [software/](software/README.md) | `plot_serial.py` live serial plotter (includes `--demo` synthetic mode) |
| [docs/](docs/TECH_REPORT.md) | [Technical Report](docs/TECH_REPORT.md) ([PDF](docs/TECH_REPORT.pdf)) |

## Quick start: open and verify

1. **Open in KiCad 10 (10.0.1+):** open `hardware/kicad/CONVEY.kicad_pro` (press **Alt+3** in PCB Editor for 3D view).
2. **Run all three automated checks** from `hardware/kicad/` using KiCad's Python:

```bash
"C:/Program Files/KiCad/10.0/bin/python.exe" verify_board.py --gate
"C:/Program Files/KiCad/10.0/bin/python.exe" verify_gerber_barrier.py
"C:/Program Files/KiCad/10.0/bin/python.exe" check_tvs_inline.py CONVEY.kicad_pcb
```

Expected results:
- `verify_board.py --gate`: `107 passed, 0 failed` (strict DRC with schematic parity: `0` errors, `0` unconnected; ERC: `0` violations; `73` accepted silkscreen-only warnings).
- `verify_gerber_barrier.py`: `BARRIER ON THE PLOTS: CLEAN`.
- `check_tvs_inline.py`: `RESULT: PASS (19 of 19 lines in line ...)`.

## Open items before ordering & bench testing

- Confirm edge-rail requirements in the JLCPCB quote tool (never place rails on the bottom edge where `J2` overhangs).
- Physically confirm a genuine JST `ZHR-2` patient plug cannot seat on the JST PH power header `J5`.
- Verify polarized part orientation (`D1` to `D5`, `D6`, `D7`, `D8`, `C15`, `U1` to `U11`, `Y1`) in the assembly preview and keep non-conductive nylon hardware ready for `H1` to `H4`.
- Bench-only unknowns to measure on the first article: `IMB0105S12` light-load regulation (`R66`), `ISO676x-Q1` power-up ramp, shorted-input noise floor, `VCAP1` charge time, LDO stability (`C69`/`C70`), clock edge (`C74`), `SRB1` cap (`C72`), and bias-loop stability (`C71`). See [bring-up plan](hardware/docs/10_bringup_plan.md).

## Licenses

Hardware: **CERN-OHL-S v2** ([LICENSE](LICENSE)). Firmware, software, and scripts: **MIT** ([LICENSE-MIT](LICENSE-MIT)). Technical Report: **CC BY 4.0**. See [LICENSING.md](LICENSING.md).
