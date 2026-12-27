# IC-705: the radio at a glance

The IC-705 is Icom's portable HF/VHF/UHF all-mode transceiver: 10 W from an external 13.8 V
supply, 5 W from its own 7.4 V battery pack, D-STAR, a 4.3-inch touch screen, GPS, Bluetooth and
WLAN in a box the size of a large book. Inside it is the same Renesas RZ/A1H as the IC-7300,
IC-9700 and IC-7610, running the same family of firmware, but packed onto far fewer boards and
with some unusual economies: there is **no front-panel MCU** (the main CPU reads the touch screen
and encoders itself, and an STM32 sub CPU reports the keys), **no USB-UART bridge** (the CPU's own
USB function presents the two virtual COM ports), **no external SDRAM**, and **one 2 MiB flash
for the FPGA and both DSPs**. Icom's internal model code is **SX-4075**, which appears in the
service passwords and in the firmware's own build tags.

This directory describes what is specific to the IC-705. The family-wide pages under
[`../common/`](../common/) carry everything the four radios share, with the IC-705 in a column of
each comparison table; the pages here summarise those columns, add what the common pages do not
carry, and link back rather than repeat.

Marks used on every page: **confirmed** (observed in the emulator running stock firmware, read
from code, or stated in an Icom document and consistent with the firmware), **inferred**
(reasoned from naming, numbering or analogy, not exercised), **unknown**. Most pages say which
kind of confirmation in brackets, as in **confirmed (static)** or **confirmed (manual)**. This
project has measured nothing on a real IC-705; a **confirmed (radio)** mark is a measurement the
Open705 project (replacement firmware, by va3bpf, MIT) reports from its own radio, and says so.

## The chip set

| Block | Part | Reference | Notes |
|---|---|---|---|
| Main CPU | Renesas R7S721001VCBG (RZ/A1H, Cortex-A9, 10 MiB on-chip RAM) | IC701, MAIN unit | 48 MHz crystal X701; boots from serial flash |
| Boot flash | ISSI IS25LP128F, 16 MiB | IC704 | bootstrap, two main-image slots, fonts and resources |
| FPGA/DSP configuration flash | ISSI IS25LP016D, 2 MiB | IC553 | FPGA bitstream, IF-DSP program, DV-DSP images |
| Settings EEPROM | Giantec GT24C1024, 128 KiB, ×2 | IC705, IC706 | settings, S-meter and other calibration |
| FPGA | Intel (Altera) Cyclone 10 LP 10CL025 | IC521 | receive and transmit sample processing; band scope |
| IF DSP | Analog Devices ADSP-21478 (SHARC) | IC202 | demodulation, filters, AGC, transmit processing |
| DV DSP | Texas Instruments TMS320C5517 | IC602 | D-STAR vocoder and GMSK modem |
| Sub CPU | ST STM32L051R8 | IC901 | keys, voltages, ALC; radio-side housekeeping |
| Audio codec | AKM AK4951 or TI TLV320AIC3105, by board revision | MAIN 2/8 | speaker, phones, microphone |
| USB | TI TUSB2046 hub, TI PCM2901E USB audio codec | IC1221, IC1191 | the CPU's own USB0 function behind the hub |
| WLAN | TI CC3120MOD (own 4 MiB flash) | IC1101 | RSPI1; firmware in the update file |
| Bluetooth | Hosiden HRM1016 (CSR8670) | IC1131 | SCIF4; firmware lives in the module |
| GPS | Sony GNSS receiver (CXD5603-class command set) | DISPLAY unit | SCIF2 |
| RTC | Epson RX8130CE | IC751 | RIIC1, 1 Hz interrupt on P8_2 |
| Charger | TI BQ25703A (2S), MAX14656 charger detect | — | RIIC1 |
| Display | 4.3-inch 480×272 TFT, M9-2367TXW-1; UC6528 touch | DS1, IC41 | VDC5, parallel RGB |

The receiver samples 0.03–25 MHz directly and converts 25–200 MHz and 400–470 MHz to a 38.85 MHz
IF before sampling. The ADC and DAC parts are not named in Icom's service manual: their blocks
are drawn as empty boxes. See [hardware.md](hardware.md) and [signal-chain.md](signal-chain.md).

## Firmware releases held

All 24 releases Icom has published are held privately (never in this repository): E (export)
1.10 to 1.40 and J (Japan) 1.08 to 1.40. J had two releases, 1.08 and 1.09, before the radio
went on sale outside Japan. The latest is **1.40, 21 August 2025**; nothing newer was published
by 29 November 2026. E and J of one version are separate builds of the same code, not one image
with a region byte. See [firmware.md](firmware.md) for the release table, what changed, and the
public and internal version numbers of each component.

## How far the work goes

| Area | State | Where |
|---|---|---|
| Board, chips, buses | every main-CPU peripheral channel identified except SCIF0/1/5 and the external bus; pins from the service manual | [hardware.md](hardware.md), [../common/hardware/peripheral-map.md](../common/hardware/peripheral-map.md) |
| Update container | E140 and J140 decoded with SQ6EMM's decoder, with byte ranges for the ARM, sub CPU, 2 MiB FPGA/DSP flash and WLAN service pack | [firmware architecture](firmware-architecture.md), [firmware.md](firmware.md) |
| Boot chain, slots | bootstrap identical in all 24 releases; slot B and the marker traced; Icom's updater run end to end in the emulator with a flash log | [firmware.md](firmware.md), [backup-and-recovery.md](backup-and-recovery.md) |
| Settings EEPROM | six layout signatures, block tables, the boot-time converter (1.26 on), the S-meter record; memory and call channels, DV history, the operating-state slots and touch calibration located (static); the rest of the calibration located by Open705 on its radio (not independently checked); the reference trim not found | [eeprom.md](eeprom.md) |
| CI-V | the firmware's command table read in all 24 releases (190 entries, 386 SET-menu items); transports from the manuals; USB port A works in the emulator and its path to the dispatcher is traced | [civ.md](civ.md), [civ-commands.md](civ-commands.md) |
| Front panel | keys, encoders, touch and the sub-CPU link traced and emulated; the STM32's key-ladder classifier traced statically | [front-panel.md](front-panel.md) |
| DSP and FPGA | C55x sections and SHARC/FPGA load addresses identified; Open705 measured the FPGA's 48 kS/s I/Q into the SHARC on a radio. Other internal sample paths and the configured logic remain open | [firmware architecture](firmware-architecture.md), [signal-chain.md](signal-chain.md) |
| Emulator | all 24 releases boot to the main screen; receive, scope, transmit (PTT), SD card, the SD-card firmware update, GPS, ICAP apps work; CI-V over USB port A, Bluetooth and (opt-in) WLAN, with a full RS-BA1 session; no DSP code | [emulator.md](emulator.md) |
| Modified firmware | SQ6EMM's A/B loader and ICAP apps alongside BI1BIF's patch (its APRS modulation audio and receive hook; its digital voice modes are out of scope) | [SQ6EMM](../common/modding/sq6emm.md), [BI1BIF firmware audit](bi1bif-firmware.md) |
| Recovery | no software or USB route; desolder the boot flash | [backup-and-recovery.md](backup-and-recovery.md) |

## Where to read next

Pages in this directory:

- [hardware.md](hardware.md): boards and versions, chips, buses, connectors, clocks, power.
  [hardware-reference.md](hardware-reference.md) goes deeper: every part, pin and net the
  firmware drives, with Open705's radio measurements.
- [signal-chain.md](signal-chain.md): the receive and transmit paths, ADC/DAC, FPGA and DSPs.
- [firmware.md](firmware.md): the container, slots, flash layout, memory-map fragments,
  releases and what changed in each.
- [firmware-implementation.md](firmware-implementation.md): what the firmware writes and reads
  to run the radio, subsystem by subsystem, at register level; the page for replacement-firmware
  work.
- [firmware-architecture.md](firmware-architecture.md) follows every 1.40
  DAT region to its processor and identifies DSP and FPGA mode-change boundaries.
- [bi1bif-firmware.md](bi1bif-firmware.md) compares v1.6.1 and Icom 1.40
  in both regions and explains the APRS transmit evidence and the FM receive hook.
- [eeprom.md](eeprom.md): settings layouts and calibration, downgrades, resets, service mode.
- [civ.md](civ.md): transports, address and quirks. [civ-commands.md](civ-commands.md): every
  command the firmware accepts, release by release.
- [civ-set-items.md](civ-set-items.md): the SET-menu items CI-V `1A 05` reads and writes, and the items studied here.
- [front-panel.md](front-panel.md): keys, encoders, touch, the sub-CPU link.
- [backup-and-recovery.md](backup-and-recovery.md): backing up, updating safely, recovering.
- [emulator.md](emulator.md): the `icom-ic705` machine in icom-emu.
- [open-questions.md](open-questions.md): every unknown, the outcome of the fourteen web claims and seventeen forum claims tested, and what Open705 settles or narrows.

Family pages that matter most for the IC-705:

- Hardware: [rza1h.md](../common/hardware/rza1h.md),
  [peripheral-map.md](../common/hardware/peripheral-map.md),
  [flash-eeprom.md](../common/hardware/flash-eeprom.md),
  [debug-access.md](../common/hardware/debug-access.md),
  [display.md](../common/hardware/display.md).
- Firmware: [container-format.md](../common/firmware/container-format.md),
  [boot-chain.md](../common/firmware/boot-chain.md),
  [update-mechanism.md](../common/firmware/update-mechanism.md),
  [memory-map.md](../common/firmware/memory-map.md).
- Links: [dsp-protocol.md](../common/links/dsp-protocol.md),
  [fpga-link.md](../common/links/fpga-link.md),
  [front-panel.md](../common/links/front-panel.md),
  [multi-cpu-images.md](../common/links/multi-cpu-images.md).
- CI-V: [overview.md](../common/civ/overview.md),
  [command-reference.md](../common/civ/command-reference.md),
  [undocumented.md](../common/civ/undocumented.md),
  [civ-engine.md](../common/civ/civ-engine.md).
- Modding and tools: [sq6emm.md](../common/modding/sq6emm.md),
  [risks.md](../common/modding/risks.md), [patch-pipeline.md](../common/modding/patch-pipeline.md),
  [emulators.md](../common/tools/emulators.md), [web-panels.md](../common/tools/web-panels.md).

## Disagreements and open points

- **No machine README.** The brief expected `machines/ic705/README.md` in icom-emu; there is none
  on main or on any 705 branch. The machine's documentation is its notes files (`machines/ic705/notes/`, twelve
  Markdown files at icom-emu `52b28a9`), whose main ones are summarised in [emulator.md](emulator.md).
- The open questions for this radio are collected in [open-questions.md](open-questions.md).

## Evidence

| Claim | Source | Confidence |
|---|---|---|
| Output power 10 W external / 5 W battery; receive system and 38.85 MHz IF | Icom, *IC-705 Service Manual Addendum* S-15707XZ-C1 (May 2021), specifications, PDF page 3 | confirmed |
| Chip parts and references | the same, MAIN unit schematics (PDF pages 40–47), display unit (PDF page 38), mechanical parts (PDF pages 15–16); detail and further citations in [hardware.md](hardware.md) | confirmed |
| No front MCU, no USB bridge, no SDRAM | [../common/links/front-panel.md](../common/links/front-panel.md); [../common/hardware/peripheral-map.md](../common/hardware/peripheral-map.md); [../common/firmware/memory-map.md](../common/firmware/memory-map.md) | confirmed (front MCU, bridge); SDRAM: none known |
| Model code SX-4075 | service passwords and build tags in the firmware ([../common/civ/undocumented.md](../common/civ/undocumented.md)); "4075" in Icom's mechanical part names (SM PDF page 15) | confirmed |
| 24 releases held; 1.40 of 21 Aug 2025 the latest | icom-emu `machines/ic705/notes/firmware-matrix.md` ("What exists"); Icom Japan IC-705 firmware page for E1.40 (firmware_driver/4422) | confirmed |
| Emulator status | icom-emu `machines/ic705/notes/` (the notes files at `52b28a9`); [emulator.md](emulator.md) | confirmed |

## Credits

The IC-705 work rests on the 705 Emulator session's bring-up and release analyses (icom-emu, MIT),
built on jeskko's IC-7300 reverse engineering and RZ/A1H models (icom-emu, MIT). Dawid SQ6EMM's
decoder, flash layout and custom firmware (MIT) opened the firmware. BI1BIF's IC-705-Firmware
notes (no licence; facts used with credit, nothing copied) mapped the board from the service
manual and traced the J1.40 image. Open705 (va3bpf, MIT), replacement firmware its author runs on
a real IC-705, supplied the only radio measurements and the calibration layout; its claims are
marked as such wherever used. Icom's manuals are cited, not reproduced.
