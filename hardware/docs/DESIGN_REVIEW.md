# CONVEY - Adversarial design review

Two ground-up review passes were run on the finished design before it was declared fab-ready, with the
standing rule "assume everything is wrong until proven right". Nothing was accepted from a summary: every
verdict traces to a machine check on the live board and netlist files or to a datasheet figure rendered and
read during the review. The first pass found two build-quality defects; the second pass (after further hand
layout work) found four open items. All six were closed in the design that ships in this repository.

## Method

- Netlist re-parsed from `CONVEY.net` (S-expression parse) and compared pin by pin against datasheet figures.
- Board re-parsed from `CONVEY.kicad_pcb`; plane connectivity checked by connectivity, not by fill presence.
- Gerbers parsed by `verify_gerber_barrier.py`; drills counted against the board's pad and via totals.
- BOM and pick-and-place compared designator by designator against the netlist and the board.
- Every gate (`verify_board.py --drc`, ERC, barrier check) re-run after each fix.

## What was verified, and how

| Area | Result | Evidence |
|---|---|---|
| U1 ADS1299 pinout, all 64 pins | 64/64 correct | SBAS499C pin figure and Pin Functions table: every net, NC pins open, RESERVED pin open, RESV1 to DGND, VREFN to AVSS, DAISY_IN to DGND, GPIO1-4 pulled down through 10 k (the datasheet rule), CLKSEL two-state through >= 10 k, VREFP >= 10 uF |
| Barrier invariant (netlist level) | PASS | every net is single-sided by pad position; only U2/U6/U7 straddle the band, internally |
| U6 ISO7761F / U7 ISO7762F | pin-exact | SLLSER1H pin figures: channel counts (5 forward + 1 reverse / 4 forward + 2 reverse), directions, unused inputs tied on the host side, unused outputs open; F-variant default-low holds the ADC in reset/power-down when the host is dark |
| U5 SN74HC4040 divide-by-64 tap | correct | SCLS160E figure: pin 2 = Q_F = /64 = 32.000 kHz, inside the IMU CLKIN window 31-50 kHz; CLR tied low |
| Y1 gating by U10 | correct | ASEM datasheet: enable pin "1 or open = oscillation, 0 = Hi-Z", so the open-drain TPS3808 RESET output works; R51 100 k to DVDD adds a defined high. U10 confirmed TPS3808G30 in netlist, BOM and sourcing notes |
| U3/U4 TPS7A4901 | correct | SBVS121E: DNC open, NC open, EN to IN, NR/SS capacitors fitted, output caps >= 2.2 uF, exposed pad to plane. Dividers 324 k/100 k = 5.02 V and 178 k/100 k = 3.29 V (V_FB 1.185 V) |
| U8 ICM-42688-P | correct | RESV pins handled per datasheet (RESV-7 to GND mandatory), VDD/VDDIO, CLKIN through R52 + C51, separate MISO line to J1 (no bus contention) |
| Input chain | correct | J5 to D6 (reverse-polarity diode, anode at the connector) to the TPS259631 eFuse to V_IN_F; POWER and STATUS LEDs at ~2 mA and ~1.2 mA |
| Electrode front end | textbook-regular | 16 lines: TVS (D1-D4, connector side) to 5.11 k to 10 n differential (C21-C28) + 560 p common-mode (C29-C44, 10:1 ratio) to U1, channel order verified pin by pin; D5 covers BIAS/SRB1/SRB2 |
| Isolated-line pulls | deliberate and sound | 10 k to DGND on all isolated control lines; matches the isolator default-low; the DOUT pull keeps U7's input defined when U1 tri-states |
| BOM | value + footprint match for every designator vs netlist | external-source lines exact; LED and resistor LCSC numbers live-verified |
| Pick-and-place | 0 mismatches | designator set exact (SMD parts only; THT, holes, the DNP part and the test pad excluded); positions match the board in the Gerber frame; rotations 0 mismatches |
| Drills | exact | PTH pads + vias = PTH drill count; NPTH 0 |
| Plane integrity | connected | inner-layer secondary islands each verified stitched by >= 2 same-net vias inside the island |
| Zones to pads | thermal relief everywhere (hand-solderable THT) |
| Silkscreen | correct | connector labels map to the correct pins and nets; J1 pin names = nets; J2 P/N rows and digits |

## Findings and fixes

**F1. V_IN routed at signal width.** The input trace from J5 ran five segments at 0.127 mm while every
downstream power net runs 0.45-0.6 mm. Not a functional failure (~0.2 A load; 5-mil 1-oz copper carries
~0.5 A at +10 C) but below the design's own power-class standard on the one net the protection does not
cover. Fixed: widened to 0.45 mm (0.60 on the input chain); the track-width convention was then made a
permanent gate in `verify_board.py`.

**F2. U7 VCC2 had no local bypass.** The isolated-side supply pin of the ISO7762 had its nearest 100 nF at
~11 mm; a capacitor intended for it had drifted during a re-placement and bypassed nothing. Fixed: C59
relocated so its DVDD pad reaches the pin through 2.1 mm of copper and its DGND pad ties into the ground
web with a plane via placed on machine-verified inner-layer fill (the first via position landed on an
unfilled strip and was caught by the gates as dangling; the leg was redesigned onto verified fill).

**F3. No overvoltage protection on the 5 V input.** TLV702 absolute maximum VIN is 6.0 V and the REM1 input
range is 4.5-5.5 V; a TVS cannot both pass 5.5 V and clamp below 6.0 V. Fixed: TPS259631 eFuse with an
adjustable OVLO (5.73 V rising, 5.50-5.92 V worst case), UVLO 4.17 V, 0.46 A current limit and inrush
control. The reverse-polarity diode stays in front of it because the TPS2596 has no reverse protection.

**F4. Decoupling distances.** SBAS499C section 11 asks for capacitors as close to the package as possible;
the first layout had them at 3-7 mm on a fully routed TQFP fan-out. Fixed by re-placement: right-side
AVDD caps in a column 1.5 mm from the supply pins with each AVSS pad on its own plane via; left-side
AVDD/AVDD1 caps at 1.46 mm; VCAP1 on a straight 0.3 mm link; 1 uF at each TPS7A49 IN pin; 10 uF at the
DC/DC input pin.

**F5. VCAP1 dielectric.** SBAS499C section 11, verbatim: "in systems where the board is subjected to high-
or low-frequency vibration, install a nonferroelectric capacitor, such as a tantalum or class 1 ... When
using internal reference, noise on the VCAP1 node results in performance degradation." A body-worn board
is that system and the design uses the internal reference. Fixed: C15 is a Panasonic POSCAP 6TPE100MAZB
polymer tantalum (100 uF / 6.3 V) whose terminals land fully on the existing 1210 pads (checked against
the Panasonic land-pattern drawing); the symbol is polarized and the `+` silk sits at pad 1 = VCAP1.

**F6. Bias-loop documentation.** The bring-up plan still described an earlier feedback network. Verified
from SBAS499C figure 34 and the loop arithmetic: 1 MOhm in parallel with 1 nF gives a 159 Hz pole, DC gain
~73, unity-gain crossover ~11.6 kHz and ~78 degrees of phase margin before cable and electrode dynamics.
The board's values are the deliberate ones; the plan was corrected.

## Observations (no action required; noted for bring-up and for a follow-on board)

- 0805 capacitors cannot get closer than ~4 mm to a TQFP pin through its fan-out; C9 stays at 4.2 mm.
- The SRB1 reference escape limits one AVDD capacitor to a horizontal orientation; its return is a plane via
  0.7 mm away, electrically the same plane.
- Silkscreen inside the 8 mm band ("5V", "GND", the nameplate) is non-conductive epoxy ink: it neither
  shortens creepage nor counts as copper. The remaining DRC warnings are silkscreen overlaps under the J2
  body (invisible after assembly) and the J2 outline past the board edge (clipped at plot).
- CLK route lengths (Y1 to U1 and U5: 14 mm + 22 mm over 5 vias) are fine at 2.048 MHz.
- BIASIN floats when JP2 is open; it is a MUX input, legal per SBAS499C; the bring-up plan covers it.

## Verdict

**Safe to fabricate.** Zero electrical defects in schematic, netlist, BOM, pick-and-place or Gerbers; every
build-quality finding fixed and re-gated. The remaining gates before ordering are human: electrode
positions for the chosen montage, the rotation and polarity review in the JLCPCB preview, and the six
external-source purchases listed in `hardware/fab/README_ORDERING.md`.
