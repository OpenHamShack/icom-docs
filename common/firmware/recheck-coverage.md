# Firmware resource coverage and follow-up

This reference covers the current public update packages for six models. The model
pages identify the official files, give hashes and account for their stored ranges.
An update can contain a compressed program, a boot stage and assets that the
program fetches later from the same slot. The expanded program's end is therefore
a boundary inside the audit. Physical ROMs, settings, calibration and factory-only
banks are outside the public-package inventory unless an updater supplies them.

## What the complete slot supplies

| Model | Evidence beyond the main program | Remaining firmware questions |
|---|---|---|
| [IC-7300 1.42](../../ic7300/firmware-audit.md) | Main-slot fonts and splash masks are separate. Three more streams supply the C6745 AIS program, its voice data and Cyclone IV configuration. The voice directory has 776 slots and 279 populated clips. | C6745 modulator and coefficient data flow, FPGA logic and IF wire format. Fixed-source FM and FM-D control traces cover all three FM filters. Stock DSP replay isolates DX_FMT from the squelched recorder and speaker streams. |
| [IC-705 E/J 1.40](../../ic705/firmware-architecture.md) | The main slot has separate bootstrap, auxiliary, graphics and font regions. IC553 holds two C5517 boot tables, 231 SHARC loader records, 324 indexed clips and a distinct FPGA configuration record. The export DAT also carries STM32 update streams. Both variants carry a separate WLAN service pack. Stock SHARC replay identifies the FM callbacks, filter-width settings and AF/IF receive selector. | SHARC DSP routines and the final sample buffer for a flat modulator, purposes of 45 additional voice slots, internal FPGA logic and the detailed WLAN service-pack file format. |
| [IC-9700 E/J 1.50](../../ic9700/firmware.md#current-release-and-complete-file-map) | An additional stream expands to 527,404 bytes of graphics. Both regions carry the front program, fonts, bitmap data and a shared IC331 image with the C5517, announcement index and Cyclone V configuration. Stock code traces DX_FMT through SSIF5/DMA12 to separate MAIN/SUB receive lanes and identifies the LAN AF/IF switch. The announcement scheduler communicates through the FPGA. | Which FPGA routines drive those audio lanes, how individual speech tokens select the data, and whether a usable flat modulation input exists. |
| [IC-7610 1.45](../../ic7610/firmware.md#current-release-and-complete-file-map) | Domain 1 contains the Front CPU loader and program. Domain 2 supplies the 4,770,804-byte fallback OEM graphics package and two font files after the display program. Domain 3 includes a 624-entry index and FPGA configuration. Replaying the stock updater shows the official Domain 2 provisions either display-resource bank, with matching package and font hashes. Domain 3 replay reached all 123 flash sector compares. | Actual installed flash contents, exact consumers and meanings of all indexed entries, and the FPGA's full logic and internal data path. |
| [ID-5100 E8/J8](../../id5100/firmware.md) | The Windows host package and radio payloads have separate maps. The update carries three loading helpers, RX main, ARM head, DSP and, in E8, H8S sub-CPU bytes. The display software is in the head program. Both DSP tables and the SCI3 recorder/playback transport were traced, including recurring 10 ms blocks of 8 kHz, 16-bit mono PCM. | Raw display resource structure, C5517 algorithm and residual packet metadata, and the sample path through the hardware filters. |
| [ID-51 PLUS E5/J5](../../id51plus/firmware.md) | Three update arrays carry an RX loader, the main program or its Japanese placeholder, and the C5517 payload. The LCD is driven by the RX program. The E5/J5 DSP tables reach the array's end. The E5 main-to-DSP replay covers its wire format and ties the 160-byte data blocks to 8 kHz, 16-bit mono recording and playback. | RX display-resource structure, DSP algorithms and converter sample routing. Hardware details inferred from the original ID-51 require PLUS-specific evidence. |

## Independent checks for overlooked data

A second resource pass inspected 43 stored and expanded windows from these
packages. Some windows overlap because both the container slot and its expanded
resources were examined. The scan validated SFNT table directories and complete
PNG chunk streams with CRCs. It recovered the documented SFNT faces from the
four IC-series slot maps at their expected offsets. No additional complete,
standard SFNT or PNG stream was detected in the windows checked. The native
graphics packs, font masks and ID panel resources use their own formats. Their
evidence comes from format-specific decoders, known memory ranges and display
code, independent of the signature scan.

Cross-checking directory structure also identified the previously provisional
IC-705 DSP Data region. It shares **all 279** populated IC-7300 clip slots
byte-for-byte. The IC-705's complete directory and 833,534 bytes of clip data
reach IC553 `0x14d046`, followed by erased flash up to the FPGA record.
The IC-9700 and IC-7610 directories contain aliased slots and also share
many clips byte-for-byte. See the [IC-705 directory](../../ic705/firmware-architecture.md#dsp-data-voice-announcement-directory)
and the complete maps above for the exact counts, units and offsets.

For the IC-7610 graphics, verify the complete official Domain 2 with the
[extractor and reference hashes](../../ic7610/emulator.md#labels-and-resources-in-the-complete-domain-2-slot).
The recheck used the latest official Japanese DAT and matched all eight
reference lengths and hashes. The global 1.45 DAT is byte-identical. The [display updater replay](../../ic7610/firmware.md#the-display-cpus-image-domain-2) separately checks the content written to the lower and upper banks.
