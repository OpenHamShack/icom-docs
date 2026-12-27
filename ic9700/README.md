# IC-9700

The Icom IC-9700 is a 144, 430 and 1200 MHz all-mode transceiver (SSB, CW, RTTY, AM, FM, D-STAR
DV, and DD data on 1200 MHz) with two simultaneous receivers, a satellite mode, a 4.3-inch touch
screen with a real-time spectrum scope, and LAN, USB and SD-card connections. It came out in
early 2019 (first Japanese firmware 1.02, February 2019). Inside it is a software-defined radio:
the antenna signal is sampled directly on 144 and 430 MHz and at an IF on 1200 MHz, and a Cyclone
V FPGA does all the signal processing. Its main processor is the Renesas RZ/A1H shared by all
four radios in this set, running Keil RTX; around it sit a TI C5517 DSP for D-STAR, an STM32 sub
CPU, a Lattice CPLD and an RL78 front-panel MCU. The archive contains 37 regional firmware
builds, all decoded. The original 31-build corpus booted in the emulator. The six additional
E builds were checked statically. Icom's service manual documents the board. The main remaining
signal-chain questions are which of the FPGA's receive-control words act on the audio, and DD
receive: DD transmit runs on the main CPU's SCIF6, but its receive path and the Ethernet bridge are
untraced.
The 9700 Emulator session's fourteen-part study of the main firmware maps its tasks,
CI-V, settings, calibration, storage, network and updater ([firmware.md](firmware.md)).

## At a glance

| | |
|---|---|
| Model code | SX-3913 (service strings), CI-V address `A2h` |
| Main CPU | IC101 Renesas R7S721001 (RZ/A1H, Cortex-A9, 10 MB on-chip RAM), 48 MHz crystal, 8 MiB SDRAM |
| Signal processing | IC7601 Intel Cyclone V E 5CEFA9F23I7N, between IC7501 LTC2156-14 (dual 14-bit ADC, 196.608 MHz inferred) and IC7201 DAC3482 (dual 16-bit DAC, 1179.648 MHz); no IF DSP |
| Reference | X8601, 49.152 MHz, ±0.5 ppm; AD9518-1 clock generator; [REF IN 10MHz] for calibration |
| D-STAR | IC502 TI TMS320C5517, Icom's "DV DSP" (vocoder and GMSK modem), on RSPI0 |
| Sub CPU | IC311 STM32F030C6, Icom's "sub CPU", on SCIF3 (housekeeping, TX state) |
| Glue | IC301 Lattice LCMXO256C CPLD on CS2: FPGA configuration, serial-bus strobes |
| Front panel | IC501 Renesas RL78/G14 R5F104LCAFB on the display unit, SCIF4; UC6528 touch controller |
| Flash | IC181 S25FL127S 16 MiB (boot, A/B slots); IC331 S25FL127S 16 MiB (DV DSP and FPGA images) |
| EEPROM | IC191, IC192 GT24C1024, 256 KiB in all (settings, alignment) |
| Connectivity | USB hub TUSB2046 with two CP2102N bridges and a PCM2901 codec; LAN8710 Ethernet PHY; [REMOTE], [DATA] (RS-232), [ACC] |
| JTAG | J101, a populated 10-way socket on the main CPU, untried |

## Versions

The service manual (S-15513XZ-C1, cover and p. 1-1; **confirmed (manual)**) lists six versions,
which differ only in their band edges. Output power is the same in all of them: 100 W on 144 MHz,
75 W on 430 MHz and 10 W on 1200 MHz, with AM at a quarter.

| Version | 144 MHz | 430 MHz | 1200 MHz |
|---|---|---|---|
| USA (#12), EXP (#19) | 144–148 | 430–450 | 1240–1300 |
| EUR (#13) | 144–146 | 430–440 | 1240–1300 |
| KOR (#18) | 144–146 | 430–440 | 1260–1300 |
| ITA/ITR (#15) | 144–146 | 430–434, 435–438 | 1240–1245, 1270–1298 |
| TPE (#17) | 144–146 | 430–432 | 1260–1265 |

The ranges are the same for receive and transmit. The Japanese domestic model is not in this
manual; it takes the J firmware stream, and every other version takes the E stream (**inferred**).
How a unit holds its version is described in [eeprom.md](eeprom.md), "The destination byte", which
deliberately gives no way to change it.

## Firmware held

The 18 global E builds are 1.05, 1.06, 1.10, 1.11, 1.13, 1.20, 1.21, 1.23, 1.24, 1.30, 1.31,
1.32, 1.40–1.44 and 1.50. The 19 Japanese J builds are 1.02, 1.03, 1.05, 1.06, 1.10, 1.11,
1.13, 1.20, 1.21, 1.24, 1.30–1.32, 1.40–1.44 and 1.50. Icom released 1.50 in both regions on
21 August 2025. The latest complete byte map, hashes and DSP/FPGA findings are in the
[firmware audit](firmware.md#current-release-and-complete-file-map).


## How far the work has got

| Area | State |
|---|---|
| Update container | fully decoded (SQ6EMM's format and decoder); every byte of every file accounted for; descrambling seeds explained |
| Boot chain and slots | known and exercised in the emulator, including power cuts at every step of an update |
| Bootstrap | identical in all 37 regional builds |
| Memory map, peripherals | mapped for E1.50; anchors carried through the original 31-build corpus |
| CI-V | the command table read from the original 31-build corpus and set against Icom's guide; all four ports traced in the firmware; run in the emulator on [REMOTE], USB (A) and the LAN; Hamlib and WSJT-X run over emulated USB |
| Front panel | protocol, register map and key codes; driven in the emulator |
| Audio | the SSIF streams mapped; receive and transmit audio in the emulator |
| FPGA | bitstream decoded with Mistral, memory tables read, two soft CPUs (5×32 system + 2×32 DSP clock) disassembled as Nios II, the CS1 window and the receive-control words mapped ([firmware.md](firmware.md)); not runnable in an emulator, but the stock FPGA has been driven on a real radio by OpenHamShack's replacement firmware |
| DV DSP | images and link decoded; the link answered in the emulator; vocoder not examined |
| Settings | the whole EEPROM map; seven signatures across releases; the 206-byte alignment record at `0x3fd00`, which **no stock backup route copies** |
| LAN | the RS-BA1 server read in the firmware and run in the emulator; a clean-room client matched the emulator on the real radio (23 Nov 2026) |
| Custom firmware | SQ6EMM's patched 1.50 and ICAP apps installed, run and removed in the emulator; FT8 decodes and transmits |
| Real radio | no firmware, EEPROM or alignment change made to one by this project; on 23 Nov 2026 read-only commands and reversible set-and-restore over the LAN on GM4BRI's own radio, no transmission |

## Where to read next

This radio's pages:

- [hardware.md](hardware.md): the overview of the hardware: units, chips, buses, connectors and
  pin-outs, clocks, power
- [hardware-reference.md](hardware-reference.md): the detailed hardware a replacement firmware
  drives: the clock tree, power key, power-off sequence, DV DSP and its boot flash, FPGA
  configuration, and the transmit hardware (slow DAC, ALC/APC, meters, PA temperature)
- [signal-chain.md](signal-chain.md): RF, ADC, FPGA, DAC, the audio streams, the scope, DV
- [firmware.md](firmware.md): the update file, both flashes, memory-map additions, the unit check,
  all 37 regional builds
- [firmware-implementation.md](firmware-implementation.md): the control contracts at register
  level: the DV DSP link, the FPGA's soft CPUs, and transmit from key-up to protection
- [eeprom.md](eeprom.md): settings blocks and layouts, what resets do, the adjust mode
- [civ.md](civ.md): ports, settings and quirks; [civ-commands.md](civ-commands.md): every command
  in the firmware, release by release; [civ-set-items.md](civ-set-items.md): every SET-menu item
  that CI-V `1A 05` reads and writes
- [front-panel.md](front-panel.md): panel hardware, register file, key codes, panel firmware
- [backup-and-recovery.md](backup-and-recovery.md): backups, safe updating, recovery with the risk
  of each step
- [emulator.md](emulator.md): the `icom-ic9700` machine, how to run it, what works, gaps
- [open-questions.md](open-questions.md): every unknown, and the 27 claims sent for testing with
  their results

The family pages these build on:

- Hardware: [../common/hardware/rza1h.md](../common/hardware/rza1h.md),
  [../common/hardware/peripheral-map.md](../common/hardware/peripheral-map.md),
  [../common/hardware/flash-eeprom.md](../common/hardware/flash-eeprom.md),
  [../common/hardware/debug-access.md](../common/hardware/debug-access.md),
  [../common/hardware/display.md](../common/hardware/display.md)
- Firmware: [../common/firmware/container-format.md](../common/firmware/container-format.md),
  [../common/firmware/boot-chain.md](../common/firmware/boot-chain.md),
  [../common/firmware/update-mechanism.md](../common/firmware/update-mechanism.md),
  [../common/firmware/memory-map.md](../common/firmware/memory-map.md),
  [../common/firmware/rtos-and-tasks.md](../common/firmware/rtos-and-tasks.md),
  [../common/firmware/settings-eeprom.md](../common/firmware/settings-eeprom.md),
  [../common/firmware/ui-and-graphics.md](../common/firmware/ui-and-graphics.md)
- Links between processors: [../common/links/fpga-link.md](../common/links/fpga-link.md),
  [../common/links/dsp-protocol.md](../common/links/dsp-protocol.md),
  [../common/links/front-panel.md](../common/links/front-panel.md),
  [../common/links/multi-cpu-images.md](../common/links/multi-cpu-images.md)
- CI-V: [../common/civ/overview.md](../common/civ/overview.md),
  [../common/civ/command-reference.md](../common/civ/command-reference.md),
  [../common/civ/civ-engine.md](../common/civ/civ-engine.md),
  [../common/civ/undocumented.md](../common/civ/undocumented.md)
- Modifying and recovering: [../common/modding/sq6emm.md](../common/modding/sq6emm.md),
  [../common/modding/patch-pipeline.md](../common/modding/patch-pipeline.md),
  [../common/modding/risks.md](../common/modding/risks.md)
- Tools: [../common/tools/emulators.md](../common/tools/emulators.md),
  [../common/tools/web-panels.md](../common/tools/web-panels.md),
  [../common/tools/re-workflow.md](../common/tools/re-workflow.md)
- Documents: [../SOURCES.md](../SOURCES.md)

## Naming caution

Icom's **sub CPU** is the unit on SCIF3 (most likely IC311, the STM32), and Icom's **DV DSP** is
the unit on RSPI0 (IC502, the C5517). The earliest emulator notes and one model file had these the
other way round; Icom's own version dialogs settle it. These pages use Icom's names throughout.

## Evidence

| Claim | Source | Confidence |
|---|---|---|
| Bands, modes, receivers, memories, stability | Icom, *IC-9700 Service Manual* S-15513XZ-C1 (March 2019), specifications (PDF pages 4–6) | confirmed |
| Parts | SM parts lists (PDF pages 22–23, 41) | confirmed |
| Clock rates | SM block diagram (PDF page 70); see [hardware.md](hardware.md) | confirmed (labels), ADC pairing inferred |
| Model code `SX3913` | firmware strings (bootstrap tag, settings signature); [../common/civ/overview.md](../common/civ/overview.md) | confirmed |
| Address `A2h` | Icom, *IC-9700 Basic Manual* A7508H-1EX-7 (January 2026), p. 8-16 | confirmed |
| Releases held, dates | the release pages saved with each file; [firmware.md](firmware.md) | confirmed |
| State of each area | the pages linked in the table | as stated there |

Credits: the IC-9700's firmware analysis and emulator are the 9700 Emulator session's work
(icom-emu, MIT), on jeskko's IC-7300 emulator and notes (MIT). The update format, decoder, flash
layout and custom firmware are SQ6EMM's (MIT). The IC-9700 DMR desk study (internal reverse-engineering notes)
supplied the first architecture reading. BI1BIF's IC-705 traces underpin the family pages these
build on.
