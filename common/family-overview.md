# The family: four radios on one design

The IC-7300, IC-7610, IC-9700 and IC-705 look like four different products: an HF base station,
an HF flagship with two receivers, a VHF/UHF/SHF satellite rig and a portable. Underneath they
are one design carried forward over four years. Each runs its main firmware on a Renesas RZ/A1H
under Keil RTX, boots through a 64 KiB bootstrap that picks one of two firmware slots, updates
itself from an SD card with the same family of `.dat` container, keeps its settings in I²C
EEPROM behind a versioned layout signature, and answers CI-V through the same two-table
dispatcher. What differs is everything around the main CPU: who does the signal processing
(a DSP chip, an FPGA, or both), how the FPGA is loaded, what reads the front panel, which
companion processors exist, and how the radio reaches the outside world. This page sets the four
side by side, says what is shared and what is not, and states the findings that hold across the
whole family. It is a map, not a reference: each row links to the page that carries the detail
and the evidence, and nothing here should be read as more certain than that page makes it. The
value of the family view is practical. A fact established on one radio is a strong hint for the
others, an emulator model or a tool written for one is usually most of the way to the next, and
a difference between them often explains a behaviour that looks arbitrary on one radio alone.

See also: [../README.md](../README.md) (the index and how to read the evidence marks),
[../GLOSSARY.md](../GLOSSARY.md), and each radio's own `README.md`:
[IC-7300](../ic7300/README.md), [IC-9700](../ic9700/README.md), [IC-705](../ic705/README.md),
[IC-7610](../ic7610/README.md).

## The four radios side by side

| | IC-7300 | IC-9700 | IC-705 | IC-7610 |
|---|---|---|---|---|
| Kind | 100 W HF/50 MHz (70 MHz by version) | 144/430/1200 MHz all-mode, D-STAR, satellite | 10 W portable HF to 430 MHz, D-STAR | 100 W HF/50 MHz, two receivers |
| Icom project code | SX-3765 | SX-3913 | SX-4075 | SX-3864 |
| Main CPU | RZ/A1H, R7S721000 (QFP) | RZ/A1H, R7S721001 (BGA) | RZ/A1H, R7S721001 (BGA) | RZ/A1H, R7S721001 (BGA) |
| Second ARM CPU | none | none | none | a second RZ/A1H, the display ("SUB") CPU, which draws the whole screen; its image is container domain 2 |
| Other processors | none besides DSP, FPGA and panel MCU | STM32F030 sub CPU (SCIF3); TI C5517 DV DSP (RSPI0) | STM32L051 sub CPU (SCIF3); TI C5517 DV DSP; CC3120 WLAN; HRM1016 Bluetooth; GNSS receiver | none besides the display CPU, FPGAs and panel MCU |
| IF signal processing | TI TMS320C6745 DSP, self-booting from its own flash | none separate: the FPGA does it | Analog Devices ADSP-21478 SHARC | inside the RF FPGA |
| FPGA(s) | Intel Cyclone IV E EP4CE55, configured by the DSP | Intel Cyclone V E 5CEFA9, configured by the main CPU through a Lattice LCMXO256C CPLD | Intel Cyclone 10 LP 10CL025, passive serial while the CPU reads the flash | Lattice MachXO2-1200 "COMM FPGA" joining the CPUs; Intel Arria V GX "RF-FPGA", loaded by the MachXO2 from its own flash |
| Front-panel MCU | Renesas RL78/G14 R5F104LCAFB, SCIF3 | the same RL78 part, SCIF4 | **none**: keys through the sub CPU, encoders and touch on the main CPU's pins | Renesas RX R5F52103BDFM on the display unit |
| Boot flash | EN25Q64, 8 MiB | S25FL127S, 16 MiB | IS25LP128F, 16 MiB | EN25QH64A, 8 MiB |
| Other flash | 4 MiB, the DSP's (DSP program, DSP data, FPGA bitstream) | 16 MiB on SPIBSC1 (DV DSP and FPGA images) | 2 MiB on RSPI4 (FPGA and both DSPs) | 8 MiB for the display CPU (its program, and the identity-matched fonts and icons; a fallback set of fonts, icons and logo is also carried in the update container, so no chip dump is needed for a working set — corrected 24 Nov 2026); 16 MiB for the Arria V's configuration |
| Settings EEPROM | GT24C128B, 16 KiB | 2 × GT24C1024, 256 KiB | 2 × GT24C1024, 256 KiB | GT24C128B, 16 KiB, plus small EEPROMs on other units |
| External SDRAM | none | 8 MiB on CS3 | none | 2 × 8 MiB behind the COMM FPGA, on CS3 (the main CPU's audio recorder; the display CPU's working memory) |
| Display | 4.3-inch 480×272, VDC5 and OpenVG | 4.3-inch, 480×272 inferred, VDC5 | 4.3-inch 480×272, VDC5 | 7-inch 800×480 plus DVI, drawn by the display CPU with VDC5, OpenVG and FreeType, from data the main CPU passes through a dual-port RAM |
| Touch | UC6528, read by the panel MCU | UC6528, read by the panel MCU | UC6528, bit-banged by the main CPU | UC6528, on the display unit |
| Connectivity | [REMOTE] jack, one USB serial port and sound card, ACC, SD | [REMOTE], two USB serial ports and sound card, LAN, [DATA], ACC, SD | micro-USB (two virtual ports from the CPU's own USB), Bluetooth, WLAN, GPS, microSD; no [REMOTE] | [REMOTE], two USB serial ports and sound card, USB 3 I/Q, LAN, DVI, SD and USB flash drive |
| Default CI-V address | `94` | `A2` | `A4` | `98` |
| Main-CPU JTAG | populated socket J491 (the same pin-out as the IC-9700's, confirmed from its own schematic) | populated socket J101 | nets present; socket not traced | nets on both CPUs; no socket in the parts list |
| Firmware releases | 10, 1.11 (Feb 2016) to 1.42 (May 2024) | 31 files, E and J, J1.02 (Feb 2019) to 1.50 (Aug 2025) | 24 files, E and J, J1.08 (Apr 2020) to 1.40 (Aug 2025) | 13 listed, 1.03 (Nov 2017) to 1.45 (Dec 2025), 1.40 Japan only; 3 held |
| Container generation | 1: plain LZSS, fixed slots | 2: autokey + LZSS, per-domain MD5 | 2 | 2 (two autokey domains, one per CPU; one plain-LZSS domain) |
| RTOS | Keil RTX | Keil RTX | Keil RTX | Keil RTX (licence notice only) |
| Emulator (icom-emu) | every release boots; CI-V, USB, live RF | every release boots | every release boots | on a branch, two machines: the main CPU reaches operate mode, the display CPU draws the operate screen and a live waterfall; joined, the redraw stops after one frame |

Where each row comes from: the main CPUs, crystals and SDRAM in
[hardware/rza1h.md](hardware/rza1h.md); companion processors and channels in
[hardware/peripheral-map.md](hardware/peripheral-map.md); flash and EEPROM parts in
[hardware/flash-eeprom.md](hardware/flash-eeprom.md); DSPs in
[links/dsp-protocol.md](links/dsp-protocol.md); FPGAs in [links/fpga-link.md](links/fpga-link.md);
panel MCUs in [links/front-panel.md](links/front-panel.md); displays and touch in
[hardware/display.md](hardware/display.md); JTAG in
[hardware/debug-access.md](hardware/debug-access.md); transports and addresses in
[civ/overview.md](civ/overview.md); releases in
[firmware/version-history.md](firmware/version-history.md); container generations in
[firmware/container-format.md](firmware/container-format.md); the kernel in
[firmware/rtos-and-tasks.md](firmware/rtos-and-tasks.md); emulators in
[tools/emulators.md](tools/emulators.md). Each radio's `hardware.md` has the reference designators.

## What is shared, and what is not

**Shared by all four.** The SoC and the way Icom fit it (48 MHz crystal, quad-SPI boot flash
executed in place at `0x18000000`, firmware copied into on-chip RAM at `0x20005000`, boot mode 3).
The boot chain: boot ROM, single-copy bootstrap, 16-byte slot marker, two slots
([firmware/boot-chain.md](firmware/boot-chain.md)). The update model: the main firmware's own
updater writes the inactive slot, hands the other processors their images and flips the marker
([firmware/update-mechanism.md](firmware/update-mechanism.md)). Okumura LZSS in every container.
The settings mechanism: an `SX<model> V<x.yy>-<rrr>` signature in EEPROM, compared at boot
([firmware/settings-eeprom.md](firmware/settings-eeprom.md)). The CI-V numbering `00` to `2A` and
the dispatcher design ([civ/civ-engine.md](civ/civ-engine.md)). TrueType fonts drawn by the main
firmware, or on the IC-7610 by the display CPU's ([firmware/ui-and-graphics.md](firmware/ui-and-graphics.md)). The 32-bit command-word
protocol to the IF DSP, where there is one, and a common version-tag format for the other
processors ([links/dsp-protocol.md](links/dsp-protocol.md)).

**Shared by some.** The IC-7300, IC-9700 and IC-7610 use one front-panel protocol (a register
file mirrored in `FE … FD` frames); the IC-7300 and IC-9700 use the same RL78 part for it. The
IC-9700 and IC-705 share D-STAR, the C5517 DV DSP and its link, an STM32 sub CPU on SCIF3,
256 KiB of EEPROM in two chips with the same block-and-shadow design, region builds (E and J),
and SQ6EMM's custom firmware. The IC-7300 and IC-705 share the IF-DSP command protocol word for
word, carried on different buses. The IC-9700, IC-705 and IC-7610 share the generation-2
container.

**Not shared.** Which peripheral channel carries what: the panel is on SCIF3 on one radio and
SCIF4 on another, the FPGA link is RSPI2, RSPI3 or an external-bus window
([hardware/peripheral-map.md](hardware/peripheral-map.md)). How each FPGA is configured: by the
DSP, by the CPU through a CPLD, by eavesdropping on the CPU's flash reads, or by a second FPGA
([links/fpga-link.md](links/fpga-link.md)). Where the other processors' images live and who
writes them ([links/multi-cpu-images.md](links/multi-cpu-images.md)). Flash slot placement, the
EEPROM map and calibration, and the memory map above the main image
([firmware/memory-map.md](firmware/memory-map.md)). Almost every function address: under 2 % of
functions keep their address between releases even on one radio.

## Findings that hold across the family

- **All four run Keil CMSIS-RTOS RTX.** Icom's licence notices say so for every radio, and on the
  IC-7300 the kernel's SVC handler has been read and matches RTX. An earlier identification as
  FreeRTOS is superseded. On every radio examined the design built on it is the same: a few RTX
  threads for blocking services, the radio itself in one large main loop on a hardware tick, and
  time-critical work in a fast timer interrupt. See
  [firmware/rtos-and-tasks.md](firmware/rtos-and-tasks.md).
- **No signature; an unkeyed MD5 is the only integrity check.** Every byte of every container
  is accounted for, and there is nowhere for a signature to hide. The expected MD5 is in the
  same file, so whoever builds a file can re-seal it, and a correctly re-packed modified
  container is accepted. The IC-7300 is weaker still: it writes flash before it compares the
  MD5. The IC-905, outside this family, is RSA-signed. See
  [firmware/update-mechanism.md](firmware/update-mechanism.md) and
  [firmware/container-format.md](firmware/container-format.md).
- **The bootstrap is rewritten only when it differs.** The updater compares each 64 KiB block
  with flash and skips unchanged ones (traced on the IC-7300 and IC-705, seen in emulator erase
  logs on the IC-9700, not yet traced on the IC-7610). The stock bootstrap has not changed in
  any release held for the IC-9700, IC-705 or IC-7610, nor on the IC-7300 since 1.12, so an
  official update never rewrites the one part of flash that has no second copy. A modified
  bootstrap, such as SQ6EMM's loader, is the exception, and is where the risk of a dark radio
  lies. See [firmware/boot-chain.md](firmware/boot-chain.md) and
  [modding/risks.md](modding/risks.md).
- **Settings converters arrived in mid-2021.** Until then, an update across a settings-layout
  change reset the radio. The IC-705 1.26, IC-9700 1.31 and IC-7300 1.41 were all published on
  9 July 2021, each the first to convert older layouts; the IC-7610 had done so at 1.30 in April
  2021. A downgrade across a layout change still resets, because older firmware cannot know a
  newer layout. Resets follow the signature, not the release number. See
  [firmware/settings-eeprom.md](firmware/settings-eeprom.md) and
  [firmware/version-history.md](firmware/version-history.md).
- **Fonts are shared and almost never change.** The IC-9700's and IC-705's large TrueType fonts
  are the same file (same length and SHA-256), and neither radio's fonts changed in any release
  (31 and 24 respectively). One IC-7300 font is byte-identical from 1.11 to 1.42. See
  [firmware/ui-and-graphics.md](firmware/ui-and-graphics.md).
- **CI-V tables never shrink.** No command entry was removed in any release of any radio, and E
  and J builds of one version accept the same set. The tables grew by four to seven entries over
  each radio's life, while the handlers behind them changed at almost every feature release. A
  command that works on one release can be relied on in every later one. See
  [civ/civ-engine.md](civ/civ-engine.md) and [civ/command-reference.md](civ/command-reference.md).
- **Features travel across the family in step.** The scope Scroll mode, DV Repeater Monitor,
  the `16 66` TX Inhibit command for the IC-PW2, and a late "way out of a wedged radio" power-on
  combination each reached several radios within months of one another. Several fixes Icom
  describe are in the DSP or FPGA image, not the main CPU's code. See
  [firmware/version-history.md](firmware/version-history.md).
- **The EEPROM is the one thing no file restores.** It carries the factory alignment as well as
  the settings, and no update file or SD settings save is known to hold the alignment. Back it
  up before any work. See [hardware/flash-eeprom.md](hardware/flash-eeprom.md) and
  [modding/risks.md](modding/risks.md).

## Disagreements and open points

- **IC-7610 kernel.** RTX rests on Icom's licence notice alone; one IC-7610 note says "a
  different RTOS". No kernel code has been read on the IC-7610
  ([firmware/rtos-and-tasks.md](firmware/rtos-and-tasks.md)).
- **IC-9700 unit names.** Icom's "sub CPU" is the SCIF3 unit and its "DV DSP" the RSPI0 unit;
  early emulator notes and model files have them reversed. These pages use Icom's names
  ([hardware/peripheral-map.md](hardware/peripheral-map.md)).
- **IC-7300 hardware** in this table was first read by jeskko from a service manual his user
  supplied; it is now checked against a held copy of the same manual (S-15218XZ-C1; see
  [../SOURCES.md](../SOURCES.md)), which also confirms that its JTAG pin-out matches the
  IC-9700's. The corrections it brought are on [../ic7300/hardware.md](../ic7300/hardware.md).
- **IC-7300MK2.** Not part of the family as documented here; whether it keeps the same
  processors is unknown ([../ic7300/README.md](../ic7300/README.md)).
- **IC-7610 display (superseded 24 Nov 2026).** Earlier versions of this table said the IC-7610's
  screen is drawn in software by the main CPU into SDRAM ("the frame buffer") and only scanned out
  by the display CPU, and that one container domain is an uncoded FPGA bitstream. Both came from
  emulator readings since retracted (icom-emu Advance 54): the main CPU's SDRAM traffic is its
  audio recorder, the display CPU draws the screen, and the "bitstream" domain is the display
  CPU's coded ARM image ([../ic7610/emulator.md](../ic7610/emulator.md),
  [../ic7610/firmware.md](../ic7610/firmware.md)).
- **The bootstrap rule on the IC-7610** and **when the IC-9700 compares its MD5** relative to
  the writes are not yet traced
  ([firmware/update-mechanism.md](firmware/update-mechanism.md)).

## Evidence

This page restates; it does not establish. Each claim is marked on the page that carries it.

| Claim | Where the evidence is | Confidence |
|---|---|---|
| Main CPUs, second CPU, crystals, SDRAM | [hardware/rza1h.md](hardware/rza1h.md), "The parts" | confirmed |
| Companion processors and their channels | [hardware/peripheral-map.md](hardware/peripheral-map.md) | as marked there; several channels inferred |
| Flash and EEPROM parts | [hardware/flash-eeprom.md](hardware/flash-eeprom.md) | confirmed |
| DSPs and where IF processing happens | [links/dsp-protocol.md](links/dsp-protocol.md) | confirmed |
| FPGAs and how each is configured | [links/fpga-link.md](links/fpga-link.md) | confirmed (wiring); some loading paths inferred |
| Panel MCUs and protocol | [links/front-panel.md](links/front-panel.md) | confirmed |
| Displays and touch | [hardware/display.md](hardware/display.md) | confirmed; the IC-9700 panel's 480×272 is inferred there |
| Transports and CI-V addresses | [civ/overview.md](civ/overview.md) | confirmed (Icom's manuals) |
| JTAG | [hardware/debug-access.md](hardware/debug-access.md) | confirmed (IC-9700 and IC-7300 schematics); not metered on a radio |
| Release counts and dates | [firmware/version-history.md](firmware/version-history.md) | confirmed (Icom's pages) |
| Container generations; no signature | [firmware/container-format.md](firmware/container-format.md) | confirmed (bytes) |
| MD5 the only check; IC-7300 writes first | [firmware/update-mechanism.md](firmware/update-mechanism.md) | confirmed (static and emulator) |
| Bootstrap rewritten only when it differs; unchanged across releases | [firmware/update-mechanism.md](firmware/update-mechanism.md), [firmware/boot-chain.md](firmware/boot-chain.md) | confirmed (IC-7300, IC-705 code; IC-9700 emulator); IC-7610 unknown |
| RTX on all four | [firmware/rtos-and-tasks.md](firmware/rtos-and-tasks.md) | confirmed (licence notices; IC-7300 code) |
| Settings converters from mid-2021 | [firmware/settings-eeprom.md](firmware/settings-eeprom.md), [firmware/version-history.md](firmware/version-history.md) | confirmed (Icom's notes; IC-705 and IC-9700 code) |
| Shared IC-9700/IC-705 font | [firmware/ui-and-graphics.md](firmware/ui-and-graphics.md), "Fonts" | confirmed (bytes) |
| CI-V tables never shrink | [civ/civ-engine.md](civ/civ-engine.md), "Growth across releases" | confirmed (static, every release held) |
| Emulator state per radio | [tools/emulators.md](tools/emulators.md) | confirmed (emulator) |

Credits: the IC-7300 findings rest on jeskko's reverse engineering (icom-emu, MIT); the
generation-2 container, the IC-9700 and IC-705 flash layouts and the custom-firmware findings on
SQ6EMM's work (MIT); IC-705 board and release findings in part on BI1BIF's notes; the
cross-version analyses, CI-V table reads and emulator results on the four Emulator sessions'
work. Specifications are summarised from Icom's manuals and service manuals, listed in
[../SOURCES.md](../SOURCES.md).
