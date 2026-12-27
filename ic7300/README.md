# Icom IC-7300

The IC-7300 (2016) is Icom's 100 W HF, 50 MHz and (in some markets) 70 MHz transceiver, and the
first direct-sampling SDR in its amateur range: the antenna signal is digitised straight after the
filters and the rest is done in an FPGA and a DSP. Inside, Icom's project code is **SX-3765**, and
it appears everywhere: in the firmware's version tags, the slot marker, the EEPROM signatures, the
adjust-mode password and the front-panel MCU's marking. Of the four radios in this documentation it
is the most thoroughly understood. jeskko's reverse engineering began with it, so its firmware
format, boot chain, updater, CI-V engine, DSP and FPGA links, front-panel protocol and much of its
EEPROM are traced. Its emulator boots every official release from 1.11 to 1.42 (the latest, E1.43,
has not yet been booted in it) and is driven by real ham software.
Its hardware is checked against Icom's service manual (S-15218XZ-C1), held since 23 November 2026.
What is missing is any modification or JTAG session on a real radio.

## At a glance

| | |
|---|---|
| Coverage | RX 0.03–74.8 MHz; TX on the amateur bands 1.8–50 MHz and 70 MHz by version; 100 W (50 W on 70 MHz) |
| Architecture | direct sampling; FPGA down-conversion to a 36 kHz digital IF; DSP demodulation |
| Main CPU | Renesas RZ/A1H, IC301 R7S721000VCFP (Cortex-A9, 10 MB on-chip RAM), 48 MHz crystal |
| Boot flash | IC391 EN25Q64, 8 MiB, A/B slots |
| EEPROM | IC351 GT24C128B, 16 KiB |
| IF-DSP | IC901 TI TMS320C6745, self-booting from its own 4 MiB flash IC902 |
| FPGA | IC1351 Intel Cyclone IV E EP4CE55, configured by the DSP |
| TX DAC | IC1331 ISL5857 |
| Front-panel MCU | IC501 Renesas RL78/G14 R5F104LCAFB ("SX-3765C-1") |
| Display | 4.3-inch 480 × 272 TFT, resistive touch (UC6528), driven by the CPU's VDC5 and OpenVG |
| Interfaces | [REMOTE] CI-V jack; USB (CP2102 COM port, PCM2901 sound card, TUSB2046 hub); ACC; SD card; no LAN |
| RTOS | Keil RTX |
| CI-V | address `94h`; 143 command entries in 1.42, 13 of them undocumented |
| Debug | JTAG socket J491 (JST 10FLT), live from power-on, no unlock |
| Firmware releases held | eleven: 1.11, 1.12, 1.13, 1.14, 1.20, 1.21, 1.30, 1.40, 1.41, 1.42 (internal `SX3765 V4.96-000`) and E1.43 (latest; its DSP Program, DSP Data and FPGA are byte-identical to 1.42's) |

## How far the work goes

| Area | State |
|---|---|
| Update container | fully accounted for in every release; repacks byte-exact; MD5 only, no signature |
| Boot chain and slots | traced and emulated, including Icom's own updater writing slot B and restarting |
| Main image | RTOS and tasks catalogued; UI, menus, bitmaps and fonts mapped; CI-V tables read for the ten releases from 1.11 to 1.42 (E1.43 not yet run through the table reader); E1.43's control contracts traced statically on [firmware-implementation.md](firmware-implementation.md) |
| DSP link | decoded from both ends (the main CPU's driver and the DSP's own program) |
| FPGA link | the scope protocol decoded; the bitstream itself is opaque |
| Front panel | protocol, register file, key codes and calibration decoded; the panel MCU's own firmware not found |
| EEPROM | format signatures, conversion and downgrade behaviour; all four settings regions, the eight operating-state slots and the adjustment block placed; most field-by-field contents still open |
| Hardware | parts, pins, nets and values checked against the service manual; the RF ADC is the one part it does not name |
| Calibration | every stored adjust item is in the `0x3ec0` adjustment block, located and typed; how the factory sets each value is not seen on a radio |
| Emulation | the ten releases from 1.11 to 1.42 boot (E1.43 not yet tried); CI-V, USB, live RF, SD, updater, power, the internal tuner and the JTAG rehearsal work; exact timing now runs faster than real time and can be paced to it. DSP and FPGA are behavioural models |
| Modification | a recipe engine (fwmod) for band plan, start-up logo, menu labels and the homebrew loader, with a restricted, off-by-default general-coverage transmit recipe; homebrew apps with TrueType text, MENU tiles and a guarded transmit path. All in the emulator only |
| Real radio | nothing modified or flashed yet; the JTAG pin-out is confirmed from the service manual but not yet metered on a radio |

## The IC-7300MK2

Icom's IC-7300MK2 (2025) is treated here as a different radio. It adds LAN (CI-V, audio and NTP),
HDMI output, USB-C and receive-antenna I/O, changes the CI-V address to `B6h` and renumbers the
`1A 05` menu items. Its 1.02 firmware lists the same four components as the original (Main 1.02,
DSP Program 1.01, DSP Data 1.00, FPGA 1.01). Whether it keeps the same processors is **unknown**
until an MK2 update file or board is examined ([open-questions.md](open-questions.md), claim 12). Nothing on these pages should be assumed to
apply to it.

## Where to read next

**This radio**

- [hardware.md](hardware.md): boards, parts, the main CPU's pins, the diode matrix, connectors, clocks and power
- [hardware-reference.md](hardware-reference.md): the detailed hardware reference (IC census, rail tree, RF path, pin and MMIO highlights, service adjustments, failure behaviour); it wins where the older pages disagree
- [firmware-implementation.md](firmware-implementation.md): the firmware's control contracts, subsystem by subsystem, at E1.43 addresses (the other pages use 1.42's; [firmware.md](firmware.md#memory-map-deltas-from-the-family-skeleton) gives the conversion)
- [signal-chain.md](signal-chain.md): the receive and transmit paths, rates and formats
- [firmware.md](firmware.md): the release contents, slots, memory-map deltas, version numbers and every release's changes
- [firmware-audit.md](firmware-audit.md) gives the full 1.42 byte map, DSP load records, FPGA identity and digital-mode boundaries.
- [eeprom.md](eeprom.md): the settings and calibration map, layouts and downgrades, resets and the adjust mode
- [civ.md](civ.md): transports, address and quirks
- [civ-commands.md](civ-commands.md): every CI-V command in the firmware, release by release
- [civ-set-items.md](civ-set-items.md): the SET-menu items CI-V `1A 05` reads and writes, and the items studied here
- [front-panel.md](front-panel.md): the panel MCU, keys, timing and power-on combinations
- [backup-and-recovery.md](backup-and-recovery.md): what to back up, updating safely, recovering a dark radio
- [emulator.md](emulator.md): the IC-7300 machine, how to run it, and its gaps
- [open-questions.md](open-questions.md): every known unknown, and the results of the claims tested

**The family pages the IC-7300 leans on**

- Hardware: [rza1h.md](../common/hardware/rza1h.md), [peripheral-map.md](../common/hardware/peripheral-map.md), [flash-eeprom.md](../common/hardware/flash-eeprom.md), [debug-access.md](../common/hardware/debug-access.md), [display.md](../common/hardware/display.md)
- Firmware: [container-format.md](../common/firmware/container-format.md), [boot-chain.md](../common/firmware/boot-chain.md), [update-mechanism.md](../common/firmware/update-mechanism.md), [memory-map.md](../common/firmware/memory-map.md), [sd-card.md](../common/firmware/sd-card.md), [ui-and-graphics.md](../common/firmware/ui-and-graphics.md)
- Links: [dsp-protocol.md](../common/links/dsp-protocol.md), [fpga-link.md](../common/links/fpga-link.md), [front-panel.md](../common/links/front-panel.md), [multi-cpu-images.md](../common/links/multi-cpu-images.md)
- CI-V: [overview.md](../common/civ/overview.md), [command-reference.md](../common/civ/command-reference.md), [undocumented.md](../common/civ/undocumented.md), [civ-engine.md](../common/civ/civ-engine.md)
- Modding: [patch-pipeline.md](../common/modding/patch-pipeline.md) (the GM4BRI logo), [homebrew-sdk.md](../common/modding/homebrew-sdk.md), [risks.md](../common/modding/risks.md)
- Tools: [emulators.md](../common/tools/emulators.md), [web-panels.md](../common/tools/web-panels.md), [re-workflow.md](../common/tools/re-workflow.md)
- Sources: [../SOURCES.md](../SOURCES.md)

## Disagreements and open points

- **The service manual corrects jeskko's notes in places** (the reset detector's designator, the
  latch strobes, `DRESH`, the clock chain, the tuner and SD pin order). The old readings are listed
  on [hardware.md](hardware.md), "Disagreements". The manual held is a third-party copy; see
  [../SOURCES.md](../SOURCES.md).
- **No CI-V Reference Guide** exists for the original IC-7300; Icom's official command set is the
  Full Manual's section 19 plus the firmware information sheets.
- The rest are on [open-questions.md](open-questions.md).

## Evidence

| Claim | Source | Confidence |
|---|---|---|
| Coverage, power, receive system, RTX licence | Icom, *IC-7300 Full Manual*, A7292-4EX-11 (August 2021), "Features" and pp. 16-2, 16-3 | confirmed |
| Parts | IC-7300 Service Manual (S-15218XZ-C1), parts lists, PDF pages 22–40 (first surveyed by jeskko, icom-emu `notes/ic7300-hardware.md`) | confirmed |
| Releases held, internal version; E1.43's DSP-side components identical to 1.42's | [firmware.md](firmware.md); firmware study of E1.43; [../common/firmware/container-format.md](../common/firmware/container-format.md) | confirmed |
| CI-V counts | [civ-commands.md](civ-commands.md) | confirmed (static) |
| MK2 changes, address, 1.02 components | Icom, *IC-7300MK2 CI-V Reference Guide*, A7841-8EX (October 2025); Icom Japan IC-7300MK2 brochure (August 2025); Icom America firmware page 4519 (13 November 2025) | confirmed |
| State of the work | the pages linked above | as marked there |

Credits: the IC-7300 reverse engineering, the emulator machine and the homebrew SDK are jeskko's
(icom-emu, MIT). The emulator's later work (release coverage, CI-V, USB, live RF, power, recovery)
is the 7300 Emulator session's. The `1A` service codes were first described by SQ6EMM (MIT). BI1BIF's
IC-705 traces informed the family pages these link to. Specifications are summarised from Icom's
manuals.
