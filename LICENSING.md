# Licensing

| Path | License |
|---|---|
| `hardware/` (KiCad design, Gerbers, BOM/CPL, renders, engineering docs) | **CERN-OHL-S v2** - see `LICENSE` (SPDX: `CERN-OHL-S-2.0`) |
| `firmware/`, `software/`, `hardware/kicad/*.py` | **MIT** - see `LICENSE-MIT` |
| `docs/TECH_REPORT.*` | CC BY 4.0 |

## Third-party material

- **KiCad stock symbols, footprints and 3D models** referenced by the project are used under the
  [KiCad Libraries License](https://www.kicad.org/libraries/license/) (CC-BY-SA 4.0 with the
  KiCad exception). They are not copied into this repository; a KiCad 10 installation provides them.
- **Vendor 3D models** in `hardware/kicad/CONVEY.3dshapes/` (JST ZH, RECOM REM1, TDK ICM-42688-P,
  Abracon ASEM1) were obtained from the manufacturers' / their distributors' public model downloads
  for use in PCB design; provenance and SHA-256 are recorded in `hardware/docs/DATASHEETS.md`. The
  model `IMB0105S12.step` in the same folder is not a vendor model: it was drawn for this project from
  the dimensions in the XP Power IMB01 data sheet and is part of the hardware (CERN-OHL-S v2).
- **Anatomical images** in `hardware/images/sources/`: Gray's Anatomy (1918) plates 378 and 1220 -
  public domain; the International 10-20 EEG map by Brylie (Wikimedia Commons), CC0. The
  annotated figures derived from them (`electrode_*.png`) are CC BY 4.0.
- **Datasheets are not redistributed.** `hardware/docs/DATASHEETS.md` lists every datasheet the
  design relies on with document number, revision, URL and SHA-256 of the copy we used.
- **Open-hardware references** studied during the design (OpenHardwareExG, OpenBCI V3 design files,
  ads1298-breakout, Protocentral ADS1293 breakout) are credited in `hardware/docs/REFERENCES.md`
  and linked, not vendored. No schematic or layout from them is copied.

## Trademarks

ADS1299, TPS2596, TPS7A49, ISO6761-Q1/ISO6762-Q1 and ISO7761/ISO7762 are Texas Instruments products; ICM-42688-P is a TDK
InvenSense product; REM1 is a RECOM product; IMB01 is an XP Power product; OpenBCI and Cyton are trademarks of OpenBCI. CONVEY is
not affiliated with any of them.

## Not a medical device

CONVEY is a research / educational instrument design. It has not been tested, certified or
approved for diagnostic or therapeutic use.
