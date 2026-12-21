# CONVEY - Fabrication and Assembly Guide (JLCPCB)

Source of truth: [CONVEY.kicad_pcb](../kicad/CONVEY.kicad_pcb) (Rev 53, 100 % routed, not yet fabricated). Re-run the three checks below on the exact upload files after any change.

## Upload files (`hardware/fab/`)

| File | Purpose |
|---|---|
| `CONVEY_gerbers.zip` | PCB upload: 14 files (4 copper, 2 mask, 2 paste, 2 silk, edge cuts, PTH/NPTH drills, job file; identical to `gerbers/`) |
| `CONVEY_bom_jlcpcb.csv` | Assembly BOM: 51 lines, 144 designators (49 LCSC numbers; `J2` and `JP2` are generic headers) |
| `CONVEY_cpl_jlcpcb_top.csv` | Top-side pick-and-place, Gerber frame, 137 SMD rows |
| [SOURCING_NOTES.md](SOURCING_NOTES.md) | Part provenance, DC-bias notes, and separate THT sourcing |

## JLCPCB order settings

| Setting | Value |
|---|---|
| Layers / size | 4 layers, **64 x 64 mm**, 1.6 mm FR-4 (stackup `JLC04161H-7628` or default; 1 oz outer / 0.5 oz inner) |
| Mask / finish | **Black solder mask**, white silkscreen (keep bottom silk for `J1` pin names), **ENIG** finish |
| Assembly | **Standard PCB Assembly**, top side only (137 SMD parts; 3 fiducials `FID1` to `FID3` on board) |
| Edge rails | Confirm in quote tool; if required, place on **left/right (or top) only**. **Never bottom edge** (`J2` overhangs) |
| Vias / holes | 174 tented vias, 231 PTH + 4 NPTH (3.2 mm `H1` to `H4`), no via-in-pad, no impedance control |
| Fallback (if needed) | Economic assembly with black mask + lead-free HASL if Standard assembly is unavailable |

## Hand-solder THT parts (7 parts, not in CPL)

| Ref | Part | Notes |
|---|---|---|
| `U2` | XP Power **IMB0105S12** (SIP-7) | Bought separately (e.g., Mouser `209-IMB0105S12` / DigiKey `1470-IMB0105S12-ND`); seat flat on end feet |
| `J1` | 1x15 2.54 mm vertical pin header | Host SPI + control (`C54102`) |
| `J2` | 2x08 2.54 mm **right-angle** header | Electrodes; mating pins overhang bottom board edge by design |
| `J3`, `J4` | JST **B2B-ZR-3.4(LF)(SN)** (ZH 1.5 mm, 3.4 mm tail) | `C163033`; do **not** use SMT `B2B-ZR-SM4-TF` |
| `J5` | JST **B2B-PH-K-S(LF)(SN)** (PH 2.0 mm) | `C131337`; pin 1 (`5V`) is upper pin toward `H1` |
| `JP2` | 1x02 2.54 mm header + shunt | Leave shunt off or parked for normal acquisition |

## Unfitted parts (DNP, absent from BOM/CPL, zero solder paste)

Decline if the assembly preview offers to fit any of these:
- `C45` (`BIASREF` external cap), `C71` (bias-loop compensation, 1 to 3.3 nF C0G), `C72`/`C73` (`SRB1`/`SRB2` 470 pF C0G), `C74` (clock edge 2.2 to 22 pF C0G), `R66` (`U2` light-load 2.4 kOhm 1206 dummy load).
- Also not in BOM: `JP3` (open solder jumper), `TP4` (test pad), `H1` to `H4` (NPTH holes), `FID1` to `FID3`.

## Assembly preview checks (mandatory before checkout)

1. **No-substitute critical parts:**
   - `U6` **ISO6761FQDWRQ1** (`C5216367`) & `U7` **ISO6762FQDWRQ1** (`C5216383`): stocked Extended parts; **DW-16 + F suffix mandatory**.
   - `C64`/`C65`/`C66` Murata **GRM21BR61E226ME44L** (`C86816`, 22 uF 25 V 0805): **no substitute** (must keep >= 2.2 uF at 12.4 V DC bias).
   - `D1` to `D5` **TPD4E1B06DRLR** (`C1972953`, SOT-563 DRL only); `U5` **SN74HC4040PWR** (`C2682105`, TSSOP-16 only); `C15` Panasonic POSCAP **6TPE100MAZB** (`C79109`); `U8` genuine TDK **ICM-42688-P** (`C1850418`); `Y1` **SX3M2.048M20F30TNN** (`C2901549`).
2. **Polarized part rotation check** (CPL carries pre-applied JLCPCB offsets: `C15` +180, `Y1`/`U3`/`U4`/`U5`/`U6`/`U7`/`U11` -90, `U9`/`U10` +180; `U6`/`U7` pin-1 dots confirmed in JLCPCB 3D preview on 2026-12-21): inspect `C15` (`+` toward `U1`), `D1` to `D5` pin 1, `D6` (cathode toward `U11`), `D7`/`D8` (pad 1 = cathode), `U1` to `U11`, and `Y1`.
3. **CPL alignment:** Coordinates are in the Gerber frame (Y negative); use JLCPCB's align tool if mirrored rather than hand-editing the CSV.

## Pre-order safety & verification gates

1. Run from `hardware/kicad/` with KiCad's Python:
   - `verify_board.py --gate` -> `107 passed, 0 failed` (`0` DRC errors, `0` parity items, `0` ERC violations).
   - `verify_gerber_barrier.py` -> `BARRIER ON THE PLOTS: CLEAN`.
   - `check_tvs_inline.py CONVEY.kicad_pcb` -> `RESULT: PASS (19 of 19 lines ...)`.
2. Confirm a genuine JST `ZHR-2` patient plug cannot seat on `J5` (`B2B-PH-K-S`).
3. Keep **non-conductive nylon hardware** ready for `H1` to `H4` (nylon M3 standoffs/screws/washers for open bench, or PA66 nylon M2.5 pan-head screws + optional 0.80 mm washers for enclosure inserts; never metal across the barrier).
4. Never plug the electrode header (`J2`) onto the host header (`J1`), never feed 3.3 V into `J1.1` (keep `JP3` open), and connect only a 5 V power bank to `J5`.
5. Follow [10_bringup_plan.md](../docs/10_bringup_plan.md) Step 0 to 10 on isolated fixtures first.
