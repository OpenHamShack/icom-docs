# Memory map

All four radios run their main firmware on the same SoC family, the Renesas RZ/A1H (Cortex-A9,
10 MB on-chip RAM, no internal flash), so the address space has a common skeleton. The serial
boot flash appears at `0x18000000`, the main image runs from on-chip RAM at `0x20005000`, and
the peripherals sit at the RZ/A1H's fixed register addresses. The radios differ in what they
hang on the external bus (SDRAM, FPGA and CPLD windows, a mailbox to a second CPU), in flash
size and slot placement, and in how they use the RAM above the image. These addresses are what
you need to load a decoded image into a disassembler correctly, to build an emulator machine,
to place homebrew code where the firmware will not overwrite it, and to read anyone's
"function at `0x2003…`" notes. This page gives the common map first, then each radio's
differences side by side.

See also: [boot-chain.md](boot-chain.md) (how the flash slots are used),
[container-format.md](container-format.md) (how the flash contents arrive),
`../hardware/peripheral-map.md` (which peripheral channel carries what, in full).

## The common skeleton (RZ/A1H)

| Range | Size | Use in these radios |
|---|---|---|
| `0x00000000`–`0x03ffffff` | 64 MB | CS0: no device known; on the IC-9700 it decodes and returns data rather than a bus error, most likely floating-bus values (below) |
| `0x04000000`–`0x07ffffff` | 64 MB | CS1: board-specific (see below) |
| `0x08000000`–`0x0bffffff` | 64 MB | CS2: board-specific |
| `0x0c000000`–`0x0fffffff` | 64 MB | CS3: SDRAM where fitted |
| `0x10000000`–`0x17ffffff` | 128 MB | CS4, CS5: unused as far as known |
| `0x18000000`–`0x1bffffff` | 64 MB | SPI multi-I/O bus channel 0: **boot flash, read-only XIP window** |
| `0x1c000000`–`0x1fffffff` | 64 MB | SPI multi-I/O bus channel 1: second flash where fitted |
| `0x20000000`–`0x209fffff` | 10 MB | **on-chip RAM**: page tables, loader, main image, heap, stacks, frame buffers |
| `0x3fefa000` / `0x3fefb000` | | SPIBSC0 / SPIBSC1 registers |
| `0x3fffc000` | | bus state controller (CS timing, SDRAM set-up) |
| `0xe8000000`–`0xe822ffff` | | most peripherals: SCIF, RSPI, SDHI, USB, SSIF, Ethernet, the GIC (`0xe8201000`) |
| `0xfcfe0000`–`0xfcffffff` | | GPIO (`0xfcfe3000`), RIIC (`0xfcfee000` + `0x400` per channel), VDC5, power control |
| `0xffff0000` | | high exception vectors at reset |

Two details catch people out:

- **The flash window is 64 MB but the chips are 8 or 16 MiB.** Only the first 8 or 16 MiB of
  `0x18000000` are backed.
- **CS0 at `0x0` answers on the IC-9700 (12 Dec 2026).** On a real IC-9700 a crashed
  OpenHamShack image branched to address 0. The CPU fetched from `0x0`–`0x7` **without a prefetch
  abort**, executed the word at `0x4` as a store, and took a **synchronous external abort on a
  write to `0xe8be3724`** (DFSR `0x808`, a write; the abort-mode link register held `0xc`, so the
  faulting instruction was at `0x4`) (**confirmed (radio)**). So CS0 decodes and returns data. No
  device is known there, and the words read are most likely floating-bus values (**inferred**):
  in boot mode 3 the vectors are at `0xffff0000` and the boot flash runs in place at
  `0x18000000`, so nothing needs anything at 0. The same record shows that a write into the
  undecoded `0xe8be0000` area gives a precise synchronous external abort. A direct read of
  `0x0`–`0x3f` has not yet been made.
- **There is no MMU translation to undo.** The bootstrap and the main images identity-map
  everything (virtual = physical), so every address in this documentation is physical.
  Attributes do change: on the IC-7300, for example, part of the RAM is mapped uncached and
  execute-never (below).

## The four radios side by side

| | IC-7300 | IC-9700 | IC-705 | IC-7610 |
|---|---|---|---|---|
| Main CPU | IC301 R7S721000VCFP | IC101 R7S721001VCBG | IC701 R7S721001VCBG | IC4001 R7S721001VCBG |
| Second ARM CPU | none | none | none | IC6001 R7S721001VCBG ("SUB CPU"), the display CPU; its own map, summarised under "IC-7610 display CPU" below |
| Boot flash at `0x18000000` | IC391 EN25Q64, 8 MiB | IC181 S25FL127S, 16 MiB | IC704 IS25LP128, 16 MiB | IC4201 EN25QH64A, 8 MiB |
| SPIBSC1 at `0x1c000000` | unused | IC331 S25FL127S, 16 MiB (FPGA / DV-DSP images) | unused (the FPGA/DSP flash IC553 is on RSPI4) | unknown |
| CS1 `0x04000000` | unused | Cyclone V FPGA register window | unknown | 16-bit mailbox (in IC5001, inferred); once read as the link to the sub CPU, now superseded, use unknown |
| CS2 `0x08000000` | unused | MachXO CPLD register file (FPGA configuration, port-10 bus select) | unknown | dual-port RAM shared with the display CPU (about 8 KiB in use; inside IC5001, inferred): the mailbox through which the main CPU feeds the screen |
| CS3 `0x0c000000` | none | 8 MiB SDRAM (IC102 MT48LC4M16A2P) | none known | SDRAM (IC5101, IC5151, MT48LC4M16A2P, 8 MiB each), behind IC5001: on the main CPU, the 30-second audio recorder; the display CPU also sees CS3 as its working memory |
| Main image load / entry | `0x20005000` / `0x20005050` | `0x20005000` / `0x20005060` | `0x20005000` / `0x20005060` | `0x20005000` / `0x20005050` |
| Main image size (latest held) | 3,738,392 B, ends `0x20395b18` | 4,215,604 B (`osz`), ends `0x2040a334` | 3,558,876 B, ends `0x20369ddc` | 2,102,636 B, ends `0x2020656c` |
| Display | on-chip VDC5 ch0, 480×272 | on-chip VDC5 | on-chip VDC5, 480×272 | none on the main CPU; the display CPU's VDC5 ch0, 800×480 RGB565, frame buffers in its own on-chip RAM |

The IC-7610 is the odd one out. Its main CPU does not drive the display at all, and draws
nothing: its image holds no 800 × 480 frame and no VDC5 or OpenVG access. It writes what the
screen should show (the frequency as characters, the screen and pane, scope data, a paint
request) into the dual-port RAM at CS2 `0x08000000`, and the second RZ/A1H, the display CPU, draws
the screen from its own image (container domain 2) and sends it to the LCD over LVDS and to the
external DVI port. See [../../ic7610/firmware.md](../../ic7610/firmware.md).

## Flash maps

Offsets from `0x18000000`. Each container's first domain is written here, without its header
(see [container-format.md](container-format.md)).

| Region | IC-7300 | IC-9700 | IC-705 | IC-7610 |
|---|---|---|---|---|
| Bootstrap (64 KiB) | `0x000000` | `0x000000` | `0x000000` | `0x000000` |
| Slot A | `0x010000`–`0x3fffff` | `0x010000`–`0x7fffff` | `0x010000`–`0x5fffff` | `0x010000`–`0x3fffff` (inferred) |
| Slot B | `0x400000`–`0x7effff` | `0x800000`–`0xfeffff` | `0x600000`–`0xbeffff` | `0x400000`–`0x7effff` (inferred) |
| Slot marker (16 B) | `0x7f0000` | `0xff0000` | `0xbf0000` | `0x7f0000` |
| Outside the slots | — | — | `0xbf0010`–`0xbfffff` erased; `0xc00000`–`0xfbffff` the constant region (TrueType fonts at `0xc00000` and `0xfa2588`, tag `SX4075 V1.00-000` in its last 16 bytes), single copy, compared by the updater and written only if it differs; `0xfc0000` the user's opening picture, copied from the SD card by the firmware (from 1.09) | unknown |

What sits inside a slot, as offsets from the slot start:

| Slot offset | IC-7300 | IC-9700 |
|---|---|---|
| `+0x0` | u32 decompressed length, LZSS main image from `+0x4` | `csz`, `osz`, LZSS main image from `+0x8` |
| after the main stream | padding | graphics pack (header + LZSS), placed relative to `csz`, decompressed to SDRAM `0x0c000000` |
| `+0x200000` | font 1 (TrueType, raw, u32 size prefix) | — |
| `+0x230000` | font 2 | — |
| `+0x240000` | splash-logo masks | — |
| `+0x3e0000`, `+0x3e4000` | — | front-panel MCU firmware, two LZSS streams (`ICOM3913F`, `2.00-000`; attribution inferred) |
| `+0x3f0000` | — | TrueType font (`0x3a2584` bytes, to about `+0x793000`) |
| `+0x7e0000`, `+0x7ec000` | — | a small TrueType font; a bitmap |
| last 16 bytes | — | slot tag `SX3913 V1.00-000` |

The IC-705's slot starts with `compressed_size` and `output_size` at `0x10000` and the LZSS
stream at `0x10008` (SQ6EMM). Inside slot A, an embedded copy of the sub CPU's aux 1 and aux 2
sits at flash `0x262000` (empty in J files), and the graphics at `0x26b000`–`0x5effff`; slot B has
the same layout `0x5f0000` higher. The IC-7610 slot starts like the IC-7300's (length at `+0`,
stream at `+4`); the rest of it is not mapped.

The running firmware reads these resources directly by XIP address in the **active** slot. The
IC-7300 resolves the slot by reading the marker (`FUN_20062c64`). So a resource's address
depends on which slot booted: the IC-7300's font 1 is at `0x18210000` from slot A and at
`0x18600000` from slot B.

## On-chip RAM

The first part is common to all four:

| Address | Content | Evidence |
|---|---|---|
| `0x20000000` | first-level translation table (the bootstrap's, then the main image's) | 7300 traced |
| `0x20004000` | the bootstrap's loader, copied here | 705/9700 confirmed; literal in all four bootstraps |
| `0x20005000` | main image: vector table, then code and data | all four |
| image end … | `.bss`, heap, stacks, then radio-specific buffers | below |

### IC-7300 (v1.42, the most completely mapped)

| Range | Content |
|---|---|
| `0x20005000`–`0x20395b17` | main image (code, data, the message tables at about `0x2032c91c`) |
| `0x20395b18`–`0x2042d9ff` | `.bss` and static buffers |
| `0x2042da00`–`0x20478e3f` | PNG row pointers, libpng/zlib bump arena (300 KB) |
| `0x2047943c`–`0x205082df` | voice-memory frame ring, file buffer, recorder frame ring and staging |
| `0x205082e0`–`0x20587b5f` | screen-capture buffer and 480×272 canvas (511 KB) |
| `0x20587b64`–`0x205dcb5f` | C `malloc` heap (340 KB, fixed, first-fit; 348,152 bytes as one free block, which zarthur's run of the allocator `0x20186230` reproduces) |
| `0x205dcb60`–`0x205dcf5f` | CPU mode stacks; `0x205dcf60` is the top of everything the image links |
| `0x205dd000`–`0x2080afff` | **never written by the firmware**: homebrew loader and app region (jeskko's SDK uses `0x20600000`+) |
| `0x2080b000`–`0x2080cfff` | page tables (second-level table at `0x2080c400`), execute-never |
| `0x2080d000`–`0x208fffff` | uncached: GPU/DMA memory for OpenVG and the UI task |
| `0x20900000`–`0x209fffff` | uncached: includes the GR2 UI frame buffer at `0x20974fe0` |

The main image's MMU tables map `0x20000000`–`0x207fffff` cached and executable, `0x20800000` and
above execute-never, and `0x2080d000` and above uncached. Code loaded into the free region
therefore needs a D-cache clean and an I-cache invalidate before it runs, and buffers read by
the VDC5 or DMA need a D-cache clean.

Peripherals the IC-7300 firmware uses on the update and boot paths: SPIBSC0 (`0x3fefa000`,
status at `+0x48`), SDHI0 (`0xe804e000`, DMA channel 7; the MMCIF at `0xe804c800` is never
touched), SCIF5 (`0xe8009800`, the DSP link), SCIF3 (front panel), RIIC2 (`0xfcfee800`, EEPROM
IC351) and RIIC1 (`0xfcfee400`, RTC IC381), and the watchdog (WTCSR/WTCNT/WRCSR) for the
post-update reset.

### IC-9700 (E1.50)

| Address | Content |
|---|---|
| `0x20005000`–`0x2040a333` | main image |
| `0x204799dc` | unit version table (the values the boot check compares) |
| `0x2047a01c` / `0x2047a03c` | front-panel register snapshot / live copy |
| `0x204b72c0` | queue for the DMA-driven port-10 waveform that writes FPGA registers |
| `0x204671e0` | on-chip end of the FPGA bulk-DMA path (block `[0x204671e0, 0x20470e20)`), filled by one block-mode ch0 transaction at power-on; it reads back the ARM-written scratch halfwords of the CS1 `+0x000`–`+0x3FF` quarter (ARM scratch RAM, resolved 30 Nov 2026), not samples or an image. See [../../ic9700/firmware.md](../../ic9700/firmware.md) |
| SDRAM `0x0c2d99c0` | the ch6 copy of that block, `[0x0c2d99c0, 0x0c2e3600)`; likewise unread by software (SD recording begins at `0x0c2e3600`, the exact end of this copy) |
| `0x202ebea4` | table of the five RAM blocks shadowed in EEPROM |
| `0x207f1800` | SQ6EMM's ICAP app runtime (his v14 build only) |
| SDRAM `0x0c000000`+ | graphics pack, decompressed by the main image (about 6 MiB written at start-up) |

The IC-9700's FPGA *registers* are read through CS1, an 8 KB window now mapped into four quarters
(OpenHamShack project, 30 Nov 2026 (inverter-aware netlist decode),
internal analysis notes): `0x04000000`–`0x040003ff` ARM scratch RAM (read back by the
one-shot bulk DMA; OpenHamShack project, 30 Nov 2026);
`0x04000400`–`0x040007ff` mailbox X, the system soft CPU's parameter/status RAM
(identity "Icom" at `0x040007ec`, version at `0x040007f0`, mode/TX at `0x04000738`);
`0x04000800`–`0x04000fff` mailbox R2, the DSP soft CPU's scope interface (scope units at
`0x04000800` and `0x04000c00`); and `0x04001000`–`0x04001fff` unassigned — superseding the earlier
"mailbox X at offset 0" reading. They are *written* by DMA channel 10 bit-banging GPIO port 10, not
through CS1. FPGA configuration is a handshake on the CS2 CPLD (`+0x2` nCONFIG, `+0x8` status bits).

### IC-705 (E1.40)

Only fragments are mapped:

| Address | Content |
|---|---|
| `0x20005000`–`0x20369ddb` | main image (SQ6EMM's patch appends code from `0x20369ddc` to `0x2037fc00`) |
| `0x202f0000`–`0x2030ffff` | menu tables (where most of SQ6EMM's in-place edits fall) |
| `0x204014a2`, `0x204016e4` | audio receive rings (SSIF0 left, SSIF3 left) |
| `0x20498770` | DSP reply table, indexed by class |
| `0x20499553` | sub-CPU status mirror (54 bytes) |
| `0x20388b62` | CI-V mailbox: SCIF4 (Bluetooth) frames for addresses other than `F1` and `EE` are posted here whole. Called the shared CI-V input queue in the claim 1 result, but USB does not use it ([../civ/civ-engine.md](../civ/civ-engine.md)) |
| `0x20389660` | per-port CI-V frame assembler state, `0x38c` bytes per port (assembler `0x20029ea0`) |
| `0x203899ec` | 256-byte CI-V receive ring that USB packets are copied into (`0x2002a050`) |
| `0x20403424` | USB CDC packet buffers, `0x50` bytes per function: data from `+12`, count at `+0x4c` |
| `0x205d8544` | RS-BA1 radio-capabilities record (name, "ICOM_VAUDIO", a 16-byte GUID, baud) built by `0x201f908c` |
| `0x20831000`–`0x20844fff` | SQ6EMM's ICAP app window (his v14 build only): the app from its offset `0x60`, `0x14000` bytes |

The addresses SQ6EMM gives for the sub CPU's images (`0x20000008` for aux 1, `0x08000000` for
aux 2) are in the **STM32's** address space, not the RZ/A1H's.

### IC-7610 (v1.45)

| Address | Content |
|---|---|
| `0x20005000`–`0x2020656b` | main image |
| `0x202a7aa0` | updater staging buffer (one container domain at a time) |
| `0x202ccc80` | the audio recorder's working buffer, copied to CS3 `0x0c000000` by DMA channel 6 (push `0x20093ab4`); once read as a display back buffer |
| `0x204a9390` | the count the DMA push `0x20093ab4` checks, returning early while it is 0 (only store inside `0x20093b88`); part of the audio-recorder path, once read as a display dirty-line count |
| `0x0c000000` | CS3: the 30-second audio recorder, 48-byte records (twelve SSIF1 sample pairs), up to 39,990 of them, played back on SSIF3 (the TX/playback DMA endpoint is `0xe820c818`, SSIF3 by the `0xe820b000 + 0x800·n` map; SSIF2 at `0xe820c000` is unused — corrected 24 Nov 2026 from "SSIF2") |
| `0x20202750`, `0x20202871`, `0x20202fd8`, `0x20202992` | the four SCIF3 ([REMOTE] CI-V) receive buffers (ready byte at `+0`) |
| `0x202030a3` | the current CI-V frame from [REMOTE] (`+0` address, `+1` command, `+2` sub-command) handed to the router `0x2000e924` |
| `0x20115f00`, `0x20116058` | the CI-V command table (8-byte records) and handler-descriptor table (16-byte records), the external engine's (once read as an internal set) |
| `0x20868e08` | node address for the SCIF3 de-framer (`0x98`) |
| `0x20869bc4`, `0x20869bc8` | VFO-A frequency; mode and filter |
| `0x20200362` | IC-7610: the meter display bars, `0x20200362[i]`, 0–380 (`0x20067f14`). The S-meter reaches them in two stages (corrected 25 Dec 2026; earlier versions took `0x2020037a` for element i=12 of this array and ran the stages together). **Stage 1:** the publisher `0x20066cbc` stores min(`0x20066b24(rx)`, 17,293), unscaled, at `0x2020037a[rx]`, the cap right after the mapper call (`0x20066d5c`…`0x20066d78`); this is what `15 02` reads (`0x20068abc` case 1), and the publisher stores 0 unless its gates hold. The receiver level behind it is a 10-bit quantity (mask at `0x200a473c`, stored to the receiver field at `+0x6f8`). **Stage 2,** the meter bar (`0x20067e94`…`0x20067f3c`): for bar i the source is `0x2020037a[i]`, the larger of that and `0x2020037e[i]`, or `0x20067a64()`, chosen by flags; it is capped at 17,293, smoothed into `0x20200382[i]` by `0x20067c3c` (new = (old·(65536 − k) + x·k) >> 16, k = the u16 `0x20128776[m]`, m the Meter Response setting at `0x20868d1c+0x4a`), then scaled by 380/17,293 into `0x20200362[i]`. So `0x2020037a` is the capped value CI-V reads, `0x20200382` the smoothed value and `0x20200362` the display bar ([../../ic7610/firmware-implementation.md](../../ic7610/firmware-implementation.md#3-receive-chain-control-dual-receiver); **confirmed (static)**, 25 Dec 2026) |
| `0x208686c4` | sub-CPU state block; the operate code at `+0x15` selects the operate screen |
| `0x202004b6` | current screen index (`0x26` = **Save Setting**, corrected 24 Nov 2026 from "VFO field screen"; `0x3d`/`0x3e`/`0x3f` = SD Card / Save / Load). The direct VFO digit-export path does not use it — digits export at index `0xffff`; `0x26` indexes saved-list settings at `0x2005f9d8` (an independent static analysis, 24 Nov 2026 verification, folded as the 7610 session's Advance 66, icom-emu `feature/7610-fw` `8c1689d`) |
| `0x20116970`–`0x20116a6f` | a table of CI-V reply builders (16 records of `0x10`); once read as screen-field serializers, with the records 8 bytes out of line |
| `0x20200698` | command-busy flag for queued RF-FPGA commands (cleared by their 4-byte reply; once read as sub-CPU commands). Every command word, for either receiver, goes out on SCIF1, the receiver chosen by strobe P2_9 (MAIN) or P2_11 (SUB); SCIF0 sends nothing and only receives the SUB receiver's replies (**confirmed (static)**; SCIF0's silence **confirmed (emulator)**; corrected 25 Dec 2026, earlier versions put commands on both SCIF0 and SCIF1; [../../ic7610/firmware-implementation.md](../../ic7610/firmware-implementation.md#rf-command-words-over-scif1)). It is also one input to the re-export transport-busy gate: the predicate `0x200a4db0()` returns zero (admission permitted) only when `0x20200698`, `0x20200699` and the CS2 byte `+0x8a` are all zero (an independent static analysis, 24 Nov 2026; the full gate is on [../../ic7610/open-questions.md](../../ic7610/open-questions.md)) |
| `0x20200660` | the RF-FPGA reply-read block: `+0` busy, `+1` the pending receiver (1 MAIN, 2 SUB), `+3` reply bytes collected; replies arrive on SCIF1 for MAIN and SCIF0 for SUB (read `0x2009db94`, ISR `0x2009f3f8`; [../../ic7610/firmware-implementation.md](../../ic7610/firmware-implementation.md#rf-command-words-over-scif1)) |
| `0x20711350` | an 8-byte-slot event queue, 64 entries |
| `0x08000000` | CS2: the dual-port RAM shared with the display CPU; field map on [../../ic7610/firmware.md](../../ic7610/firmware.md) |
| `0x08001bc0` | CS2, inside the dual-port RAM: the updater writes `0x400`-byte pages here, and the debug-console font widths are read from here at start-up; what answers is unknown (below) |
| `0x04000000` | CS1: a 16-bit mailbox (in IC5001, inferred). Once read as the display CPU's panel-page link; its receive loop `0x2004aaf8` never runs. Its one known use is the [USB 2] I/Q state word that CI-V `1A 0B` writes at `+0x0a`; the display CPU's image never accesses this window, so FPGA logic reads it (confirmed (static), [../../ic7610/firmware-implementation.md](../../ic7610/firmware-implementation.md#5-scope-and-iq)). SCIF3 (`0xe8008800`), once read as an operate feed, is the [REMOTE] CI-V port (corrected 8 Dec 2026); the SCI at `0xe800b800` is the front-panel MCU IC101 (inferred; see [../links/front-panel.md](../links/front-panel.md)) |

Functions referred to above (1.45): SCIF3 de-framer `0x2001698c`, per-frame pull `0x2000ec3c`,
set-frequency worker `0x2000fefc`, screen manager `0x20080c6c`, navigation state machine
`0x20080854`, field producer `0x20052864`, CI-V reply builder `0x20016260` (once read as a
field serializer), and the audio recorder's DMA prepare `0x200936b4` and push `0x20093ab4`. See [../../ic7610/emulator.md](../../ic7610/emulator.md).

Peripherals seen in the IC-7610 main image: RSPI3 (`0xe800e000`; probably the scope SPI to the
COMM FPGA IC5001, as RSPI2 is on the IC-7300, inferred; see
[../links/fpga-link.md](../links/fpga-link.md)), Ethernet (`0xe8203000`), USB0 and USB1
(`0xe8010000`, `0xe8207000`), SSIF, RIIC. It makes no reference to VDC5. The wideband I/Q output is a separate USB 3 bridge, IC9401
(FTDI FT601Q), fed from the FPGA side and not visible in the main CPU's map.

**Execute permissions** (**confirmed (emulator)**, the main CPU's translation table as stock 1.45
builds it, read at operate, 25 Dec 2026). The SDRAM at `0x0c2xxxxx` is mapped as 1 MiB sections
with execute-never set, so code cannot run from Main's SDRAM without changing the table. The
small (4 KiB) page at `0x209f0000`, in the small-page region the translation builder makes from
`0x20900000` ([../../ic7610/firmware-implementation.md](../../ic7610/firmware-implementation.md#1-boot-and-hand-over)),
is executable, as is the main image's own RAM. The rest of the IC-7610's attributes have not
been read out.

### IC-7610 display CPU (domain 2, 1.44 and 1.45)

The second RZ/A1H, IC6001, runs its own image on the same skeleton. Its map, from the emulator
(confirmed (emulator) unless marked), with the full table on
[../../ic7610/firmware.md](../../ic7610/firmware.md):

| Address | Content |
|---|---|
| `0x20005000`, entry `0x20005040` | the display image, 1,908,076 bytes decoded |
| `0x205b8000`, `0x20673800`, `0x2072f000` | three RGB565 800 × 480 frame buffers, stride 1,600; the first is the active GR2 plane |
| `0x20192280` | graphics layer descriptor table |
| `0x20195b80` | ten RGB565 waterfall palettes |
| `0x08000000` | CS2: the dual-port RAM it reads from the main CPU |
| `0x0c400000`–`0x0c7fffff` | CS3: working memory, zeroed at start-up; the waterfall planes are here |
| `0x18000000` and up | its SPI flash IC6211 (inferred): program, and from `0x18400000` the factory resource package and typefaces, with an identity string at `0x187f0000` |
| `0xfcff7400` | VDC5 channel 0 (confirmed, static and emulator) |

## Disagreements and open points

- **Flash sizes in the IC-7300 notes.** "64 MB" (IC391) and "32 MB" (IC902) should read 64 Mbit
  and 32 Mbit. See [boot-chain.md](boot-chain.md).
- **`0xe8008800`–`0xe8008828` on the IC-7300.** `notes/memory-map.md` lists this as an
  FPGA-adjacent I/O block from early notes. It is the RZ/A1H's SCIF3 register block, which is the
  front-panel link on the IC-7300. The FPGA reading is very likely wrong.
- **IC-9700 FPGA bulk-DMA buffers (refined 30 Nov 2026).** Earlier this page left "a hardware
  consumer not excluded" for the two 40,000-byte buffers at `0x204671e0` and `0x0c2d99c0`. An
  independent review, 30 Nov 2026 (via OpenHamShack),
  corroborated by the 9700 Emulator session, decoded the DMA as `CHCFG0` block mode — one accepted
  DREQ runs the whole 40,000-byte transaction and ch0 is never re-armed (REN=0), so it is at most
  one block per power-on, not a periodic stream — and specifically **excluded** the candidate
  consumers (VDC5 framebuffers, OpenVG, Ethernet descriptors/buffers, SD recording from
  `0x0c2e3600`, USB/JCU/ROMDEC), contradicting the display/framebuffer hypothesis; port-10 updates
  are not paced by it. The purpose is now resolved: the `+0x000`–`+0x3FF` quarter it reads is ARM
  scratch RAM, so the path reads back the ARM's own scratch halfwords (next entry; OpenHamShack
  project, 30 Nov 2026). See
  [../../ic9700/firmware.md](../../ic9700/firmware.md).
- **IC-9700 CS1 window map (refined 30 Nov 2026).** Earlier this page read the IC-9700's CS1
  registers without a resolved window layout (the structural trace's "mailbox X at offset 0" being
  inferred). An inverter-aware netlist decode (OpenHamShack project, 30 Nov 2026 (inverter-aware netlist decode)) places the four
  quarters: `+0x000`–`+0x3FF` ARM scratch RAM (resolved — next entry), `+0x400`–`+0x7FF`
  mailbox X (system soft CPU parameter/status RAM), `+0x800`–`+0xFFF` mailbox R2 (DSP soft CPU scope
  interface) and `+0x1000`–`+0x1FFF` unassigned. Confirmed (structural).
- **IC-9700 CS1 `+0x000`–`+0x3FF` is ARM scratch RAM (resolved 30 Nov 2026).** The owner of this
  quarter, left open by the window map above, is read as **ARM scratch RAM** (`M10K.072.114` +
  `M10K.087.113`, 512 halfwords, both ports ARM-facing — written from `RZ_D`, addressed by
  `RZ_A1`–`RZ_A9`, clocked by `RZ_BCLK`, selected when `A12`–`A10` = 0); nothing else writes it, no
  soft CPU or sample producer. The one-shot bulk DMA above reads these scratch halfwords back, and
  the ARM's `+8`/`+4` writes here are scratch markers, not Nios commands or acks (OpenHamShack
  project, 30 Nov 2026 (static analysis); **confirmed
  (structural)**).
  See [../../ic9700/firmware.md](../../ic9700/firmware.md).
- **IC-7610 USB 3 chip.** The 7610 hardware note guesses a Cypress FX3-class bridge. The service
  manual's parts list gives IC9401 as an FTDI FT601Q.
- **IC-7610 `0x08001bc0` (corrected 24 Nov 2026, Advances 54 and 60).** Earlier versions of this
  page called it the FPGA configuration port and an "external flash" source of font metrics, and
  suggested a window on the flash IC9651 behind IC5001. It lies inside the dual-port RAM the two
  CPUs share at CS2, so the widths most likely come from the display CPU, and the updater's pages
  may be going to the display CPU rather than to the FPGA's flash (inferred). Superseded as an
  FPGA port; what answers there is unknown. See [../../ic7610/firmware.md](../../ic7610/firmware.md).
- **IC-7610 display back buffer and CS3 frame buffer (superseded 24 Nov 2026, Advance 54).**
  Earlier versions of this page said the main CPU renders into a back buffer at `0x202ccc80` and
  copies changed lines by DMA channel 6 to an 800 × 480 frame buffer on CS3, scanned out by the
  sub CPU, and gave CS2 as "FPGA configuration and control". The DMA path is the main CPU's
  30-second audio recorder; the display CPU draws the screen from domain 2 into its own on-chip
  RAM; and CS2 carries the dual-port RAM between the CPUs. See
  [../../ic7610/firmware.md](../../ic7610/firmware.md).
- **IC-7610 S-meter address (corrected 24 Nov 2026, and again 25 Dec 2026).** Earlier versions
  of this page documented `0x2020037a` as "the S-meter source (scale 0 to `0x438d`)", reading it
  as a single scalar. The 24 Nov 2026 correction made it element i=12 of the display-meter array
  at `0x20200362` (`0x20200362 + 2·12 = 0x2020037a`), with the cap, scale and smoothing applied
  in one step. Both are superseded: `0x2020037a[rx]` is the capped, unscaled value per receiver
  that `15 02` reads, and the smoothing (`0x20200382`) and the 380/17,293 scale into the
  display bar (`0x20200362`) are a second stage, as in the row above (**confirmed (static)**,
  25 Dec 2026). `0x438d` is 17,293.
- **IC-7610 recorder playback port (corrected 24 Nov 2026).** Earlier versions said the 30-second
  recorder plays back on SSIF2. The TX/playback DMA endpoint is `0xe820c818`, which is SSIF3 by the
  `0xe820b000 + 0x800·n` map (SSIF2 at `0xe820c000` is unused); superseded (an independent static
  analysis, 24 Nov 2026). See [../hardware/peripheral-map.md](../hardware/peripheral-map.md).
- **IC-7610 SCI peer.** The 7610 notes call the SCI at `0xe800b800` the sub CPU's handshake
  link. The service manual runs its nets to the display unit's RX MCU IC101, and the traffic is
  the family front-panel protocol; [../links/front-panel.md](../links/front-panel.md) reads it as
  IC101 (inferred). Earlier versions of this page added that the display CPU's link is the CS1
  mailbox; that is superseded (IC-7610 session handover, 23 Nov 2026, §2, which put an operate
  feed on SCIF3 instead; that too is withdrawn, SCIF3 being the [REMOTE] port, 8 Dec 2026).
- **IC-9700 slot `+0x3e0000`–`+0x7ec000`.** Earlier versions of this page called these "data
  blobs" and a "component image". The IC-9700 cross-version report decodes them as the
  front-panel MCU's firmware, two fonts and a bitmap (table above).
- **IC-7610 SDRAM ownership.** Two SDRAM chips are fitted behind IC5001. The main CPU uses CS3
  for its audio recorder, and the display CPU uses CS3 (`0x0c400000`–`0x0c7fffff` in the
  emulator) as working memory. Which CPU reaches which chip is not traced. (Earlier versions of
  this question assumed the sub CPU scanned a main-CPU frame buffer out of CS3; superseded, as
  above.)
- **The "mirrors" in `memmap.txt`** (jeskko's note of mirrored regions around
  `0x4000`–`0x609f`) and **the IC-7300's RIIC0** (no driver found) remain open.
- **IC-705 external bus, SDRAM and most of its RAM layout:** unknown.

## Evidence

| Claim | Source | Confidence |
|---|---|---|
| RZ/A1H region table | icom-emu `notes/memory-map.md:10-31` (from the RZ/A1H Hardware User's Manual, R01UH0403EJ0600) | confirmed |
| IC-9700 CS0: a fetch from `0x0`–`0x7` completes with no prefetch abort; the word at `0x4` ran as a store to `0xe8be3724`, a synchronous external abort (DFSR `0x808`, LR_abt `0xc`) | a real IC-9700 (E1.50), 12 Dec 2026, abort record of a crashed OpenHamShack image | confirmed (radio) |
| CS0 has no device and returns floating-bus data | boot mode 3 vectors at `0xffff0000`, flash XIP at `0x18000000`; no CS0 device known | inferred |
| Identity mapping, regions mapped by the bootstrap | icom-emu `notes/memory-map.md:70-75`; `notes/base-loader.md:53-62` | confirmed |
| SPIBSC0 base and status; port base | icom-emu `notes/memory-map.md:77-81` | confirmed |
| SDHI0 at `0xe804e000`, MMCIF unused | icom-emu `notes/memory-map.md:83-93` | confirmed |
| CPU and flash part numbers | icom-emu `notes/ic7300-hardware.md:19`, `:24`; `notes/ic9700-hardware.md:13-20`; `machines/ic705/notes/bring-up.md:23-35`; IC-7610 Service Manual parts list (PDF page 19) | confirmed |
| IC-7300 flash slot table, resource locator | icom-emu `notes/memory-map.md:95-115` | confirmed |
| IC-9700 slot interior | SQ6EMM `IC9700_FLASH_LAYOUT.md` (Inside a slot) | confirmed (SQ6EMM) |
| IC-9700 fixed blobs: front-CPU streams, fonts, bitmap, slot tag | icom-emu `machines/ic9700/notes/firmware-versions-diff.md:50-56` | confirmed (decode); front-CPU attribution inferred |
| IC-705 slot start and flash layout | SQ6EMM `IC705_FLASH_LAYOUT.md`; icom-emu `machines/ic705/tools/build_flash.py` | confirmed (start) |
| IC-705 slot B `0x600000`–`0xbeffff`, marker `0xbf0000`, tail `0xc00000` as the updater writes them | IC-705 session test results, 22 Nov 2026, claims 7 and 8 | confirmed (emulated update) |
| IC-705 sub-CPU copy `0x262000`, graphics `0x26b000`–`0x5effff`, constant region `0xc00000`–`0xfbffff`, opening picture `0xfc0000` | icom-emu `machines/ic705/notes/firmware-versions-diff.md` §1–§3 (all 24 releases); [../../ic705/firmware.md](../../ic705/firmware.md), "The boot flash" | confirmed (decode and code); slot B used on hardware inferred |
| Slot and marker addresses, all four | boot-chain.md C4 | confirmed (literals) |
| IC-7300 RAM map, free region, heap, stacks | icom-emu `notes/memory-map.md:191-257`, `:259-289` | confirmed (static + emulator) |
| IC-7300 heap: allocator `0x20186230`, arena `0x20587b64`–`0x205dcb60`, 348,152 bytes when empty | zarthur `research/native-receive-memory.md` (commit `2a29126`; original instructions executed) | reported (zarthur), agrees with the row above |
| IC-7300 MMU attributes | icom-emu `notes/memory-map.md:274-289` | confirmed (live tables in emulator) |
| Main image sizes and ends | icom-emu `notes/firmware-versions.md:19`; SQ6EMM `IC9700_FLASH_LAYOUT.md` (stock E1.50 `osz`); `IC705_DAT_FORMAT.md` (E140 decoded); feature/7610-fw `notes/ic7610-container.md:17-19` | confirmed |
| Entry addresses | boot-chain.md C6 | confirmed |
| IC-9700 SDRAM, CS1, CS2, SPIBSC1, RAM addresses | IC-9700 session handover §1–§2; icom-emu `machines/ic9700/notes/bring-up.md:11-16`, `:81-96` | confirmed |
| IC-9700 graphics pack goes to SDRAM | SQ6EMM `IC9700_FLASH_LAYOUT.md`; `machines/ic9700/notes/bring-up.md:13-14` | confirmed |
| IC-9700 two 40,000-byte buffers (`0x204671e0` RAM, `0x0c2d99c0` SDRAM) in `fpga_bulk_dma_init`'s literal pool, each once, E1.50 and v14; no software reads them, and the VDC5/OpenVG/Ethernet/SD/USB/JCU/ROMDEC consumers are specifically excluded; the DMA is block mode (one DREQ, one block per power-on) | OpenHamShack project, 30 Nov 2026 (static analysis); consumer exclusion and block-mode decode by an independent review, 30 Nov 2026 (via OpenHamShack), and the 9700 Emulator session | confirmed (static, two sources); the DMA reads back ARM scratch RAM (next row) |
| IC-9700 CS1 window map: `+0x000`–`+0x3FF` ARM scratch RAM, `+0x400`–`+0x7FF` mailbox X (system soft CPU param/status RAM), `+0x800`–`+0xFFF` mailbox R2 (DSP soft CPU scope interface), `+0x1000`–`+0x1FFF` unassigned; `+0x000` quarter (`M10K.072.114` + `M10K.087.113`, 512 halfwords ARM-facing) read back by the one-shot bulk DMA; ARM `+8`/`+4` writes are scratch markers, not Nios commands/acks | OpenHamShack project, 30 Nov 2026 (inverter-aware netlist decode); `+0x000` owner internal analysis notes | confirmed (structural) |
| IC-705 RAM addresses | icom-emu `machines/ic705/notes/sq6emm.md:22-24`, `:45-50`; `machines/ic705/notes/bring-up.md:97-112`, `:251` | confirmed (emulator) |
| IC-705 CI-V input queue, RS-BA1 capabilities record, ICAP app window | IC-705 session test results, 22 Nov 2026, claims 1, 4 and 11 | confirmed (static; the app window in the emulator) |
| IC-705 USB CDC buffers, CI-V ring, frame assembler state | icom-emu `machines/ic705/notes/bring-up.md` ("CI-V over USB"), commit `e3b8028` | confirmed (emulator, E1.40) |
| IC-705 aux addresses are STM32 space | SQ6EMM `IC705_DAT_FORMAT.md` (Main structure) + STM32 memory map | inferred |
| IC-7610 peripherals, no VDC5 | feature/7610-fw `notes/ic7610-hardware.md:20-36` | confirmed (literal counts) |
| IC-7610 frame buffer on CS3, back buffer, DMA ch6, 800×480 | feature/7610-fw `notes/ic7610-emulation.md:436-451` | superseded (Advance 54): the DMA path is the audio recorder |
| IC-7610 main-CPU CS3 is the 30-second audio recorder; no frame, VDC5 or OpenVG in the main image | icom-emu branch feature/7610-fw at fdc56d4, `notes/ic7610-emulation.md:2500-2512` (Advance 54); `notes/ic7610-hardware.md:46-63` | confirmed (static, three analyses) |
| IC-7610 dual-port RAM on CS2 `0x08000000`; `0x08001bc0` inside it | same, `:3017-3038` (Advance 60); [../../ic7610/firmware.md](../../ic7610/firmware.md) | confirmed (emulator); inside IC5001 inferred |
| IC-7610 display-CPU addresses | icom-emu branch feature/7610-fw at fdc56d4, `notes/ic7610-emulation.md` Advances 54–59 (`:2513-3002`) | confirmed (emulator); the flash chip inferred |
| IC-7610 `0x20116970` table holds CI-V reply builders | same, Advance 46 and addendum | confirmed (static) |
| IC-7610 CS1 mailbox, SCI `0xe800b800` | feature/7610-fw `notes/ic7610-emulation.md:731-748` | confirmed (static); CS1 as the panel link superseded |
| IC-7610 SCIF3 buffers, CI-V tables (once called internal), VFO and S-meter addresses, `0x204a9390` count, screen index | IC-7610 session handover, 23 Nov 2026, §4–§6; feature/7610-fw `notes/ic7610-emulation.md` Advances 38, 39, 44 | confirmed (emulator) |
| IC-7610 S-meter in two stages: `0x20066cbc` stores min(v, 17,293) at `0x2020037a[rx]` (`0x20066d5c`…`0x20066d78`), read by `15 02` (`0x20068abc` case 1); the meter bar (`0x20067e94`…`0x20067f3c`) caps, smooths into `0x20200382[i]` (`0x20067c3c`, k from `0x20128776`) and scales 380/17,293 into `0x20200362[i]` (`0x20067f14`). Supersedes the 24 Nov 2026 "element i=12 of `0x20200362`" | Main 1.45, 25 Dec 2026; earlier, an independent static analysis, 24 Nov 2026 (meter M06), for the mask, cap and scale addresses | confirmed (static) |
| IC-7610 audio recorder plays back on SSIF3, not SSIF2: TX endpoint `0xe820c818` = SSIF3 by the `0xe820b000 + 0x800·n` map | an independent static analysis, 24 Nov 2026 (audio A01/A02/A10) | confirmed (static/emulator); the physical codec peer inferred |
| IC-7610 `0x200a4db0()` is the re-export transport-busy gate: zero iff `0x20200698`, `0x20200699` and CS2 `+0x8a` are all zero | an independent static analysis, 24 Nov 2026 (reexport R04) | confirmed (static) |
| IC-7610 field-serializer table | feature/7610-fw `notes/ic7610-emulation.md` Advance 45 addendum 2 | superseded (Advance 46): CI-V reply builders |
| IC-7610 Main SDRAM `0x0c2xxxxx` sections execute-never; the small page at `0x209f0000` executable | the translation table stock Main 1.45 builds, read in an emulator run at operate, 25 Dec 2026 | confirmed (emulator) |
| IC-7610 SCI peer is the front MCU IC101 | IC-7610 Service Manual, MAIN 5/11 (PDF page 88), front and display unit sheets (PDF pages 80, 81) | inferred |
| IC-7610 RSPI3 = scope SPI to IC5001 | feature/7610-fw `notes/ic7610-hardware.md:20-36` (literal counts); SCP* nets, IC-7610 SM MAIN 6/11 (PDF page 89) | inferred |
| IC-7610 SUB CPU, SDRAM, FT601Q, TFP410, LVDS | IC-7610 Service Manual, MAIN unit inside view (PDF page 7), block diagram (PDF page 77) and parts list (PDF page 19) | confirmed |
| `0xe8008800` is SCIF3 | RZ/A1H register map as used in `machines/ic705/notes/bring-up.md:66` (FTDR `0xe800880c`) and `notes/multi-cpu-images.md:82` | inferred |

Credits: the RZ/A1H map and the IC-7300 RAM and MMU maps are jeskko's (icom-emu `notes/`, MIT).
The IC-9700 and IC-705 flash layouts are SQ6EMM's (cited, not copied). The IC-9700, IC-705 and
IC-7610 RAM and bus facts come from the respective Emulator sessions, the IC-705 board map via
BI1BIF. The run of the IC-7300's heap allocator is zarthur's
(`ic-7300_firmware`, MIT).
