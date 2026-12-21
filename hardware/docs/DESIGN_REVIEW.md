# CONVEY - Adversarial design review

This document summarises the design review of the board in this repository (hardware Rev 53) and
what it found. The standing rule is "assume everything is wrong until proven right". Nothing is
accepted from a summary: every verdict traces to a machine check on the board, schematic, netlist,
BOM, placement file or Gerbers in this repository, or to a data-sheet figure read from the data sheet
itself. The board has not been fabricated, so nothing here is a measurement: figures are data-sheet
values, design values or estimates.

## Method

- Netlist parsed from `CONVEY.net` (S-expression parse) and compared pin by pin against data-sheet figures.
- Board parsed from `CONVEY.kicad_pcb` with KiCad's Python; planes checked by their fill geometry, not by fill presence.
- Gerbers and drill files parsed by `verify_gerber_barrier.py`; drills counted against the board's pad and via totals.
- BOM and pick-and-place compared designator by designator against the netlist and the board.
- The three verification commands below run on the files exactly as they are in this repository.

## The checks the design ships with

From `hardware/kicad/`, with KiCad's Python:

| Command | What it checks | Expected |
|---|---|---|
| `verify_board.py --gate` | 107 checks: title-block revision; footprint, component, net and pad counts; pad-by-pad net parity with the netlist; unfitted parts on the board, in the netlist, absent from the BOM and placement file, without paste; BOM and placement file against the netlist; outline; the 8 mm barrier band on all layers and the parts that straddle it; footprint and 3D-model resolution; design rules, net classes and DRC severities; track-width convention; no track on either inner layer; strict KiCad DRC with schematic parity; ERC; by geometry: no zone fill in the band, each of the four planes in one piece, no copper within 4 mm of a mounting hole, every keepout free of copper | `107 passed, 0 failed`; DRC 0 errors, 0 unconnected; ERC 0; 73 silkscreen-only warnings (47 silk overlap, 18 text height, 8 silk edge clearance) as the accepted baseline |
| `verify_gerber_barrier.py` | the actual Gerber and Excellon files in `hardware/fab/gerbers/`: no copper, pour or hole (hole edge, not only centre) in the band on any layer; a control band must contain copper or the check fails as blind; the fab zip holds the same files | `BARRIER ON THE PLOTS: CLEAN` |
| `check_tvs_inline.py CONVEY.kicad_pcb` | the copper path of each of the 19 patient lines from connector pin to series resistor passes through its TVS pad; each TVS ground pin reaches an AVSS plane via within 1.0 mm of copper | `RESULT: PASS (19 of 19 lines in line ...)` |

The barrier band and the four mounting-hole keepouts are checked by geometry in the gate and on the
plots, independently of the KiCad rule areas themselves.

## What is verified, and how

| Area | Result | Evidence |
|---|---|---|
| U1 ADS1299 pinout, all 64 pins | 64/64 correct | SBAS499C pin figure and Pin Functions table: every net, NC pins open, RESERVED pin open, RESV1 to DGND, VREFN to AVSS, DAISY_IN to DGND, GPIO1-4 pulled down through 10 k (the datasheet rule), CLKSEL two-state through >= 10 k, VREFP >= 10 uF. The pin table asks 1 uF at AVDD (C4, C5, C7, with C5 at the charge-pump pin 59), at AVDD1 (pin 54: C9 is 10 uF, more than asked) and at DVDD (C12), each beside 100 nF capacitors |
| Barrier invariant | PASS | no net has pads, tracks or vias on both sides of the band (pcbnew, all 100 nets); only U2/U6/U7 straddle the band, internally; pads across the band 8.000 mm apart at U6/U7 and 8.652 mm at U2. The gate re-checks the straddlers, the pad gap and the supply and ground nets of each side |
| U6 ISO6761FQDWRQ1 / U7 ISO6762FQDWRQ1 | pin-exact | SLLSFK2C Rev C pin figures (pin-for-pin drop-in for baseline ISO7761F/ISO7762F): channel counts (5 forward + 1 reverse / 4 forward + 2 reverse), directions, unused inputs tied on the host side, unused outputs open; F-variant default-low holds the ADC in reset/power-down when the host is dark (1.05 to 2.25 V power-up ramp checked at bring-up Step 1) |
| U5 SN74HC4040 divide-by-64 tap | correct | SCLS160E figure: pin 2 = Q_F = /64 = 32.000 kHz, inside the IMU CLKIN window 31-50 kHz; CLR tied low |
| Y1 gating by U10 | correct | Y1 is the SCTF SX3M2.048M20F30TNN (2.048 MHz CMOS oscillator, 1.62 to 3.63 V). Its data sheet (p. 1, and the test-circuit note on p. 7): tri-state pin 1 at 0.7 x VDD or more, or open, enables the output; 0.3 x VDD or less disables it. The open-drain TPS3808 RESET output with R51 100 k to DVDD drives pin 1 to about 0 V or the full rail, past both thresholds; R64 100 k to DGND holds the clock net low while the output is disabled (the data sheet does not state the level of a disabled output), so the clock inputs never float. Output high at least 0.9 x VDD at 15 pF against the ADS1299's 0.8 x DVDD on the same rail: about 0.33 V of margin at 3.29 V (calculated). U10 is a TPS3808G30 in netlist, BOM and sourcing notes; its delay with C54 = 100 pF is 1.25 ms typical (SBVS050M) |
| Clock contention | limited | R50 330 ohm sits between Y1 and the clock net, about 2 mm from the oscillator output: if the ADS1299's own clock output were enabled against Y1, the current stays near 10 mA (3.3 V / 330 ohm). The reference firmware refuses that register setting |
| U3/U4 TPS7A4901 | correct | SBVS121E: DNC open, NC open, EN to IN, NR/SS capacitors at pin 6, 10 nF feed-forward capacitors (C69, C70, section 9.1.4), 22 uF 25 V input capacitors at the IN pins (C64, C65; about 3.8 uF left at 12.4 V of DC bias on the maker's typical curve, against the 2.2 uF minimum), output capacitors >= 2.2 uF (C6, C11, 10 uF, about 2 mm from the OUT pins), C11 returned to AVSS at U4, exposed pad to plane. Dividers 324 k (1 %)/100 k (0.1 %) = 5.02 V and 178 k/100 k = 3.29 V (V_FB 1.185 V) |
| U8 ICM-42688-P | correct | RESV pins handled per datasheet (RESV-7 to GND mandatory), VDD/VDDIO, CLKIN through R52 + C51, separate MISO line to J1 (the ADS1299 DOUT reaches J1 through a push-pull ISO6762FQDWRQ1 output with no enable, so that line is always driven and the IMU's SDO cannot share it); R65 10 k pulls nCS_IMU up to the host 3.3 V, so the IMU stays deselected while the host pin is an input |
| Input chain | correct | J5 (JST PH) to D6 (reverse-polarity diode, anode at the connector) to the TPS259631 eFuse to V_IN_F; UVLO/OVLO divider R60/R61/R62 0.1 %. POWER LED D7 (red, R58 1.5 k from V_IN_F) about 1.5 to 2.1 mA (estimate: V_IN_F 4.6 to 5.0 V, forward voltage 1.8 to 2.4 V as listed for LCSC C2286); STATUS LED D8 (blue, R59 330 from DVDD 3.29 V) about 0.6 mA (estimate with the 3.1 V forward voltage listed for LCSC C2288; more if the forward voltage is lower at this small current) |
| Host link J1 | correct | pin map identical to the reference firmware (15/15); J1 pin 1 reaches V3V3_HOST only through solder jumper JP3, open by default, so the host shares ground and signals only |
| Electrode front end | textbook-regular | 16 inputs plus BIAS, SRB1, SRB2: connector, then TVS (D1-D4; D5 for BIAS/SRB1/SRB2 next to J3/J4), then 5.11 k 0.1 %; 4.7 n differential (C21-C28) + 470 p common-mode (C29-C44, 10:1 ratio) to U1, channel order verified pin by pin; every TVS ground pin has an AVSS plane via within 0.65 mm (D1-D4) or 0.87 mm (D5) of copper |
| Isolated-line pulls | deliberate and sound | 10 k to DGND on all isolated control lines; matches the isolator default-low; the DOUT pull keeps U7's input defined when U1 tri-states |
| BOM | value + footprint match for every designator vs netlist | 51 lines, 144 designators; the unfitted parts (C45, C71-C74, R66) absent |
| Pick-and-place | 0 mismatches | 137 rows = the BOM minus the seven hand-solder THT parts; positions in the Gerber frame |
| Drills | exact | 57 PTH pads + 174 vias = 231 PTH drill hits; NPTH 4 (H1-H4) |
| Planes | one piece each | In1 (GND_HOST, AVSS) and In2 (V3V3_HOST, DGND) carry no track; each of the four planes fills as one piece |
| Zones to pads | thermal relief, except solid on the thermal-via pads under U3, U4 and U11 | hand-solderable THT; solid connection where the vias carry heat |
| Vias | tented, none in a pad | 157 of 0.6/0.3 mm, 13 of 0.8/0.4 mm (supply nets), 4 of 0.56/0.3 mm (TVS ground pins of D1-D4); no via hole inside an SMD pad opening; the thermal holes under U3, U4 and U11 are plated holes of those footprints (4, 4 and 6), counted with the 57 component holes |
| Mounting holes | no copper | H1-H4 unplated 3.2 mm, no copper on any layer within 4.0 mm of the hole centre |
| Silkscreen | correct | connector labels map to the correct pins and nets; J1 pin names = nets (back silk); J2 P/N rows and digits; C15 "+" at pad 1 |

## Findings and how the design answers them

**F1. Power-class track widths.** The input from J5 carries the whole board current on the one net
the protection does not cover. The input chain (V_IN, V_IN_D, V_IN_F) runs at 0.45 to 0.60 mm and
every other power net at a 0.45 mm target with short necks of at least 0.25 mm at fine-pitch pads; the
track-width convention is a permanent gate check in `verify_board.py`.

**F2. Isolator supply bypass.** Each isolator supply pin has its own 100 nF next to it: C58 and C60
at U6, C57 and C59 at U7 (about 1.8 to 2.7 mm, pad centre to pad centre), and the DGND pads of C59 and
C60 have a DGND via about 1.3 mm away.

**F3. No overvoltage protection on the 5 V input.** TLV702 absolute maximum VIN is 6.0 V and the input
range of the isolated DC/DC converter U2 is 4.5-5.5 V; a TVS cannot both pass 5.5 V and clamp below 6.0 V. Answer: TPS259631 eFuse
with an adjustable OVLO (5.73 V rising; 5.58-5.83 V worst case from the data-sheet threshold limits
1.17-1.22 V and the 0.1 % divider), UVLO 4.17 V, 0.46 A current limit and inrush control. The
reverse-polarity diode sits in front of it because the TPS2596 has no reverse protection. The
lock-out works at DC; hot-plugging a 9 V or 12 V adapter can ring above the 21 V absolute maximum of the
eFuse input, so only a 5 V source belongs on J5.

**F4. Decoupling distances.** SBAS499C section 11 asks for capacitors as close to the package as
possible. Same-net pad centre to the centre of the U1 pin pad (pcbnew): seven 0402 capacitors at
about 1.46 mm (C1, C2, C3, C5, C8, C16, C19); C10 1.85 mm, C4 1.89 mm, C14 2.16 mm, C7 2.72 mm;
C17 and C18 on VCAP3 3.96 mm and 4.11 mm; C12, the only 1 uF on DVDD, 5.47 mm from pin 50 (C10,
100 nF, sits at pin 48). The 0805 and 1210 parts: C9 4.17 mm, C15 4.38 mm (a straight 0.3 mm
link), C13 4.86 mm. Every 0402 AVSS pad has an AVSS plane via within 0.75 mm. C12 at 5.5 mm and
C17/C18 at about 4 mm are further out than the data sheet's "as close as possible"; they are left as
built. 22 uF sits at each TPS7A49 IN pin, and 22 uF (C66) beside the input pins of the DC/DC converter.
The LDO input capacitors are 22 uF 25 V 0805 because a class-2 ceramic capacitor loses much of its
capacitance under DC bias; the rail is about 12 V (the nominal output of the unregulated IMB0105S12,
with a 3 % set accuracy and up to 10 % load regulation from 10 % to full load, data sheet; below
10 % load the data sheet gives no figure, see the converter section below). The TPS7A49 needs at
least 2.2 uF there. On the makers'
typical curves the fitted 22 uF part keeps about 3.8 uF at 12.4 V, where a 10 uF 25 V 0805 part keeps
about 1.8 uF (figures and their limits in `../fab/SOURCING_NOTES.md`).

**F5. VCAP1 dielectric.** SBAS499C section 11, verbatim: "in systems where the board is subjected to high-
or low-frequency vibration, install a nonferroelectric capacitor, such as a tantalum or class 1 ... When
using internal reference, noise on the VCAP1 node results in performance degradation." A body-worn board
is that system and the design uses the internal reference. Answer: C15 is a Panasonic POSCAP 6TPE100MAZB
polymer tantalum (100 uF / 6.3 V) whose terminals land fully on the 1210 pads (checked against
the Panasonic land-pattern drawing); the symbol is polarized and the `+` silk sits at pad 1 = VCAP1.

**F6. Bias-loop stability.** 1 MOhm in parallel with 1 nF gives a 159 Hz pole (SBAS499C figure 34 uses
1 MOhm with 1.5 nF). The phase margin of the whole loop depends on the electrode and cable impedance and
cannot be settled on paper, so it is the first thing to scope at bring-up (Steps 8 and 8B). C71, an
unfitted 0402 footprint in parallel with C20, takes 1 nF to 3.3 nF C0G if BIASOUT rings.

**F7. Mounting hardware across the barrier.** H1 to H4 are unplated, with a 4.0 mm copper keepout on
all layers. That alone does not make metal hardware safe: metal linking a host-side hole (H1, H2) and a
patient-side hole (H3, H4) would leave only about 1 mm of creepage (estimate). Nylon screws, standoffs
and washers are required at least at H3/H4.

**F8. Power plug in a patient connector.** The bias and SRB electrodes use 2-pin JST ZH headers (J3,
J4); the 5 V input J5 is a 2-pin JST PH header (2.0 mm pitch instead of 1.5 mm), so an electrode plug
is not meant to mate with it. A real ZH plug must still be tried on the PH header before ordering. J1
(host) and J2 (electrodes) are both 2.54 mm headers: the electrode housing must never go onto J1.

**F9. Host supply back-feed.** A host that wires its own 3.3 V output to J1 pin 1 would tie two
regulators together. J1 pin 1 goes through solder jumper JP3, open by default; the reference firmware
leaves pin 1 unconnected.

**F10. Floating clock inputs.** While U10 holds Y1's tri-state pin low, its output is disabled, and
the data sheet does not state what level a disabled output takes; R64 (100 k to DGND) holds the clock
net low either way.

**F11. Patient fault current.** The bias electrode is driven through R18 (5.11 k), which sits inside
the bias loop and stays 5.11 k. A single fault could push about 1 mA DC into the bias electrode (5 V
across R18, estimate). The hardware does not limit this further; the reference firmware switches the
bias amplifier off when a channel sits at the rail, and refuses the uA lead-off currents.

**F12. Protection order on the patient lines.** All 19 patient lines run from the connector pin
through the TVS pad and only then to the series resistor, so a transient reaches the clamp first;
`check_tvs_inline.py` proves it on the board file.

**F13. Plane integrity.** The layers are signal / planes AVSS and GND_HOST / planes DGND and
V3V3_HOST / signal. No track runs on either inner layer: In1 holds the two analog and host grounds
(AVSS, GND_HOST), In2 holds the patient-side digital ground DGND and the host-side supply V3V3_HOST,
and each of the four planes fills as one piece.
Every signal is on the top or bottom layer, so every signal can be probed or patched.

**F14. Vias in pads.** No via hole sits inside an SMD pad opening, so standard tented vias suffice and
no via filling is needed.

## The isolated DC/DC converter U2 and its layout review

U2 is the XP Power IMB0105S12: 1 W, 5 V in, 12 V out, unregulated, SIP-7, pins 1 (+Vin), 2 (-Vin),
6 (-Vout) and 7 (+Vout) in four plated holes, body 22.0 x 7.5 mm and 12.5 mm overall including its
0.5 mm feet. Data-sheet figures (XP Power IMB01 series, 30 April 2026): isolation 4000 VAC for 60 s,
reinforced, 2 x MOPP at 300 Vrms; isolation capacitance 20 pF typical; input 4.5 to 5.5 V; minimum load
10 % for regulation; burst mode at 12 to 28 kHz at light load; maximum capacitive load 220 uF;
emissions EN55011 Class A with the input filter of its application note (47 uF at the input of the
5 V models). The board's own rating stays component-limited: 2 MOPP at 250 Vrms by component ratings
(IMB0105S12: 2 x MOPP at 300 Vrms; ISO6761FQDWRQ1 / ISO6762FQDWRQ1, drop-in replacements for ISO776xF with the same CSA IEC 60601-1 2 MOPP at 250 Vrms rating), not certified, no IEC 60601 claim. No EMC claim is made:
C66 is 22 uF, not the 47 uF of the application note, and the note's surge and EFT filter is not fitted.
U2's pads face each other across the band 8.652 mm apart (calculated: 10.16 mm pin pitch minus the 1.508 mm pads).

Layout around it: J5 runs along the left edge (pin 1, 5 V, is the upper pin toward H1; silk "5V"
above, "GND" below). C66 (22 uF 25 V X5R 0805) sits beside U2 pins 1 and 2, and V_IN_F reaches pin 1
with no via in series. R62, R63 and C48 sit to the right of U2 and C64 to the right of U3; the U3
feedback divider (R53, C69, R54) sits to the left of U2, so the feedback trace does not run under the
converter. The inrush into the 32 uF on V_IN_F (C46 + C66) is about 134 mA at the eFuse's 4.2 mV/us
ramp (calculated).

An independent review of the layout around the converter found no blocking defect. Its findings and
how the board answers them:

- **Minimum load.** The converter needs 10 % load (8.4 mA) to regulate. The isolated side draws about
  24 to 32 mA with the ADS1299 running (estimate, `11_part_selection.md` section 5) and much less while
  it is powered down (estimate). Answer: R66, an unfitted 1206 footprint from
  V_ISO_IN to AVSS under C48 (2.4 k if fitted, no solder paste), and bring-up Step 0c (isolated
  converter: start-up and light-load regulation), which measures
  V_ISO_IN at light load and says when to fit it.
- **Input loop.** C66 sits beside pins 1 and 2, with no via in series on V_IN_F.
- **Mechanical fit.** The 12.5 mm height is checked against the planned enclosure.
- **Records.** The schematic symbol, the design notes and the 3D model describe the IMB0105S12.

Noted and accepted as built:

- The U3 feedback route is 9.1 mm of top-layer copper.
- C64 returns to U3 through the AVSS plane.
- The U11 current-limit (ILM) trace runs about 1.0 mm (centre to centre) from V_IN_F.
- The converter's end feet rest on copper; this is mechanical only (the case is non-conductive
  plastic, data sheet).
- The start-up current, the eFuse charging 32 uF while U2 charges about 54 uF on V_ISO_IN, may come near
  the 0.46 A eFuse limit (calculated, not measured); bring-up Step 0c scopes it.

## Accepted as built

These layout compromises are accepted as built:

- **C72/C73 position.** The unfitted SRB1/SRB2 filter footprints sit next to R19/R20, on branches of
  about 0.95 mm and 1.52 mm, roughly 30 mm of copper from U1 pins 17/18, not at the pins. They are only
  fitted if SRB1 or SRB2 is used as a reference input.
- **BIASOUT beside IN7P.** BIASOUT runs beside the IN7P input track for about 3.8 mm at about 0.2 mm
  edge to edge on the top layer. The coupling has not been quantified on a board; the shorted-input and
  full-path steps of the bring-up plan (Steps 4 and 8) would show it on channel 7.
- **Three U1 decoupling capacitors further out.** C12 (1 uF, DVDD) sits about 5.5 mm from pin 50, and
  C17/C18 (VCAP3) about 4 mm from pin 55 (F4).
- **3.3 V LDO feedback node.** The feedback node of U4 is about 11 mm of top-layer copper without a
  via, and C70 sits about 9 mm of copper from the FB pin (U3's node is about 9 mm, with C69 about 8 mm
  from its FB pin, because the U3 divider sits beside the converter rather than under it).

## Observations (no action required; noted for bring-up and for a follow-on board)

- 0805 capacitors cannot get closer than ~4 mm to a TQFP pin through its fan-out; C9 stays at 4.2 mm (pad centre to pin).
- Silkscreen inside the 8 mm band (the "GND" label at J5, the nameplate) is non-conductive epoxy ink: it neither
  shortens creepage nor counts as copper. The DRC warnings are all on the front silkscreen: overlaps at the J2 pin digits
  and outline, hand-placed labels below the default minimum text height, and the J2 outline at the board edge.
- The 2.048 MHz clock runs about 30 mm of copper over 4 vias from R50 to U1 and U5; fine at 2.048 MHz. C74, an unfitted
  0402 footprint next to U1 pin 37, takes 2.2 pF to 22 pF, smallest value first, if the edge rings.
- JP2 joins BIASOUT to BIASIN, a multiplexer input, for the data sheet's options of routing the bias signal to another
  electrode or measuring it on a channel (SBAS499C sections 9.3.2.4.1 and 9.3.2.4.2). It does not open or close the bias
  loop: R17/C20 and the electrodes close it. The reference firmware never selects BIASIN, so the shunt position has no
  effect on normal acquisition; fit the shunt only to use those options. With it off, BIASIN floats, which the data
  sheet allows for an unused BIASIN (section 10.1.1).

## Open until hardware exists

- Bias-loop stability with real electrodes (F6; C71).
- The noise floor (bring-up Step 4).
- LDO stability with the feed-forward capacitors C69/C70 (they can be removed as an experiment).
- Clock edge quality at U1 (C74) and the SRB input filter if SRB1/SRB2 are used (C72/C73).
- The VCAP1 charge time, which sets the firmware's power-up wait (4 s until a board has been scoped).
- Regulation of the isolated converter U2 at light load, and its start-up against the 0.46 A eFuse limit (bring-up
  Step 0c; R66).
- Power draw, eFuse thresholds and barrier resistance: all in the bring-up plan with expected values.

## Open before ordering

- Whether the 64 x 64 mm board needs edge rails for assembly (confirm in the quote tool; never on the bottom edge, where J2 overhangs).
- A JST ZH plug must not seat, even partly, on the JST PH header J5.
- Electrode positions for the chosen montage on a real face.
- Pin 1 of D1 to D5, and the other polarity marks, in the assembly preview.

## Verdict

**Ready to order once the items under "Open before ordering" are settled.** No electrical defect is
known in schematic, netlist, BOM, pick-and-place or Gerbers, and all three checks pass. What remains
is listed above: the before-ordering items, the hand-soldered converter U2 (bought separately) and
the nylon mounting hardware listed in `hardware/fab/README_ORDERING.md`, and the questions only a built
board can answer.
