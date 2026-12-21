# CONVEY - Fabrication and assembly package

Target: **JLCPCB 4-layer PCB, black solder mask, ENIG finish, Standard PCB assembly (top side)**.
Fallback if the quote tool will not take this board for Standard assembly: black mask with lead-free
HASL on Economic assembly (Economic assembly may not offer black mask with ENIG; confirm in the quote
tool).

Source of truth: `hardware/kicad/CONVEY.kicad_pcb` (hardware Rev 53, the revision in the title block, the
gerbers and the job file) and the netlist `hardware/kicad/CONVEY.net` (156 components). The board is
100 % routed (0 unconnected items). Nothing has been fabricated yet. Re-run the three checks under
"Gates before ordering" after ANY board change and on the exact files being uploaded.

## Files

| file | purpose |
|---|---|
| `CONVEY_gerbers.zip` | upload as the PCB order: 14 files (11 plot layers: four copper, two mask, two paste, two silk, edge cuts; PTH and NPTH drill files; job file) |
| `gerbers/` | the same 14 files unzipped, for the barrier check and for viewing |
| `CONVEY_bom_jlcpcb.csv` | SMT assembly BOM (Designator / Comment / Footprint / LCSC Part #), 51 lines, 144 designators |
| `CONVEY_cpl_jlcpcb_top.csv` | SMT pick-and-place, top side, Gerber coordinate frame, 137 rows |
| `SOURCING_NOTES.md` | LCSC part-number provenance, stock seen with its read date, and the part bought outside the assembly order (`U2`) |

## PCB order parameters

- **4 layers**, **64 x 64 mm** (M3 mounting-hole pattern 54 x 54 mm), FR-4, **1.6 mm**.
- Stackup **JLC04161H-7628** (the board file carries its layers: 0.2104 mm prepreg, 1.065 mm core), or
  the default stack. Copper **1 oz outer, 0.5 oz inner**.
- **Solder mask: black** (the stackup carries a black mask so renders match). Silkscreen white: it
  carries pin names on both sides.
- **Surface finish: ENIG** (TQFP-64 at 0.5 mm pitch and the LGA-14 IMU). HASL only with the fallback
  above.
- Minimum track width **0.127 mm (5 mil)**, minimum clearance rule 0.127 mm.
- Vias: 157 of 0.6/0.3 mm, 13 of 0.8/0.4 mm and 4 of 0.56/0.3 mm (between the pad rows of `D1` to
  `D4`), all **tented**. No via hole sits inside an SMD pad opening. The thermal vias inside the
  exposed pads of `U3`, `U4` and `U11` are open by design (the `U3`/`U4` paste is a cross of two
  openings that avoids the holes). No via filling, plugging or covering option is required.
- Holes: **231 plated** (174 vias and 57 component holes) and **4 non-plated**: the 3.2 mm mounting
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
- `LCSC Part #` is filled for 49 of the 51 lines; the 2 blank lines are the generic headers `J2` and
  `JP2`. Lines that need care: 5.11 kOhm 0.1 % 25 ppm 0805 thin film (x19, Yageo RT0805BRD075K11L,
  C865574), 470 pF C0G 0402 (x16, Murata GRM1555C1H471JA01D, C76971), TPD4E1B06**DRLR** (x5,
  C1972953; never the DCKR package, which has a different pinout), SN74HC4040**PWR** (TSSOP,
  C2682105), **ISO6761FQDWRQ1** (C5216367) and **ISO6762FQDWRQ1** (C5216383). **`U6` and `U7` are
  placed directly by JLCPCB** from JLCPCB stock (428 and 9,820 in stock on 2026-12-21; F-suffix
  fail-safe low, DW-16 reinforced, 2 MOPP at 250 Vrms per CSA IEC 60601-1; never non-F or DBQ).
  Re-read all stock at checkout. Plus the standing rule: a genuine TDK ICM-42688-P only.
- **`U2` is bought separately.** Its BOM line carries LCSC C6061795, which had no stock; buy the
  XP Power IMB0105S12 from Mouser (209-IMB0105S12) and solder it by hand (see the hand-solder kit
  below). It is not in the CPL.
- `R53` is a 1 % part (Stackpole RMCF0402FT324K, C2479405) and `R54` a 0.1 % part. Design estimate of
  AVDD, worst case: 4.83 to 5.19 V, against the ADS1299 range of 4.75 to 5.25 V. It combines the
  TPS7A49 overall accuracy of ±2.5 % on 1.185 V, the divider tolerance, and the feedback-pin current
  (3 nA typical, 100 nA maximum, flowing out of FB, SBVS121E p. 6), which lowers AVDD by up to
  100 nA x 324 kOhm = 32 mV. Nominal: 1.185 x (1 + 324 / 100) = 5.02 V.
- Constraints also carried in the Comment column: `C48` 25 V minimum; `R54` and `R60` to `R62`
  0.1 %; `R53`, `R55`/`R56` 1 %; oscillator **SX3M2.048M20F30TNN** (SCTF, C2901549, no substitute);
  **`C15` is a POLYMER TANTALUM
  and polarized** (Panasonic POSCAP 6TPE100MAZB, 100 uF / 6.3 V, on the 1210 pads; pad 1 = the `+` silk
  mark = VCAP1). `C64`/`C65`/`C66` are the Murata 22 uF 25 V 0805 part
  (GRM21BR61E226ME44L, C86816): accept no substitute for it. `C62` is X7R (C100082).
- `Y1` is the SCTF SX3M2.048M20F30TNN, a 2.048 MHz CMOS oscillator in a 3.2 x 2.5 mm package with
  pins 1 tri-state, 2 GND, 3 output, 4 VDD, supply 1.62 to 3.63 V and an output high level of at least
  0.9 x VDD (data sheet, revision 05/12/2026). The footprint keeps the name
  `ASEM1-2.048MHZ_3.2x2.5mm`; its pads and pin order fit this part.
- `U11` TPS259631 eFuse (HSOIC-8 PowerPAD, pin-1 dot bottom-right at board rotation 180), design
  values from the SLVSET8A equations: OVLO 5.73 V, UVLO 4.17 V, I_LIM 0.46 A, dV/dt 4.2 mV/us. Its
  exposed pad carries 6 thermal vias to the GND_HOST plane; it is SMD-attributed and in the CPL.
- **Parts JLC places**: every SMD designator in the BOM, 137 of the 144. The other 7 are the
  hand-solder kit.
- **Hand-solder kit (THT, not in the SMT job)**: `J1` (1x15 header), `J2` (2x08 electrode header,
  **right-angle**, mating pins overhang the bottom board edge by design), `J3`/`J4` (JST ZH
  B2B-ZR-3.4, the 3.4 mm solder-tail version for the 1.6 mm board), `J5` (JST PH B2B-PH-K-S, 2-pin
  power input along the left edge, pin 1 (5 V) the upper pin toward `H1`), `JP2` (1x02 header +
  shunt), `U2` (XP Power IMB0105S12, SIP-7, bought from Mouser; body 22.0 x 7.5 mm, 12.5 mm overall
  height including its 0.5 mm end feet, data sheet p. 4; seat it flat on its feet).
- **`JP2` shunt: leave it off, or parked on one pin.** `JP2` joins `BIASOUT` to `BIASIN`, a
  multiplexer input of the ADS1299; it is not in the bias loop, which `R17`/`C20` and the electrodes
  close. The shunt only serves the `BIASIN` options of SBAS499C sections 9.3.2.4.1 and 9.3.2.4.2
  (routing the bias signal to an electrode, or measuring it), which the reference firmware never uses
  (`BIAS_MEAS` stays 0), so its position has no effect on normal acquisition or on any bring-up step.
  `BIASIN` may float when unused (SBAS499C p. 61). Fit it only for a firmware that uses those options.
- **`JP3` is a solder jumper (copper only) and stays OPEN.** Nothing to assemble.
- **Not assembled on purpose**, and absent from both the BOM and the CPL: `C45` (unfitted), `TP4` (bare
  BIASREF test pad beside `U1`, board x 117.8, y 84.2), `H1` to `H4` (holes), `FID1` to `FID3`, the
  four unfitted 0402 tuning footprints `C71` to `C74`, and the unfitted 1206 footprint `R66`. The
  unfitted pads get NO solder paste: the paste layer has 442 openings and none of them is on `C45`,
  `C71` to `C74` or `R66`. If the preview offers to place them, decline.
  - `C71` (BIASOUT to BIASINV, beside `R17` and `C20`): fit 1 nF to 3.3 nF C0G if the bias loop rings.
  - `C72`, `C73` (SRB1 / SRB2 to AVSS, beside `R19` / `R20`): fit 470 pF C0G only if SRB1 or SRB2 is
    used as a reference input.
  - `C74` (CLK_2M048 to DGND, beside `U1` pin 37): fit 2.2 pF to 22 pF C0G, smallest value
    first, only if the clock rings. It sits behind `R50` (330 Ω), not on the oscillator pin; re-check the
    clock levels after fitting (bring-up plan, Step 3).
  - `R66` (V_ISO_IN to AVSS, under `C48`): a dummy load for `U2`, which needs at least 10 % load
    (8.4 mA) for regulation and may run in burst mode at 12 to 28 kHz at light load (data sheet
    p. 2). Fit 2.4 kOhm, 0.25 W (5 mA and 60 mW at 12 V, calculated) only if bring-up Step 0c
    shows `V_ISO_IN` out of regulation at light load.

  When and how to fit each one is in [`../docs/10_bringup_plan.md`](../docs/10_bringup_plan.md)
  (Steps 3, 8 and 8B; `R66` in Step 0c, *Isolated converter: start-up and light-load regulation*).
- `U3`/`U4`/`U11` have thermal-via PowerPAD footprints; they are SMD and in the CPL.
- **Rotation and polarity review at the JLCPCB order preview**, against the board render: `C15`
  (tantalum `+` at pad 1, toward `U1`), `D1` to `D5` (SOT-563, pin 1: `D1` to `D4` sit at 180 degrees,
  `D5` at 270 degrees next to `J3`/`J4`; check pin 1 of all five), `D6` (SOD-123, cathode band toward
  `U11`, anode toward `J5`), `D7` (POWER LED, LED_0603: pad 1 = cathode = the lower pad, toward `U6`),
  `D8` (STATUS LED, pad 1 = cathode), pin 1 of `U1`, `U3` to `U11`, and `Y1`. JLCPCB's library models use their
  own zero orientation, so the placement file carries corrections for them: `C15` +180, `Y1` -90,
  `U3`/`U4` -90, `U5` -90, `U9` +180, `U10` +180, `U11` -90 (degrees, counter-clockwise positive),
  read in the JLCPCB preview; with them, every placed polarized part showed its mark on pad 1.
  `U6`/`U7` carry -90 as well, visually confirmed in the JLCPCB 3D placement preview on 2026-12-21
  (molded pin-1 dot aligned with pad 1). Correct the placement file rather than JLCPCB's editor,
  so a re-upload keeps the fix.
- **CPL frame**: coordinates are in the Gerber frame (Y negative). If the preview shows a vertical
  mirror, use JLCPCB's align tool; do not hand-edit the CSV.
- **`J1` pin names are on the bottom silkscreen** (vertical, mirrored to read from the back, centred on
  their pins). Keep the bottom silk layer in the order. The name printed at pin 1 is `3V3`, but with
  `JP3` open (the default) that pin is not connected.

## Safety-critical notes

- **Isolation rating:** 2 MOPP at 250 Vrms by component ratings (IMB0105S12: 4 kVAC for 60 s,
  reinforced, 2 x MOPP at 300 Vrms, 20 pF, data sheet p. 2; ISO6761FQDWRQ1 / ISO6762FQDWRQ1:
  5,000 Vrms UL 1577, reinforced VDE 0884-17, 2 MOPP at 250 Vrms per CSA IEC 60601-1, SLLSFK2C),
  component-limited, not certified, no IEC 60601 claim.
- **Mounting hardware:** `H1` to `H4` are unplated and carry NO net, but unplated holes alone do NOT
  make metal hardware safe. With metal hardware linking a host-side hole (`H1`/`H2`) and a patient-side
  hole (`H3`/`H4`), only about 1 mm of creepage would remain across the barrier. **Use nylon screws,
  nylon standoffs and nylon washers at least at the patient-side holes `H3`/`H4`**, and never join a
  host-side hole to a patient-side hole through metal (screw, standoff, chassis or bracket).
- The 8 mm barrier band (board y 60 to 68 mm) must remain copper-free on every layer in any rework.
- **`J5` is JST PH (2.0 mm pitch)** so the patient JST ZH plugs (1.5 mm pitch) of `J3`/`J4` cannot
  mate with it. Before ordering, check with a real ZHR-2 plug that it cannot partly seat on a PH
  header. `J5` runs along the left edge: pin 1 (5 V) is the upper pin, toward `H1`, and pin 2 (GND)
  the lower one; the silkscreen reads `5V` above the connector and `GND` below it. Check the wiring
  of the supply plug against that before the first power-up. Only connect a 5 V source to `J5`: the eFuse locks out above about 5.6 to 5.8 V at DC, but
  hot-plugging a 12 V adapter can ring above the 21 V absolute maximum of the eFuse input (estimate of
  the overshoot; the 21 V is the data-sheet figure).
- **`J1` (host) and `J2` (patient) are both 2.54 mm headers.** Never plug the electrode housing onto
  `J1`.
- **`J1` pin 1 and `JP3`:** `JP3` is OPEN by default, so `J1` pin 1 is not connected and the host
  shares ground and signals only. Never connect a host 3V3 output to `J1` pin 1. Bridging `JP3` makes
  `J1` pin 1 a 3.3 V OUTPUT for a host that has no supply of its own, limited to **50 mA**. That is a
  conservative design limit, not a part limit. `U9` (TLV70233, SOT-23-5) is rated 300 mA (SLVSAG6D
  p. 4) and already supplies about 21 mA on the board (host sides of `U6` and `U7`, 10.3 mA and 9.6 mA
  maximum at 3.3 V, SLLSFK2C section 6.12; the IMU, 0.88 mA typical; the `R65` pull-up, 0.33 mA). Heat
  binds first: at 5.5 V in (the TLV702 maximum recommended input) and 40 degrees C ambient
  (assumption), R_thetaJA = 249.2 degrees C/W (p. 4) allows (125 - 40) / 249.2 / (5.5 - 3.3) = 155 mA in
  total. With 50 mA at `J1` the total is about 71 mA and the junction stays near 80 degrees C
  (estimate).

## Gates before ordering

1. Electrode positions confirmed on a real face for the chosen montage.
2. All three checks clean on the exact files being uploaded, run from `hardware/kicad/` with the
   Python that ships with KiCad 10 (it provides `pcbnew`):
   - `verify_board.py --gate`: expect `107 passed, 0 failed`. It runs strict DRC with schematic
     parity and ERC (0 errors, 0 unconnected); the 73 silkscreen-only warnings (47 silk overlap,
     18 text height, 8 silk edge clearance) are the accepted baseline.
   - `verify_gerber_barrier.py`: expect `BARRIER ON THE PLOTS: CLEAN`.
   - `check_tvs_inline.py CONVEY.kicad_pcb`: expect `RESULT: PASS (19 of 19 lines in line ...)`, every
     patient line passes through its TVS pad before its series resistor.
3. LCSC numbers and stock re-verified in the JLCPCB preview (`U6` `C5216367` and `U7` `C5216383` stocked Extended parts; no substitute for `C64`/`C65`/`C66`), and the IMB0105S12 for `U2` on hand.
4. The quote tool accepts Standard assembly (black mask + ENIG), with rails on the left and right
   edges if it requires them (see "Edge rails" above); otherwise use the fallback above.
5. ZHR-2 plug test on a PH header done: it must not seat, even partly.
6. `C64`/`C65` in the preview are the Murata GRM21BR61E226ME44L (C86816), with no substitute. Each
   has to keep at least the 2.2 uF minimum input capacitance of the TPS7A49 (SBVS121E section 9.1.3)
   at the `U2` output voltage. The IMB0105S12 is unregulated and its data sheet gives no load curve:
   its limits (initial set accuracy ±3 %, load regulation ±10 % from 10 % to full load, line
   regulation ±1.5 %, p. 2) put the 12 V output at about 10.3 to 13.7 V above 10 % load
   (calculated, the three limits added). Murata's typical curve gives 3.8 uF at 12.4 V and 3.1 uF at
   15 V; a 10 uF 25 V 0805 part keeps about 1.8 uF at 12.6 V (see `SOURCING_NOTES.md`).
7. Pin 1 of `D1` to `D5` checked in the assembly preview (see the rotation review above).
8. Non-conductive nylon mounting hardware on hand for `H1` to `H4` (nylon M3 standoffs/screws/washers for open bench mounting, or PA66 nylon M2.5 pan-head screws and optional 0.80 mm nylon washers matching enclosure inserts; never metal across the barrier).
9. Host firmware: use the reference firmware in [`firmware/`](../../firmware/README.md) or one that
   follows the same rules (power-up wait, clock and lead-off limits, bias cutoff). It reports
   `CONVEY-ACQ-3.0.0-M8` by default (`CONVEY-ACQ-3.0.0-B8` for `-DCONVEY_BIPOLAR_FIXTURE`); it passed
   host simulation but has not run on hardware yet.
