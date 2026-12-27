# IC-7610 firmware

An IC-7610 update file (`7610_*.dat`) is a second-generation Icom container: a 52-byte (`0x34`)
plain header, three MD5-sealed domains of about 4 MiB each, and a short trailer. **Two of the
three domains are ARM images for the radio's two RZ/A1H processors.** Domain 1 is the main CPU's
bootstrap and slot image. Domain 2 is the display CPU's image, coded the same way with a
different starting value: it carries the VDC5 display driver, an EGL/OpenVG graphics stack,
FreeType and libpng, and an 800 × 480 screen, and it calls itself `SX3864 V3.91`. Domain 3 is
coded the family way too — autokey (seed `0xcc`, counter `0x40`) then LZSS, like domains 1 and 2
(corrected 24 Nov 2026 from an earlier "plain LZSS, no autokey" reading; see "Disagreements") —
and decodes to `0x7a8690` = 8,029,840 bytes with a version tag, an indexed data block and a
candidate RF-FPGA configuration region. Both CPU images have been booted in the emulator. Icom say an update
writes four units, Main CPU, Sub CPU, Front CPU and FPGA; all four now have an image. Main CPU, Sub CPU and FPGA correspond to domains 1, 2 and 3. The Front CPU (the panel MCU IC101), is a separate
programmable target inside domain 1, a loader and a controller program at flash offset `0x3f0000`
(corrected 8 Dec 2026 from "slot offset `+0x3f0000`": the package sits at a fixed boot-flash
offset, between slot A and slot B, not relative to a slot), found by an independent static
analysis, 24 Nov 2026 (below). An earlier version of
this page called domain 2 a finished Arria V bitstream and put the display CPU's image in domain
3; that was wrong (24 Nov 2026, Advance 54; see "Disagreements"), and an earlier version also
listed the Front CPU's image as "not found". This page is the IC-7610's
summary: what the file holds, where each part goes, how the two images sit in memory, the
mailbox between them, and what each release changed. The format itself, the updater and the boot
chain are in `common/` and are linked rather than repeated.

See also: [../common/firmware/container-format.md](../common/firmware/container-format.md)
(the byte layout, "IC-7610"), [../common/firmware/update-mechanism.md](../common/firmware/update-mechanism.md),
[../common/firmware/boot-chain.md](../common/firmware/boot-chain.md),
[../common/firmware/memory-map.md](../common/firmware/memory-map.md),
[../common/links/multi-cpu-images.md](../common/links/multi-cpu-images.md),
[../common/firmware/rtos-and-tasks.md](../common/firmware/rtos-and-tasks.md),
[eeprom.md](eeprom.md), [backup-and-recovery.md](backup-and-recovery.md).

## Current release and complete file map

Icom lists **1.45**, dated **5 December 2025**, with Main CPU 1.45, Sub CPU 1.07, Front CPU 1.01
and FPGA 1.12. The international IC-7610 and Japanese IC-7610/IC-7610M downloads were both
retrieved on 29 November 2026. Both ZIPs passed their CRC checks and are byte-identical. The
archive contains one update file. [Icom Global](https://www.icomjapan.com/support/firmware_driver/4514/), [Icom Japan](https://www.icom.co.jp/support/drivers/8729/)

| File | Bytes | SHA-256 |
|---|---:|---|
| `7610_145.zip` | 8,429,262 | `25babfae961bbe95d80528e334859e4ecf9e9ca1c6e7938747fd632208d04202` |
| `7610_145.dat` | 14,020,668 | `0481ff749d13f6260229f4609b238b303004efd84ec4b0a5da3c87661c82d786` |

Each file range below excludes the following range's first byte. All three MD5 seals matched
the stored data. Every byte of the update file belongs to a row.

| File offset | Bytes | Part |
|---|---:|---|
| `0x000000` | 52 | Header with magic `33 88 66 45`, four unit stamps and stored/decoded sizes |
| `0x000034` | 4,194,304 | Domain 1, Main CPU flash image |
| `0x400034` | 16 | Domain 1 MD5 |
| `0x400044` | 4,194,304 | Domain 2, Sub CPU flash image |
| `0x800044` | 16 | Domain 2 MD5 |
| `0x800054` | 5,631,950 | Encoded domain 3, configuration and indexed data |
| `0xd5f022` | 16 | Domain 3 MD5 |
| `0xd5f032` | 10 | Eight ASCII bytes `4.91-000`, then model bytes `38 64` |

Both decoded 4 MiB CPU domains begin with a 64 KiB bootstrap. Domain 1 yields a 2,102,636-byte
Main CPU program (`70299db9c2f4…` SHA-256) and the independent 886-byte loader plus 65,536-byte
IC101 program at domain-relative `0x3f0000`. Domain 2 yields the 1,908,076-byte ARM display
program (`0f90745a046e…`), a 4,770,804-byte fallback graphics package and two SFNT font files
of 267,960 and 25,636 bytes. The identity-matched package lives at different flash addresses. The stock updater places the
same supplied image body in either bank. Both CPU domains, both programs, the front loader
and program, the three resource files and the expanded third domain reproduced the archived
1.45 hashes. [Display resource banks](#display-resource-banks)

### Decoded domain 3

The third domain uses the family autokey (feedback byte `0xcc`, counter `0x40`) and LZSS to
produce 8,029,840 bytes (SHA-256
`a2784b1fef5efdbf820d474c0658d7e213f610edbea628f2a961e19d9783dff7`). Its internal structure
is visible after the outer decoding (**confirmed**, bytes).

| Decoded offsets, end excluded | Contents |
|---|---|
| `0x000000–0x000008` | ASCII `33801120`, which matches the SCIF1 boot identity 3.38 and published FPGA version 1.12 |
| `0x000008–0x040000` | All `ff` |
| `0x040000–0x08ff9c` | An indexed data block starting with ASCII `30101010` |
| `0x08ff9c–0x100000` | All `ff` |
| `0x100000–0x7a8690` | Candidate RF-FPGA configuration region (6,981,264 bytes, including 128 leading and 460 trailing `ff` bytes) |

At `0x100080`, the configuration region starts with `56 56 56 56` at the same relative
offset as the bit-reversed RBF in the IC-9700. Its 1.45 SHA-256 is
`9e14f71f464c39f887cf0a0ce9eefc168830d79097af799e68071e8001adfe29`. Its position, tag, version
changes and the IC5001-to-IC8901 wiring support the RF-FPGA interpretation. The Arria V packet
layout, logic, routing and ownership of each internal memory region remain unresolved.
[IC-9700 comparator](../ic9700/firmware.md#current-release-and-complete-file-map)

#### Indexed data shared with the IC-9700

The first eight bytes are `30101010`. The directory starts at block-relative `+8`. Its first
record offset is `0x1380`, also the directory length. There are **624 directory records**
with two little-endian 32-bit fields each. For a record `(offset, count)`, read
`2 × count` bytes starting at `block + 8 + offset`. There are 154 populated slots, 123 distinct
byte ranges and 122 distinct payloads. Aliased slots share a range. The distinct ranges are
contiguous from block offset `0x1388` through the exclusive end `0x4ff9c`. The 624th record
starts at `0x1380`, within the directory. Treating offsets as relative to the start of the
version tag made this record look like data.

The same parser, with index base `+12`, accounts for the IC-9700's `ICOM20001000` data bank.
**148 populated slot IDs contain identical bytes in the two radios**, representing 118
distinct shared payloads. For example, slot zero is 3,206 bytes on each, SHA-256
`b15e0e2456aebc4316b69ce4bf0628c68ea457c93848d819d2cd6d9df9a9702d`. The IC-9700 stock
announcement routine hands tokens to the RF FPGA, and the shared data bank is the leading
candidate for spoken prompts. The IC-7610 data bank retains the same SHA-256 throughout the
audited 1.10–1.45 images while its RF-FPGA configuration changes. The update writer compares
this data at physical configuration-flash offset `0x40000`. The IC-7610 run-time reader,
the token-to-slot mapping and payload codec remain open.
[IC-9700 firmware trace](../ic9700/firmware.md#spoken-announcements-and-the-fpga-control-path)

### Where a new mode would run

| Layer | Confirmed boundary | What remains to establish |
|---|---|---|
| RZ/A1H Main CPU | Owns operating controls, sends modulation/playback audio on `DR_MOD`/`DR_PLY`, and receives `DX_AF`, `DX_REC`, `DX_FMT` and `DX_IF`. RSPI3 and GPIO selection carry scope status/rows. SCIF1 queries the RF FPGA during boot. | Trace the mode selector and sample-source selection to RF-FPGA registers, then characterise which sample taps precede mode-dependent filtering. A scope row contains magnitudes and cannot carry the phase needed for a modem. |
| Arria V RF FPGA | Sits between both ADCs and the TX DAC and implements receive filtering/demodulation and TX filtering/modulation. The schematics wire the `DSP*` nets to this FPGA. | An FPGA-native waveform needs a decoded register/stream boundary or logic and timing reconstruction. A raw transmit-I/Q path or filter bypass has yet to be demonstrated. |
| MachXO2 communications FPGA | Physically connects IC9651 to the Arria V configuration pins and participates in inter-CPU communication. | The aggregate domain does not establish how this device selects or interprets the other records. |
| Sub CPU and front MCU | Render the display and scan panel controls respectively, using their own software images. | A mode exposed in the UI still depends on a proven owner for waveform processing and a control contract with the Main CPU. |
| USB 2 wideband I/Q | FT601Q receives 1.92 MS/s, 16-bit I/Q from one selected receiver. | PC-side receive work can start on stock I/Q within the radio's bands. Icom documents output on this HF/50 MHz platform. |

[IC-7610 signal chain](signal-chain.md), [FPGA control and configuration links](../common/links/fpga-link.md), [Audio and DSP links](../common/links/dsp-protocol.md)

## Releases held

| Release | Evidence |
|---|---|
| 1.03–1.06 | Private archive copies. Header and all three stored MD5s checked. The legacy magic is `33 88 66 44`. The four legacy payloads need a separate decode. |
| 1.10, 1.11 | Private archive copies, decoded and component-hashed. |
| 1.20 | Official ZIP recovered and fully decoded. The fresh ZIP passed its CRC check. [Icom Global 1.20](https://www.icomjapan.com/support/firmware_driver/1949/) |
| 1.30, 1.41, 1.42 | Private archive copies, decoded and component-hashed. |
| 1.40 | Official Japanese ZIP recovered, all three domains decoded and component-hashed. [Icom Japan 1.40](https://www.icom.co.jp/support/drivers/7601/) |
| 1.44 and 1.45 | Fresh official ZIPs, decoded and compared to local reference extractions. [Icom Global 1.44](https://www.icomjapan.com/support/firmware_driver/4450/) |

The 1.20 DAT is 13,536,920 bytes, SHA-256
`113829fbdce3325329731d9e2afd7dc441e71dcd9c84c63ee21b72660375dd6a`. The previous CI-V
catalogue and emulator coverage retain their originally stated release scope. The 1.40 DAT
is 14,009,488 bytes, SHA-256
`c77558bd11742c05fba492eb2e5af9bc65ad971f0ef8d336e87b0fb5daddd7be`.

## The container, in one table

The full layout is in [../common/firmware/container-format.md](../common/firmware/container-format.md).

| Part | Codec | Destination | Changes |
|---|---|---|---|
| Header (`0x00`–`0x33`) | plain | read by the updater | four unit-version strings: `3.01-000`, `3.72-000`, `2.00`, `3.23` in 1.30; `3.01-000`, `3.91-000`, `2.00`, `3.38` in 1.44 and 1.45 |
| Domain 1 (4 MiB) | autokey (KEY `0xF4`, initial value 137) + LZSS | main CPU, boot flash IC4201: 64 KiB bootstrap + slot | every release |
| Domain 2 (4 MiB) | autokey (initial value 136) + LZSS from `+0x10008`; 1,908,076-byte display image decoded, entry `0x20005040`; a resource package (fonts, icons, logo) is appended in the same slot (below) | the display CPU IC6001 (Icom's Sub CPU); its flash IC6211 (inferred) | 1.30 → 1.44, not 1.44 → 1.45 |
| Domain 3 (`0x4e8e2a` in 1.30, `0x55efce` in 1.44/1.45) | autokey (seed `0xcc`, counter `0x40`) then LZSS (corrected 24 Nov 2026); decodes to `0x7a8690` = 8,029,840 bytes | RF-FPGA / DDC data; most likely the Arria V's configuration in IC9651 (plausible) | 1.30 → 1.44, not 1.44 → 1.45 |
| Trailer | plain | main version stamp: `4.81-000` (1.44), `4.91-000` (1.45), then model bytes `38 64` | every release |

Three points are worth drawing out. First, the header's unit versions changed in exactly two
places between 1.30 and 1.44 (`3.72` → `3.91`, `3.23` → `3.38`) and not at all between 1.44 and
1.45, which matches Icom's statement that only the Main CPU changed in 1.45. Second, one header
string is now tied to an image: `3.91-000` is domain 2's own internal version, `SX3864 V3.91`
(confirmed, static). The others are not tied down, and none is the "1.0x" form Icom print for
the Sub CPU, Front CPU and FPGA. Third, the trailer's `4.x1` stamp is the main image's internal
`SX3864 Vx.xx` version, not the public release number — `SX3864 V4.91-000` in 1.45, a copy of
which also sits in the decoded image head at `0x20005040`, immediately before the entry
(confirmed, static).

## The four units and the three domains

| Icom's unit | Part | Image in the file | Confidence |
|---|---|---|---|
| Main CPU | IC4001 RZ/A1H | domain 1 | confirmed |
| Sub CPU (the display CPU) | IC6001 RZ/A1H | domain 2 | confirmed (static and emulator) that domain 2 is the display CPU's image; that the display CPU is the chip Icom call the Sub CPU, inferred (below), and agreed with the 7610 session (Advance 63) |
| FPGA | IC8901 Arria V GX | domain 3 includes the expected tag and candidate RF-FPGA region | version and structure confirmed, packet and logic interpretation inferred |
| Front CPU | IC101 R5F52103BDFM (Renesas RX) | **domain 1, a fourth target at flash offset `0x3f0000`** (a loader and a 64 KiB controller program) | confirmed (static) that a fourth programmable image ships and is updated over a serial link; the part is confirmed (manual), service manual |

**Which unit domain 2 is.** The radio's INFORMATION screen names four units, Main, Sub, Front
and FPGA, and Icom's own documents say which chip each is. The service manual's
inside view and block diagram label IC6001 "SUB CPU" and IC101, the panel MCU on the display
unit, "FRONT CPU" (PDF pages 7, 77, 78); the Technical Report draws the scope data passing
"DRAW → SUB CPU → LCD"; and the release table below shows the Front CPU unchanged at 1.01
since 1.06 while domain 2 changed between 1.30 and 1.44, when Icom's Sub CPU went from 1.05 to
1.07. An RX MCU cannot run an ARM image in any case. These pages therefore call the display CPU
the Sub CPU (**inferred**, but from three independent Icom sources) and keep "Front CPU" for
IC101. This is agreed with the 7610 session, Advance 63 (`275d714`): its committed Advances
54–62 already said "display sub-CPU", and only its verbal update of 24 Nov used "Front CPU".

The service manual narrows the FPGA path. IC8901's configuration pins (DCLK, DATA0,
nCONFIG, nSTATUS, CONF_DONE) all run to IC5001 as the `RBT_*` group, its nCE is grounded, and
its MSEL pins are strapped 1-0-0-0-1 (MSEL0 and MSEL4 high through R8901, MSEL1–3 low). IC9651
connects only to IC5001, on the `RFL_*` group. So the Arria V does not read its own flash: IC5001
holds the flash and feeds the FPGA serially. That is passive-serial configuration with IC5001 as
host, the arrangement the IC-9700 uses with its MachXO CPLD (net reading confirmed; the MSEL value
read as passive serial from Intel's table, which is not held, so **inferred**). It fits Icom's
"the programs that operate the FPGA are stored in an external Flash ROM": an update writes the
FPGA's image into IC9651 through IC5001, after which IC5001 configures the FPGA on every
power-up. The domain-3 configuration region, boot identity and schematic wiring support this path. The indexed middle block shares records with the IC-9700. Its IC-7610 run-time reader remains unverified. See [../common/links/fpga-link.md](../common/links/fpga-link.md).

The Front CPU image is no longer a gap. An independent static analysis, 24 Nov 2026,
found a fourth programmable target inside decoded domain 1, at flash offset `0x3f0000`: a package
whose header describes two streams, a small serial loader at `0x3f0010` and a controller program
at `0x3f4000` that expands to 65,536 bytes. The program carries the identifier `ICOM3864F`, the
version string `3.01-000`, and ends with the reset-vector address `0xfffff175`; its vectors and
instruction shape fit the RX family, so it is read as IC101's image. That a fourth target ships
is **confirmed (static)**, and the controller it feeds is the R5F52103BDFM (**confirmed
(manual)**, service manual; corrected 8 Dec 2026: earlier versions marked the RX identity
inferred and gave the offsets as slot-relative). The package is present and identical in all three releases, which fits
Icom changing the Front CPU only once (1.00 to 1.01, at release 1.06) and carrying 1.01 ever
since. It is absent from the decoded `main.bin` extraction only because it sits in another region
of the slot, past the main image. This matches Icom's statement that the updater writes the Front
CPU, and it is consistent with the 7610 session's naming (Advance 63): the fourth target is the
Front CPU, IC101.

The controller is reprogrammed over a serial link by an updater routine at `0x2003c578`, invoked
from `0x2003f574` using flash offset `0x3f0000` (or the alternate package at `0x7e0000`). That
routine sends the enter-loader request `FE 00 02 FD`, performs the loader handshake, expands the
small loader (`0x2003ca64`) and the program (`0x2003cb88`) and transfers addressed blocks over
the SCI — the same routine the 7610 emulator session read as an operate-mode "link training"
state machine to the front MCU (see [front-panel.md](front-panel.md)).
The display unit's J101 shows that IC101 can also be reprogrammed at the factory over its FINE
pins. See [open-questions.md](open-questions.md).

### Display resource banks

The display CPU's 8 MiB IC6211 flash is mapped at `0x18000000`. The lower bank occupies
`0x18010000–0x18400000` and the upper bank `0x18400000–0x187f0000`, both end-exclusive.
The shared bootstrap is in the first 64 KiB. The marker at `0x187f0000` selects the
upper bank when it contains `SX3864 V1.00-000`. The stock resource loader
`0x20009008` and font selector `0x2000b5e4` use that same test.

| Resource | Lower XIP address | Upper XIP address | Decoded length |
|---|---:|---:|---:|
| Package prefix | `0x18010000` | `0x18400000` | — |
| Package LZSS stream | `0x180f4648` | `0x184e4648` | 4,770,804 bytes |
| First SFNT face | `0x18320004` | `0x18710004` | 267,960 bytes |
| Second SFNT face | `0x18370004` | `0x18760004` | 25,636 bytes |

The stock updater proves how those upper addresses receive the official assets.

1. The Main CPU descrambles the front of domain 2 and copies its byte range
   `0x4f00–0x4f10` to mailbox `0x08001ac1` at `0x2003f12c–0x2003f168`. In
   1.45 that range is exactly `SX3864 V1.00-000`. It then sends status `0xe0`.
2. The orchestrator calls `0x2003b4e0` at `0x2003f250`. This worker updates MD5 on
   the stored bytes, calls autokey `0x2003b240` and copies the decoded bytes to the
   `0x08001bc0` mailbox in 1,024-byte pages. The receiving display worker
   `0x20059830` takes 64 pages per flash sector. Running the main worker against
   the official encoded 1.45 domain reproduced all 4,096 decoded pages, SHA-256
   `37d7402d132133949a80dcaa29991b2f69c25fccc8fd858b44d0bbfabfe938ed`.
3. Display updater `0x20059f34` compares the request tag. In the matched branch,
   the first 64 KiB goes to offset zero. The next `0x3f0000` bytes go to offset
   `0x10000` (lower) or `0x400000` (upper), according to the display CPU's saved
   identity-selector byte at `0x201e3040`. The unmatched branch compares the
   entire 4 MiB from offset zero. The receiver `0x20059d20` compares each sector
   against XIP and invokes erase/program only when its bytes differ.
4. The Main CPU writes fixed handshake word `33 88 66 44` to `0x08001ad1`,
   followed by status `0xe8` and then `0xe9` at `0x08001ac0`. On the
   eligible `0xe8` path, `0x20059cc8` erases the marker sector and programs
   the 16-byte tag when the saved selector is upper. A lower bank leaves the
   marker erased (all `ff`). The handshake word is distinct from the current
   DAT header magic.

A separate stock receiver replay used the decoded official pages and synthetic flash
and handshakes. It exercised matching/lower, matching/upper and mismatching requests.
The upper output decoded to the same complete graphics package and SFNT faces as the lower
image. Package SHA-256 was
`4dfac9d11fe2b8d8570dd19842e37f9eb8c83ff2f856d76b28bb1898877716bc`.
This establishes the official updater's source and destination. Bytes currently on a
particular radio and their history before its latest update were outside the replay.

## Flash layout of the main boot flash (IC4201)

| Offset | Content | Changes 1.30–1.45 |
|---|---|---|
| `0x000000`–`0x00ffff` | bootstrap: vector page at `0x0000`, loader copy at `0x4000`, the rest erased | **identical** in all three releases (SHA-256 `ca64efb5…979e`) |
| `0x010000` | slot A: u32 decompressed length, LZSS main image from `+4` | every release |
| `0x3f0000` (4 KB), `0x3f4000` (20 KB) | the **fourth programmable target**: a serial loader at `0x3f0010` and a controller program at `0x3f4000` that expands to 65,536 bytes, carrying `ICOM3864F`, version `3.01-000` and reset vector `0xfffff175` (an independent static analysis, 24 Nov 2026). Formerly read only as "two fixed data blocks" | identical in all three |
| `0x400000` | slot B, same format as slot A (**confirmed (static)**) | — |
| `0x7e0000` | alternate front-controller package | — |
| `0x7f0000` | slot selector: 16 bytes compared with `SX3864 V0.10-000` | — |

The domain is exactly the IC-7300's 4 MiB slot size, and the bootstrap, loader and slot header
match the IC-7300's shape rather than the IC-9700's. **Slot B is confirmed, not inferred**
(corrected 8 Dec 2026): the RAM loader compares all 16 bytes at flash `0x7f0000` with
`SX3864 V0.10-000`; an exact match selects slot B at `0x400000`, anything else (erased included)
slot A at `0x10000`. There is no validation and no fallback to the other slot (**confirmed
(static)**, RAM loader `0x20004374`; [firmware-implementation.md](firmware-implementation.md#1-boot-and-hand-over)).
Earlier versions said the two-slot scheme was inferred by analogy with the IC-7300. This also
gives `V0.10`, listed below as having no known role, its job. Slot extents between the listed
starts are inferred.

## Memory-map deltas from common/

The skeleton (bootstrap translation table at `0x20000000`, loader at `0x20004000`, image at
`0x20005000`) is the family's. What is the IC-7610's own:

| Item | 1.30 | 1.44 / 1.45 | Source |
|---|---|---|---|
| Main image size | 2,102,600 B | 2,102,636 B | cross-version note |
| Entry | `0x20005050` | `0x20005050` | SQ6EMM; the emulator |
| Debug-console font-width table (RAM) | `0x20878bb4` | `0x20869c58` | cross-version note; emulator Advance 22 |
| CI-V command table | `0x2010be1c` | `0x20115f00` | [civ-commands.md](civ-commands.md) |
| Updater staging buffer, event queue | — | `0x202a7aa0`, `0x20711350` (1.45) | [../common/firmware/memory-map.md](../common/firmware/memory-map.md) |
| Audio-recorder working buffer (was read as a display back buffer) | — | `0x202ccc80` (1.45), copied by DMA channel 6 (`0x20093ab4`) to CS3 | emulator Advance 54 |
| Operate-state byte (loaded from EEPROM `0x3d80`) | — | `0x202014f0` (1.45) | emulator Advance 17 |
| Current screen-index halfword (`0x26` = **Save Setting**; `0x3d`/`0x3e`/`0x3f` = SD Card / Save / Load). The direct VFO digit-export path does not use it — digits export at index `0xffff`, and `0x26` indexes saved-list settings at `0x2005f9d8` | — | `0x202004b6` (1.45) | an independent static analysis, 24 Nov 2026 verification, folded as the 7610 session's Advance 66 (icom-emu `feature/7610-fw` `8c1689d`) |
| Operating frequency (VFO-A); display-VFO record (stride `0x10`, frequency at `+4`) | — | `0x20869bc4`; `0x208693dc` (1.45) | emulator Advances 39, 61 |
| Operate mailbox builder; its dispatcher; operate routine; parked flag; waker; periodic display service | — | `0x2005a92c`; `0x2005b0a0`; `0x200747fc` (the operate call is at `0x200749f0`); `0x20200524`; `0x2008e1c4`; `0x20005c0c` (1.45, as booted) | emulator Advances 61, 62; the dispatcher, operate and waker entries corrected from Advance 62's interior/return addresses by an independent static analysis, 24 Nov 2026 (R01/R02) |

The navigation machinery behind the screen-index correction (Advance 66) is now mapped. The main
image holds 24-byte navigation descriptors at `0x20129f78`/`0x20129f90`/`0x20129fa8` carrying
indices `0x25`/`0x26`/`0x27`, chosen by the base-code selector `0x200804c8`; ordinary operate
codes `0` to `0x12` store index `0xffff` (the dedicated writes are at `0x20080f7c`/`0x20080fd8`),
which is a legitimate VFO state and not a missing index; and the display CPU's matching page
records are at `0x20114cb4 + (code − 13)·0x20`, reached with exporter root selector 9. (An
independent static analysis, 24 Nov 2026; confirmed (static).)

The data area moved by `−0xef5c` between 1.30 and 1.44 and is stable between 1.44 and 1.45.
Every RAM address above is per release; anything that pokes RAM (the emulator's font stub, a
patch) has to be re-derived for each one. Flash-side and external-bus addresses (CS1 mailbox,
the CS2 mailbox, CS3) are the same in all three.

**CS3 on the main CPU is the 30-second audio recorder**, not a frame buffer. SSIF1's receive
data is decimated into 48-byte records (twelve sample pairs), captured to CS3 from `0x0c000000`,
read back and played out on SSIF3's transmit side (DMA channel 9), up to 39,990 records (30 s ×
1,333 records a second; corrected 8 Dec 2026 from "played out on SSIF2": SSIF2 is never
initialised, and only SSIF0/1/3/4/5 are used, **confirmed (static)**, `0x2008a45c`). The
main image contains no 800 × 480 frame size, no VDC5 access and no OpenVG access (confirmed,
static, Advance 54). Which user feature it serves (a receive recorder, a voice memory) has not
been traced.

An independent static analysis, 24 Nov 2026, confirms this chain from the main image
alone: the ring writer `0x200932ec` lays 48-byte records into the buffer at `0x202ccc80` and
wraps it; DMA channel 6 (`0x20093ab4`) programmes source, destination and length into the
channel-6 registers (`0xe8200180`/`+4`/`+8`) with the destination `0x0c000000` plus a record
offset; a duration-to-records conversion (`0x200939b8`, factor 1,333) gives a capacity of about
30.5 s; and the playback path (`0x20093da8`) feeds the records back through the audio queue. This
is a third independent reading that the `0x202ccc80` → DMAC ch6 → CS3 path is the audio recorder,
not the framebuffer an earlier version of this page described. The same analysis found no display
rendering in the main image (domain 1) at all — no VDC5 or OpenVG access — which is why the screen
is drawn by the display CPU; that there is a **second physical** RZ/A1H is a firmware inference
from two separately bootable images sharing one address space (the service manual's two-chip
labelling, below, confirms it independently), not something firmware alone proves.

## The display CPU's image (domain 2)

Domain 2 decodes, with the family's autokey and LZSS, to a 1,908,076-byte ARM image for an
RZ/A1H, loaded at `0x20005000` with its entry at `0x20005040`. It references VDC5 channels 0 and 1
(`0xfcff7400`, `0xfcff9400`), which the main image never touches; it carries Renesas's
LCD-driver path, an EGL/OpenVG stack, FreeType, libpng, the string `800x480`, user-interface
strings (external display resolution, scope and waterfall settings, display font), and its own
version `SX3864 V3.91`. Domain 2 is identical in 1.44 and 1.45, so the addresses below hold
for both.

| Item | Address | Confidence |
|---|---|---|
| Load address; entry; vector base the boot environment must set | `0x20005000`; `0x20005040`; `0x20005000` | confirmed (emulator) |
| Stack and task frames | top of the on-chip page at `0xffff0000` | confirmed (emulator) |
| Scan-out frame buffers, RGB565 800 × 480, stride 1,600, three of them | `0x205b8000`, `0x20673800`, `0x2072f000`; the operate plane (graphics plane 2 of channel 0) is double-buffered between `0x205b8000` and `0x2072f000`, and `GR2_FLM2` (`0xfcff770c`) names the one the panel shows, so a capture must read that register first | confirmed (emulator) |
| Graphics layer descriptor table | `0x20192280` | confirmed (emulator) |
| VDC5 channel 0 | `0xfcff7400` | confirmed (static and emulator) |
| Waterfall palettes: ten RGB565 tables | `0x20195b80` | confirmed (emulator) |
| Waterfall planes (in CS3) | `0x0c63b4d2`, `0x0c5ab352` | confirmed (emulator) |
| External working memory: CS3, zeroed at start-up; libpng input buffer | `0x0c400000`–`0x0c7fffff`; `0x0c4e0000` | confirmed (emulator) |
| Resource loader; identity it expects at `0x187f0000` | `0x20009008` (the loader that derives source/length from the package prefix is at `0x20009048`); `SX3864 V1.00-000` | confirmed (emulator) |
| Fallback resource package, appended in the domain-2 slot (prefix word `0x18010000`, resource stream `0x180f4648`, 4,770,804 B decoded, sha-256 `4dfac9d1…`, loaded to D2 `0x0c000000`); fallback SFNT faces at `0x18320004` (267,960 B, sha `3bb224df…`) and `0x18370004` (25,636 B, sha `19d2af9e…`) | `0x18010000`, `0x180f4648`, `0x18320000`, `0x18370000` | **confirmed (static, independent analysis)** that these are in the update container: the display CPU's own resource loader was re-run over the slot and reproduced the three hashes (24 Nov 2026 verification) |
| "Match" resource package and faces (identity-matched set) | `0x18400000`, `0x18710000`, `0x18760000` | the stock updater maps the same official package and faces into the upper bank. The synthetic flash output reproduces the lower assets byte for byte |
| Control loop; paint acknowledgement; scope frame consumer | `0x2000a188`; `0x20009aec`; `0x2000aea8` | confirmed (emulator) |
| GIC 41 set-up: DMA channel 0's transfer end (DMAINT0), handler `0x2005f7ec` (corrected 25 Dec 2026 from "mailbox doorbell") | `0x2005f83c` | confirmed (static) |
| Busy-poll loop servicing the main CPU's event blocks (`CS2+0x8c`/`+0x9c`) | `0x2005f8b8` | confirmed (static) |

The `0x18000000` addresses are the RZ/A1H's SPI multi-I/O bus space, where a CPU sees its SPI
boot flash. The resource flash is described on [hardware.md](hardware.md).

**The fonts, icons and OEM logo are in the update container (corrected 24 Nov 2026).** An
independent static analysis, 24 Nov 2026 verification, folded as the 7610 session's
Advance 66 (icom-emu `feature/7610-fw` `8c1689d`), re-ran the display CPU's own resource loader
(`0x20009048`, which derives source and length from the package prefix at `0x18010000`) over the
domain-2 slot and recovered a **fallback** graphics package — the OEM logo, menu-tile bitmaps and
two SFNT faces — appended in the slot after the 1,908,076-byte display image. The package decodes
to 4,770,804 bytes (sha-256 `4dfac9d1…`, loaded to `0x0c000000`); the two faces are at
`0x18320004` and `0x18370004`. An earlier version of this page (and of
[hardware.md](hardware.md), [backup-and-recovery.md](backup-and-recovery.md) and the common
pages) said these assets live only on factory flash IC6211 and are in no update file; that was an
extraction artifact — the decoder read only the domain-2 main image and missed the package in the
same slot. The identity at `0x187f0000` selects between this fallback package (`0x18010000`, faces
`0x18320000`/`0x18370000`) and an identity-matched "match" package (`0x18400000`, faces
`0x18710000`/`0x18760000`). [The stock display updater](#display-resource-banks) populates the lower or upper addresses
from the same body. Those assets can be recovered from the official domain.

## The CS2 mailbox between the two CPUs

The two RZ/A1Hs talk through a **dual-port RAM** that both see at `0x08000000` on chip select
CS2, about 8 KiB in use. The main CPU writes commands and screen data, the display CPU reads
them, and each handshake byte is written by one side and cleared by the other when taken
(write, then poll until cleared). The display CPU services the main CPU's event blocks
(`CS2+0x8c`/`+0x9c`) in a busy-poll loop (`0x2005f8b8`). Earlier versions of this page said an
interrupt, a "doorbell" on GIC 41, accompanied the polling for speed. **Corrected 25 Dec 2026:**
GIC 41 is DMAINT0, the end of a DMA channel 0 transfer. Its handler `0x2005f7ec` does only
channel 0's end-of-transfer housekeeping, and channel 0 moves a RAM waveform (`0x20261ea0`) out to
`0xfcfe3128`, which is PSR10: the `MDAT`/`MCK` latch-bus waveform of
[hardware-reference.md](hardware-reference.md#4-the-rf-path-in-hardware-terms). So GIC 41 marks the
end of a latch-bus transfer, not a mailbox arrival (**confirmed (static)**, by the agreement of the
handler, the channel's destination and the latch-bus routine). The operate redraw itself, however, is
**not** clocked by a cross-CPU doorbell: the redraw wake is a local periodic timer (GIC 154) and
the `+0xa20` paint request is **polled** from the shared CS2 state, so no cross-instance interrupt
is needed to drive it (two independent static analyses, 24 Nov 2026, converging with the
7610 session's Advance 64; this corrects the earlier paint-doorbell reading, Advance 62; see
[emulator.md](emulator.md), "The redraw wake"). That the RAM is inside IC5001, the COMM FPGA both
CPUs' buses meet in, is inferred from the wiring.

**Frames in operate mode are requested, and the request is notified (added 25 Dec 2026).** The
"no interrupt is needed" conclusion above holds for the wake and the paint flag, but it was
incomplete: on entering operate mode the main CPU sets `+0x4e` to 1, which switches off the
display CPU's own automatic frame service, and from then on asks for each frame explicitly. It
writes the command halfword at `+0x4c` (1 = draw a frame), sets `+0x4d` to 1 and raises bit 14 of
`+0x2002`; the display CPU takes that as **GIC 497**, a different interrupt from GIC 41 (the
latch-bus DMA's end) and from the GIC 154 timer. The 497 handler snapshots `+0x4c`, clears `+0x4d` and, for
command 1, signals the drawing task; the main CPU lowers bit 14 again when the next frame is
admitted. Shared memory carries the command but cannot by itself wake its consumer, which is why
a bridge that shares only the RAM drew one screen and stopped. Full redraws remain driven by the
main CPU's invalidations (bit 6), not by every admitted frame (**confirmed (emulator)**, the
IC-7610 Emulator session's Advance 67, with the producer and handler addresses in the table;
how bit 14 reaches the display CPU's GIC 497 input, presumably through IC5001, is **inferred**).

**A published paint is drawn only on a requested frame (corrected 25 Dec 2026: earlier versions
said that publishing a paint is enough to update the screen).** Writing the fields and then
`+0xa20` = 2 publishes a paint, but the display CPU does not draw it on that alone: it draws on
a frame the main CPU requests after it, `+0x4c` = 1, `+0x4d` = 1 and `+0x2002 |= 0x4000` (bit 14).
That is not always the next request: the display CPU can take a frame request, clearing `+0x4d`,
without drawing a paint that is pending, and the paint is then drawn on a later request
(**confirmed (emulator)**, a second study, 25 Dec 2026; corrected 25 Dec 2026: the paragraph had
said "the next frame"). So a paint is not lost when one request passes it by, but nor does one
request prove it was drawn. In that study the main CPU wrote `+0xa20` = 1 and then 2 for a paint,
and the display CPU cleared it.
A paint published with no frame request after it is never drawn (**confirmed (emulator)**,
25 Dec 2026, in operate mode; before operate entry the display CPU's automatic frame service is
still on, and a paint there was not tested). So the order for anything that updates the screen is fields, then the paint flag,
then a frame request. In the same runs the VFO-A characters at `+0xbe8` read as ASCII, for
example `1407400 ` for 14.074.00 MHz, and the seven soft-key records at `+0xa35` are 31 bytes
each (**confirmed (emulator)**), as the table has them.

"Main writes" in the table means the main CPU's own firmware was seen writing the field in the
emulator (Advance 60); "harness" means the field was supplied by the emulator's harness standing
in for the main CPU, and the display CPU's response to it was seen.

At boot Main never reads or verifies the display CPU's image; it only waits on
these CS2 flags, and no hash or signature check appears anywhere on Main's side
(**confirmed (emulator)** plus read of Main's path, 27 Dec 2026). Whether the
display CPU's own boot ROM verifies its image is **unknown** — only its reset
wiring, not its boot path, has been looked at ([hardware.md](hardware.md#the-two-cpus-link-and-the-display-cpus-flash)).

| Offset | Field | Evidence |
|---|---|---|
| `+0x48` | boot handshake: main writes 1, display clears; then 2, display clears | confirmed (emulator; main writes) |
| `+0x4a`, `+0x4b` | primary state (1 = start the UI workers) and its strobe | confirmed (emulator; main writes) |
| `+0x4c`, `+0x4d` | explicit frame request: main writes the command halfword at `+0x4c` (1 = draw a frame), then 1 at `+0x4d`, and raises `+0x2002` bit 14 (`0x2008e22c` → `0x200a4ac4`). The display CPU's GIC 497 handler `0x2000b504` snapshots the halfword, clears `+0x4d` and, for command 1, posts its control signal 2 (`0x2000b4f4`) | confirmed (emulator; main writes, display clears) |
| `+0x4e` | main sets 1 at operate entry (`0x20074814` → `0x200a4ad8`), turning off the display CPU's automatic frame service, so that frames come only on request | confirmed (emulator; main writes) |
| `+0x50` | releases the display CPU's readiness wait | confirmed (emulator; harness) |
| `+0x54` | display CPU's readiness: display writes 2, main waits for it and clears. Formerly read as "FPGA ready" | confirmed (emulator; both sides) |
| `+0x8c` (word), `+0x9c` (halfword); payload `+0x90`–`+0x9a` | event blocks; three must arrive before the display CPU's UI workers start. The payload is the seven front-end latch fields, RSTB1–RSTB5 then PSTB then MSTB ([hardware-reference.md](hardware-reference.md#the-control-latches-and-who-drives-them)) | confirmed (emulator; main writes) |
| `+0xb8`, `+0xb9`, `+0xba` | scope frame: ready (written **last**), receiver selector (0 none, 1 MAIN, 2 SUB), then 689 levels, legal range **0–200** (corrected 8 Dec 2026: earlier "ready, valid, 0–255"; levels above 200 read past the display CPU's 201-entry height and colour tables) | confirmed (emulator; main writes ready/selector, harness the magnitudes); confirmed (static), `0x2007e518` |
| `+0x36b`, `+0x373` | two 8-byte per-receiver scope records, one per receiver (`+0x36b` MAIN and `+0x373` SUB): byte 0 enables the receiver, byte 1 centre/fixed, **byte 2 HOLD** (`+0x36d`, `+0x375`; written by `0x2007e5b4`, and seen to follow `27 17` in the emulator), bytes 3–7 geometry (a change clears the history). Corrected 8 Dec 2026: earlier versions read byte 2 as "out-of-range (must be 0)". An independent static analysis, 24 Nov 2026, puts the second receiver's record at `+0x373`, not `+0x37b`: the display CPU copies 16 bytes from `+0x36b` (the two records), then the 8 bytes from `+0x37b` | confirmed (emulator; main writes); confirmed (static) |
| `+0x37b`–`+0x382` | 8 shared scope bytes: two settings bytes, MAIN and SUB speed selectors (two each), one setting, one Main flag (this reading, from firmware study of Main 1.45, replaces the earlier "byte 1 enables waterfall scrolling, byte 7 selects the append rule", 8 Dec 2026) | confirmed (static) |
| `+0x990`–`+0x9b4` | service blocks; opcode 2 on block A asks for a screen capture | static (from the display image); exercised once, returned an empty capture |
| `+0x9cc`; `+0x9d0`–`+0x9d2`; records `+0x9d4`/`+0x9f8` | meter and indicator packet. The writer is `0x20056b84`: it sets `+0x9d0` = 1, then the one-byte fields `+0x9d1`/`+0x9d2`, builds **two 36-byte (`0x24`) records** at `+0x9d4` and `+0x9f8` (loop of stride `0x24` starting right after `+0x9d2`), and tail-calls the publisher `0x20055eec`, which sets `+0x9cc` = 2; `0x20046b4c` clears `+0x9cc` to 0. A dispatcher (`0x2005b0a0`) runs the writer only while `+0x9cc` == 0 with a dirty bit set, and reads `+0x9cc` back for completion. So `+0x9d0`/`+0x9d1`/`+0x9d2` are three separate one-byte fields, **not** a record, and the two records begin at `+0x9d4`/`+0x9f8` — this resolves the earlier `+0x9cc`/`+0x9d0` reading (**confirmed (static)**, 27 Dec 2026, by reading the writer). The emulator study of 25 Dec 2026 fits it: the S-meter needle's `+0x9d8` (u32), `+0x9fc`, `+0xa00` and the u16 copy at `+0xb88` sit at `+4`/`+0`/`+8` into those records. The absolute base is now pinned: an emulator write-watchpoint trace of 27 Dec 2026 caught `0x20056be4` writing `CS2+0x9d0` = 1 and `0x20056c20` writing the first record byte with `r4` = `0x080009d4`, so the records sit at **CS2 + 0x9d4** (`r9` = `0x9d4` loaded by the MOVW at `0x20056c0c`, not live on entry — objdump mis-decodes that MOVW as `tst`, which is what had left the base inferred) (**confirmed (emulator)**, 27 Dec 2026) | writer, fields and record stride **confirmed (static)**; absolute base **confirmed (emulator)** at CS2 + 0x9d4 |
| `+0xa20` | paint flag: 1 initial, 2 paint; the display CPU clears it when done. A paint is drawn only on a frame requested after it through `+0x4c`/`+0x4d` and `+0x2002` bit 14, not necessarily the first such request; one with no later request is never drawn (corrected 25 Dec 2026: earlier versions read the flag alone as enough) | confirmed (emulator; main writes, display clears) |
| `+0xa24`, `+0xa25` | root screen (2 = operate); secondary pane (3 = spectrum scope) | confirmed (emulator; main writes) |
| `+0xa28` | scope mode | confirmed (emulator; harness) |
| `+0xa35` + 31·n, n = 0–6 | seven soft-key records, up to three 9-character lines each (corrected 8 Dec 2026 from `+0xa33`) | confirmed (static); records confirmed (emulator; harness) |
| `+0xb0f` + 11·n, n = 0–6 | seven bottom-menu records (corrected 8 Dec 2026 from `+0xb0d`) | confirmed (static); records confirmed (emulator; harness) |
| `+0xbda`, `+0xc9e` | TX badge state of the two receiver records (`+0xc9e` = `+0xbda` + `0xc4`): 0 none, 1 receive, 2 transmit, 3 inhibit, 4 readiness; the writer and the sprite table are in [firmware-implementation.md](firmware-implementation.md#10-front-controls-and-display) | confirmed (static); confirmed (emulator; main writes) |
| `+0xbe6`–`+0xbef` | VFO-A: two separator flags at `+0xbe6`/`+0xbe7`, then eight ASCII characters from `+0xbe8`: the frequency in Hz/10, right-aligned in seven characters, then a space (`1407400 ` at 14.074.00 MHz, 25 Dec 2026; the layout **confirmed (emulator)** in a second study the same day). An independent static analysis, 24 Nov 2026, confirms `+0xbe6` is a flag and the digits begin at `+0xbe8`, as the 7610 session's Advances 60–62 had it; the older "`+0xbe6` is the character field" reading was wrong | confirmed (emulator; main writes) |
| `+0xbf0`, `+0xcb4` | VFO record state byte: bit 0 set = the record is not focused, bit 1 set = the SUB record; so VFO-A reads `00` or `01` and VFO-B `02` or `03` | confirmed (emulator) |
| `+0xbf4`, `+0xcb8` | VFO record mode: LSB 0, USB 1, CW 2, CW-R 3, RTTY 4, RTTY-R 5, AM 8, FM `0x0a`. These are the main CPU's internal mode numbers (section 3 of [firmware-implementation.md](firmware-implementation.md#3-receive-chain-control-dual-receiver)), **not** the RF FPGA's word `22` codes, which swap LSB and USB and give AM `0x0a` and FM `0x0c`; PSK (6, 7 by that numbering) was not seen | confirmed (emulator); PSK inferred |
| `+0xbf6`, `+0xcba` | companion fields of the two frequency fields; blank in every run | static |
| `+0xc07`, `+0xccb` | VFO record filter number: 1 in FM, 2 in the other modes, in the runs seen (the default filter of each mode, **inferred**) | confirmed (emulator) |
| `+0xcaa` | VFO-B: two separator flags at `+0xcaa`/`+0xcab`, then eight ASCII digits from `+0xcac` (`+0xbe6` + `0xc4`; characters at `+0xbe8` + `0xc4`), in VFO-A's format — independent static analysis, 24 Nov 2026 | confirmed (emulator; main writes) |
| `+0xd06` | selected soft-key, encoded as slot + 13 | confirmed (emulator; harness) |
| `+0x1868`, `+0x1869`, `+0x187a`, `+0x18e9` | scope on, waterfall on, active, receiver 0 | confirmed (emulator; harness) |
| `+0x187d` | waterfall palette, 0–9 | confirmed (emulator; harness) |
| `+0x1882` | scope out-of-range status; non-zero draws "Scope Out of Range" | confirmed (emulator; harness) |
| `+0x18a4`, `+0x18d8` | byte `+0x24` of two per-receiver settings records at `+0x1880 + 0x34·rx`: the scope HOLD bit, written by the main CPU (`0x200582dc` in `0x20058244`). It is a second copy of the same bit as byte 2 of the row headers (`+0x36d`, `+0x375`), and both are written; SUB's record only once the dual scope is on ([firmware-implementation.md](firmware-implementation.md#5-scope-and-iq)) | confirmed (static); confirmed (emulator; main writes) |
| `+0x2002` | lifecycle word (0 or `0x8000`, [firmware-implementation.md](firmware-implementation.md#main--display-cpu-over-cs2)); **bit 14** is the frame-request notify, raised with `+0x4d` and lowered by main at frame admission (`0x2008e1f8`), seen by the display CPU as GIC 497 | confirmed (emulator; main writes); the electrical route to GIC 497 inferred |
| `+0x1bc0` | the main CPU reads debug-console font widths here, and the updater writes `0x400`-byte pages here | confirmed (static) for both accesses; what answers is unknown |

The display CPU copies the block from `+0xa24` into its own RAM before each paint, so an offset
`U` in its code is `+0xa24 + U` here.

**The two VFO records** (added 25 Dec 2026). Every VFO-A field has a VFO-B twin `0xc4` further on:
badge `+0xbda`/`+0xc9e`, characters `+0xbe8`/`+0xcac`, state `+0xbf0`/`+0xcb4`, mode
`+0xbf4`/`+0xcb8`, filter `+0xc07`/`+0xccb`. That fits the display CPU's own copy of each receiver's
record at `0x20240f4c + 0x138 + 0xc4·n`, whose badge byte is `+0x7e`: `+0xa24 + 0x138 + 0x7e` is
`+0xbda`. So the records most likely begin at `+0xb5c` and `+0xc20` (**inferred**; the boundary has
not been traced). The characters are the frequency in Hz/10, right-aligned in seven places and
followed by a space, so 14.074 MHz is `1407400 `. The state byte's bit 1 says which record it is
and bit 0 that it is not the focused one; the mode byte uses the main CPU's internal mode numbers,
not the RF FPGA's (**confirmed (emulator)**, a study of stock Main and display 1.45 on 25 Dec
2026; nothing here has been read from a radio). Fields in the table are as the 1.45 main image and the
1.44/1.45 display image use them.

Strings in the main image give the model code (`SX-3864`) and a history of internal versions:
`V0.9D`, `V0.10`, `V1.90`, `V3.94`, `V4.21`, `V4.36`, `V4.40`, `V4.91` in 1.45. Not all of these
are settings signatures. `V4.91` is the running build, the same stamp as the container trailer;
`V4.40` and `V0.9D` are the two EEPROM templates the boot checks (see [eeprom.md](eeprom.md));
`V1.90`, `V3.94` and `V4.21` are the older settings layouts the firmware recognises (see
[../common/firmware/settings-eeprom.md](../common/firmware/settings-eeprom.md)). `V0.10` is the
boot-slot selector identity (`SX3864 V0.10-000` at flash `0x7f0000` selects slot B; noted
8 Dec 2026). No role has been found for `V4.36`, which is why the common page does not list it.

## What each release changed

Icom's published unit versions, from the release pages and the old-version list (firmware pages
cited in [../SOURCES.md](../SOURCES.md)):

| Release | Date (Icom Japan) | Main | Sub CPU | Front CPU | FPGA | Headline change |
|---|---|---|---|---|---|---|
| 1.03 | 2017-11-20 | 1.03 | 1.01 | 1.00 | 1.02 | dual-scope TX meters; ACC XFC default |
| 1.04 | 2018-01-09 | 1.04 | 1.01 | 1.00 | 1.03 | noise after a cold start |
| 1.05 | 2018-01-31 | 1.05 | 1.01 | 1.00 | 1.04 | FPGA: SSB suppression, AM filter, COMP meter |
| 1.06 | 2018-03-01 | 1.06 | 1.02 | **1.01** | 1.05 | hang-ups; external display output |
| 1.10 | 2018-07-20 | 1.10 | 1.03 | 1.01 | 1.05 | RS-BA1 V2; SSB-D TBW; USB inhibit timer; Save Form; CI-V `29`, `1A 0A`, `1A 05 0296/0297` |
| 1.11 | 2018-07-30 | 1.11 | 1.03 | 1.01 | 1.05 | fixes the `27 00` USB scope format |
| 1.20 | 2018-08-24 | 1.20 | 1.04 | 1.01 | 1.06 | [USB 2] I/Q output; MAC address on the Information screen |
| 1.30 | 2021-04-23 | 1.30 | 1.05 | 1.01 | 1.06 | scope Scroll mode, fourth fixed edge; settings kept after an update but not a downgrade |
| 1.40 | 2023-11-22 | 1.40 | 1.06 | 1.01 | 1.10 | DPD, IC-PW2 linkage and forced reset improvements (Japan) |
| 1.41 | 2024-05-15 | 1.41 | 1.06 | 1.01 | 1.11 | DPD; IC-PW2 linkage; TX Inhibit `16 66`; manual All Reset on external-supply power-up |
| 1.42 | 2024-06-07 | 1.42 | 1.06 | 1.01 | 1.12 | HDSDR / [USB 2] error fixed |
| 1.44 | 2025-09-24 | 1.44 | 1.07 | 1.01 | 1.12 | Network Radio Name characters; tuner failure with DPD on |
| 1.45 | 2025-12-05 | 1.45 | 1.07 | 1.01 | 1.12 | RTTY/PSK decode text colour |

No 1.00–1.02 or 1.43 was published. Icom America's dates differ from Icom Japan's by a day or
more.

What the held files show against that table:

| Compared packages | Decoded components which changed |
|---|---|
| 1.10 → 1.11 | Main program only |
| 1.11 → 1.20 | Main and display programs, RF-FPGA domain |
| 1.20 → 1.30 | Main and display programs, fallback graphics. Domain 3 stayed byte-identical |
| 1.30 → 1.40 | Main and display programs, RF-FPGA domain, fallback graphics, first SFNT face |
| 1.40 → 1.41 | Main program and RF-FPGA domain |
| 1.41 → 1.42 | Main program and RF-FPGA domain |
| 1.42 → 1.44 | Main and display programs |
| 1.44 → 1.45 | Main program only. The header, domain 2 and domain 3 are identical. Domain 1's main program and MD5 changed, and the trailer carries the new main tag |

The two bootstrap images, front loader and program, and second fallback font are unchanged
across the nine decoded packages. The CI-V table grew from 158 entries in 1.30 to 165 in
1.44, and 1.45's is identical to 1.44's; that survey covered those three releases only, not the
others now held. [CI-V version table](civ-commands.md)

- **Stepping stones.** Icom require 1.06 before going from 1.05 or earlier to 1.11 or later, and
  1.11 before going from 1.20 or later back to 1.06 or earlier. 1.06 is the release that first
  changed the Front CPU; that the stepping stones mark the front-CPU image and a format change in
  the updater is a guess (claim 14 in [open-questions.md](open-questions.md)).

The per-release detail for the whole family belongs on `common/firmware/version-history.md`.

## Integrity and re-packing

The file carries one unkeyed MD5 per domain and no signature (see
[../common/firmware/update-mechanism.md](../common/firmware/update-mechanism.md)). The updater
stages chunks in RAM and accumulates MD5 on the stored bytes. Its domain-1 and domain-3
final digest comparisons sit after the corresponding write workers, but a bad stored domain-1
digest is refused before any write: "Illegal Data." about 4 s after YES, and no flash block
changed (**confirmed (emulator)**, 26 Dec 2026; corrected 26 Dec 2026: earlier versions said the
domain-1 comparison follows the write worker). Whether a corrupted data byte is caught before
writing is **unknown**. SQ6EMM's
`ic_rza1_repack.py` rebuilds domain 1 from a decoded image with a valid MD5; an identity re-pack
decodes back to the same image. Nobody has offered a modified file to a real IC-7610. The
emulator runs the stock updater from its SD card once the final YES is held (**confirmed
(emulator)**, 26 Dec 2026; corrected 26 Dec 2026 from "the emulator cannot run the updater yet";
see [../common/firmware/update-mechanism.md](../common/firmware/update-mechanism.md#ic-7610)).

## Disagreements and open points

- **The cross-version note's "asset region".** `feature/7610-fw-diff:machines/ic7610/notes/firmware-versions-diff.md`
  treats everything past flash `0x400000` as one region of "fonts, graphics, FPGA bitstream and
  TI C6x/sub-CPU payloads", finds "zero identical bytes" between 1.44 and 1.45 and concludes its
  decode parameters are wrong there. The container map and the per-domain MD5s show that domains 2
  and 3 are **identical** between 1.44 and 1.45; the note decoded them with domain 1's autokey
  settings, which neither uses (domain 2 starts from initial value 136; domain 3 is autokey too
  but with seed `0xcc`, counter `0x40` — see the domain-3 codec correction below).
  There is also no TI C6x in this radio. The container map is followed here.
- **The same note's "updater code is not in these images".** The updater is in the main image
  (orchestrator `0x2003e6a4` in 1.45) and checks MD5; see `feature/7610-fw:notes/ic7610-updater.md`.
- **Domain 2 as the Arria V's bitstream (superseded 24 Nov 2026, Advance 54).** Earlier versions
  of this page, following `notes/ic7610-updater.md`, said domain 2 is a finished FPGA bitstream
  with no Icom coding, streamed raw to IC5001, and that domain 3 was most likely the display
  CPU's image. Domain 2 decodes with the family autokey (starting value 136, where domain 1 uses
  137; its first 256 stored bytes match domain 1's in 255 places) and LZSS into an ARM image that
  drives VDC5, and it boots in the emulator. The "no codec" belief came from never trying other
  starting values. Domain 3 holds no ARM code and is not the display CPU's resource or font data
  either (Advance 57). The 7610 session flagged its container and updater notes for revision on
  23 Nov; at `275d714` they still carry the old reading.
- **Updater worker assignment.** Replaying stock 1.45 confirms `0x2003b4e0` descrambles
  and delivers domain 2 to the display CPU's mailbox. Updater `0x2003bca8` descrambles
  domain 3 before LZSS and begins serial flash comparisons at offset zero. Its 123
  candidate sectors extend through `0x7b0000` exclusive. The first 8,029,840 bytes
  reproduce the independently decoded domain and the remaining 31,088 bytes are all
  `ff`. When only flash sector `0x40000` was simulated as changed, only that sector
  reached the write helper `0x2003bc7c`. Radio flash was represented by stubs. The
  real write helper uses RSPI3 and the IC5001 wiring supports IC9651 as the destination.
- **"Front CPU" or "Sub CPU" for the display CPU (settled 24 Nov 2026).** The display CPU is
  the Sub CPU, IC6001; the Front CPU is IC101 (above). Agreed with the 7610 session, Advance 63
  (`275d714`); only its verbal update of 24 Nov used "Front CPU".
- **"Cyclone-class" bitstream.** The updater note's term; the part is an Arria V GX.
- **Direct FPGA configuration versus via flash.** Settled at the net level in favour of the
  flash (above): whatever the updater sends for the FPGA goes into IC9651 by way of IC5001, not
  into the FPGA itself. The exact protocol IC5001 speaks is unknown.
- **Domain 3 codec: "plain LZSS, no autokey, ~19.9 MB" (superseded 24 Nov 2026).** Earlier
  versions of this page, following `notes/ic7610-updater.md` and Advances 54/63, read domain 3 as
  raw LZSS with no autokey and gave a continuous inflate of about 19,918,360 bytes. An independent
  static analysis, 24 Nov 2026 verification, folded as the 7610 session's Advance 66
  (icom-emu `feature/7610-fw` `8c1689d`), overturns this: domain 3 is autokey (seed `0xcc`, counter
  `0x40`) then streaming LZSS, like domains 1 and 2 (the updater calls the autokey helper before
  the LZSS worker). The correct decoded size is `0x7a8690` = 8,029,840 bytes, the length the header
  carries at `+0x30`; 1.44 and 1.45 decode identical (sha-256 `a2784b1f…`) and 1.30 decodes to
  7,517,044 bytes (sha-256 `cc502e21…`). The old ~19.9 MB figure was an over-run of a wrong
  raw-inflate model. Domain 3 is programmed to serial flash through RSPI3; that it is the Arria V /
  IC9651 configuration image is plausible, not newly proven.
- **Display fonts, icons and logo: "in no update file; a chip dump is the only backup"
  (superseded 24 Nov 2026).** Earlier versions of this page and its neighbours said the display
  CPU's fonts, icons and logo live only on factory flash IC6211. The same verification shows a
  fallback resource package and two fallback faces are appended in the domain-2 slot of the update
  and recover without a chip dump (detail under "The display CPU's image (domain 2)"). The old
  negative was an extraction artifact. Both banks receive the same official body when selected
  by the stock updater. [Display updater trace](#display-resource-banks)
- **The Front CPU's image (found 24 Nov 2026).** Earlier versions of this page gave it as "not
  found". An independent static analysis, 24 Nov 2026, identified the fourth programmable
  target inside domain 1 at flash offset `0x3f0000` (a loader and a 64 KiB controller program carrying
  `ICOM3864F` and `3.01-000`), reprogrammed over a serial link by the updater at `0x2003c578`
  (above). That a fourth target ships is confirmed (static); that it is IC101's RX image is
  inferred. **Corrected 8 Dec 2026:** the offset is a fixed flash offset, not slot-relative; the controller is confirmed R5F52103BDFM (service manual). This agrees with Icom (the updater writes four units) and with the emulator's
  naming (Advance 63, Front CPU = IC101); it is recorded as a resolution, not a contradiction.
- **The CS2 field map (corrected 24 Nov 2026).** An independent static analysis places the
  second receiver's scope record at `+0x373` (not `+0x37b`, which is the shared-flags block) and
  the VFO frequency characters at `+0xbe8`/`+0xcac` behind the flags at `+0xbe6`/`+0xcaa`. The
  receiver-1 record at `+0x36b` and the character start at `+0xbe8` already matched the session's
  Advances 60–62; the corrections are the receiver-2 offset and any older reading that treated
  `+0xbe6`/`+0xcaa` themselves as the character fields. The table above now carries both.
- **The CS2 scope and soft-key fields (corrected 8 Dec 2026).** Firmware study of Main 1.45
  gives: `+0xb9` is a receiver selector (0 none, 1 MAIN, 2 SUB), not a "valid" flag; levels run
  0–200, not 0–255; byte 2 of each 8-byte receiver record is HOLD, not "out-of-range"; the eight
  bytes at `+0x37b`–`+0x382` are two settings bytes, two speed selectors each for MAIN and SUB,
  one setting and one Main flag; and the soft-key and bottom-menu records start at `+0xa35` and
  `+0xb0f`, two bytes later than the `+0xa33`/`+0xb0d` given earlier. The earlier readings came
  from harness-fed emulator runs; the static reading wins.
- **Slot B and the selector (corrected 8 Dec 2026).** Earlier versions marked slot B "inferred,
  by analogy with the IC-7300". The RAM loader's 16-byte compare at flash `0x7f0000` with
  `SX3864 V0.10-000` confirms it.
- **Recorder playback (corrected 8 Dec 2026).** Playback leaves on SSIF3 transmit (DMA channel
  9), not SSIF2; SSIF2 is never initialised.
- **RF version check (corrected 8 Dec 2026).** `3.38` or four spaces passes; see "Header unit
  strings" below.
- **Header unit strings**: `3.91-000` is domain 2's (the display CPU, above). `3.01-000`, the
  first header string, is now also tied: it is the version the fourth target's controller program
  carries (`3.01-000` beside `ICOM3864F`), so it is most likely the Front CPU's (**inferred**, from
  the string match). The main image itself treats `3.01-000` as the front unit's version: its updater
  compares the front's reported version with the string at `0x2003c170` and reprograms the
  front only on a difference (**confirmed (static)**, 26 Dec 2026). That the header field is
  that string's copy is still inferred. **`3.38` is the RF-unit FPGA's version** (**confirmed (emulator)**, from an
  emulator run of stock 1.44-era firmware, 25 Nov 2026, not from a radio): at boot the main CPU queries the
  RF-unit FPGA over SCIF1, sending `e0000000` and expecting `f0333338` (ASCII "338"); a
  different reply raises "FPGA firmware is wrong version", and the matching reply lets it boot to
  the operate screen. **Corrected 8 Dec 2026:** the check (`0x20044a38`) compares the formatted
  four bytes with `3.38` and then with **four spaces**, and either passes (**confirmed
  (static)**); four spaces is the stock no-reply sentinel, so a missing reply most likely passes
  too (**inferred**). Earlier versions said any missing or different reply raises the error. So `3.38` is the expected RF-FPGA version in 1.44/1.45, and `3.23` was
  presumably the same for 1.30 (**inferred**; only 1.44-era firmware was run). A second emulator
  run, 25 Dec 2026, confirms it again: with the class-F word `f0333338` the gate `0x20044a38`
  passes and boot reaches operate with no FPGA dialog (**confirmed (emulator)**). The last string,
  `2.00`, is still not tied to a unit.
- **1.40**: a Japan-only release reported from a machine-translated notice; not on Icom's
  English pages.

## Evidence

| Claim | Source | Confidence |
|---|---|---|
| Current file and predecessor provenance, domain seals and nine-version component comparison | Official 1.20, 1.40, 1.44 and 1.45 packages, archived 1.03–1.11, 1.30, 1.41, 1.42, matching extraction via `extract_container.py` and `extract_resflash.py` (29 November 2026) | confirmed (bytes), with 1.03–1.06 payload decoding open |
| Domain 3 version tag, middle index and configuration candidate | Decoded byte ranges and SHA-256, SCIF1 `f0333338`, Icom unit-version table and schematic, same relative RBF preamble on IC-9700 | bytes and public tag confirmed, full Arria V interpretation inferred |
| Header strings 1.30 vs 1.44/1.45 | `firmware-versions-diff.md` §8 (same branch) | confirmed |
| GIC 41 is DMAINT0, the end of the latch-bus DMA into PSR10, not a mailbox doorbell; the event blocks are busy-polled by `0x2005f8b8` | the IC-7610 Emulator session, icom-emu `notes/ic7610-platform-for-docs.md` at `7925d5d`, the GIC 41 section of 25 Dec (`:173-189`); [hardware-reference.md](hardware-reference.md#4-the-rf-path-in-hardware-terms) for PSR10 | confirmed (static), by agreement of the two readings |
| Domain codecs and workers | `feature/7610-fw:notes/ic7610-updater.md:18-56`; `notes/ic7610-container.md:24-45` | confirmed (static) |
| The emulator runs the stock updater from its SD card once the final YES is held (supersedes "cannot run the updater yet") | an emulator run, 26 Dec 2026, stock Main 1.45 and the stock 1.45 file | confirmed (emulator) |
| A bad stored domain-1 MD5 gives "Illegal Data." about 4 s after YES with no flash block changed (corrects "the domain-1 comparison follows the write worker") | an emulator run, 26 Dec 2026, stock Main 1.45 | confirmed (emulator); a corrupted data byte unknown |
| Main 1.45 compares the front unit's reported version with `3.01-000` (`0x2003c170`, also `0x2003d280`) and reprograms the front only on a difference | a static reading of Main 1.45, 26 Dec 2026 | confirmed (static); the header field as its copy inferred |
| Domain 3 codec and decoded size: autokey (seed `0xcc`, counter `0x40`) then LZSS; `0x7a8690` = 8,029,840 B (header `+0x30`); 1.44 == 1.45 (sha `a2784b1f…`), 1.30 = 7,517,044 B (sha `cc502e21…`); supersedes "plain LZSS, ~19.9 MB" | an independent static analysis, 24 Nov 2026 verification, folded as the 7610 session's Advance 66 (icom-emu `feature/7610-fw` `8c1689d`); header bytes `0x30`–`0x33` of the held files; [../common/firmware/container-format.md](../common/firmware/container-format.md) | confirmed (static, independent analysis) |
| Fallback fonts/icons/logo package appended in the domain-2 slot (prefix `0x18010000`, stream `0x180f4648`, 4,770,804 B, sha `4dfac9d1…`; faces `0x18320004`/`0x18370004`); no chip dump needed; supersedes "in no update file" | same verification (re-ran the display loader `0x20009048`) | confirmed (static, independent analysis); the bank-selection policy confirmed by the display updater replay (next row; [Display resource banks](#display-resource-banks)) |
| Display flash writer, bank selection and assets | Stock 1.45 Main CPU worker `0x2003b4e0`, display receiver `0x20059f34`, XIP loaders and synthetic flash | all 4 MiB matched the official slot, upper and lower bank outputs reproduced and asset hashes confirmed |
| Domain 3 sector map and compare-before-write | Stock 1.45 `0x2003bca8` replay using the encoded DAT, 123 observed comparison calls and an injected difference at `0x40000` | confirmed (synthetic I/O), chip operation untested |
| Domain 3 index extent and shared IC-9700 entries | Decode, bounds and exact payload comparisons over each bank | confirmed (bytes), run-time reader and codec open |
| Domain 2 is the display CPU's ARM image: codec, size, entry, contents, `SX3864 V3.91`; domain 3 non-ARM data | icom-emu branch feature/7610-fw at fdc56d4, `notes/ic7610-emulation.md:2513-2533` (Advance 54) | confirmed (static) |
| Domain 2 boots and draws | same, Advances 55–60 (`:2566-3091`); see [emulator.md](emulator.md) | confirmed (emulator) |
| Domain 3 is not the resource flash | same, `:2770-2795` (Advance 57) | confirmed (emulator) |
| Domain 3 = the FPGA's image | elimination; the session's reading "FPGA/DDC data" (icom-emu branch feature/7610-fw at 275d714, `notes/ic7610-emulation.md:3254`, Advance 63) | inferred |
| Updater worker pairing off by one | `notes/ic7610-emulation.md:2541-2548` (Advance 54) | unknown (asserted, not re-traced) |
| IC6001 "SUB CPU", IC101 "FRONT CPU" | *IC-7610 Service Manual* S-15418XZ-C1, MAIN unit inside view (PDF page 7); block diagram (PDF pages 77, 78) | confirmed (Icom's labels) |
| The radio's INFORMATION screen lists Main, Sub, Front and FPGA | icom-emu branch feature/7610-fw at 275d714, `notes/ic7610-emulation.md:3245-3246` (Advance 63) | confirmed (secondary: reported by the session) |
| Display CPU = Sub CPU (IC6001), Front CPU = IC101; agreed by the 7610 session | icom-emu branch feature/7610-fw at 275d714, `notes/ic7610-emulation.md:3245-3254` (Advance 63) | inferred (from Icom's documents); agreed by the session |
| Main-CPU CS3 is the audio recorder | `notes/ic7610-emulation.md:2500-2512` (Advance 54); `notes/ic7610-hardware.md:46-63` | confirmed (static, three analyses) |
| Audio-recorder chain (ring `0x200932ec` → `0x202ccc80`; DMA ch6 `0x20093ab4` → `0x0c000000`; 1,333 records/s, ~30.5 s; playback `0x20093da8`); no VDC5/OpenVG in the main image | an independent static analysis, 24 Nov 2026 (A2 PROVEN) | confirmed (static) |
| Fourth programmable target in domain 1 at flash offset `0x3f0000` (formerly given as slot `+0x3f0000`): loader + 64 KiB controller program, `ICOM3864F`, `3.01-000`, reset vector `0xfffff175`, in all three releases; updater `0x2003c578` (invoked `0x2003f574`) | an independent static analysis, 24 Nov 2026 (B10); firmware study of Main 1.45 | confirmed (static) that a fourth target ships |
| Front controller is R5F52103BDFM | service manual, parts list and sheet 10-1 | confirmed (manual) |
| Slot B at `0x400000`, selected by `SX3864 V0.10-000` at `0x7f0000`; no fallback | firmware study of Main 1.45, RAM loader `0x20004374` | confirmed (static) |
| Recorder playback on SSIF3 TX (DMA 9); SSIF2 unused; RF check accepts `3.38` or four spaces; CS2 `+0xb9` selector, levels 0–200, record byte 2 HOLD, soft keys `+0xa35`/`+0xb0f` | firmware study of Main 1.45 (`0x2008a45c`, `0x20044a38`, `0x2007e518`); [firmware-implementation.md](firmware-implementation.md) | confirmed (static) |
| CS2 field map: receiver-2 record at `+0x373`; VFO characters at `+0xbe8`/`+0xcac` behind flags at `+0xbe6`/`+0xcaa` | an independent static analysis, 24 Nov 2026 (A3) | confirmed (static) |
| Display-image addresses | `notes/ic7610-emulation.md` Advances 55–59 (`:2566-3002`) | as marked in the table |
| CS2 mailbox fields | same, Advances 55–60 (`:2604-2608`, `:2649-2682`, `:2736-2760`, `:2821-2850`, `:2916-2965`, `:3017-3038`), 61 (`:3108-3116`) | as marked in the table |
| Main-CPU operate-loop addresses | same, Advances 61–62 (`:3102-3238`) | confirmed (emulator) |
| Operate frames requested through `+0x4c`/`+0x4d` and `+0x2002` bit 14, notified to the display CPU as GIC 497 (handler `0x2000b504`); `+0x4e` = 1 at operate entry disables automatic frames | the IC-7610 Emulator session, icom-emu `notes/ic7610-emulation.md` at `f75b252`, `:3372-3431` (Advance 67), instruction checkpoints in a live two-CPU run | confirmed (emulator); the bit-14-to-GIC-497 wiring inferred |
| A published paint (`+0xa20` = 2) is drawn only on a later frame request (`+0x4c` = 1, `+0x4d` = 1, `+0x2002 \|= 0x4000`); with none after it the paint is never drawn — corrects "publishing a paint is enough"; VFO-A characters at `+0xbe8` (`1407400 `), soft keys 7 × 31 bytes at `+0xa35` | an emulator run, 25 Dec 2026, stock Main and display images 1.45 | confirmed (emulator) |
| S-meter needle driven through `+0x9d0` = 1, u32 position `+0x9d8`, `+0x9fc` = 0, `+0xa00` = 1, u16 copy `+0xb88`, published by `+0x9cc` = 2; position = v·360/16384 capped at 380 matched stock Main's needle at five levels | an emulator study, 25 Dec 2026, stock Main and display images 1.45 | confirmed (emulator); not seen on a radio |
| A frame request can be taken (`+0x4d` cleared) without drawing a pending paint, which is then drawn on a later request; refines the entry above, which said "the next frame"; main writes `+0xa20` = 1 then 2 | an emulator study, 25 Dec 2026, stock Main and display images 1.45 | confirmed (emulator) |
| VFO record fields: characters at `+0xbe8`/`+0xcac` as Hz/10 right-aligned in seven characters plus a space; state `+0xbf0`/`+0xcb4` (b0 not focused, b1 SUB); mode `+0xbf4`/`+0xcb8` (internal mode numbers); filter `+0xc07`/`+0xccb` (FM 1, others 2); badge `+0xbda`/`+0xc9e`; records `0xc4` apart | an emulator study, 25 Dec 2026, stock Main and display images 1.45; the record base from the display CPU's record copy (`0x20240f4c + 0x138 + 0xc4·n`) | confirmed (emulator); the record base inferred; not seen on a radio |
| Operate-loop entry addresses corrected: dispatcher `0x2005b0a0`, operate routine `0x200747fc` (call `0x200749f0`), waker `0x2008e1c4` (Advance 62's `…a4`/`…800`/`…9f4`/`…1c8` were interior/return addresses) | an independent static analysis, 24 Nov 2026 (reexport R01/R02) | confirmed (static) |
| Nav tables: 24-byte descriptors `0x20129f78`/`f90`/`fa8` (indices `0x25`/`0x26`/`0x27`); base-code selector `0x200804c8`; index `0xffff` writes `0x20080f7c`/`fd8` for codes 0–`0x12`; D2 page records `0x20114cb4+(code−13)·0x20`; exporter root 9 | an independent static analysis, 24 Nov 2026 (nav N01–N04) | confirmed (static) |
| Domains 2, 3 identical 1.44 = 1.45 | `feature/7610-fw:notes/ic7610-container.md` ("They are genuine independent components") | confirmed (MD5) |
| Domains 2 and 3 byte-identical 1.44 = 1.45, domain 1 differs (full-file comparison) | an independent static analysis, 24 Nov 2026 (B9 PROVEN) | confirmed (static) |
| Bootstrap identical 1.30–1.45; fixed blocks; main sizes | `firmware-versions-diff.md` §0, §2 | confirmed |
| Entry `0x20005050`, KEY `0xF4`, MD5 region `0x400000` | SQ6EMM `ic7610-bring-your-own-firmware` README (f950094) | confirmed |
| Updater writes four units | Icom, *IC-7610 Advanced Manual* A7380-2EX-6a, §13, p. 100 | confirmed |
| IC8901 configuration nets to IC5001; nCE grounded; MSEL 1-0-0-0-1; IC9651 only on `RFL_*` | *IC-7610 Service Manual* S-15418XZ-C1, MAIN 9/11 (PDF page 92) and MAIN 11/11 (PDF page 94) | confirmed (nets) |
| MSEL 10001 = passive serial | Intel *Arria V Device Handbook* Vol. 1 (683213), MSEL table, not held | inferred |
| FPGA programs in an external Flash ROM | Icom, *IC-7610 Technical Report* Vol. 3, PDF page 9 | confirmed (Icom) |
| Release table | Icom Japan firmware pages 1949–1955, 3298, 4101, 4125, 4450, 4514 and the old-version list (read 22 Nov 2026, not archived); Icom Docs research file, 22 Nov 2026, T1 | confirmed (official web pages) |
| 1.10 additions incl. Save Form and CI-V | *IC-7610 Firmware Update Information*, V1.10 sheet A7380-9EX-1, PDF page 10 | confirmed |
| Stepping stones | Icom release pages (as above), T2 | confirmed (official web pages) |
| 1.40 Japan-only | a machine-translated Icom Japan notice (research file, claim 22) | unknown |
| RAM shift `−0xef5c`; font table addresses | `firmware-versions-diff.md` §4, §7; `feature/7610-fw:notes/ic7610-emulation.md:634-660` | confirmed (static) |
| Internal version strings | `feature/7610-fw:notes/ic7610-hardware.md:11-16`; strings in the held 1.44 and 1.45 main images, re-read 23 Nov 2026 (1.44 has `V4.81` where 1.45 has `V4.91`) | confirmed; roles of `V0.10` and `V4.36` unknown |
| Identity re-pack | SQ6EMM README (Re-packing); `notes/ic7610-container.md` (SQ6EMM corroboration section) | confirmed |

Credits: the container map, updater reading, cross-version comparison, the decoding of domain 2
and the mailbox map are the 7610 Emulator session's (icom-emu branches `feature/7610-fw` and `feature/7610-fw-diff`, MIT). The decoder,
KEY and re-packer are SQ6EMM's (`ic7610-bring-your-own-firmware`, MIT), credited and not copied.
The LZSS family and the container lineage were first worked out on the IC-7300 by jeskko (MIT).
