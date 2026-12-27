# Icom radios: hardware and firmware reference

> **Public edition.** Reverse-engineering reference documentation for the Icom
> IC-7300, IC-9700, IC-705 and IC-7610 transceivers, maintained by the
> OpenHamShack project and licensed under [CC BY-SA 4.0](LICENSE).
>
> No Icom firmware, manual, schematic, or firmware image is included or
> redistributed here. What is documented are facts — memory addresses,
> protocols, register and pin maps, and measurements — established by reverse
> engineering and from public documents. Firmware behaviour is *described*,
> never reproduced. "Icom" and the radio model names are trademarks of Icom
> Inc.; this project is not affiliated with or endorsed by Icom.


This is a reference for four Icom transceivers that share one design underneath: the IC-7300
(2016), the IC-7610 (2017), the IC-9700 (2019) and the IC-705 (2020). All four run their main
firmware on the same Renesas RZ/A1H processor, update themselves from the same family of
`.dat` file, boot through the same bootstrap and A/B slot scheme, and answer CI-V through the
same command engine. That common ground is why they are documented together: a fact found on
one radio is very often true of the others, and where it is not, the difference is itself
informative. The set covers the boards and buses, the update container and boot chain, the
memory maps and the RTOS, the settings EEPROM and calibration, the CI-V engine and its tables,
the links to the DSPs, FPGAs and front panels, every firmware release, how to back up and
recover a radio, how firmware is modified, and the emulators that let all of this be tried
without touching a radio.

The firmware audits also cover the ID-5100 and ID-51 PLUS. Their RX-family
main processors and dedicated digital-voice hardware differ from the RZ/A1H
models. Use the [digital-mode boundaries](common/modding/digital-mode-boundaries.md)
comparison to locate the processor, signal path and remaining tests for a new mode.
The [resource coverage recheck](common/firmware/recheck-coverage.md) indexes the
assets found beyond each main program and records the remaining firmware gaps.

It is written for two kinds of reader. The first is the **capable radio amateur**: someone who
owns one of these radios, writes or configures software for it, and wants to know what an
update, a reset or a modification really does before doing it. The second is the **reverse
engineer**: someone reading the firmware, building an emulator or a patch, who needs addresses,
formats and protocols and needs to know how far each one can be trusted. Neither is assumed to
have read the other pages first; each page opens with a summary that says why its subject
matters.

## How to read it

### The evidence marks

Every non-obvious claim carries one of three marks, either in the text or in the page's
**Evidence** table at the foot. The marks are there because much of this material was found by
reading firmware rather than documents, and a reader deciding whether to act on a fact needs to
know how it was established.

| Mark | Meaning | What you can do with it |
|---|---|---|
| **confirmed** | Observed directly: stated in an Icom or vendor document and consistent with the firmware, read from the code or the bytes, or seen happening when the real firmware runs in an emulator | rely on it, within the qualifier |
| **inferred** | Reasoned from naming, numbering, sizes, wiring or analogy with a sister radio, but not exercised or read in full | use it as a working assumption, and check before anything irreversible |
| **unknown** | Not established; the page says what would settle it | treat as open; the radio's `open-questions.md` collects these |

A qualifier in brackets says how a confirmation was made, because the kinds differ in weight:
**(static)** read from code or data without running it; **(structural)** read from the layout of
an FPGA bitstream — the fabric's cells, pins, clock domains and routing — rather than from CPU
code; **(emulator)** seen in an icom-emu run
of stock firmware; **(secondary)** reported by a source that read a document not held here (the
main case was the IC-7300 service manual through jeskko's notes, until a copy was obtained on
23 November 2026; a few IC-7300 facts not yet re-read keep the mark); **(SQ6EMM)**, **(BI1BIF)** taken
from that author's published work and not re-checked; **(bytes)** checked in the release file
itself. "Rehearsed in the emulator only" means a procedure has run end to end against emulated
hardware and never against a real radio. A growing number of facts, chiefly on the IC-9700, now
carry **confirmed (radio)**: the RS-BA1 LAN runs below, and a first-silicon session on GM4BRI's
own IC-9700 (E1.50, 2 Dec 2026) that confirmed the standby-not-reset power behaviour, the USB
CI-V port, the slot-switch-every-update rule, the audio DMA channels and more. Most of the set is
still emulator- and static-confirmed, not yet checked on a radio. The first exception to the marks above is the LAN protocol,
[common/civ/rs-ba1.md](common/civ/rs-ba1.md), which adds **confirmed (radio)** for what GM4BRI
measured on his own IC-9700 with his own clients (each with its commit), and **reported
(*source*)** for what comes from wfview, kappanhang, Hamlib or other public work and has not been
checked here. **Reported (*source*)** is used in the same sense wherever a page takes a claim
from an independent third-party repository that this project's evidence does not confirm, such
as VK3TR's HB-7300 or zarthur's `ic-7300_firmware` on the IC-7300 pages; such a claim is never
stated as fact, and a testable one is listed in the radio's `open-questions.md`.

### "Disagreements and open points"

Every page ends its body with a section of this name. Sources disagree often: jeskko's notes
and the later emulator notes, SQ6EMM's documents and the firmware, Icom's own release pages and
the files they serve, and earlier versions of these pages. The rule is not to pick silently.
Each disagreement is stated with both positions, which one the page follows, and why. Items
that are simply not known yet are listed there too, so that the body text can stay readable.

### How sources are cited

- **Icom and vendor documents** by title, document number and page: for example *IC-9700
  Service Manual* S-15513XZ-C1, PDF page 22. [SOURCES.md](SOURCES.md) gives the edition and
  date of every one used and lists those known to exist but not held. The documents themselves
  are kept privately; they are cited, summarised and tabulated here, never copied.
- **Repositories** by repository, path and line: icom-emu `notes/ic7300-hardware.md:20-28`, or
  `feature/7610-fw:machines/ic7610/hw/ic7610.c` for a file on a branch. SQ6EMM's repositories are
  cited by file and section, with the commit read given on
  [common/modding/sq6emm.md](common/modding/sq6emm.md).
- **Emulator sessions' handovers and test results** by session, date and section: "IC-9700
  session handover, 22 Nov 2026, §2". These are the reports the four radio sessions sent to this
  project; their underlying evidence is in icom-emu.
- **Firmware addresses** with the release they belong to (`0x2001b648` in E1.40), because almost
  nothing keeps its address from one release to the next.
- **Other pages** by relative link. A common page holds the comparison across the four radios
  and links to each radio's page for detail; a radio page summarises its column and links back.

No firmware bytes are in this repository, and none should ever be added. Version strings,
addresses, sizes, magic numbers and short identifiers are given as facts.

## Start here

**An owner who wants to back up, update or recover a radio.** Read your radio's `README.md`
for the parts and what is known, then
[common/modding/risks.md](common/modding/risks.md) for what can and cannot go wrong, then your
radio's `backup-and-recovery.md` for the routine in order. The background is in
[common/firmware/update-mechanism.md](common/firmware/update-mechanism.md) (what an interrupted
update does), [common/firmware/settings-eeprom.md](common/firmware/settings-eeprom.md) (why a
downgrade can wipe settings, and why the EEPROM is the one thing no file restores) and
[common/firmware/sd-card.md](common/firmware/sd-card.md) (what the SD-card saves do and do not
hold). Read the warning at the top of
[common/civ/undocumented.md](common/civ/undocumented.md) before sending any command you found
on the internet.

**Someone writing CI-V software.** Start with
[common/civ/overview.md](common/civ/overview.md) (framing, addresses, transceive, transports and
baud rates), then [common/civ/command-reference.md](common/civ/command-reference.md) to see which
commands exist on which radio, then your radio's `civ.md` for its quirks and `civ-commands.md`
for its complete table, read from the firmware. Icom's CI-V Reference Guides remain the source
for data formats. An emulated IC-7300 with CI-V over TCP and `rigctld` is described in
[common/tools/web-panels.md](common/tools/web-panels.md), and is a safe place to test.

**A developer adding a digital mode.** Compare the
[DSP, FPGA and sample paths](common/modding/digital-mode-boundaries.md), then
read the model's updater map and signal chain. The maps identify the components
present in the public update and distinguish decoded firmware from opaque
configuration data.

**A reverse engineer.** Start with
[common/family-overview.md](common/family-overview.md), then the chip
([common/hardware/rza1h.md](common/hardware/rza1h.md),
[common/hardware/peripheral-map.md](common/hardware/peripheral-map.md)), then the firmware path in
the order the radio meets it:
[container-format.md](common/firmware/container-format.md),
[boot-chain.md](common/firmware/boot-chain.md),
[memory-map.md](common/firmware/memory-map.md),
[rtos-and-tasks.md](common/firmware/rtos-and-tasks.md). The method and tools are in
[common/tools/re-workflow.md](common/tools/re-workflow.md) and
[common/tools/emulators.md](common/tools/emulators.md). Each radio's `open-questions.md` lists
what is not known and what would settle it, which is the quickest way to find useful work.
[GLOSSARY.md](GLOSSARY.md) explains the terms.

## Contents

### Top level

- [README.md](README.md): this index.
- [GLOSSARY.md](GLOSSARY.md): every term a reader meets, with a link to the page that explains it.
- [SOURCES.md](SOURCES.md): the official documents used, by edition and date, and those known but not held.

### common/: what the family shares

- [common/family-overview.md](common/family-overview.md): the four radios side by side, and the findings that hold across all of them.

**Hardware**

- [common/hardware/rza1h.md](common/hardware/rza1h.md): the RZ/A1H as Icom fit it: parts, clocks, on-chip RAM, caches, boot, the IC-7610's two CPUs.
- [common/hardware/peripheral-map.md](common/hardware/peripheral-map.md): which SCIF, RSPI, RIIC, SSIF, DMA and timer channel carries what, per radio.
- [common/hardware/flash-eeprom.md](common/hardware/flash-eeprom.md): every flash and EEPROM part, its size in bits and bytes, what it holds and who writes it.
- [common/hardware/debug-access.md](common/hardware/debug-access.md): JTAG sockets, the other processors' debug ports, consoles and boot straps.
- [common/hardware/display.md](common/hardware/display.md): VDC5, the panels, OpenVG and touch, and the IC-7610's separate display CPU.

**Firmware**

- [common/firmware/container-format.md](common/firmware/container-format.md): the `.dat` update container, both generations, LZSS, the autokey scrambling and the MD5s.
- [common/firmware/boot-chain.md](common/firmware/boot-chain.md): boot ROM, bootstrap, slot marker, A/B slots and SQ6EMM's loader.
- [common/firmware/update-mechanism.md](common/firmware/update-mechanism.md): the SD-card update step by step, what is checked, and what an interruption does.
- [common/firmware/memory-map.md](common/firmware/memory-map.md): the address space, the four radios side by side, flash maps and RAM use.
- [common/firmware/rtos-and-tasks.md](common/firmware/rtos-and-tasks.md): Keil RTX, the ticks, the tasks, inter-task communication and interrupts.
- [common/firmware/settings-eeprom.md](common/firmware/settings-eeprom.md): settings signatures, layouts, conversion and downgrades, calibration and resets.
- [common/firmware/sd-card.md](common/firmware/sd-card.md): the card as the owner and the firmware see it, and a backup routine.
- [common/firmware/ui-and-graphics.md](common/firmware/ui-and-graphics.md): menus, fonts, icons, start-up screens, band plans and the scope's state.
- [common/firmware/version-history.md](common/firmware/version-history.md): every release of all four radios and what the cross-version analyses found.

**Links between processors**

- [common/links/dsp-protocol.md](common/links/dsp-protocol.md): the main CPU to DSP command protocol, the DV DSP link, and where each radio does its DSP.
- [common/links/fpga-link.md](common/links/fpga-link.md): how each FPGA is configured and how the main CPU talks to it.
- [common/links/front-panel.md](common/links/front-panel.md): the panel MCU, its register-file protocol, and the IC-705's different arrangement.
- [common/links/multi-cpu-images.md](common/links/multi-cpu-images.md): every other processor's image: where it is in the file, where it goes, how its version is checked.

**CI-V**

- [common/civ/overview.md](common/civ/overview.md): framing, addresses, transceive, transports and baud rates.
- [common/civ/command-reference.md](common/civ/command-reference.md): the family command table, one column per radio, read from the firmware.
- [common/civ/undocumented.md](common/civ/undocumented.md): commands in the firmware but not in Icom's guides, including the dangerous service block.
- [common/civ/civ-engine.md](common/civ/civ-engine.md): how the firmware dispatches CI-V: the two tables, their growth, reply framing.
- [common/civ/rs-ba1.md](common/civ/rs-ba1.md): the RS-BA1 LAN protocol: ports, packets, log-in and streams, the firmware's server, a server checklist and an annotated session.

**Modifying firmware**

- [common/modding/patch-pipeline.md](common/modding/patch-pipeline.md): building a patched image end to end, with the GM4BRI start-up logo as the worked example.
- [common/modding/sq6emm.md](common/modding/sq6emm.md): SQ6EMM's patch, A/B bootloader and ICAP apps for the IC-9700 and IC-705.
- [common/modding/digital-mode-boundaries.md](common/modding/digital-mode-boundaries.md) compares the signal paths and firmware integration points for all six models.
- [common/modding/homebrew-sdk.md](common/modding/homebrew-sdk.md): jeskko's loader firmware and C app SDK for the IC-7300.
- [common/modding/risks.md](common/modding/risks.md): what can brick each radio, how each failure is recovered, and a safe order of work.

**Tools**

- [common/tools/emulators.md](common/tools/emulators.md): icom-emu's machines, how to run them, and what they have proved.
- [common/tools/web-panels.md](common/tools/web-panels.md): fpctl, the web panels, CI-V over TCP, rigctld, USB and live RF.
- [common/tools/re-workflow.md](common/tools/re-workflow.md): Ghidra, the scripts and the method behind every "confirmed (static)".
- [common/tools/real-radio-tests.md](common/tools/real-radio-tests.md): a graded plan of safe tests that turn emulator and static findings into "confirmed (radio)", with the results log.

### ic7300/: IC-7300

- [ic7300/README.md](ic7300/README.md): the radio at a glance, how far the work goes, and the IC-7300MK2.
- [ic7300/hardware.md](ic7300/hardware.md): boards, parts, CPU pins, the diode matrix, connectors (with J491's pin-out), clocks and power, checked against the service manual.
- [ic7300/signal-chain.md](ic7300/signal-chain.md): direct sampling, the FPGA, the 36 kHz IF and the DSP; rates and formats.
- [ic7300/firmware-audit.md](ic7300/firmware-audit.md) maps every byte of 1.42 and the C6745 loader, DSP Data and FPGA payload.
- [ic7300/firmware.md](ic7300/firmware.md): release contents, slots, memory-map deltas, versions and every release's changes.
- [ic7300/eeprom.md](ic7300/eeprom.md): the settings and calibration map, layouts, downgrades, resets and the adjust mode.
- [ic7300/civ.md](ic7300/civ.md): transports, address and the quirks that catch programs out.
- [ic7300/civ-commands.md](ic7300/civ-commands.md): every CI-V command in the firmware, release by release, and the `1A 05` menu.
- [ic7300/front-panel.md](ic7300/front-panel.md): the RL78 panel MCU, keys, timing and power-on key combinations.
- [ic7300/backup-and-recovery.md](ic7300/backup-and-recovery.md): what to back up, updating safely, and JTAG recovery of a dark radio.
- [ic7300/emulator.md](ic7300/emulator.md): the IC-7300 machine, how to run it, and its gaps.
- [ic7300/open-questions.md](ic7300/open-questions.md): every known unknown, and the results of the claims tested.

### ic9700/: IC-9700

- [ic9700/README.md](ic9700/README.md): the radio at a glance, the 37 regional builds held, how far the work goes, and Icom's unit names.
- [ic9700/hardware.md](ic9700/hardware.md): units, chips, buses, connectors and pin-outs, clocks and power, from the service manual.
- [ic9700/signal-chain.md](ic9700/signal-chain.md): RF, ADC, the Cyclone V, DAC, the audio streams, the scope and DV.
- [ic9700/firmware.md](ic9700/firmware.md): the update file, both flashes, memory-map additions, the unit check and all 37 regional builds.
- [ic9700/eeprom.md](ic9700/eeprom.md): the five settings blocks, seven layouts, what resets do, and the adjust mode.
- [ic9700/civ.md](ic9700/civ.md): ports, settings and quirks.
- [ic9700/civ-commands.md](ic9700/civ-commands.md): every CI-V command in the firmware, release by release.
- [ic9700/front-panel.md](ic9700/front-panel.md): panel hardware, the RL78, the register file, key codes and panel firmware.
- [ic9700/backup-and-recovery.md](ic9700/backup-and-recovery.md): backups, safe updating and recovery, with the risk of each step.
- [ic9700/emulator.md](ic9700/emulator.md): the `icom-ic9700` machine, how to run it, what works and the gaps.
- [ic9700/open-questions.md](ic9700/open-questions.md): every unknown, and the claims sent for testing with their results.

### ic705/: IC-705

- [ic705/README.md](ic705/README.md): the radio at a glance, its chip set, the 24 releases held and how far the work goes.
- [ic705/hardware.md](ic705/hardware.md): boards and versions, chips, buses, connectors, clocks and power.
- [ic705/signal-chain.md](ic705/signal-chain.md): RF, IF, converters, the Cyclone 10, the SHARC IF DSP and the DV DSP.
- [ic705/firmware-architecture.md](ic705/firmware-architecture.md) covers the complete E/J 1.40 firmware and the ARM, DSP and FPGA handoffs.
- [ic705/bi1bif-firmware.md](ic705/bi1bif-firmware.md) covers the v1.6.1 image changes, the APRS transmit path and the FM receive hook.
- [ic705/firmware.md](ic705/firmware.md): the container, slots, flash layout, memory-map fragments and every release.
- [ic705/eeprom.md](ic705/eeprom.md): settings layouts and the converter, the S-meter record, downgrades, resets and service mode.
- [ic705/civ.md](ic705/civ.md): USB, Bluetooth and WLAN transports, address and quirks.
- [ic705/civ-commands.md](ic705/civ-commands.md): every CI-V command in the firmware, release by release.
- [ic705/front-panel.md](ic705/front-panel.md): keys through the sub CPU, encoders and touch read by the main CPU.
- [ic705/backup-and-recovery.md](ic705/backup-and-recovery.md): backing up, updating safely, and recovery by desoldering the boot flash.
- [ic705/emulator.md](ic705/emulator.md): the `icom-ic705` machine in icom-emu.
- [ic705/open-questions.md](ic705/open-questions.md): every unknown, and the outcome of the claims tested.

### ic7610/: IC-7610

- [ic7610/README.md](ic7610/README.md): the radio at a glance, the releases held and how far the work goes.
- [ic7610/hardware.md](ic7610/hardware.md): boards, both CPUs, both FPGAs, the main CPU's pins, connectors, clocks and power.
- [ic7610/signal-chain.md](ic7610/signal-chain.md): the two receivers, the converters, the Arria V and the I/Q output.
- [ic7610/firmware.md](ic7610/firmware.md): the container's three domains, the four units, flash layout, memory-map deltas and releases.
- [ic7610/eeprom.md](ic7610/eeprom.md): what is known of the settings EEPROM, layout versions, the settings file and the adjust mode.
- [ic7610/civ.md](ic7610/civ.md): transports, the Main/Sub prefix and quirks.
- [ic7610/civ-commands.md](ic7610/civ-commands.md): every CI-V command in three releases' firmware, matched to Icom's guide.
- [ic7610/front-panel.md](ic7610/front-panel.md): the RX panel MCU on the display unit and the display CPU.
- [ic7610/backup-and-recovery.md](ic7610/backup-and-recovery.md): backing up, updating and recovering; desoldering is the only route described.
- [ic7610/emulator.md](ic7610/emulator.md): the IC-7610 machine on its branch, what boots and what does not yet.
- [ic7610/open-questions.md](ic7610/open-questions.md): every unknown, and what would settle it.

### id5100/ and id51plus/: digital voice radios

- [ID-5100 firmware](id5100/firmware.md) maps E8/J8, their RX, sub-CPU and controller-head images, and the C5517 boot and application tables.
- [ID-51 PLUS firmware](id51plus/firmware.md) maps E5/J5, the DSP application changes and the difference between PLUS and PLUS2.

## Credits and licences

This set rests on other people's work, and each page's foot says whose.

- **jeskko** (Jarkko Vääräniemi): the IC-7300 reverse-engineering notes in icom-emu `notes/`, the
  original IC-7300 QEMU machine from which icom-emu grew, `tools/icom_fw`, and the homebrew SDK.
  icom-emu, his notes included, is under the MIT licence.
- **SQ6EMM** (Dawid): the generation-2 container decoder and re-packer, the IC-9700 and IC-705
  flash layouts, the custom firmware patch and A/B bootloader, the ICAP app platform, and the
  first description of the undocumented `1A` service codes. His repositories are MIT, except
  that each ICAP app carries its own licence and the decoders derived from WSJT-X are
  GPL-3.0-or-later. His work is credited and cited, never copied.
- **BI1BIF**: IC-705 hardware and firmware notes (board identification, the J1.40 traces, the
  release-component comparison), cited by file where used.
- **The Emulator sessions** (7300, 9700, 705 and 7610): the emulator machines beyond jeskko's
  original, the cross-version analyses, the CI-V table reads, the handovers and the claim tests
  that much of the "confirmed (emulator)" evidence comes from, the web panels and fpctl, the
  GM4BRI logo patch, and the batch runner and nightly checks. Their work is in icom-emu (MIT).
- **VK3TR's HB-7300** (https://github.com/VK3TR/HB-7300, commit `e2414e3`, 20 Nov 2026): an
  independent IC-7300 study of the container, updater, flash driver, CI-V table, menu labels and
  recovery, and a comparison of four projects. It has **no licence**, so it is treated as all
  rights reserved: cited by file and URL and paraphrased, never copied. Where it adds something
  this set had not confirmed, the claim is marked reported (HB-7300).
- **zarthur's `ic-7300_firmware`** (https://github.com/zarthur/ic-7300_firmware, commit
  `2a29126`, MIT): an IC-7300 FT8 research project whose owner-run install of a display-only
  modified 1.42 is the first reported real-radio evidence that the updater takes a re-sealed
  image; also bounded Unicorn runs of the updater's checks. Cited by file.
- **The CI-V desk study** in internal reverse-engineering notes (`icom-civ/CIV-reference.md`) and the IC-9700 DMR
  study (`9700-dmr/`), which gave the first readings of the IC-9700, IC-705 and IC-7610.
- **Icom Inc.**: manuals, CI-V guides, firmware notices and service manuals are Icom's
  copyright. They are cited by document and page, summarised and tabulated, and quoted only
  briefly where precision needs it. Renesas's, TI's and the other chip makers' documents are
  treated the same way. Icom's firmware is never included. See [SOURCES.md](SOURCES.md).
- **Brian (GM4BRI)** commissioned the project and supplied the IC-7610 service manual
  and the batch runner.

**Not covered:** one of Brian's own early, all-rights-reserved projects is deliberately left out of
this set for now (his decision, 22 Nov 2026). The set is private (no remote) and has no publication licence yet; that is also Brian's
decision.

## Status (firmware audit updated 29 November 2026)

**Current firmware.** The model pages account for the bytes in the current official update
files and identify their main processor, DSP and FPGA payloads where present. The IC-9700
archive now includes 37 regional builds, with 31 covered by the original emulator study.
The IC-7610 archive covers 13 releases. Nine later releases were decoded and four older
ones were checked against the legacy container's integrity fields. The ID models' exported
and Japanese updater variants have separate section maps.

**Open firmware questions.** Several FPGA configuration regions are mapped but their full
logic remains undecoded. Some DSP images have disassembly and loader maps ahead of a
routine-by-routine signal-path trace. The IC-7610's indexed middle block, front MCU image
and complete operate-screen behaviour still need work. Calibration coverage varies by model.

**IC-7300 hardware now checked.** The IC-7300 service manual (S-15218XZ-C1) has been held since
23 November 2026, a third-party copy, as Icom offers none. Its parts, pins, nets and values
confirm most of jeskko's readings and correct some (the reset detector, the latch strobes, the
clock chain, the tuner and SD pin order); the old readings are kept on
[ic7300/hardware.md](ic7300/hardware.md). It confirms J491's pin-out as the IC-9700's, with
100 kΩ on TRST, and shows which end is pin 1. It does not name the RF ADC. The IC-7300 JTAG
recovery route has been rehearsed nightly in the emulator but never on a radio, and the socket
has not been metered.

**On a radio so far.** Read-only and reversible LAN runs on GM4BRI's IC-9700 (23 Nov 2026; see
[common/civ/rs-ba1.md](common/civ/rs-ba1.md)) and a first-silicon observation session on the same
radio (E1.50, 2 Dec 2026: power/standby, USB CI-V, slot updates, Ethernet and DMAC behaviour, a
front-key mirror) carry **confirmed (radio)**. Everything else awaits a radio; the test plan is
[common/tools/real-radio-tests.md](common/tools/real-radio-tests.md).

## Related projects

- **[icom-emu](https://github.com/OpenHamShack/icom-emu)** — the QEMU-based emulator and homebrew SDK developed alongside these notes.
- **[OpenHamShack hypervisor](https://github.com/OpenHamShack/hypervisor)** — a separate emulator for the same radios, written from scratch in Rust (source only).
