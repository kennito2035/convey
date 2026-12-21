# Datasheets and primary sources (not redistributed)

Every value in the design traces to one of these documents. The PDFs are copyrighted by their
publishers and are **not** included in this repository; the SHA-256 identifies the exact copy we
worked from so a reviewer can confirm they are reading the same revision.

| Part / topic | Document | Revision | URL | SHA-256 of our copy |
|---|---|---|---|---|
| ADS1299 - 8-ch 24-bit biopotential AFE (U1) | TI **SBAS499C** | C, Jan 2017 (package addendum Nov 2025) | https://www.ti.com/lit/ds/symlink/ads1299.pdf | `5855849fe5bd666eeeb6520d036cf5aebd6f20531802b022b78c9a3f2d9a7d32` |
| ADS1299EEG-FE evaluation module user guide (reference layout practice) | TI **SLAU443B** | B | https://www.ti.com/lit/ug/slau443b/slau443b.pdf | `6fd26141fe2d0f740c82a4de860d9c14e893a3297ce8c9860b55a044f4a666fa` |
| ISO6761-Q1/ISO6762-Q1 - AEC-Q100 reinforced six-channel digital isolators, 50 Mbps, 5 kVrms, 2 MOPP at 250 Vrms (U6, U7, fitted) | TI **SLLSFK2C** | C | https://www.ti.com/lit/ds/symlink/iso6761-q1.pdf | *(read online 2026-12-21; not held as local PDF)* |
| ISO7761/ISO7762 - pin-compatible reinforced six-channel digital isolators (historical design baseline and DW-16 land-pattern source for U6, U7) | TI **SLLSER1H** | H | https://www.ti.com/lit/ds/symlink/iso7761.pdf | `5ac634e6596ab7e6283800d11cc5f2170b9323aab3c3b46c018e142d3b3eb06a` |
| TPD4E1B06 - 4-ch ultra-low-leakage ESD protection (D1-D5) | TI **SLVSBQ8E** | E | https://www.ti.com/lit/ds/symlink/tpd4e1b06.pdf | `20a73968ca6c9987cb8fc287fb56af6bf2eef6514862e4f0cc542cb1832b460a` |
| TPS7A49 - 36 V ultralow-noise LDO (U3, U4) | TI **SBVS121E** | E | https://www.ti.com/lit/ds/symlink/tps7a49.pdf | `0a5e198966ab05ebb39f4512355352c0946af5f52e1fbd2e9ec554041123a126` |
| TPS2596 - eFuse with adjustable OVLO/UVLO/I_LIM (U11) | TI **SLVSET8A** | A | https://www.ti.com/lit/ds/symlink/tps2596.pdf | `66f6bae4494f7bfe7dfdc314e508f0291d9ca1e87265cca9b6fdfeaa5cb19fe9` |
| SN74HC4040 - 12-bit binary counter, ÷64 clock tap (U5) | TI **SCLS160E** | E, Mar 2022 | https://www.ti.com/lit/ds/symlink/sn74hc4040.pdf | `37c25f42ecef1ab239d4b345f523228bde19710c93f60101250608131add432b` |
| TPS3808 - programmable-delay supervisor (U10) | TI **SBVS050M** | M, Mar 2023 | https://www.ti.com/lit/ds/symlink/tps3808.pdf | `682abbc06a0cc46659d330729fcc86e1d328feb85fb6f3ab71f3921895caefdb` |
| TLV702 - 300 mA LDO, host 3.3 V (U9) | TI **SLVSAG6D** | D, Jul 2019 | https://www.ti.com/lit/ds/symlink/tlv702.pdf | `d496dea879087ac2a5ae090669dd1918428778204df3f29c82a41b689b1de099` |
| IMB0105S12 - 1 W medical-grade isolated DC/DC, 4 kVAC reinforced, 2 x MOPP at 300 Vrms (U2) | XP Power **IMB01 series** | 30 April 2026 | https://www.xppower.com/storage/portals/0/pdfs/SF_IMB01.pdf | `af484f3a4c99afe607c74b1b87f70a7fb723a2cb9dbb2e047ad2f849fa49d8ef` |
| REM1-0512S - isolated DC/DC with the same pins and holes; source of the library footprint `CONVEY:REM1-0512S_SIP7`, which no part on the board uses | RECOM **REM1 series** | 6/2024 | https://recom-power.com/pdf/Medline_DC-DC/REM1.pdf | `7c67ec73cefb03e5b26d984c18669ed55d4a06949a873659eaa078b9399e9bc4` |
| SX3M2.048M20F30TNN - 2.048 MHz CMOS oscillator, 1.62 V to 3.63 V (Y1) | SCTF **Multi Voltage MHz Crystal Oscillator**, 0CM to 7CM series | 05/12/2026 | https://www.lcsc.com/product-detail/C2901549.html (data sheet linked from the product page) | `520206a9623f0382ee2efd709c4ca6068edac04784be5e00994ba553d68d8bee` |
| ASEM1-2.048MHZ - MEMS oscillator of the same size and pin order; source of the `Y1` land pattern `CONVEY:ASEM1-2.048MHZ_3.2x2.5mm` | Abracon **ASEM series** | P, Jan 2025 | https://abracon.com/Oscillators/ASEM.pdf | `db3745b984f83a1a7f22832915a3dd3e38c420305fa6e6136885bd370deeac71` |
| ICM-42688-P - 6-axis IMU with CLKIN (U8) | TDK **DS-000347** | 1.6, Jun 2021 (production) | https://invensense.tdk.com/products/motion-tracking/6-axis/icm-42688-p/ (download is registration-gated) | `5710af9388adbb311557e99203e5834e17fb0b6e16baf9c09a8bce18b2ce1b9c` |
| 6TPE100MAZB - POSCAP 100 µF/6.3 V polymer tantalum (C15) | Panasonic **AAA8000C36** (TPE series) | - | https://industrial.panasonic.com/cdbs/www-data/pdf/AAA8000/AAA8000C36.pdf | `1511fbc08146cc852fa6a9b1158340d4e48a895b12fed57c19bb58fc87cd7173` |
| POSCAP mounting / land pattern | Panasonic **ast-ind-139507** | - | https://industrial.panasonic.com/ | `9e702f03e833f50ca84d672af655f115ddbdf9b6f19716980069ff35a7a72789` |
| POSCAP TPE catalogue (secondary copy) | LCSC-hosted | - | https://www.lcsc.com/product-detail/C79109.html | `252f6dfa50853502912039322e30b1733c9bf37f1146887ef8a7cd243db93630` |
| GRM188R61E475KE11 - 4.7 µF 25 V X5R 0603: capacitance vs DC bias (why C64/C65 are not a 0603 part) | Murata **Electrical Characteristics Data** | as of Nov. 2026 | https://www.murata.com/ (product page for GRM188R61E475KE11) | `8b876303f706debc2bebfa9acd73addc2b0ee7f1c42bb8e2778c271c2ae621ba` |
| GRM188R61E475KE11 - product data sheet | Murata **GRM188R61E475KE11-01A** | as of Jun. 16, 2026 | https://www.murata.com/ (product page for GRM188R61E475KE11) | `6761a7a6642e646c6d89e356d71aa72db8851b227ab01ac68089296db9b2988d` |

Not on file: JST's data sheets for the PH (`J5`) and ZH (`J3`/`J4`) headers. The connector land
patterns are KiCad's stock JST footprints (ZH copied into the project library).

Read online, not held as files: the typical DC-bias curves of the fitted `C64`/`C65` part
(Murata GRM21BR61E226ME44L, 22 µF 25 V X5R 0805,
https://pim.murata.com/en-us/pim/details/?partNum=GRM21BR61E226ME44%23) and of the 10 µF 25 V 0805
part it is compared with (Samsung CL21A106KAYNNNE,
https://product.samsungsem.com/mlcc/CL21A106KAYNNN.do), both read on 2026-12-13. The figures are in
`../fab/SOURCING_NOTES.md`.

## Vendor models retained in `hardware/kicad/CONVEY.3dshapes/`

| File | Origin | SHA-256 (first 32) |
|---|---|---|
| `IMB0105S12.step` | drawn for this project from the IMB01 data-sheet dimensions (FreeCAD) | `f9dcb35dff8a6ca44f0ba17750003633` |
| `REM1-0512S.step` | SnapEDA / RECOM (library footprint only, not on the board) | `a6bd345ba1dad336328d931f750345a7` |
| `ICM-42688-P.step` | SnapEDA / TDK | `74b501175bab6b682225cf66e9c95b88` |
| `ASEM1-2.048MHZ.step` | SnapEDA / Abracon (shown for `Y1`, same body size) | `21c05d839a27c222f28326dc4c620714` |
| `JST_ZH_B2B-ZR_1x02.step` | JST (B2B-ZR.STEP, SolidWorks 2021) | `f6fd36270b506a994630e38453e05844` |

Cosmetic only. Land patterns come from the data-sheet drawings listed above or, for the JST headers
and the generic packages, from KiCad's stock library; none was taken from a model. The `Y1` land
pattern was drawn from the Abracon drawing and checked against the SCTF drawing (data sheet p. 4):
same pin order, and its pads cover the SCTF part's terminals.
