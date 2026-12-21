# CONVEY Schematic Specification (Rev 53)

> **Design authority:** The KiCad files in [`hardware/kicad/`](../kicad/) are authoritative. Every net and pin is tabulated in [`05_netlist_table.md`](05_netlist_table.md). For system architecture and verification status, see [`TECH_REPORT.md`](../../docs/TECH_REPORT.md) and [`DESIGN_REVIEW.md`](DESIGN_REVIEW.md).

CONVEY is an MCU-agnostic, 8-channel, 24-bit isolated biopotential acquisition board (64 x 64 mm, 4 layers). The signal chain (electrode, TVS, series resistor, RC filter, ADS1299 PGA, bias/reference, clock) is frozen on this board. Putting the host MCU off-board on `J1` lets the host change without altering the analog front end.

The single-sheet schematic ([`CONVEY_schematic.pdf`](CONVEY_schematic.pdf), 711.2 x 482.6 mm) is organized into 11 framed functional blocks matching the sections below.

---

## Block Map (11 Schematic Sections)

| Box | Schematic Block | Domain | Key Parts |
|---|---|---|---|
| 01 | Patient Connectors & TVS Protection | Isolated / Patient | `J2` (2x08), `J3` (BIAS), `J4` (SRB1/2), `D1`-`D5` (`TPD4E1B06-DRL`) |
| 02 | Differential & CM RC Antialiasing | Isolated / Patient | `R1`-`R16` (5.11 k 0.1%), `C21`-`C28` (4.7 nF C0G), `C29`-`C44` (470 pF C0G) |
| 03 | ADS1299 8-Channel 24-Bit ADC | Isolated / Patient | `U1` (`ADS1299IPAG`), `C1`-`C19`, `FB1`, `NB1`, `R22`-`R25` |
| 04 | Bias / RLD Drive & Shared Reference | Isolated / Patient | `R17` (1 M), `C20` (1 nF C0G), `R18`-`R20` (5.11 k), `JP2`, `TP4`, `C45`/`C71`-`C73` (DNP) |
| 05 | Master Clock (2.048 MHz) & Divide-by-64 | Isolated / Digital | `Y1`, `U5` (`SN74HC4040PW`), `U10` (`TPS3808G30`), `R21`, `R50`, `R51`, `R64`, `C74` (DNP) |
| 06 | Galvanic Isolation Barrier (8 mm Keepout) | Straddles Barrier | `U6` (`ISO6761FQDWRQ1`), `U7` (`ISO6762FQDWRQ1`), `R44`-`R49`, `R57`, `C57`-`C60` |
| 07 | Isolated Power Supply (12 V -> 5 V & 3.3 V) | Straddles / Isolated | `U2` (`IMB0105S12`), `U3`/`U4` (`TPS7A4901-DGN`), `R53`-`R56`, `C48`/`C64`/`C65`, `R66` (DNP) |
| 08 | Host Power Input & eFuse Protection | Host | `J5` (JST PH), `D6` (`B5819W`), `U11` (`TPS259631DDAR`), `R60`-`R63`, `C66`-`C68` |
| 09 | Host 3.3 V LDO & Status LEDs | Host / Isolated | `U9` (`TLV70233`), `C46`, `C47`, `D7`/`R58` (POWER), `D8`/`R59` (STATUS) |
| 10 | Host-Side 6-Axis IMU | Host | `U8` (`ICM-42688-P`), `R52` (1 k), `C51` (22 pF C0G), `R65` (10 k), `C61`-`C63` |
| 11 | Host MCU Header | Host | `J1` (1x15 2.54 mm), `JP3` (open solder jumper), `H1`-`H4` (NPTH M3) |

---

## [01]-[02] Analog Front End (16 Inputs + BIAS + SRB1/2)

Every patient line routes strictly in order: **Connector -> TVS pad -> 5.11 kOhm series resistor -> RC filter -> `U1` pin**. Inline TVS ordering across all 19 patient lines is verified on the PCB by [`check_tvs_inline.py`](../kicad/check_tvs_inline.py).

| Refs | Value | Spec / Tolerance | Role |
|---|---|---|---|
| `D1`-`D5` | `TPD4E1B06-DRL` (SOT-563) | V_RWM +/-5.5 V, V_BR 7 V min, V_CLAMP 10.9 V typ @ 1 A, C_L 0.95 pF max, I_LEAK 0.5 nA @ 2.5 V | ESD clamp on all 19 patient lines (16 IN + BIAS + SRB1/2; 1 spare on `D5.6`). DRL pinout differs from DCK. |
| `R1`-`R16`, `R18`-`R20` | 5.11 kOhm | 0.1%, 25 ppm, 0805 thin film | Current limiting and CMRR-matched filter resistance (0805 for surge pulse energy). |
| `C21`-`C28` | 4.7 nF | C0G/NP0, 5%, 50 V, 0603 | Differential RC filter: 3.16 kHz corner (with two 470 pF in series; 3.31 kHz alone, zero-Z source). |
| `C29`-`C44` | 470 pF | C0G/NP0, 5%, 50 V, 0402 | Common-mode RC filter: 66.3 kHz corner (10x smaller than `C_diff` per ADS1299 section 10.2). |

- **DC-coupled throughout:** No series AC-coupling capacitors, avoiding DC-return path bugs. Host software enforces a +/-60% full-scale DC headroom gate ([`08_acquisition_contract.md`](08_acquisition_contract.md)).
- **C0G mandatory in the signal path:** Class-2 ceramics (X5R/X7R) are piezoelectric and convert jaw/head vibration into in-band artifacts.
- **No unused-input tie-offs (`R26`-`R43` do not exist):** All 8 channels and both SRB pins route to connectors.

---

## [03]-[04] ADS1299 Core, Reference, and Bias / RLD

- **Core (`U1`, `ADS1299IPAG` TQFP-64):** Internal 4.5 V reference (`PD_REFBUF = 1`, `VREFN` tied to `AVSS`, `VREFP` decoupled with `C13` 10 uF + `C14` 0.1 uF). Supply decoupling satisfies both ADS1299 section 11 (10 uF + 0.1 uF per rail) and section 6 (1 uF per supply pin). `FB1` (0 Ohm, 0805) feeds `AVDD1_5V`; `NB1` (0 Ohm, 0805) is the single star bond between `AVSS` and `DGND`.
- **Mandatory pin terminations:** `RESV1` (pin 31) and `DAISY_IN` (pin 41) tied directly to `DGND`; `GPIO1`-`GPIO4` (pins 42, 44-46) and `CLKSEL` (pin 52) pulled down via 10 kOhm (`R21`-`R25`) to `DGND`; `NC` (pins 27, 29) and `RESERVED` (pin 64) left open.
- **VCAP network:** `VCAP1` (`C15`) uses a **100 uF / 6.3 V polymer tantalum** (Panasonic `6TPE100MAZB`, pad 1 `+` = `VCAP1`) to eliminate piezoelectric vibration noise on the internal reference node. `VCAP2` (`C16`, 1 uF), `VCAP3` (`C17`/`C18`, 1 uF || 0.1 uF), and `VCAP4` (`C19`, 1 uF) use standard X5R/X7R.
- **Bias / RLD drive:** Closed by `R17` (1 MOhm) || `C20` (1 nF C0G, pole 159.2 Hz, designed for worst-case internal summing resistor 220 kOhm / DC gain 72.7) and routed through `R18` (5.11 kOhm) and `D5.1` to `J3.1`. `JP2` links `BIASOUT` to `BIASIN` only for optional `MUX`/`BIAS_MEAS` modes (leave shunt off for normal acquisition).
- **Shared reference (`SRB1`/`SRB2`):** `J4.1` (`SRB1`) and `J4.2` (`SRB2`) route via `D5.3`/`D5.4` and `R19`/`R20` (5.11 kOhm) to `U1.17`/`U1.18`. Default Rev 53 M8 uses `SRB1` (`MISC1 = 0x20`).
- **Unfitted tuning positions (DNP, no solder paste):** `C45` (100 nF on `BIASREF`, probed via `TP4`), `C71` (parallel bias-loop cap), `C72`/`C73` (470 pF SRB1/SRB2 to `AVSS`), `C74` (2.2-22 pF clock damping), and `R66` (2.4 kOhm 1206 dummy load on `V_ISO_IN`).

---

## [05] Master Clock and Synchronization

One 2.048 MHz CMOS oscillator (`Y1`, `SX3M2.048M20F30TNN`) drives both sensors, eliminating relative clock drift:

- **ADS1299:** `f_CLK = 2.048 MHz` -> `f_MOD = 1.024 MHz` -> `f_DR = 4000 SPS` (`CONFIG1 = 0x92`, sinc3 -3 dB at 1048 Hz).
- **IMU:** `U5` (`SN74HC4040PW`, pin 2 = `Q_F` / `Q5`, divide-by-64, active-high `CLR` pin 11 tied to `DGND`) outputs **32.000 kHz** across `U7` channel E to `U8.9` (`CLKIN`). Residual ADC-to-IMU offset is fixed and calibratable (+/-0.5 ms quantization at 1 kHz ODR, zero long-term drift).
- **Power-up gating (ADS1299 section 11.1):** Supervisor `U10` (`TPS3808G30`, 2.79 V threshold, 1.25 ms delay via `C54` = 100 pF) holds `PWR_GOOD` (pulled up by `R51` = 100 kOhm) low until `DVDD_3V3` stabilizes, keeping `Y1` disabled while `R64` (100 kOhm) holds `CLK_2M048` low. `U10` uses the **G30** (not G33) variant so worst-case LDO/divider lows (3.171 V) stay ~0.24 V above release threshold.
- **Contention guard:** `R50` (330 Ohm) limits fault current to ~10 mA if `CLK_EN` were misprogrammed. `CLKSEL` has no jumper (`JP1` does not exist); `R21` (10 kOhm) and fail-safe-low `U7.14` both hold it low for external clock mode.

---

## [06] Galvanic Isolation Barrier (Binding Layout Rules)

- **Isolators (updated 2026-12-21):** `U6` = **`ISO6761FQDWRQ1`** (5F/1R) and `U7` = **`ISO6762FQDWRQ1`** (4F/2R), AEC-Q100 pin-for-pin drop-in replacements for `ISO7761F-DW` / `ISO7762F-DW` (TI `SLLSFK2C` Rev C: DW-16 package, 5,000 V_RMS UL 1577, reinforced VDE 0884-17, 2 MOPP at 250 V_RMS CSA IEC 60601-1, >8 mm creepage/clearance).
- **Fail-safe low (`F` suffix):** Outputs default LOW on power loss, reinforced by `R44`-`R49` (10 kOhm pull-downs on the isolated side) and `R57` (10 kOhm pull-down on `SPI_DOUT_ISO`). Spare forward inputs `U7.4`/`U7.5` tie to `GND_HOST`.
- **Timing and edge rate:** At 3.3 V (`SLLSFK2C` section 6.18), `t_PD` is 18 ns max and PWD is 7 ns max against the 31.25 us 32 kHz period. Because isolator rise/fall time is <=3.2 ns while `ICM-42688-P` requires `tRiseRTC >= 5 ns`, **`R52` (1 kOhm) + `C51` (22 pF C0G)** sit at `U8.9` to slow the edge to ~48 ns.
- **Barrier rules (zero exceptions):**
  1. **8.000 mm copper-free band** across the full 64 mm board width on all 4 layers (verified on Gerbers by [`verify_gerber_barrier.py`](../kicad/verify_gerber_barrier.py)). No traces, planes, vias, stitching, or Y-capacitors cross it.
  2. **Only `U2`, `U6`, and `U7` straddle the barrier.** `U8` (IMU) stays on the host side.
  3. **`AVSS`/`DGND` never touch `GND_HOST`.**
  4. **Nylon mounting hardware required** on unplated M3 holes `H1`-`H4` (at least `H3`/`H4` on the patient side) so metal screws never bridge the barrier.
  5. **Claim boundary:** Component ratings support 2 MOPP at 250 V_RMS (limited by `U6`/`U7`; `U2` is 2 MOPP at 300 V_RMS). The board is **not certified** to IEC 60601-1 or EMC standards.

---

## [07]-[09] Power Architecture and Input Protection

```text
J5 (5V JST PH) -> D6 (B5819W: A pin 2 -> K pin 1) -> U11 (TPS259631 eFuse)
  -> V_IN_F -> U9 (TLV70233) -> V3V3_HOST (host logic + IMU + U6/U7 side 1)
            -> U2 (IMB0105S12, 5V->12V iso) -> V_ISO_IN (10.3-13.7 V at >=10% load)
                 -> U3 (TPS7A4901, 324k/100k) -> AVDD_5V  (5.024 V)
                 -> U4 (TPS7A4901, 178k/100k) -> DVDD_3V3 (3.294 V)
```

- **Input protection (`D6`, `U11`):** `D6` sits ahead of `U11` because `TPS259631` has no reverse-polarity protection. **Pin order warning:** KiCad's `Device:D_Schottky` puts cathode (`K`) on pin 1 and anode (`A`) on pin 2 (`J5.1 -> D6.2 -> D6.1 -> U11.4`, cathode band facing `U11`). `U11` sets current limit = 0.46 A (`R63` = 2 kOhm), UVLO rising = 4.17 V, OVLO rising = 5.73 V typ / 5.83 V max (`R60`/`R61`/`R62` = 51k / 5.6k / 15k 0.1%), and slew rate = 4.2 mV/us (`C67` = 10 nF). Use a 5 V supply only.
- **Isolated DC-DC (`U2`, `IMB0105S12`):** 12 V output guarantees >=1 V LDO headroom (`V_ISO_IN >= 5.0 + 0.6 + 1.0 = 6.6 V`). Unregulated below 10% load (8.4 mA); `R66` (2.4 kOhm 1206 DNP, 5 mA / 60 mW) is available if bring-up Step 0c sees >14 V or burst mode while `U1` is powered down. Output capacitance (`C48` + `C64` + `C65` = 54 uF nominal, all 25 V rated) stays inside `U2`'s 220 uF limit.
- **Isolated LDOs (`U3`/`U4`, `TPS7A4901-DGN`):** Low noise (15.4 uV_RMS at V_REF; 21.15 uV_RMS at 5 V with 10 nF `NR/SS` `C52`/`C53` and 10 nF feed-forward `C69`/`C70`). Pin 7 (`DNC`) is left strictly unconnected. Exposed thermal pad (pin 9) connects to `AVSS`. `C64`/`C65` are 22 uF / 25 V 0805 so effective capacitance stays above 2.2 uF under 12 V DC bias.
- **Status LEDs:** Red `D7` (`V_IN_F` via `R58` 1.5 kOhm) shows host power; blue `D8` (`DVDD_3V3` via `R59` 330 Ohm) shows isolated logic power.

---

## [10]-[11] Host-Side IMU and MCU Header (`J1`)

- **IMU (`U8`, `ICM-42688-P`):** Placed host-side to keep digital switching noise out of the microvolt analog plane. Decoupled per TDK `DS-000347` Table 11 (`C61` 0.1 uF + `C62` 2.2 uF X7R on `VDD`, `C63` 10 nF on `VDDIO`). `R65` (10 kOhm) pulls `nCS_IMU` up to `V3V3_HOST` at boot.
- **Separate MISO return lines:** `U7` has no output-enable and drives `SPI_MISO` continuously. To prevent bus contention, `U8.1` (`AP_SDO`) routes separately as `SPI_MISO_IMU` on `J1.14` while `SPI_MISO` routes on `J1.5`.
- **Host header `J1` (1x15, 2.54 mm):** `1: J1_3V3 (via open JP3)`, `2: GND_HOST`, `3: SPI_SCLK`, `4: SPI_MOSI`, `5: SPI_MISO`, `6: nCS`, `7: nDRDY`, `8: nRESET`, `9: nPWDN`, `10: START`, `11: CLKSEL_H`, `12: nCS_IMU`, `13: IMU_INT1`, `14: SPI_MISO_IMU`, `15: GND_HOST`. Keep `JP3` open whenever the host supplies its own 3.3 V.

---

## Hardware vs Firmware Configuration

Almost all acquisition settings are register writes (`CHnSET`, `CONFIG1`-`CONFIG4`, `LOFF`, `BIAS_SENSP/N`, `MISC1`). There are no gain jumpers, no `JP1` CLKSEL jumper, no `J6` mode header, and no `R26`-`R43` unused-input ties. Only `JP2` (optional `BIASOUT`-to-`BIASIN` jumper) and `JP3` (open `J1.1` 3.3 V link) exist on the board.
