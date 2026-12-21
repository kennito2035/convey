# Open-hardware references studied

CONVEY's schematic is authored from the component datasheets (see `DATASHEETS.md`); it copies no
schematic or layout from the projects below. They were read as prior art and as a sanity check on
ADS129x design practice. They are linked, not vendored.

| Project | Link | What we took from it |
|---|---|---|
| **OpenHardwareExG** (ADS1298 open biosignal board + Arduino firmware) | https://github.com/OpenElectronicsLab/OpenHardwareExG | Conventions for ADS129x SPI bring-up sequencing, RDATAC framing and lead-off usage in an open firmware; confirmed the split-domain (isolated) architecture is workable on a hobby budget. |
| **OpenBCI Cyton V3 hardware design files** (ADS1299, the ₱70k+ board CONVEY is the accessible alternative to) | https://github.com/OpenBCI/V3_Hardware_Design_Files | Reference for ADS1299 front-end values in a shipping product (series R, bias drive, SRB usage); also the price benchmark in the problem statement. |
| **ads1298-breakout** | https://github.com/conorpp/ads1298-breakout (and forks) | Minimal ADS129x decoupling and reference-capacitor placement example. |
| **Protocentral ADS1293 breakout** (TI ADS1293, a 3-channel biopotential front end) | https://github.com/Protocentral/protocentral_ads1293 | Prior art for an open biopotential front end, credited in `LICENSING.md`. No value, schematic or layout from it is used in the current board. |
| **TI ADS1299EEG-FE EVM user guide** (SLAU443B) | https://www.ti.com/lit/ug/slau443b/slau443b.pdf | TI's own layout practice for the part: decoupling, reference, bias electrode handling. |
| **Kapur, Kapur & Maes, "AlterEgo" (ACM IUI 2018)** | https://doi.org/10.1145/3172944.3172977 | The only systematic electrode-site study we found for facial/laryngeal sEMG; used to choose the *example* sEMG montage (`CONVEY-MAP-2.0-M8` and earlier `CONVEY-MAP-1.0`). Not a hardware source. |
| **KiCad 10 stock libraries** | https://gitlab.com/kicad/libraries | Symbols, footprints and 3D models (KiCad Libraries License, CC-BY-SA 4.0 + exception). |

Standards referenced in the design notes: IEC 60601-1 (2×MOPP / reinforced isolation rationale),
IEC 61000-4-2 (ESD levels), IPC-2221 (trace ampacity), DIN EN IEC 60747-17 (isolator rating).
CONVEY is a research/educational design and is **not** certified to any of them.
