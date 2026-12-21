# CONVEY - Design Review Summary (Hardware Rev 53)

Standing rule: **assume everything is wrong until proven by a machine check or datasheet figure.** The board has not been fabricated yet, so all figures below are datasheet or design values rather than bench measurements.

## Automated verification commands

Run from `hardware/kicad/` with KiCad 10's Python:

| Command | Scope | Expected result |
|---|---|---|
| `verify_board.py --gate` | 107 checks: file hygiene, Rev 53 title block, 159 footprints / 156 netlist parts, DNP paste closure, BOM/CPL exactness, pad-by-pad net parity, 8 mm barrier + 4 mm hole keepouts by `pcbnew` geometry, 4 single-piece planes, net-class widths, strict DRC + schematic parity, ERC | **`107 passed, 0 failed`** (`0` DRC errors, `0` unconnected, `0` parity items, `0` ERC violations, `73` accepted silk-only warnings) |
| `verify_gerber_barrier.py` | Parses actual Gerber X2 + Excellon files in `hardware/fab/gerbers/` (and compares zip) for copper/holes in y = 60 to 68 mm + anti-vacuity control band | **`BARRIER ON THE PLOTS: CLEAN`** |
| `check_tvs_inline.py CONVEY.kicad_pcb` | Traces copper on all 19 patient lines from connector -> TVS -> series resistor; checks TVS GND via <= 1.0 mm | **`RESULT: PASS (19 of 19 lines ...)`** |

## Subsystem verification matrix

| Area | Verdict | Evidence |
|---|---|---|
| `U1` ADS1299 (64 pins) | 64/64 PASS | Matches `SBAS499C`: NC/RESERVED open, `RESV1`/`DAISY_IN` to `DGND`, `VREFN` to `AVSS`, `GPIO1-4` 10 kOhm pull-downs, `CLKSEL` 10 kOhm pull-down, `VREFP` >= 10 uF, `VCAP1` 100 uF POSCAP |
| 8.000 mm barrier | PASS | Zero cross-barrier nets; only `U2` (8.652 mm pad gap) and `U6`/`U7` (8.000 mm pad gap) straddle y = 60 to 68 mm; verified on PCB and Gerbers |
| `U6`/`U7` ISO6761F/6762F-Q1 | Pin-exact | `SLLSFK2C` Rev C: 5F/1R + 4F/2R DW-16, spare inputs tied to `GND_HOST`, F fail-safe-low holds ADC in reset/power-down; 1.05 to 2.25 V ramp checked at bring-up Step 1 |
| `U5` / `Y1` / `U10` clock chain | PASS | `U5` pin 2 (`Q_F`) = 2.048 MHz / 64 = 32.000 kHz (`CLR` tied low); `U10` (`TPS3808G30`) gates `Y1` off until `DVDD > 2.79 V` (1.25 ms typ) with `R51` 100 kOhm pull-up and `R64` 100 kOhm clock pull-down; `R50` 330 Ohm limits clock contention to ~10 mA |
| `U3`/`U4` TPS7A4901 LDOs | PASS | `C64`/`C65` 22 uF 25 V (~3.8 uF at 12.4 V vs 2.2 uF min), `C69`/`C70` 10 nF feed-forward, `C6`/`C11` 10 uF out (`C11` returned to `AVSS` at `U4`), dividers -> 5.02 V / 3.29 V |
| `U8` ICM-42688-P IMU | PASS | `RESV` pins tied to `GND_HOST`, `CLKIN` shaped by `R52`/`C51` (1 kOhm / 22 pF, ~48 ns >= 5 ns floor), separate `SPI_MISO_IMU` (`U7` has no tri-state), `R65` 10 kOhm `nCS_IMU` pull-up |
| Input protection (`J5`, `D6`, `U11`) | PASS | `D6` reverse protection ahead of `TPS259631` eFuse; 0.1 % divider `R60-R62` gives UVLO 4.17 V, OVLO 5.73 V (5.58 to 5.83 V worst case), `R63` 2 kOhm = 0.46 A limit |
| Electrode front end (19 lines) | PASS | Connector -> `TPD4E1B06` TVS (AVSS via <= 0.87 mm) -> 5.11 kOhm 0.1 % -> 4.7 nF diff / 470 pF CM C0G |
| Planes, vias, BOM, CPL | PASS | 4 single-piece inner planes (no inner tracks), 174 tented vias, 231 PTH + 4 NPTH (`H1` to `H4` 4.0 mm keepout), 144 BOM designators / 137 CPL rows (0 mismatches) |

## Accepted trade-offs & closed findings

- **Power trace widths:** Input chain >= 0.45 mm (many 0.60 mm runs), necks >= 0.25 mm at fine-pitch pads; >= 4x ampacity margin at 0.3 A max draw.
- **EMC posture:** `U2` (`IMB0105S12`) uses 22 uF input cap (`C66`) without the datasheet's EN55011 Class A surge/EFT filter; safety isolation (4 kVAC reinforced, 2 x MOPP at 300 Vrms) is unaffected, and no EMC or IEC 60601 claim is made.
- **No capacitor across the barrier:** Preserves both the 8.000 mm keepout and patient leakage budget.
- **Mounting hardware:** Unplated `H1` to `H4` require non-conductive nylon hardware (metal bridging host and patient holes would collapse creepage to ~1 mm).
- **Bias fault current:** Single fault through `R18` (5.11 kOhm) could drive ~1 mA DC; mitigated in firmware by the flash-latched 250 ms rail cutoff (`firmware/README.md`).
- **73 DRC warnings (accepted baseline):** All front silkscreen cosmetic (`47` `J2` pin-digit overlaps, `18` compact labels, `8` `J2` edge-silk clearances).

## Open items (require physical parts or a built board)

1. **Pre-order:** Confirm JLCPCB edge rails (never on bottom edge), physical `ZHR-2`-on-`J5` non-mating, and polarized part orientations in the assembly preview.
2. **Bench bring-up (`10_bringup_plan.md`):** Barrier resistance >= 10 MOhm, `IMB0105S12` light-load behavior (`R66`), `ISO676x-Q1` 1.05 to 2.25 V power-up ramp, `VCAP1` charge time, shorted-input noise floor, LDO stability with `C69`/`C70`, clock edge (`C74`), `SRB1` cap (`C72`), bias-loop stability (`C71`), and IMU `976/977` / `32-count` clock lock.
