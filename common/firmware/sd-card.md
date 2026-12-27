# The SD card

Each of the four radios has a card slot (full-size SD on the IC-7300, IC-9700 and IC-7610,
microSD on the IC-705), and the IC-7610 can use a USB flash drive for some of the same jobs.
The card holds the settings backups, voice and QSO recordings, decode logs, screen captures and
firmware updates, and on radios running SQ6EMM's or jeskko's modified firmware, the apps. This
page describes the card as the owner sees it (the folders, the file names, what each menu item
writes) and as the firmware sees it (the controller, the filesystem layer, what it checks when it
reads a file). It ends with practical advice, including a backup routine.

The short version for an owner: format the card in the radio, keep it at 32 GB or less unless
the manual for your radio says otherwise (the IC-705 from 1.40 and the IC-9700 from 1.50 take
SDXC cards to 256 GB), save a settings file after any change you would mind
losing, and copy the whole radio folder to a PC from time to time. The short version for anyone
modifying the radio: the firmware checks very little about the files it reads. The IC-705's
settings file carries a model code and a map revision, update files carry an MD5 their builder
writes, and nothing on the card is signed.

See also: [update-mechanism.md](update-mechanism.md) (the firmware update from the card, step by
step), [container-format.md](container-format.md), [rtos-and-tasks.md](rtos-and-tasks.md) (the
tasks that serve the card), [ui-and-graphics.md](ui-and-graphics.md) (the SD CARD menu as a
data table), [../modding/homebrew-sdk.md](../modding/homebrew-sdk.md) and
[../modding/sq6emm.md](../modding/sq6emm.md) (apps loaded from the card).

## Cards and formatting

| | IC-7300 | IC-9700 | IC-705 | IC-7610 |
|---|---|---|---|---|
| Slot | SD, front panel | SD, front panel | microSD, side | SD, front panel; also USB-A for a flash drive |
| Cards Icom names | SD to 2 GB, SDHC to 32 GB; SanDisk 2–32 GB checked | SD to 2 GB, SDHC to 32 GB; SDXC to 256 GB from 1.50, formatted in the radio; SanDisk 2–256 GB checked (January 2026 manual; the 2019 edition stopped at SDHC 32 GB) | microSD to 2 GB, microSDHC to 32 GB; SanDisk 2–32 GB checked (2021 manual); microSDXC to 256 GB from 1.40, formatted in the radio | SD to 2 GB, SDHC to 32 GB; SanDisk 2–32 GB checked; USB flash drive "interface 1.1 or 2.0", no size given |
| Format in the radio | MENU > SET > SD Card > Format | MENU > SET > SD Card > Format | MENU > SET > SD Card > Format | MENU > SET > SD Card (or USB Flash Drive) > Format |
| Remove while on | SET > SD Card > Unmount first | same | same | same; not needed when the radio is off |
| File-name length | 15 characters | 20 characters | 23 characters | not stated |
| Manual | IC-7300 Full Manual A7292-4EX-11, pp. 8-2, 8-3, 8-5 | IC-9700 Basic Manual A7508H-1EX, pp. 6-1, 6-2, 1-8; A7508H-1EX-7, p. 6-1 | IC-705 Basic Manual A7560D-1EX-6, pp. 6-1, 6-2; Advanced Manual A7560-7EX, p. 4-3 | IC-7610 Basic Manual A7380D-1EX, pp. 6-1, 6-2 |

Every manual says to format a card in the radio before use, "even preformatted cards for PCs",
and gives the reason: formatting "creates a special folder on the card that you need for
operations like updating the firmware" (IC-7300 Full Manual, p. 8-3). In practice the firmware
also creates its folder tree whenever it mounts a FAT32 card that lacks one: the IC-7300 and
IC-9700 emulators did so on cards formatted on a PC (below). Formatting in the radio is still the safe course,
because it guarantees a layout the firmware wrote itself. The manuals also warn that a format
does not erase everything, and that a card being disposed of should be physically destroyed.

No manual names a card speed class or gives recording time per gigabyte; SD Card Info shows
the free space and the recording time left. None names the filesystem either. The emulators
all run on an MBR-partitioned FAT32 card (type `0x0c`), built on a PC, and every radio mounts it, creates its folders and writes
files that `fsck.fat` passes. What a radio's own Format writes (FAT16 for small cards, FAT32,
the partition offset, the cluster size) has not been observed; no emulator has run Format yet.

## The folder tree

Every radio keeps everything in one top-level folder named after the model. Inside it the
layout is close to common across the family; the D-STAR radios add folders for DV logs,
pictures and GPS.

| Folder | IC-7300 | IC-9700 | IC-705 | IC-7610 | Contents |
|---|---|---|---|---|---|
| `IC-xxxx\` (top) | yes | yes | yes | yes (SD and USB) | firmware `.dat` files for an update go here |
| `Capture\` | yes | yes | yes | yes (SD and USB) | screen captures, PNG or BMP |
| `Csv\GpsMemory`, `RptList`, `YourMemory` | — | yes | yes | — | CSV import and export of GPS memories, the repeater list and UR call signs |
| `Csv\MemoryCh` | — | — | yes | — | memory channels as CSV |
| `Decode\Rtty\` | yes | yes | yes | yes | RTTY decode logs, text or HTML |
| `Decode\Psk\` | — | — | — | yes | PSK decode logs, text or HTML |
| `Gps\` | — | — | yes | — | GPS logger, `yyyymmdd_hhmmss.log`, NMEA sentences |
| `OpeningPicture\` | — | — | yes | — | candidate opening pictures, 24-bit BMP |
| `Picture\` | — | — | yes | — | Share Pictures images, JPEG |
| `Picture\Private\Rx`, `\Tx` | — | — | yes | — | RX and TX picture history, `.dat`, hidden from a PC |
| `QsoLog\` | — | yes | yes | — | DV QSO log, CSV, `yyyymmdd_hhmmss.csv` |
| `Reply\` | — | yes | yes | — | the DV auto-reply message, WAV, one only, 10 s at most |
| `RxLog\` | — | yes | yes | — | DV receive history log, CSV |
| `Setting\` | yes | yes | yes | yes (SD and USB) | settings files |
| `Voice\yyyymmdd\` | yes | yes | yes | yes | QSO recordings, WAV, one folder per day |
| `VoiceTx\` | yes | yes | yes | yes | TX voice memories T1–T8, WAV |

Sources: IC-7300 Full Manual p. 8-8; IC-9700 Basic Manual p. 6-7; IC-705 Advanced Manual p. 4-5;
IC-7610 Advanced Manual p. 68. The IC-705 manual's diagram draws `Private` beside `Picture`; the
firmware creates it inside `Picture` (below), so the diagram is read as nesting it there.

The IC-7610's USB flash drive gets only `IC-7610\`, `Capture\` and `Setting\`: recordings,
voice memories and decode logs go to the SD card only.

### What the emulators saw the firmware create

- **IC-7300** (v1.42): on mounting a blank FAT32 card, `IC-7300\` with `Capture`, `Decode\Rtty`,
  `Setting`, `Voice` and `VoiceTx`.
- **IC-9700** (E1.50): `IC-9700\` with `Setting`, `Capture`, `QsoLog`, `Voice` and the rest of
  the manual's tree.
- **IC-705** (E1.40): on a card already holding the manual's tree, it added `IC-705\Reply` and
  `IC-705\Picture\Private\Rx` and `\Tx`, dated from the radio's clock.

The IC-705's own folders and files have mixed-case long names (`Private`, `Rx`,
`Set20261121_01.icf` with the short alias `SET202~1.ICF`), so the IC-705 firmware writes VFAT
long-file-name entries. On the IC-7300 jeskko's reading of the filesystem code is that long
names are compiled out (a working assumption, not proved), and its file browser copies names
with 8.3 limits. The IC-9700's filesystem code handles long names (the firmware study, below);
whether it writes them has not been seen. The IC-7610 is not known.

## File names and formats

| File | Name | Format | Notes |
|---|---|---|---|
| Settings | `Setyyyymmdd_xx.<ext>`, `xx` a serial number; renamable | IC-7300 and IC-7610: `.dat`, binary. IC-9700 and IC-705: `.icf`, text | see below |
| QSO recording | `Voice\yyyymmdd\yyyymmdd_hhmmss.wav` (e.g. `20160106_120255.wav`) | WAV (RIFF); sample rate not given by Icom | a new file at 2 GB; split on TX/RX or squelch changes if File Split is on |
| TX voice memory | `VoiceTx\` (the IC-7300 firmware builds `voicetxN.wav`) | WAV | up to 1.5 minutes each, T1–T8 |
| Decode log | `Decode\Rtty\` (and `Psk\`), dated names | `.txt` or `.htm`, chosen in the log settings; cannot change while logging | the IC-7300 firmware filters on the extensions `TXT` and `HTM` |
| Screen capture | `Capture\` | PNG (default) or BMP, set by Screen Capture File Type | the POWER key captures once Screen Capture [POWER] Switch is ON |
| Firmware | `7300_*.dat`, `9700_*.dat`, `705*.dat`, `7610_*.dat`, in the top folder | the update container | see [update-mechanism.md](update-mechanism.md) |
| CSV export (IC-9700, IC-705) | `Your*yyyymmdd_xx`, `*` = `Rpt`, `Gps` (and `Mch` on the IC-705) | CSV; separator, decimal mark and date order set under Import/Export > CSV Format | "Before importing, make a backup" (IC-705 Advanced Manual p. 4-3) |
| QSO and RX logs (IC-9700, IC-705) | `QsoLog\` or `RxLog\yyyymmdd_hhmmss.csv` | CSV; the RX log's columns are listed in the IC-705 Basic Manual p. 8-14 | written to the card only, never shown on the radio |
| GPS log (IC-705) | `Gps\yyyymmdd_hhmmss.log` | plain NMEA (RMC, GGA, VTG, GSA, each selectable), every 1 s to 10 min; on by default | IC-705 Advanced Manual pp. 12-27–12-30 |
| Opening picture (IC-705) | `OpeningPicture\`, up to 23 characters | 24-bit BMP, 480×272 | IC-705 Advanced Manual p. 9-8 |

### Settings files

The settings file holds the memory channels and the radio's settings (IC-7300 Full Manual
p. 8-4). Loading offers ALL or Select: Select lets the owner leave out items such as the CI-V
address, REF Adjust (and on the IC-7610 antenna memory, REF IN and DPD Adjust), while the SET
mode settings and memory channels are always loaded. The radio then asks for a restart.

Two formats are in use:

- **IC-7300 and IC-7610: `.dat`.** The emulated IC-7300 wrote an 8,224-byte file
  (`Set20261122_01.dat`); its internal layout has not been decoded. The IC-7610's saved record is
  `0x1e1c` bytes, and part of its structure is now read: an optional 16-bit checksum — the negated
  byte-sum of the record — sits at `+0x1e18`, and the checker at `0x2003a8dc` rejects a mutation in
  the covered data while a verification-disabled call is accepted. EEPROM block 3 is excluded from
  the covered range. It is a per-record integrity field, not an EEPROM CRC (an independent static
  analysis, 24 Nov 2026, **confirmed (static)**; see
  [settings-eeprom.md](settings-eeprom.md)).
- **IC-9700 and IC-705: `.icf`, an ASCII text file with CRLF line ends.** Icom's IC-9700 manual
  says the file is the format of the CS-9700 programming software, which can edit it, and
  that the same file serves cloning one radio to another (voice memories are not included;
  IC-9700 Basic Manual p. 10-3). Icom's repeater-list downloads ship an `.icf` beside the CSVs,
  loaded with the Load Option "Repeater List Only" (IC-9700 Advanced Manual A7508-2EX,
  pp. 9-11, 9-12). The emulated IC-705 wrote a 589,697-byte file. Its first line is a model code (`4075` for the IC-705, the SX-4075 of its
  service name, followed by `0001`); then `#Comment=`, `#MapRev=` and `#EtcData=` lines; then 7,758
  records, each an 8-digit hex address, a 2-digit length (`20`) and 32 bytes of data in hex,
  covering addresses `0x00000`–`0x3c9bf` without gaps (about 243 KB); and finally a `#CD=` line
  with 32 hex digits (128 bits). This is the "Icom Cloning Format" that Icom's cloning software
  also writes (the IC-9700 session reports the same for its card and CS-9700 files). The `#CD`
  value is an **MD5 over the record bytes, seeded with six bytes: the model's firmware-file magic
  and its model code**. The IC-9700 study read this from the writer and the reader (seed `33 99
  11 33 39 13`, checked on loading together with the model line and a parity in `#EtcData`; no
  region or serial check) (icom-emu `machines/ic9700/notes/firmware/11-storage-update.md` §9,
  **confirmed (static)**; then **confirmed (emulator, E1.50)** on 24 Nov 2026, when a file saved
  in the emulated IC-9700, 555,801 bytes with records over `0x00000`–`0x391ff`, reproduced its
  `#CD` byte for byte: icom-emu `machines/ic9700/notes/eeprom-backup.md` at `1cdb4dc`). A Save
  Setting file from **GM4BRI's own E1.50 radio** (saved 30 Nov 2026) confirms this on real
  hardware: 555,801 bytes, `#MapRev=6`, 7,312 records of 37 bytes (BE32 address, length `0x20`,
  32-byte payload) decoding to the full 233,984-byte (`0x39200`) image and ending with the
  `IcomCloneFormat3` clone marker at logical `0x391E0`, and its `#CD`
  (`622B02F3C568EC7BAD8346E3809ED1EE`) validates against the seeded recompute (**confirmed (radio
  file)**). The same radio's **upgrade to E1.50** wrote such a file itself while converting the
settings to the new format — `IC-9700\Setting\Set20261130_01.icf`, 555,801 bytes — and each Save
Setting makes a new `SetYYYYMMDD_NN.icf`; this confirms the `.icf` name pattern and the file size
on real hardware (a real IC-9700 (E1.50), 3 Dec 2026 (OpenHamShack); **confirmed (radio file)**;
the contents are private, no settings bytes are recorded here). The radio writes **`#MapRev=6`**,
and **map revisions 6 and 7 are structurally
  identical** — same size, record format and checksum — differing only in the header string, so a
  MapRev-7-headed copy decodes byte for byte the same. The same rule with the IC-705's magic and model, `44 00 77 55 40 75`,
  reproduces the `#CD` of the emulated IC-705's file exactly (**confirmed (bytes)**, computed for
  this page, 24 Nov 2026). That is why the plain hashes tried earlier did not match. Each record
  line is a 32-bit offset, a length byte and the data, so the hash runs over those 37 bytes per
  line, decoded from hex.

**Versions.** Settings layouts change between firmware releases, and the files follow them.
After a firmware update the IC-7300, IC-705 and IC-7610 add a **Save Form** item to the SD CARD menu:
"Now Ver" or "Old Ver (x.xx – x.xx)", so a file can be saved for a radio still on older
firmware. A file saved in the current format cannot be loaded by an older release, and features
newer than the chosen format are left out (IC-7300 Full Manual p. 8-4, p. 12-13; IC-7610 Advanced
Manual p. 64; IC-705 Basic Manual pp. 6-2, 8-26). The IC-9700 has the same item, "Now Ver" or
"Old Ver" (Basic Manual A7508H-1EX-7, p. 8-22); its firmware writes the older layout by running
its settings converters downwards (`icf_save_prepare`, E1.50 `0x2005af9c`). This page said until
24 Nov 2026 that the IC-9700 manuals mention no Save Form; that was wrong. In the IC-7300's menu table Save Form is a permanent row, and
the table counts eight SD CARD entries where the notes record seven shown on a stock radio; a
visibility filter that hides Save Form until an update has happened would explain both
(inferred from the manual's wording, not traced). The IC-705 firmware from 1.26 converts older layouts at boot through a table of
earlier layouts, and the same table very likely serves Load Setting of an older file (inferred).

## The SD CARD menu

All four put the card's functions under MENU > SET > SD Card. The rows, as each Basic or Full
manual lists them:

| Row | IC-7300 | IC-9700 | IC-705 | IC-7610 |
|---|---|---|---|---|
| Load Setting, Save Setting | yes | yes | yes | yes (also under USB Flash Drive) |
| Save Form | after an update | yes (Basic Manual p. 8-22; from 1.10) | after an update | after an update |
| Import/Export (CSV) | — | yes | yes | — |
| Opening Picture | — | — | yes | — |
| SD Card Info | yes | yes | yes | yes |
| Screen Capture View | yes | yes | yes | yes |
| TX/RX Picture View | — | — | yes (up to 500 pictures) | — |
| Firmware Update | yes | yes | yes, and a second row for the AH-705 tuner | yes |
| Format, Unmount | yes | yes | yes | yes |

Sources: IC-7300 Full Manual p. 12-13; IC-9700 Basic Manual p. 8-18 (Unmount on p. 6-2); IC-705
Basic Manual p. 8-26; IC-7610 Basic Manual pp. 8-9, 8-10. In the IC-7300 firmware this list is
a data table (see [ui-and-graphics.md](ui-and-graphics.md)).

## What the radio checks when it reads a file

| File | Checks known | Source |
|---|---|---|
| Firmware update | file in the model's folder; IC-9700: magic and model bytes, unit versions, destination code, MD5 per domain; IC-705: a pre-write MD5 of every domain; IC-7300 and IC-7610: MD5 (after writing on the IC-7300, before on the IC-7610) | [update-mechanism.md](update-mechanism.md) |
| Settings | IC-7300: a "file check" step before loading. What it compares is not traced. IC-9700: the model and format line, a parity in `#EtcData` and the seeded MD5 in `#CD`, then conversion of an older map revision; no region or serial check. The IC-705's `#CD` follows the same rule (whether its loader checks it is not traced) | manuals; icom-emu `machines/ic9700/notes/firmware/11-storage-update.md` §9; this page |
| Screen Capture View | IC-7300: a PNG is decoded only if it is exactly 480×272, 8-bit, RGB or RGBA; how a BMP capture is shown was not followed | icom-emu `notes/memory-map.md:252` |
| Opening picture (IC-705) | the manual asks for a 24-bit BMP of 480×272; what the firmware does with anything else is not traced. Once set, the picture is copied into the radio's flash (`0xfc0000`) and shows with no card and after either reset | IC-705 Advanced Manual p. 9-8; [ui-and-graphics.md](ui-and-graphics.md) |
| Apps (modified firmware only) | IC-9700/IC-705 ICAP: magic, build, size and CRC of each `.APP` and runtime file; IC-7300 homebrew: the loader's own header checks | [../modding/sq6emm.md](../modding/sq6emm.md), [../modding/homebrew-sdk.md](../modding/homebrew-sdk.md) |

Nothing on the card is signed. For updates this is the point of
[update-mechanism.md](update-mechanism.md). For apps it matters more: an ICAP app runs
privileged in the radio's address space, so anyone who can put a file on the card of a radio
running SQ6EMM's firmware can run code on it.

One more thing found in the IC-705's updater (now also in
[update-mechanism.md](update-mechanism.md)): a pre-write check MD5s every domain first, and the
writer then re-computes the MD5 while it writes and compares it only *after* the slot marker is
written. A card read error during the second pass would leave the new slot selected even
though the first check passed (icom-emu `machines/ic705/notes/firmware-versions-diff.md:253-256`
at commit `fc8e190`; order confirmed, consequence inferred).

## How the firmware drives the card

### Controller and driver

The IC-7300, IC-9700 and IC-705 all use the RZ/A1H's SD host interface channel 0 (SDHI0, `0xe804e000`), not the
MMC interface. On the IC-7300 and IC-705 the firmware hands that base to Renesas's SD driver
library (`"RENESAS RZ/A1 SD Driver Ver4.01"` in the IC-7300 image; `sd_init(0, 0xE804E000, …)`
at `0x2007ace0` in IC-705 E1.40). Card detect comes from the controller's own `SD_CD` status bit
and its insert and remove interrupts, not from a GPIO. A microSD socket has no write-protect
switch. Sector transfers use DMA channel 7. The IC-7300 reads one block per command; the IC-705
reads eight sectors at once (CMD18), which exposed a bug in the emulator's SDHI model. On the
IC-705 the pins are P11_6–P11_11 for data, clock and command, P11_4 for card detect and P11_3 for
the card's power switch (`SDPWS`) — from the service manual's CPU symbol (MAIN 6/8), with the
label-to-wire alignment checked against 600 dpi renders and against Open705's radio reading. The
IC-9700 also mounts through SDHI0 with the controller's card-detect bits. The IC-7610 has not
been traced.

### The filesystem layer: GR-FILE, not FatFs

Above the driver sits a filesystem that is not the common open-source embedded FAT library
(FatFs) a first guess assumed. Its assert strings (`"GRP_FS: negative file ref …"`, `"GRP_FS: file
still busy …"`) describe an OS-grade layer: block devices, a reference-counted buffer cache, file
objects with open counts. The 9700 Emulator session's firmware study names it: **Grape Systems'
GR-FILE**, a commercial embedded FAT filesystem (icom-emu
`machines/ic9700/notes/firmware/11-storage-update.md` §1). The evidence in IC-9700 E1.50:

- every diagnostic carries the prefix `GRP_FS:` or `FAT:`;
- the device names follow Grape's convention, `sd2a` for the card and `us0a` for a USB drive
  the IC-9700 does not have (shared code, inferred);
- it runs as two RTX tasks, `FS_TK` and `FS_CTL`, fed by an asynchronous request ring: each call
  queues a `0x34`-byte request and returns an id the caller waits on;
- the literal string "GR-FILE" sits beside the filesystem task's handler table, which has 27
  slots: index 0 and 26 request codes, `0x01`–`0x1a`.

The vendor is **inferred** from these, strongly; the string is **confirmed (bytes)**. Its FAT
core handles FAT12, FAT16 and FAT32 with long file names. The other radios: the decoded main
images of the IC-705 (E1.40) and the IC-7610 (1.45) also hold the literal "GR-FILE" and the
`GRP_FS:` diagnostics (checked for this page, 24 Nov 2026, **confirmed (bytes)**). The IC-7300's
image has the same `GRP_FS:` diagnostics (jeskko's reading, below) and its file service has 27
request numbers, as the IC-9700's has 27 slots, so it is very probably GR-FILE too (**inferred**;
its compressed image was not searched for the literal). So all four radios most likely share one
filesystem, built with different options: the IC-705 writes long names, and on the IC-7300 long
names and exFAT appear to be compiled out (below). One study document on SQ6EMM's v14 calls the
wrappers "FatFs"; that is a slip, corrected in the study's synthesis.

Two findings from jeskko's audit are worth recording:

- **A real but unreachable bug.** The routine that drops a file object's reference count
  (`0x200c7f10`, reached from `vfs_close`) logs a count going negative and then carries on with
  the full "last reference gone" clean-up: unlinking from a list and calling the release
  function again. That is a double-release shape. No way to trigger it from a card or a menu has
  been found, and the investigation was set aside once the app loaders gave a cleaner route to
  running code.
- **The directory listing** (`vfs_read_dir_entry`, `0x200cbcf0`) copies names into a 128-byte
  buffer with a length clamp; whether the layer below honours the size hint was not settled.

### The file service and its users (IC-7300)

Code that wants the card does not call the filesystem directly. It posts a request to
`sdcard_file_rpc_dispatch_task`, the highest-priority task in the catalogue, through
`file_rpc_post_command`; the service runs open, read, write, seek, close, rename and list by
command number (`0x0f` open, `0x10` close, `0x11` read, `0x12` write, `0x13` seek are
confirmed). Paths are plain strings such as `C:\IC-7300\Voice`. The callers are tasks of their
own: QSO recording, TX voice memories, the RTTY log, screen capture and the SD menu's 41-case
dispatcher, whose case `0xb` is the firmware update. The wait for a reply has no timeout: if the
request ring is full, the caller waits for ever, which matters to anyone adding code that
touches the card. See [rtos-and-tasks.md](rtos-and-tasks.md) for the task table.

File names that must be unique are built from the radio's clock: the IC-7300 has a helper that
makes a date code from the RTC, and another that scans existing names for a `~N` numeric tail.
A radio whose clock has never been set names its files from whatever the clock holds (Icom's
default date is 2000/01/01, IC-7300 Full Manual p. 12-13); the IC-7300 emulator, its clock not
yet set, wrote `Set20000001_01.dat`, whose month of `00` suggests the clock registers were
still blank rather than at the default.

### The file calls (IC-7610)

The IC-7610's file calls have the same shape as the request ring above, and are asynchronous
(**confirmed (static)**, Main 1.45, 25 Dec 2026). Open (`0x200af138`), read (`0x200af1e8`) and
close (`0x200af190`) each queue a request and return at once with a request id, not a result.
The caller then polls with `0x200ac214(id, 0)`, which waits at most 10 ticks and returns a value
greater than 0 while the request is still pending, and otherwise the request's result, 0 meaning
success. Stock's own waiter, `0x200372bc`, polls with no bound, the same hazard as the IC-7300's
unbounded reply wait. Code running alongside stock that touches the card should poll with a
deadline of its own (**inferred**), or a stalled card stalls it for ever. Opening a file that is
not on the card completes with the result `0xffffb9f3` (**confirmed (emulator)**).

### Screen capture and the recorder (IC-7300)

A capture reads the 480×272 screen back from the graphics processor into a 511 KB buffer,
converts it in place to a 24-bit BMP, and, for PNG, encodes it with libpng and zlib in a fixed
300 KB arena. Screen Capture View decodes PNGs into the same buffer. The QSO recorder and the
TX voice memories share one recording pipeline with a frame ring of 1,914 entries; the file
writer patches the RIFF sizes when a recording is closed. All of these buffers are fixed
addresses below the stacks; none uses a general heap.

## Apps on the card (modified firmware)

Stock firmware runs no code from the card. Two projects add that:

| | IC-7300 (jeskko's SDK) | IC-9700 and IC-705 (SQ6EMM's ICAP) |
|---|---|---|
| Folder | `\homebrew\*.BIN` (card root) | `\IC-9700\Apps\`, `\IC-705\Apps\` |
| Started from | MENU > SET > SD Card > Homebrew Apps | MENU > SET > Apps; or named on the first line of `Apps\AUTORUN.CFG` |
| Other files | — | the runtime (`ICAPRT.BIN`, `ICAPTX.BIN`, `ICAPSPOT.BIN`, `ICAPCOLD.BIN`), per-app `.CFG`, and files the apps write (`APRS.LOG`, `SYSINFO.TXT`, FT8 capture and decode files, SAT's `SAT.TLE` orbit data) |

The firmware and the app bundle must come from the same SQ6EMM release. Details, and the safety
advice about FETCH and `AUTORUN.CFG`, are in [../modding/sq6emm.md](../modding/sq6emm.md) and
[../modding/homebrew-sdk.md](../modding/homebrew-sdk.md).

## Practical notes and a backup routine

- **Card size.** Stay within what your radio's manual lists. Large cards take longer to mount,
  and the manuals say so. Deleting old settings files shortens the mount time too (IC-7300 Full
  Manual p. 8-7).
- **Unmount** before removing a card from a radio that is on. A card pulled mid-write, or a power
  cut while writing, can corrupt it, and the emulated IC-7300 has shown how a card that drops out
  during Save and Load Setting leaves the radio unable to list files until it is remounted.
- **Set the clock.** File and folder names come from it.
- **Turn the IC-705's GPS logger off if you do not use it.** It is on by default and writes a
  log for as long as the radio is on, until the card is full (IC-705 Basic Manual p. 7-2).
- **Keep updates separate.** Before a firmware update, accept the offer to save a settings file
  (IC-9700, IC-705; recommended in a dialog on the IC-7300 from 1.40), then copy that file off the
  card before going on.

A routine that covers what an owner would mind losing:

1. When the radio is new, or after an All Reset, save a settings file and keep it as the
   factory baseline. Icom recommends exactly this (IC-7300 Full Manual p. 8-2).
2. After any session of changes to memories or settings, save a new settings file. Name it so
   you can tell it apart; the radio adds a date and a serial number by default.
3. Every so often, and always before a firmware update, a reset or a format: unmount the card,
   copy the whole `IC-xxxx` folder to a PC, and keep the copy with the firmware version it was
   saved under. A settings file saved by newer firmware will not load on older firmware, so the
   version matters if you ever go back.
4. Keep the voice memories (`VoiceTx`) with that copy: they are on the card only, not in the radio.
5. If the radio ever needs a downgrade, use Save Form to write the settings in the older format
   first (all four radios). On the IC-9700 an upgrade from 1.31 converts old settings itself, but a
   downgrade across a layout signature resets them.

A settings file is not a full backup of the radio. It holds memories and settings but not the
factory calibration in the EEPROM or the firmware itself; for those see the radio's
`backup-and-recovery.md` and [../hardware/flash-eeprom.md](../hardware/flash-eeprom.md).

## Disagreements and open points

- **IC-9700 and IC-705 card sizes.** The 2019 Basic Manual (A7508H-1EX) names SD to 2 GB and SDHC to
  32 GB, and this page said so until the audit of 23 Nov 2026. The January 2026 edition
  (A7508H-1EX-7, p. 6-1) adds SDXC to 256 GB, with SanDisk 64, 128 and 256 GB cards checked. The
  page follows the newer edition. Whether the firmware change behind it is exFAT or FAT32 on a
  large card is not known. Icom's 1.50 release note says only "Supported for SDXC cards up to
  256GB. Formatting on the transceiver is required"; the IC-705 gained the same at 1.40, the same
  day (21 August 2025), and its 2021 Basic Manual still stops at microSDHC 32 GB.
- **Long file names.** The IC-705 writes long-name entries; jeskko's working assumption for the
  IC-7300 is that long names are compiled out. Both may be true (different filesystem builds), but
  the IC-7300 assumption rests on absent strings and an 8.3-shaped browser, not on a test. A
  long-named file put on an IC-7300 card would settle it.
- **The number of file-service commands (resolved by analogy).** The IC-7300 notes say the
  service has "26 entries total (`0`–`0x1a`)"; that range is 27 numbers. The IC-9700's GR-FILE
  task has the same shape, read by the study's verifier: 27 table slots, index 0 and 26 request
  codes `0x01`–`0x1a`. Both figures are right if one counts slots and the other codes.
- **Recording file names.** The IC-7300 Full Manual describes the name as
  "yyyy-mm-dd hh:mm:ss" (p. 6-2) but its own example is `20160106_120255.wav` (p. 6-7); colons
  cannot appear in a FAT name, and the example is right.
- **Characters allowed in names.** The IC-7300 Full Manual lists `\ / : ; * ? " < > |` as illegal
  on p. 8-5 but only `/ : ; * < >` in the keyboard table on p. 1-8.
- **USB flash drives on the IC-7610.** The Basic Manual's USB-A description (p. 13-4) lists a
  USB flash drive among the things the port connects, and the note directly below says a USB flash
  drive is not supported. The rest of both manuals treats the flash drive as supported.
- **IC-7300 and USB flash drives.** The IC-7300 Full Manual's update procedure says to copy the
  firmware "into the IC-7300 folder on an SD card or a USB flash drive" (p. 15-5); the IC-7300 has
  no USB flash drive support. A carry-over from the IC-7610's text, most likely.
- **"Communication log" on the IC-7300.** The manual's list of data saved to the card includes a
  communication and receive history log (p. 8-2); no such folder or feature appears anywhere else
  in the manual.
- **Where `Private` sits on the IC-705.** The Advanced Manual's diagram (p. 4-5) shows
  `Private\Rx` and `Private\Tx` beside `Picture`; the emulated firmware created
  `Picture\Private\Rx` and `\Tx`. The firmware is the better witness; the diagram's indentation
  is easy to misread.
- **Name lengths.** The IC-9700 Basic Manual's character table (p. 1-8) lists `/` and `:` as both
  selectable and illegal in file names. The IC-705 says a name over 24 characters cannot be
  displayed and asks for 23 or fewer (Advanced Manual p. 4-3); the IC-9700 says 21 and 20 (Basic
  Manual p. 6-5).
- **What `.icf`'s `#CD` is (resolved).** A seeded MD5 (above); this page's earlier negative
  test hashed without the seed. Whether the IC-7300's settings check is more than a model test is
  still unknown.
- **Long names on the IC-9700.** The study reads its FAT core as handling long names; whether the
  radio writes them, as the IC-705 does, has not been seen on an emulated card.

## Evidence

Line numbers given for icom-emu `notes/kernel-rtos.md` are at commit `3e858c0`; from commit
`dbc5900` on, everything after line 64 of that file sits 13 lines lower (checked in the audit of
23 Nov 2026). Line numbers for `machines/ic705/notes/firmware-versions-diff.md` are at commit
`fc8e190`; on main, lines after 112 sit 20 lines lower.

| Claim | Source | Confidence |
|---|---|---|
| IC-7300 card sizes, checked cards, format, unmount, folder tree, Save/Load Setting, Save Form, delete, backup advice | Icom, *IC-7300 Full Manual* A7292-4EX-11, pp. 8-2–8-9, 12-13; the same pages in A7292-4EX-5 | confirmed |
| IC-7300 recording names and recorder options | IC-7300 Full Manual pp. 6-2–6-9 | confirmed |
| IC-7300 capture settings and view | IC-7300 Full Manual p. 12-9; p. 13-5 | confirmed |
| IC-7610 card and flash-drive sizes, format, unmount | Icom, *IC-7610 Basic Manual* A7380D-1EX, pp. 6-1, 6-2 | confirmed |
| IC-7610 folders on SD and USB, settings, Save Form, info, delete | Icom, *IC-7610 Advanced Manual* A7380-2EX-6a, pp. 64–68 | confirmed |
| IC-7610 recorder and voice memories SD only | IC-7610 Advanced Manual pp. 51–63, 68 | confirmed |
| IC-7610 capture storage and file type | IC-7610 Advanced Manual p. 92; Basic Manual p. 8-4 | confirmed |
| IC-7610 USB flash drive contradiction | IC-7610 Basic Manual p. 13-4 | confirmed (the text) |
| IC-9700 card sizes, format, unmount, folders, file names, Load Option, CSV, logs, menu rows | Icom, *IC-9700 Basic Manual* A7508H-1EX, pp. 1-8, 6-1–6-7, 8-8, 8-18, 10-3 | confirmed |
| IC-9700 SDXC to 256 GB, SanDisk 64/128/256 GB checked "as of January 2026" | Icom, *IC-9700 Basic Manual* A7508H-1EX-7 (Jan. 2026), p. 6-1 | confirmed (manual); not tried on a card here |
| SDXC to 256 GB added in IC-705 1.40 and IC-9700 1.50, "Formatting on the transceiver is required" | Icom Japan firmware pages 4422 (IC-705 1.40) and 4407 (IC-9700 1.50), text saved with the firmware | confirmed (official web pages) |
| IC-9700 recorder, auto reply, capture, repeater-list `.icf` | Icom, *IC-9700 Advanced Manual* A7508-2EX, pp. 2-1, 2-2, 6-3, 9-11, 9-12, 10-21 | confirmed |
| IC-705 card sizes, format, unmount, Save Form, menu rows, Partial Reset keeps the opening picture | Icom, *IC-705 Basic Manual* A7560D-1EX-6, pp. 6-1, 6-2, 7-2, 8-12, 8-14, 8-26, 8-27 | confirmed |
| IC-705 folder tree, CSV, recorder, auto reply, GPS log, opening picture | Icom, *IC-705 Advanced Manual* A7560-7EX, pp. 4-1–4-5, 5-1–5-6, 9-5, 9-7, 9-8, 12-27–12-30, 14-17 | confirmed |
| IC-7300 firmware creates its folder tree; Save Setting writes an 8,224-byte `.dat` | icom-emu `machines/ic7300/README.md:185-209`, `:546-552` | confirmed (emulator) |
| IC-9700 creates its folder tree | icom-emu `machines/ic9700/notes/bring-up.md:293-297` | confirmed (emulator) |
| IC-705 adds `Reply` and `Picture\Private\{Rx,Tx}`; Save Setting writes a 589,697-byte `.icf` | icom-emu `machines/ic705/notes/sdcard.md:54-60` | confirmed (emulator) |
| IC-705 writes long-name entries | the IC-705 emulator's card image after its Save Setting run (705 Emulator session, 22 Nov 2026), read with `mdir` for this page | confirmed (emulator) |
| `.icf` structure (model code, header lines, 32-byte hex records, `#CD`) | `Set20261121_01.icf` on that card, read for this page | confirmed (one file) |
| `.icf` is Icom Cloning Format | IC-9700 Emulator session research list, item 26 (22 Nov 2026); also the IC-9700 Basic Manual p. 10-3 (CS-9700 format) | inferred (community sources) |
| IC-9700 E1.50 writes `.icf` as `#MapRev=6`; MapRev 6 ≡ 7 (header string only); a real E1.50 Save Setting file (555,801 B, 7,312×37-byte records → 233,984 B, `IcomCloneFormat3` at `0x391E0`) validates its `#CD` against the seeded recompute | GM4BRI's own IC-9700 E1.50 Save Setting file, saved 30 Nov 2026 (forwarded via the 9700 Emulator session; OpenHamShack) | confirmed (radio file) |
| The E1.50 upgrade wrote `IC-9700\Setting\Set20261130_01.icf` (555,801 B) while converting settings, each save making a new `SetYYYYMMDD_NN.icf` — confirming the `.icf` name pattern and size on hardware (contents private) | a real IC-9700 (E1.50), 3 Dec 2026 (OpenHamShack) | confirmed (radio file) |
| `#CD` not a plain MD5 of data, records or file | tested for this page (MD5, SHA-1, SHA-256 of the file before `#CD`, of the record text and of the decoded data; repeated in the audit of 23 Nov 2026) | confirmed (negative); explained by the seed |
| `#CD` = MD5 of magic and model, then the decoded record bytes; IC-9700 load checks; no region or serial check; Save Form by down-converters | icom-emu `machines/ic9700/notes/firmware/11-storage-update.md` §9 and verifier item 15; `05-settings-eeprom-cal.md` §8 (commit `97d124a`) | confirmed (static) |
| An IC-9700 file saved in the emulator: 555,801 bytes, `39130001` header, records `0x00000`–`0x391ff`, `#CD` reproduced | icom-emu `machines/ic9700/notes/eeprom-backup.md` (commit `1cdb4dc`) | confirmed (emulator, E1.50) |
| The IC-705 file's `#CD` matches MD5(`44 00 77 55 40 75` ‖ records) | computed on `Set20261121_01.icf` from the emulated card, 24 Nov 2026 | confirmed (bytes) |
| GR-FILE: diagnostics, device names, `FS_TK`/`FS_CTL`, request ring, 27 slots, FAT12/16/32 with long names | `11-storage-update.md` §1 and verifier item 1 | confirmed (static); the vendor inferred |
| "GR-FILE" and `GRP_FS:` strings in IC-9700 E1.50, IC-705 E1.40 and IC-7610 1.45 | the decoded main images, searched for this page, 24 Nov 2026 | confirmed (bytes) |
| IC-7610 file calls asynchronous: open `0x200af138`, read `0x200af1e8`, close `0x200af190` return a request id; poll `0x200ac214(id, 0)` waits at most 10 ticks, > 0 pending, else the result (0 OK); stock's waiter `0x200372bc` unbounded | a static reading of Main 1.45, 25 Dec 2026 | confirmed (static) |
| IC-7610 open of a missing file completes with `0xffffb9f3` | an emulator run, 25 Dec 2026, stock Main 1.45 | confirmed (emulator) |
| IC-705 settings converter from 1.26 | icom-emu `machines/ic705/notes/firmware-versions-diff.md:160-167` | confirmed (code); Load Setting use inferred |
| IC-9700 settings reset when the layout changes | `machines/ic9700/notes/firmware-versions-diff.md:20-23` | confirmed (code) for releases to 1.30 and for downgrades; from 1.31 an upgrade converts ([../../ic9700/eeprom.md](../../ic9700/eeprom.md)) |
| IC-9700 Save Form | Icom, *IC-9700 Basic Manual* A7508H-1EX-7, p. 8-22 | confirmed |
| Save Form a permanent row; 8 entries in the table, 7 noted on stock | icom-emu `notes/ui-menu.md:147-150`, `:217-226`; IC-7300 Full Manual p. 8-4 | confirmed (table); the filter explanation inferred |
| IC-705 updater's post-marker MD5 compare | `machines/ic705/notes/firmware-versions-diff.md:253-256` at commit `fc8e190` (§8; lines 274-277 on main) | confirmed (order); consequence inferred |
| SDHI0, Renesas driver, card detect, DMA ch7 | icom-emu `notes/memory-map.md:83-92`; `notes/kernel-rtos.md:134`; `machines/ic705/notes/sdcard.md:8-46` | confirmed |
| IC-705 SD pins | `machines/ic705/notes/sdcard.md:12-20` (IC-705 Service Manual Addendum, MAIN UNIT 6/8) | inferred (column alignment) |
| `GRP_FS` layer, not the open-source FAT library; long names and exFAT off | icom-emu `notes/sd-card-filesystem-security.md:14-28`, `:97-132`, `:198-205` | confirmed (strings); long names off is a working assumption |
| Reference-count double-release bug; no trigger | `notes/sd-card-filesystem-security.md:144-192` | confirmed (code); unreachable so far |
| Directory listing buffer | `notes/sd-card-filesystem-security.md:68-86` | confirmed (code); lower layer open |
| File-service task, commands `0x0f`–`0x13`, unbounded wait | icom-emu `notes/kernel-rtos.md:235`, `:442-482` | confirmed (listing and live) |
| SD menu dispatcher, 41 cases, case `0xb` | `notes/kernel-rtos.md:229`, `:265-298` | confirmed |
| Recording, voice-memory, RTTY-log and capture tasks; `TXT`/`HTM` filter; `~N` helper | `notes/kernel-rtos.md:227-234` | confirmed (static) |
| Date-code file-name helper from the RTC | icom-emu `notes/band-scope-state.md:100` | confirmed (static) |
| Capture and recorder buffers, BMP24 then PNG, `voicetxN.wav`, Screen Capture View's PNG check | icom-emu `notes/memory-map.md:224-253` | confirmed (static) |
| Card drop-out during Save and Load Setting | `machines/ic7300/README.md:546-552` | confirmed once (emulator); not reproduced since |
| ICAP folder, runtime, `AUTORUN.CFG`, app files | `machines/ic705/notes/sdcard.md:86-157`; `machines/ic705/notes/apps.md`; the emulated cards' `Apps` folders | confirmed (emulator) |
| Homebrew folder and menu row | icom-emu `sdk/README.md`; [../modding/homebrew-sdk.md](../modding/homebrew-sdk.md) | confirmed (emulator) |
| IC-7610 native saved `.dat` record `0x1e1c` bytes, optional negated 16-bit byte-sum at `+0x1e18`, checker `0x2003a8dc`, EEPROM block 3 excluded; not an EEPROM CRC | an independent static analysis, 24 Nov 2026 (E11) | confirmed (static) |

Credits: the IC-7300 filesystem, file-service, task and buffer findings are jeskko's (icom-emu
`notes/`, MIT), with the IC-7300 Emulator session's live runs. The IC-705 card findings and the
app runs come from the 705 Emulator session, the IC-9700's (including the GR-FILE identification
and the `.icf` writer and reader) from the 9700 Emulator session;
SQ6EMM wrote the ICAP platform and BI1BIF's trace of the IC-705 confirmed the controller. Icom's
manuals are cited by title and page.
