# CONVEY - Fabrication and assembly package

Target: **JLCPCB 4-layer PCB, black solder mask, ENIG finish, Standard PCB assembly (top side)**.
Fallback if the quote tool will not take this board for Standard assembly: black mask with lead-free
HASL on Economic assembly (Economic assembly may not offer black mask with ENIG; confirm in the quote
tool).

Source of truth: `hardware/kicad/CONVEY.kicad_pcb` (hardware Rev 52, the revision in the title block, the
gerbers and the job file) and the netlist `hardware/kicad/CONVEY.net` (155 components). The board is
100 % routed (0 unconnected items). Nothing has been fabricated yet. Re-run the three checks under
"Gates before ordering" after ANY board change and on the exact files being uploaded.

## Files

| file | purpose |
|---|---|
| `CONVEY_gerbers.zip` | upload as the PCB order: 14 files (11 plot layers: four copper, two mask, two paste, two silk, edge cuts; PTH and NPTH drill files; job file) |
| `gerbers/` | the same 14 files unzipped, for the barrier check and for viewing |
| `CONVEY_bom_jlcpcb.csv` | SMT assembly BOM (Designator / Comment / Footprint / LCSC Part #), 50 lines, 144 designators |
| `CONVEY_cpl_jlcpcb_top.csv` | SMT pick-and-place, top side, Gerber coordinate frame, 137 rows |
| `SOURCING_NOTES.md` | LCSC part-number provenance, stock seen with its read date, and the external-source lines |

## PCB order parameters

- **4 layers**, **64 x 64 mm** (M3 mounting-hole pattern 54 x 54 mm), FR-4, **1.6 mm**.
- Stackup **JLC04161H-7628** (the board file carries its layers: 0.2104 mm prepreg, 1.065 mm core), or
  the default stack. Copper **1 oz outer, 0.5 oz inner**.
- **Solder mask: black** (the stackup carries a black mask so renders match). Silkscreen white: it
  carries pin names on both sides.
- **Surface finish: ENIG** (TQFP-64 at 0.5 mm pitch and the LGA-14 IMU). HASL only with the fallback
  above.
- Minimum track width **0.127 mm (5 mil)**, minimum clearance rule 0.127 mm.
- Vias: 156 of 0.6/0.3 mm, 13 of 0.8/0.4 mm and 4 of 0.56/0.3 mm (between the pad rows of `D1` to
  `D4`), all **tented**. No via hole sits inside an SMD pad opening. The thermal vias inside the
  exposed pads of `U3`, `U4` and `U11` are open by design (the `U3`/`U4` paste is a cross of two
  openings that avoids the holes). No via filling, plugging or covering option is required.
- Holes: **230 plated** (173 vias and 57 component holes) and **4 non-plated**: the 3.2 mm mounting
  holes `H1` to `H4`, each with a 4.0 mm copper keepout on all four layers.
- No controlled impedance. Standard process, no extras.
- Track-width convention, checked by `verify_board.py`: power nets 0.45 mm target and at least
  0.25 mm (many power runs are 0.60 mm); ground stubs, electrode and analog nets 0.20 mm; digital
  0.15 mm; ADS1299 input fan-out 0.127 mm; width steps only at pads and vias.

## Assembly notes

- **Fiducials are on the board**: `FID1`, `FID2`, `FID3` (1 mm copper, 2 mm mask opening). They are
  board-only items, not in the BOM or the CPL.
- **Edge rails: confirm at order time.** This package does not state JLCPCB's current minimum board
  size for Standard assembly, so whether a 64 x 64 mm board needs edge rails is read from the quote
  tool when ordering. If the tool requires or offers rails, add them on the **left and right edges**,
  and on the top edge only if the tool asks for more. **Never on the bottom edge**: the right-angle
  pins of `J2` overhang the bottom board edge by design. If the tool accepts the board without rails,
  order it without. The three fiducials on the board serve either way.
- `LCSC Part #` is filled for 42 of the 50 lines. The **6 external-source lines** are flagged
  `[EXTERNAL: ...]` in the Comment column and left blank on purpose: 5.11 kOhm 0.1 % 0805 (x19),
  470 pF C0G 0402 (x16), TPD4E1B06**DRLR** (x5; the DCKR in stock is a different package and
  pinout), SN74HC4040**PWR** (TSSOP), ISO7761**FDWR** (not stocked), ASEM1-2.048MHZ-**LR**-T (not
  -ER-T). The other 2 blank lines are the generic headers `J2` and `JP2`. Decide at order time: JLC
  global sourcing, consigned parts, or hand placement. Plus the standing rule: a genuine TDK
  ICM-42688-P only.
- **Stock risk:** `R53` (324 kOhm 0.1 %, C4187295) showed only 4 pieces on 2026-11-20. If the preview
  reports a shortage, buy TE CPF0402B324KE1 elsewhere and hand-place it, or fit a 1 % 324 kOhm part as
  the fallback. Design estimate of AVDD, worst case: 4.86 to 5.16 V with `R53` and `R54` at 0.1 %,
  4.83 to 5.19 V with a 1 % `R53`, against the ADS1299 range of 4.75 to 5.25 V. It combines the
  TPS7A49 overall accuracy of ±2.5 % on 1.185 V, the divider tolerance, and the feedback-pin current
  (3 nA typical, 100 nA maximum, flowing out of FB, SBVS121E p. 6), which lowers AVDD by up to
  100 nA x 324 kOhm = 32 mV. Nominal: 1.185 x (1 + 324 / 100) = 5.02 V.
- Constraints also carried in the Comment column: `C48` 25 V minimum; `R53`/`R54` and `R60` to `R62`
  0.1 %; `R55`/`R56` 1 %; crystal oscillator ASEM1-2.048MHZ-**LR**-T; **`C15` is a POLYMER TANTALUM
  and polarized** (Panasonic POSCAP 6TPE100MAZB, 100 uF / 6.3 V, on the 1210 pads; pad 1 = the `+` silk
  mark = VCAP1). `C64`/`C65` are on the 10 uF 25 V 0805 line (C15850).
- `U11` TPS259631 eFuse (HSOIC-8 PowerPAD, pin-1 dot bottom-right at board rotation 180), design
  values from the SLVSET8A equations: OVLO 5.73 V, UVLO 4.17 V, I_LIM 0.46 A, dV/dt 4.2 mV/us. Its
  exposed pad carries 6 thermal vias to the GND_HOST plane; it is SMD-attributed and in the CPL.
- **Parts JLC places**: every SMD designator in the BOM, 137 of the 144. The other 7 are the
  hand-solder kit.
- **Hand-solder kit (THT, not in the SMT job)**: `J1` (1x15 header), `J2` (2x08 electrode header,
  **right-angle**, mating pins overhang the bottom board edge by design), `J3`/`J4` (JST ZH
  B2B-ZR-3.4, the 3.4 mm solder-tail version for the 1.6 mm board), `J5` (JST PH B2B-PH-K-S, 2-pin
  power input), `JP2` (1x02 header + shunt), `U2` (REM1-0512S SIP-7).
- **`JP2` shunt: leave it off, or parked on one pin.** `JP2` joins `BIASOUT` to `BIASIN`, a
  multiplexer input of the ADS1299; it is not in the bias loop, which `R17`/`C20` and the electrodes
  close. The shunt only serves the `BIASIN` options of SBAS499C sections 9.3.2.4.1 and 9.3.2.4.2
  (routing the bias signal to an electrode, or measuring it), which the reference firmware never uses
  (`BIAS_MEAS` stays 0), so its position has no effect on normal acquisition or on any bring-up step.
  `BIASIN` may float when unused (SBAS499C p. 61). Fit it only for a firmware that uses those options.
- **`JP3` is a solder jumper (copper only) and stays OPEN.** Nothing to assemble.
- **Not assembled on purpose**, and absent from both the BOM and the CPL: `C45` (unfitted), `TP4` (bare
  BIASREF test pad beside `U1`, board x 117.8, y 84.2), `H1` to `H4` (holes), `FID1` to `FID3`, and the
  four unfitted 0402 tuning footprints `C71` to `C74`. The unfitted pads get NO solder paste: the paste
  layer has 442 openings and none of them is on `C45` or `C71` to `C74`. If the preview offers to place
  them, decline.
  - `C71` (BIASOUT to BIASINV, beside `R17` and `C20`): fit 1 nF to 3.3 nF C0G if the bias loop rings.
  - `C72`, `C73` (SRB1 / SRB2 to AVSS, beside `R19` / `R20`): fit 470 pF C0G only if SRB1 or SRB2 is
    used as a reference input.
  - `C74` (CLK_2M048 to DGND, beside `U1` pin 37): fit 2.2 pF to 22 pF C0G, smallest value
    first, only if the clock rings. It sits behind `R50` (330 Ω), not on the oscillator pin; re-check the
    clock levels after fitting (bring-up plan, Step 3).

  When and how to fit each one is in [`../docs/10_bringup_plan.md`](../docs/10_bringup_plan.md)
  (Steps 3, 8 and 8B).
- `U3`/`U4`/`U11` have thermal-via PowerPAD footprints; they are SMD and in the CPL.
- **Rotation and polarity review at the JLCPCB order preview**, against the board render: `C15`
  (tantalum `+` at pad 1, toward `U1`), `D1` to `D5` (SOT-563, pin 1: `D1` to `D4` sit at 180 degrees,
  `D5` at 270 degrees next to `J3`/`J4`; check pin 1 of all five), `D6` (SOD-123, cathode band toward
  `U11`, anode toward `J5`), `D7` (POWER LED, LED_0603: pad 1 = cathode = the lower pad, toward `U6`),
  `D8` (STATUS LED, pad 1 = cathode), pin 1 of `U1`, `U3` to `U11`, and `Y1`. JLCPCB applies its own
  rotation offsets; fix in their editor, never in the files.
- **CPL frame**: coordinates are in the Gerber frame (Y negative). If the preview shows a vertical
  mirror, use JLCPCB's align tool; do not hand-edit the CSV.
- **`J1` pin names are on the bottom silkscreen** (vertical, mirrored to read from the back, centred on
  their pins). Keep the bottom silk layer in the order. The name printed at pin 1 is `3V3`, but with
  `JP3` open (the default) that pin is not connected.

## Safety-critical notes

- **Isolation rating:** 2 MOPP at 250 Vrms by component ratings (REM1-0512S, ISO776x),
  component-limited, not certified, no IEC 60601 claim.
- **Mounting hardware:** `H1` to `H4` are unplated and carry NO net, but unplated holes alone do NOT
  make metal hardware safe. With metal hardware linking a host-side hole (`H1`/`H2`) and a patient-side
  hole (`H3`/`H4`), only about 1 mm of creepage would remain across the barrier. **Use nylon screws,
  nylon standoffs and nylon washers at least at the patient-side holes `H3`/`H4`**, and never join a
  host-side hole to a patient-side hole through metal (screw, standoff, chassis or bracket).
- The 8 mm barrier band (board y 60 to 68 mm) must remain copper-free on every layer in any rework.
- **`J5` is JST PH (2.0 mm pitch)** so the patient JST ZH plugs (1.5 mm pitch) of `J3`/`J4` cannot
  mate with it. Before ordering, check with a real ZHR-2 plug that it cannot partly seat on a PH
  header. Only connect a 5 V source to `J5`: the eFuse locks out above about 5.6 to 5.8 V at DC, but
  hot-plugging a 12 V adapter can ring above the 21 V absolute maximum of the eFuse input (estimate of
  the overshoot; the 21 V is the data-sheet figure).
- **`J1` (host) and `J2` (patient) are both 2.54 mm headers.** Never plug the electrode housing onto
  `J1`.
- **`J1` pin 1 and `JP3`:** `JP3` is OPEN by default, so `J1` pin 1 is not connected and the host
  shares ground and signals only. Never connect a host 3V3 output to `J1` pin 1. Bridging `JP3` makes
  `J1` pin 1 a 3.3 V OUTPUT for a host that has no supply of its own, limited to **50 mA**. That is a
  conservative design limit, not a part limit. `U9` (TLV70233, SOT-23-5) is rated 300 mA (SLVSAG6D
  p. 4) and already supplies about 21 mA on the board (host sides of `U6` and `U7`, 10.3 mA and 9.4 mA
  maximum at 3.3 V, SLLSER1H pp. 15-16; the IMU, 0.88 mA typical; the `R65` pull-up, 0.33 mA). Heat
  binds first: at 5.5 V in (the TLV702 maximum recommended input) and 40 degrees C ambient
  (assumption), R_thetaJA = 249.2 degrees C/W (p. 4) allows (125 - 40) / 249.2 / (5.5 - 3.3) = 155 mA in
  total. With 50 mA at `J1` the total is about 71 mA and the junction stays near 80 degrees C
  (estimate).

## Gates before ordering

1. Electrode positions confirmed on a real face for the chosen montage.
2. All three checks clean on the exact files being uploaded, run from `hardware/kicad/` with the
   Python that ships with KiCad 10 (it provides `pcbnew`):
   - `verify_board.py --gate`: expect `107 passed, 0 failed`. It runs strict DRC with schematic
     parity and ERC (0 errors, 0 unconnected); the 74 silkscreen-only warnings (47 silk overlap,
     18 text height, 9 silk edge clearance) are the accepted baseline.
   - `verify_gerber_barrier.py`: expect `BARRIER ON THE PLOTS: CLEAN`.
   - `check_tvs_inline.py CONVEY.kicad_pcb`: expect `RESULT: PASS (19 of 19 lines in line ...)`, every
     patient line passes through its TVS pad before its series resistor.
3. LCSC numbers and stock re-verified in the JLCPCB preview (`R53` stock risk; external parts sourced).
4. The quote tool accepts Standard assembly (black mask + ENIG), with rails on the left and right
   edges if it requires them (see "Edge rails" above); otherwise use the fallback above.
5. ZHR-2 plug test on a PH header done: it must not seat, even partly.
6. `C64`/`C65` DC bias: confirm on the Samsung CL21A106KAYNNNE DC-bias curve that each keeps at least
   the 2.2 uF minimum input capacitance of the TPS7A49 (SBVS121E section 9.1.3) at the REM1 output
   voltage: about 12.3 to 12.4 V at this board's load (estimate, read from the REM1
   deviation-versus-load curve), rising toward +24 % (about 14.9 V) at no load. Not yet read from the
   capacitor curve.
7. Pin 1 of `D1` to `D5` checked in the assembly preview (see the rotation review above).
8. Nylon screws, standoffs and washers on hand for `H3`/`H4` (preferably all four holes).
9. Host firmware: use the reference firmware in [`firmware/`](../../firmware/README.md) or one that
   follows the same rules (power-up wait, clock and lead-off limits, bias cutoff). It reports
   `CONVEY-ACQ-2.0.0-A`; it has not run on hardware yet.
10. `C62` dielectric decided. The IMU data sheet (DS-000347 Table 11, p. 22) specifies its 2.2 uF VDD
    bypass as X7R; the BOM line is X5R (C23630). Either accept X5R (see `SOURCING_NOTES.md`) or swap
    `C62` in the preview to an X7R 0603 part, for example C100082 (Samsung CL10B225KP8NNNC, 2.2 uF,
    X7R, 10 V); its stock has not been checked.
