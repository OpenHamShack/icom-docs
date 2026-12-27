# IC-7610

The Icom IC-7610 (2017) is a 100 W HF and 50 MHz transceiver with two identical direct-sampling
receivers, a 7-inch touch screen, an external DVI monitor output and a USB 3 port for wideband
I/Q. Inside it is the most complex board in this family: two Renesas RZ/A1H processors, one
running the radio and one driving the display; two FPGAs, a small Lattice MachXO2 that joins the
two CPUs and a large Intel Arria V GX that does all the receiving, transmitting and signal
processing; and a Renesas RX microcontroller reading the front panel. It shares the family's
firmware design (the same container lineage, bootstrap, LZSS and CI-V engine), but almost
everything outside the main CPU is its own. Of the four radios it is the least explored. It is
also the only one for which this project holds an official service manual with full
schematics, so its hardware is the best documented while its firmware is the least. Both of its
CPU images now boot in an emulator, and the display CPU's firmware draws the operate screen, fed
by the main CPU's firmware.

## At a glance

| | |
|---|---|
| Model code | SX-3864 (strings in the firmware and the service passwords) |
| Versions | USA #12, EUR #13, EXP #18 |
| Main CPU | IC4001 R7S721001VCBG (RZ/A1H), 48 MHz crystal, boot flash IC4201 EN25QH64A (8 MiB) |
| Display ("SUB") CPU | IC6001 R7S721001VCBG (RZ/A1H), flash IC6211 EN25QH64A (8 MiB), LVDS (IC6301) and DVI (IC6201 TFP410); draws the whole screen with VDC5 and OpenVG; image in domain 2, which also carries a fallback set of fonts, icons and the OEM logo |
| Link between the CPUs | a dual-port RAM at CS2 `0x08000000` (most likely in IC5001) |
| COMM FPGA | IC5001 Lattice MachXO2-1200, with the SDRAM pair IC5101/IC5151 (MT48LC4M16A2P) |
| RF-FPGA | IC8901 Intel Arria V GX 5AGXMA3D4F27I5N, configuration flash IC9651 S25FL127S (16 MiB) |
| Converters | two LTC2208 16-bit ADCs (IC8201, IC8701); ISL5961 14-bit DAC (IC9101); 122.88 MHz sample clock |
| Front MCU | IC101 R5F52103BDFM (Renesas RX), on the display unit |
| EEPROM | IC4211 GT24C128B (16 KiB); one CAT24C256 on each Digi-Sel unit; IC9481 BR24L16 |
| I/O chips | FT601Q USB 3 bridge; TUSB2046 hub, two CP2102, PCM2901E; LAN8710AI PHY; RX-8803LC RTC |
| CI-V | default `98h`; [REMOTE], two USB serial ports, LAN, and a restricted set on [USB 2]; [REMOTE] is SCIF3 and USB CI-V SCIF6; there is no internal CI-V link (corrected 8 Dec 2026, [civ.md](civ.md)) |
| Kernel | RTX (Icom's licence notice) |

## Firmware held

The current release is **1.45**, dated 5 December 2025. The official international and Japanese
downloads match byte for byte. The [firmware audit](firmware.md#current-release-and-complete-file-map)
gives the complete file map, component hashes and mode-related signal paths. The archive holds
the earlier releases 1.03–1.06, 1.10, 1.11, 1.20, 1.30, 1.40–1.42 and 1.44. The four oldest
copies have their container checks verified. The subsequent copies have decoded component
comparisons.

## How far the work goes

| Area | State |
|---|---|
| Hardware | the service manual's parts, nets and pins are read and tabulated; the main CPU's pin map is largely known |
| Container | fully mapped: header, three MD5-sealed domains, trailer; no signature |
| Main image (domain 1) | decoded (SQ6EMM's decoder); updater, power-on, EEPROM checks, the [REMOTE] CI-V path on SCIF3 (once read as an internal feed) and the CI-V tables read |
| Display CPU image (domain 2) | decoded (autokey + LZSS, `SX3864 V3.91`); boots and draws in the emulator; its mailbox with the main CPU mapped |
| FPGA data (domain 3) | autokey (seed `0xcc`, counter `0x40`) then LZSS, like domains 1 and 2 (corrected 24 Nov 2026 from "plain LZSS"); decodes to `0x7a8690` = 8,029,840 bytes; non-ARM; programmed to serial flash through RSPI3; version tag corroborated by SCIF1. An indexed data block and a candidate Arria V RF-FPGA configuration region are mapped |
| Display fonts and icons | a fallback set (OEM logo, menu-tile bitmaps and two SFNT faces) is carried in the update container, in the domain-2 slot, so no chip dump is needed to recover a working set; the stock updater copies the same supplied body to the selected resource bank |
| Front MCU image | in domain 1, a fourth target at flash offset `0x3f0000` (loader + 64 KiB controller program, `ICOM3864F`, `3.01-000`), reprogrammed by the updater at `0x2003c578`; an independent static analysis, 24 Nov 2026 (RX-family identity inferred) |
| EEPROM | main spans mapped, calibration located ([eeprom.md](eeprom.md)) |
| CI-V | every table entry in three releases listed and matched to Icom's guide |
| Emulator | two machines on branch `feature/7610-fw`: the main CPU boots to operate mode, with a stand-in CI-V controller on SCIF3 (the [REMOTE] port); the display CPU draws the operate screen, labels (Icom's own faces from the update) and a live waterfall; joined, the main CPU's firmware drives the display continuously, and a CI-V frequency change is redrawn on screen (updated 25 Dec 2026: in operate mode each frame is requested through CS2 and notified to the display CPU as GIC 497, which the bridge now raises; [emulator.md](emulator.md)) |
| Modification | an identity re-pack is valid; nothing has been patched or installed |
| Recovery | no route rehearsed; desoldering is the only described one |

These pages are built from the 7610 Emulator session's handover of 23 Nov 2026 and update of
24 Nov 2026, its notes and code on the icom-emu branches, Icom's documents and the service manual.
The picture has been corrected twice. The handover showed that the operate data arrives as CI-V
frames over SCIF3, not through the CS1 mailbox, and withdrew conclusions from non-deterministic
emulator runs; that reading was itself withdrawn on 8 Dec 2026, when the firmware study of Main
1.45 showed SCIF3 to be the [REMOTE] jack's CI-V port, so the frames were external CI-V from the
emulator's stand-in ([civ.md](civ.md)). Then, on 24 Nov (Advance 54), the whole account of the main CPU drawing the
screen was retracted: what had been traced as its display path is its audio recorder, and the
screen is drawn by the second CPU from container domain 2, which an earlier reading had taken for
an FPGA bitstream (see [emulator.md](emulator.md) and [firmware.md](firmware.md)).

## Where to read next

Pages for this radio:

- [hardware.md](hardware.md): boards, chips, the main CPU's pins, connectors, clocks, power.
- [signal-chain.md](signal-chain.md): the receive and transmit paths, converters, I/Q.
- [firmware.md](firmware.md): the container's parts, the four units, flash layout, memory-map
  deltas, the release history.
- [eeprom.md](eeprom.md): what is known of the settings EEPROM, layout versions, the settings
  file, the adjust mode.
- [civ.md](civ.md): transports, the [USB 2] command set, radio-specific notes.
- [civ-commands.md](civ-commands.md): every CI-V command in the firmware, release by release.
- [civ-set-items.md](civ-set-items.md): every SET-menu item that CI-V `1A 05` reads and writes,
  with the settings descriptor each one reaches and its firmware default.
- [front-panel.md](front-panel.md): the panel hardware, the RX MCU and its header, the link.
- [backup-and-recovery.md](backup-and-recovery.md): what can be backed up, how to update safely,
  what to do if it goes wrong.
- [emulator.md](emulator.md): the icom-emu machine, how to run it deterministically, the display
  path, CI-V on the [REMOTE] port (once read as an internal feed), what is missing.
- [open-questions.md](open-questions.md): every unknown, and the claims under test.

The family pages these build on:

- Hardware: [../common/hardware/rza1h.md](../common/hardware/rza1h.md) (the two CPUs),
  [../common/hardware/peripheral-map.md](../common/hardware/peripheral-map.md),
  [../common/hardware/flash-eeprom.md](../common/hardware/flash-eeprom.md),
  [../common/hardware/debug-access.md](../common/hardware/debug-access.md),
  [../common/hardware/display.md](../common/hardware/display.md).
- Firmware: [../common/firmware/container-format.md](../common/firmware/container-format.md),
  [../common/firmware/boot-chain.md](../common/firmware/boot-chain.md),
  [../common/firmware/update-mechanism.md](../common/firmware/update-mechanism.md),
  [../common/firmware/memory-map.md](../common/firmware/memory-map.md),
  [../common/firmware/rtos-and-tasks.md](../common/firmware/rtos-and-tasks.md),
  [../common/firmware/settings-eeprom.md](../common/firmware/settings-eeprom.md),
  [../common/firmware/ui-and-graphics.md](../common/firmware/ui-and-graphics.md).
- Links between processors: [../common/links/fpga-link.md](../common/links/fpga-link.md),
  [../common/links/dsp-protocol.md](../common/links/dsp-protocol.md),
  [../common/links/front-panel.md](../common/links/front-panel.md),
  [../common/links/multi-cpu-images.md](../common/links/multi-cpu-images.md).
- CI-V: [../common/civ/overview.md](../common/civ/overview.md),
  [../common/civ/command-reference.md](../common/civ/command-reference.md),
  [../common/civ/undocumented.md](../common/civ/undocumented.md),
  [../common/civ/civ-engine.md](../common/civ/civ-engine.md).
- Modding and tools: [../common/modding/risks.md](../common/modding/risks.md),
  [../common/modding/sq6emm.md](../common/modding/sq6emm.md),
  [../common/modding/patch-pipeline.md](../common/modding/patch-pipeline.md),
  [../common/tools/emulators.md](../common/tools/emulators.md).
- Sources: [../SOURCES.md](../SOURCES.md) lists every Icom document cited here, with edition.

## Disagreements and open points

- **Who draws the screen (superseded 24 Nov 2026, Advance 54).** Earlier versions of this page
  said the main image's display pipeline had been read and that the screen was blank in the
  emulator because the operate screen's shapes were never loaded. That pipeline is the main
  CPU's audio recorder; the display CPU draws the screen. Detail on [emulator.md](emulator.md).
- **Domain 2 and domain 3 (superseded, Advance 54).** Earlier versions had domain 2 as the
  FPGA bitstream and domain 3 as the display CPU's image; it is the other way round, with domain
  3's target still inferred ([firmware.md](firmware.md)).
- **Display fonts and icons: "in no update file, only a chip dump backs them up" (superseded
  24 Nov 2026).** Yesterday this page recorded that the fonts, icons and logo live only on
  factory flash IC6211 and that a chip dump is the only backup. An independent static analysis, 24 Nov 2026 verification, folded as the 7610 session's Advance 66 (icom-emu
  `feature/7610-fw` `8c1689d`), overturns that: the old reading was an extraction artifact (the
  decoder read only the domain-2 main image and missed the resource package appended in the same
  slot). Re-running the display CPU's own resource loader recovered a **fallback** graphics
  package from the domain-2 slot (prefix word at `0x18010000`, resource stream at `0x180f4648`,
  4,770,804 bytes, sha-256 `4dfac9d1…`, loaded to D2 `0x0c000000`) and two fallback SFNT faces
  (at `0x18320004` and `0x18370004`). So the OEM logo, menu tiles and fonts **are** in the
  update container and no chip dump is needed to recover a working (fallback) set. The matching upper-bank path writes the same package body to IC6211 at the upper
  addresses. [Display flash and resource trace](firmware.md#display-resource-banks)
- **Domain 3 codec: "plain LZSS, no autokey, ~19.9 MB" (superseded 24 Nov 2026).** The same
  verification shows domain 3 is autokey (seed `0xcc`, counter `0x40`) then streaming LZSS, like
  domains 1 and 2, decoding to `0x7a8690` = 8,029,840 bytes (the header's `+0x30` length), not
  the old ~19,918,360-byte raw inflate; 1.44 and 1.45 decode identical, 1.30 differs
  ([firmware.md](firmware.md)).
- **"Front CPU" or "Sub CPU" (settled 24 Nov 2026).** The display CPU is the Sub CPU, IC6001;
  the Front CPU is IC101, as Icom's documents say. Agreed with the 7610 session, Advance 63
  (`275d714`); only its verbal update of 24 Nov used "Front CPU" ([firmware.md](firmware.md)).

## Evidence

| Claim | Source | Confidence |
|---|---|---|
| Parts and versions | *IC-7610 Service Manual* S-15418XZ-C1, PDF pages 2, 19–20, 45; see [hardware.md](hardware.md) | confirmed |
| RTX kernel | *IC-7610 Basic Manual* A7380D-1EX, PDF page 2 | confirmed |
| Releases held | the project's own firmware copies (not published), checked 22 Nov 2026 | confirmed |
| State of the work | the pages listed above, each with its own evidence | as there |
| Internal CI-V feed | IC-7610 session handover, 23 Nov 2026, §1, §5; icom-emu `feature/7610-fw:notes/ic7610-emulation.md` Advances 39, 44 | withdrawn 8 Dec 2026 |
| SCIF3 is the [REMOTE] port, USB CI-V is SCIF6; no internal CI-V link | firmware study of Main 1.45 (`0x20016cc4`, `0x20018594`), via [civ.md](civ.md) | confirmed (static) |
| Display CPU = domain 2; CS3 is audio; two-machine emulator state | icom-emu branch feature/7610-fw at 275d714, `notes/ic7610-emulation.md` Advances 54–63 (`:2496-3273`) | confirmed (static and emulator) |
| Display CPU named Sub CPU, agreed | same, `:3245-3254` (Advance 63) | inferred (from Icom's documents); agreed by the session |
| Fallback fonts, icons and logo carried in the domain-2 slot (package at `0x18010000`/`0x180f4648`, 4,770,804 B; faces at `0x18320004`/`0x18370004`); no chip dump needed for them | an independent static analysis, 24 Nov 2026 verification, folded as the 7610 session's Advance 66 (icom-emu `feature/7610-fw` `8c1689d`); supersedes the "in no update file" reading of Advances 57–58, 63 | confirmed (static, independent analysis); the bank-selection policy confirmed by the display updater replay |
| IC-7610 upper display resource bank receives the same domain-2 body as the lower bank | [Display flash and resource trace](firmware.md#display-resource-banks) | confirmed (stock instructions and synthetic flash replay) |
| Container extractor and resource decoder committed; `extract_resflash.py` still valid for a physical chip dump | same, `machines/ic7610/tools/extract_container.py`, `extract_resflash.py`; `:3263-3273` (Advance 63) | confirmed (on the branch; byte-exact check by the session) |

Credits: the IC-7610 firmware and emulator work is the 7610 Emulator session's (icom-emu branches
`feature/7610-fw` and `feature/7610-fw-diff`, MIT). The decoder and the CI-V service-block
research are SQ6EMM's (`ic7610-bring-your-own-firmware`, MIT). The shared RZ/A1H models, the
container lineage and the CI-V engine reading began with jeskko's IC-7300 work (icom-emu notes,
MIT). BI1BIF's traces are of the IC-705 and are not used for this radio. Hardware facts are
Icom's, from the service manual and Technical Reports, summarised and cited.
