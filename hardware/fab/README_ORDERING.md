# CONVEY - Fabrication and assembly package

Target: **JLCPCB standard 4-layer process + economic SMT assembly (top side)**.
Source of truth: `hardware/kicad/CONVEY.kicad_pcb`, 100 % routed, DRC 0 errors, 56/56 project
checks, isolation barrier verified CLEAN on these exact Gerbers (`hardware/kicad/verify_gerber_barrier.py`).
Re-run both verifiers after ANY board change.

## Files

| file | purpose |
|---|---|
| `CONVEY_gerbers.zip` | upload as the PCB order (11 layers + PTH/NPTH drills + job file) |
| `gerbers/` | the same files unzipped, for the verifier and for viewing |
| `CONVEY_bom_jlcpcb.csv` | SMT assembly BOM (Designator / Comment / Footprint / LCSC Part #), 50 lines, 140 designators |
| `CONVEY_cpl_jlcpcb_top.csv` | SMT pick-and-place, top side, Gerber coordinate frame, 133 rows |
| `SOURCING_NOTES.md` | LCSC part-number provenance and the external-source lines |

## PCB order parameters

- **4 layers**, **64 x 64 mm** (hole pattern 54 x 54, M3), **PCB color: black** (the stackup carries a black
  mask so renders match), FR-4, **1.6 mm**, 1 oz outer / 0.5 oz inner (stock stackup).
- Minimum trace/space used: **0.127 mm (5 mil)**; minimum via **0.6 / 0.3 mm**; 282 PTH, 0 NPTH. Standard
  process, no extras. Track-width convention enforced by `verify_board.py`: power 0.45 mm target (0.60 on the
  input chain, necks >= 0.25 at fine-pitch pads), ground stubs / electrode / analog 0.20, digital 0.15, ADS1299
  input fan-out 0.127; width steps only at pads and vias.
- No controlled impedance. Surface finish **ENIG recommended** (TQFP-64 at 0.5 mm pitch + LGA-14); HASL acceptable.
- Silkscreen is functional (pin names, polarity marks): keep default white.

## Assembly notes

- `LCSC Part #` is filled for every line that JLCPCB stocks; the **6 external-source lines** are flagged
  `[EXTERNAL: ...]` in the Comment column and left blank on purpose: 5.11 kOhm 0.1 % 0805 (x19),
  560 pF C0G 0402 (x16), TPD4E1B06**DRLR** (x5; the DCKR in stock is a different package and pinout),
  SN74HC4040**PWR** (TSSOP), ISO7761**FDWR** (not stocked), ASEM1-2.048MHZ-**LR**-T (not -ER-T). Plus the
  standing rule: a genuine TDK ICM-42688-P only.
- Constraints also carried in the Comment column: `C48` >= 25 V; `R53`-`R56` 1 %; `R60`-`R63` 1 %;
  `C64`/`C65` X7R 25 V; **`C15` is a POLYMER TANTALUM and polarized** (Panasonic POSCAP 6TPE100MAZB,
  100 uF / 6.3 V, on the 1210 pads; pad 1 = the `+` silk mark = VCAP1).
- `U11` TPS259631 eFuse (HSOIC-8 PowerPAD, pin-1 dot bottom-right at board rotation 180): OVLO 5.73 V,
  UVLO 4.17 V, I_LIM 0.46 A, dV/dt 4.2 mV/us. Its exposed pad carries 6 thermal vias to the GND_HOST plane;
  it is SMD-attributed and in the CPL.
- **DNP**: `C45` is design-DNP, excluded from BOM and CPL on purpose. **`TP4`** is a bare test pad, nothing to
  assemble.
- **Hand-solder kit (THT, not in the SMT job)**: `J1` (1x15 header), `J2` (2x08 electrode header,
  **right-angle**, mating pins overhang the bottom board edge by design), `J3`/`J4`/`J5` (JST ZH B2B-ZR),
  `JP2` (1x02 jumper), `U2` (REM1-0512S SIP-7).
- `U3`/`U4`/`U11` have thermal-via PowerPAD footprints; they are SMD and in the CPL.
- No fiducials on the board; JLCPCB's standard SMT flow handles this with panel fiducials. If their review
  objects, ask them to proceed with hole-based registration.
- **Rotation and polarity review at the JLCPCB order preview**: `C15` (tantalum `+` at pad 1, toward `U1`),
  `D1`-`D5` (SOT-563), `D6` (SOD-123, cathode band toward `U11`, anode toward `J5`), `D7`/`D8` (LED_0603: pad 1 =
  cathode; for `D7` the cathode is the lower pad, toward `U6`), `U1`/`U3`-`U5`/`U7`-`U11` pin 1, `Y1`. JLCPCB
  applies its own rotation offsets; fix in their editor, never in the files.
- **CPL frame**: coordinates are in the Gerber frame (Y negative). If the preview shows a vertical mirror, use
  JLCPCB's align tool; do not hand-edit the CSV.
- **`J1` pin names are on the bottom silkscreen** (vertical, mirrored to read from the back, centred on their
  pins); the top-side pocket under `J1` carries no silk. Keep the bottom silk layer in the order.

## Safety-critical mechanical notes

- **`H1`-`H4` mounting pads carry NO net BY DESIGN.** Use non-conductive standoffs; never bond an `H1`/`H2`
  screw to an `H3`/`H4` screw. A shared metal chassis would bridge the reinforced patient-isolation barrier.
- The 8 mm barrier band (board y 60-68 mm) must remain copper-free in any rework.

## Gates before ordering

1. Electrode positions confirmed on the intended subject for the chosen montage.
2. LCSC part numbers re-verified for stock in the JLCPCB preview (rules above).
3. `verify_board.py --drc` AND `verify_gerber_barrier.py` both clean on the exact files being uploaded.
