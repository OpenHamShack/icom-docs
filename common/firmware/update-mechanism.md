# The SD-card update, end to end

All four radios update themselves from a file the user copies onto an SD card (the IC-7610 also
accepts a USB flash drive). The main firmware's own updater reads the file, writes the new main
image into whichever flash slot is *not* running, sends the other processors their images, flips
the slot marker and resets. This page follows that process step by step for each radio and says
exactly what the radio checks. It matters for two groups of people. Anyone updating a radio needs
to know which interruptions are survivable. Anyone building modified firmware needs to know what
the radio will and will not accept. The short answer to the second question is the same for all
four: the only integrity check is an **unkeyed MD5 whose expected value is in the same file**.
There is no signature, so a correctly re-sealed modified container passes. On the IC-7300,
IC-705 and IC-7610 the MD5s are checked before the first flash write, so a damaged or badly
sealed file is refused with nothing written. The IC-9700 checks the main MD5 only after it has
written the inactive slot, though before it moves the marker in the ordinary case, so a bad
file still leaves the old slot booting. The IC-7300 keeps one weakness in its ordering: when a file's
bootstrap differs from the one in flash, it commits the slot marker before the DSP/FPGA stage
has run (see "The order problem").

See also: [container-format.md](container-format.md) (what is in the file),
[boot-chain.md](boot-chain.md) (slots and marker).

## What the user does

The procedure is the same in outline on all four radios. Copy the `.dat` into the radio's own
folder on the card, then work through MENU > SET > SD Card > Firmware Update. Agree to the
precautions, choose whether to save a settings backup, pick the file from a list, and hold YES.

| | IC-7300 | IC-9700 | IC-705 | IC-7610 |
|---|---|---|---|---|
| Folder | `IC-7300\` | `IC-9700\` | `IC-705\` (microSD) | `IC-7610\` on an SD card or USB flash drive |
| Menu | SET > SD Card > Firmware Update | SET > SD Card > Firmware Update | SET > SD Card > Firmware Update; also "Firmware Update (AH-705)" for the tuner | SET > SD Card > Firmware Update, and SET > USB Flash Drive > Firmware Update |
| File list | every container in the folder, by name | any `*.dat` in the folder, by its 8.3 name; the `9700_*` pattern is not enforced | firmware files in the folder (manual's example `705*`) | `7610_*.dat` (manual's example) |
| YES hold (Icom) | 1 s (Full Manual p. 15-5) | 1 s (Advanced Manual) | 1 s | 1 s |
| Settings backup offered | from v1.40, a dialog recommends one before updating | [YES] writes a backup file to the card before the file list | [YES] writes a backup file first | not mentioned in the manual |
| Manual | IC-7300 Full Manual §15, pp. 15-2–15-5 | IC-9700 Advanced Manual A7508-2EX-3 §14, pp. 14-2–14-4; Basic Manual p. 8-18 (menu item) | IC-705 Advanced Manual §17, pp. 17-1–17-3 | IC-7610 Advanced Manual A7380-2EX-6a §13, pp. 98–100; Basic Manual pp. 8-9, 8-10 (menu items) |
| Run in an emulator | yes, stock and modified file | yes, stock and SQ6EMM file | yes, stock files (E1.12 and E1.32 to E1.40, the same release three times, E1.40 to E1.24) | yes, the stock 1.45 file, once the final YES is held (a tap does nothing; see "IC-7610") |

The on-screen sequence on a real IC-7300, recorded on video and matched to the code, runs:
"Checking the file" (progress bar), then "Updating MAIN CPU firmware. Please wait for 15sec.",
then (if needed) "Updating DSP/FPGA firmware. Please wait for 29sec.", then "Firmware updating
has completed", and a short power-LED blink as the radio restarts. The IC-9700 shows the same
stages. The YES that starts the update needs a 1 s hold, as Icom's 2026 Advanced Manual says: on
the IC-9700 the firmware counts 125 of its ticks, which the IC-9700 session took to be 1 s
(**inferred**: the tick's real rate has not been measured; see "Disagreements"). The IC-7610
counts 200 ticks, and a release before then cancels the start, so a tap does nothing
(**confirmed (static)** and **confirmed (emulator)**, 26 Dec 2026; see "IC-7610"). An earlier
emulator run seemed to need 6–9 s only because the emulator was running slower than real time.

Icom's IC-705, IC-9700 and IC-7610 manuals all warn that switching off, or a power failure,
during an update damages the firmware and needs an out-of-warranty repair by Icom. Given the A/B
slots this is stricter than the design requires for most of the update: in the IC-9700 emulator, a
power cut during the slot-B erase or write, or during the marker rewrite, left a radio that booted
slot A each time. It is accurate for the
moments when the bootstrap is being rewritten, and Renesas's own warning about resets during a
flash erase (below) gives a second reason it can be true (see "What an interruption does").

### Version steps and downgrade limits

Some releases cannot be reached directly, and some radios cannot go back:

- **IC-7610.** From 1.05 or earlier, install 1.06 before 1.11 or later. From 1.20 or later,
  install 1.11 before going back to 1.06 or earlier. Icom's 1.30 notes add that settings
  survive an update but not a downgrade.
- **IC-705.** Radios with serial numbers from 32001001 (#32), 33001001 (#33), 36001001 (#36,
  IC-705-T) and 37001001 (#37), and Japanese #31 radios from 31001001, cannot return to 1.24 or
  earlier once they have 1.26 or later: Icom says the audio will not be output correctly. This
  is a hardware change behind a firmware check or a firmware assumption; which is not known.
- **IC-7300.** Icom America's 1.41 page says a downgrade from 1.41 may lose data.

These are Icom's published rules, not checks found in the updaters. On the IC-705 the updater
does not enforce its rule: an emulated E1.40 installed E1.24 without a warning (82 erases, the
marker, no dialog), and no downgrade or serial-number message is among the update strings. The
emulated radio has blank EEPROMs, so a gate keyed to the serial number would not have fired, but
none is visible in the code either (IC-705 session test results, 22 Nov 2026, claim 10). On the
other radios it has not been traced.

## IC-7300: the traced updater

jeskko traced `firmware_update_main` (`0x20025ae4` in v1.42) completely, and the IC-7300
emulator has since run it end to end. It takes no arguments. It opens the path left in a RAM
buffer by the SD file browser and proceeds as follows. Two checks of the file come before it,
and neither writes flash; they are described after the diagram.

```mermaid
sequenceDiagram
  participant SD as SD file
  participant C as SD menu checks
  participant U as firmware_update_main
  participant F as SPI flash
  participant D as DSP (SCIF5)
  C->>SD: on touching the file: magic, trailer, header fields digits only
  C->>C: compare header fields with DSP/FPGA identities, set "differs" flags
  C->>SD: after YES ("Checking the file."): every MD5
  C->>U: start, only if both passed
  U->>SD: read header (size1..size7)
  U->>SD: read expected MD5 at size1+0x2c
  U->>SD: read new marker tag at 0x4f2c (bootstrap+0x4f00)
  loop 64 KiB blocks of [0x2c, 0x1002c) -> flash 0x000000
    U->>F: compare, erase (0xD8) and program only if different, fold into MD5
  end
  loop 64 KiB blocks of the body -> inactive slot (0x010000 or 0x400000)
    U->>F: compare, erase and program if different, fold into MD5
  end
  alt bootstrap block changed
    U->>F: write marker NOW (before MD5 compare)
  end
  U->>U: finalise MD5, compare with expected
  loop components 0..2 that differ
    U->>D: send over SCIF5, 256-byte pages, each echoed and checksummed
  end
  U->>D: reload command (if DSP Program or DSP Data changed)
  alt bootstrap unchanged, MD5 good, DSP/FPGA phase completed
    U->>F: write marker at 0x7f0000 (last)
  end
  U->>U: write "Fup_AutoEnd_3765" at top of RAM, shut down, arm watchdog
```

### The checks before any write

Two routines in the SD menu task check the file before `firmware_update_main` runs. Earlier
notes named them `factory_file_load` and `factory_file_verify_md5`, as if they served a factory
file. They open the path of the file chosen in the browser (`0x203d86c4`), the same buffer the
updater opens, so they are the update file's own checks. All of the following was run in the
emulator: a radio running stock 1.41, so 1.41's own updater, offered a 1.42 file with one fault
each. The addresses are 1.42's, from reading the code (**confirmed (emulator)** and
**(static)**; IC-7300 session test results, 23 Nov 2026, H1):

1. **On touching the file**, before the YES page (`0x200253f4`): the magic is compared with
   `3wfU` and the 2-byte trailer with `7e` (`37 65`) by `0x200247e4`, and each of the three
   4-byte header fields (`0x04`, `0x08`, `0x0c`: `3.11`, `2.00`, `3.16` in 1.42) must hold only
   digits and dots. One changed trailer byte, one changed magic byte, or a letter in a header
   field, each gives **"Illegal Data."** with a CLOSE button. No status-register write, erase or
   program command reaches the flash, and the radio still boots 1.41 after a power cycle. The
   faulty files needed no re-sealing, because the header and the trailer lie outside every MD5.
2. **In the same pass, the header fields are compared with the DSP/FPGA identities** the radio
   has just queried (`0x203def00` `+0`, `+0xd`, `+0x1a`: DSP Program, DSP Data, FPGA). A
   mismatch does not refuse the file. It sets a per-component "differs" flag (`0x2039013a`), and
   those flags decide which components the update sends to the DSP. A header field changed to
   another digit was accepted: slot B was written and the DSP/FPGA phase began. So the fields
   need not match anything; they choose what is reflashed. (In that run the phase failed,
   because the emulator's DSP takes no firmware, with "Failed to update DSP/FPGA firmware.
   Firmware updating has stopped. Restart the IC-7300 using [POWER] SW. Then retry updating the
   firmware." The marker was never written and the radio still booted 1.41.)
3. **After YES**, "Checking the file." (`0x20025650`): every payload's MD5 is computed and
   compared with the one stored in the file, before the flash is touched. One changed byte in a
   stored MD5, or one changed bootstrap byte with the old MD5 left in place, each gives
   "Illegal Data." with no flash command at all.

The MD5 is therefore checked twice: once here, before any write, and again by the block writer
as it writes (below). The first check is what refuses a damaged or mis-sealed file. The second
can only catch a card that reads differently the second time (**inferred**: no such run has been
made).

Details worth knowing:

- **Block writer.** Each 64 KiB block is first filled with `0xff` (so a short last block pads
  correctly), read from the card, and folded into the MD5. It is then compared with the flash
  at its XIP address. Only if it differs is the block erased and programmed. The erase routine
  (`0x20024bb8`) sends write-enable (`06`) and waits for the write-enable latch, then writes the
  status register (`01`) with one byte `0x00`, clearing any block protection, then
  write-enable again and the 64 KiB block erase (`D8`). It does this before **every** erase, not
  once per update. The programming routine (`0x20024a60`) writes 256-byte pages and skips words
  that are already all `ff`. In the emulator's log of a stock 1.41 → 1.42 update the first
  flash event is a status-register write of `0x00` with the latch set, immediately before the
  first erase, and there are 28 such writes for 28 erases (**confirmed (static)** and **(emulator)**;
  the flash model does not log write-enable itself, but the latch being set at the status write
  shows one came first). Unchanged blocks are never erased, so an update between two releases
  with the same bootstrap does not touch sector 0.
- **What a stock update writes.** The emulated 1.41 → 1.42 update made 28 erases of 64 KiB and
  none in sector 0: slot B at `0x400000`–`0x560000` and `0x600000`–`0x650000` (the rest of the
  slot was already erased, and the page writer skips all-`ff` pages), then the marker sector
  `0x7f0000`, erased and programmed last, after the last slot erase. Slot B then equalled the
  1.42 body, and the radio ran 1.42 after the watchdog restart and after a power cycle (run
  twice, **confirmed (emulator)**).
- **Which slot.** The updater reads the same marker the bootstrap reads and writes the slot
  that is not running: `0x10000` if slot B is active, `0x400000` if slot A is.
- **The marker value** is not a constant in the updater. It is the 16 bytes at bootstrap
  `+0x4f00` in the *new* file (`SX3765 V1.00-003` in every release). After an emulated update
  into slot B the marker reads exactly that.
- **The MD5 covers** the bootstrap and the slot contents together, file
  `[0x2c, size1 + 0x2c)`. Each of the three components has its own MD5, checked as it is
  processed. The 44-byte header and the 2-byte trailer are outside every MD5, which is why they
  have checks of their own (above).
- **The DSP/FPGA phase** runs in the same session as the main write, with no reboot in
  between. The main CPU does not write the DSP's flash. It sends each changed component to the
  DSP over SCIF5, and the DSP programs its own flash (IC902). A shared flag hands the progress
  dialog from "MAIN CPU" to "DSP/FPGA". The FPGA image is stored by the DSP at flash
  `0x100000` and loaded into the FPGA by the DSP at every boot (confirmed from the DSP's code,
  not watched on hardware; see [../links/fpga-link.md](../links/fpga-link.md)).
- **Restart.** The radio switches off the power LED and shuts down the display and graphics
  stack and the peripherals. It writes `Fup_AutoEnd_3765` near the top of RAM and arms the
  watchdog. The next boot sees the watchdog flag (WRCSR.WOVF) and the bootstrap picks the new
  slot. The warm reset keeps RAM, which is what the marker string is for. The code that consumes
  it was not found.

### The order problem

A file that fails its MD5 never reaches the flash: "Checking the file." refuses it first (above).
What the order still decides is when the update is **committed**, that is, when the marker
moves, and that depends on one thing. The updater offers sector 0 to the block writer first,
and records only whether *that* block changed (`sl`, `0x20025dc8`). Then:

| Bootstrap block in the new file | Order of writes | When the marker moves | Effect of a power cut or a DSP/FPGA failure after the slot write |
|---|---|---|---|
| Same as the flash (every update between Icom releases from 1.12 to 1.42) | slot, then the in-write MD5 compare, then the DSP/FPGA phase, then the marker | **last** (`0x200260f0`), after the compare and after the DSP/FPGA phase | The marker has not moved, so the old firmware boots. Run the update again. A DSP/FPGA failure stops the update with the marker unwritten (emulator) |
| Different (an update to or from v1.11, a custom loader, or any file with a modified bootstrap) | sector 0 erased and written first, then the slot, then the marker | as soon as the slot is written (`0x20024d60`, called at `0x20025e2c`), **before** the in-write MD5 compare (`0x20025e40`/`0x20025e50`) and **before** the DSP/FPGA phase | A power cut during the sector-0 write leaves the radio dark. After the marker, the radio boots the **new main image with the old DSP/FPGA images** (or with partly written ones), and shows "DSP/FPGA firmware is wrong version" at each boot until the update is run again |

Both rows were run in the emulator (**confirmed (emulator)** and **(static)**). A valid,
re-sealed 1.42 whose bootstrap differed by one unused padding byte erased sector 0 first, then
slot B, then the marker. With a header version digit also changed, so that the DSP/FPGA phase
ran, the marker was committed while the screen still said "Updating DSP/FPGA firmware", and a
power cycle from there booted 1.42 with the old DSP/FPGA. The flashed bootstrap is identical
from 1.12 to 1.42, so no update between those Icom releases takes the second row; it is the row
that matters to anyone building patched or custom images (see
[../modding/risks.md](../modding/risks.md)).

jeskko's note concluded that the second row applies to "essentially every real Icom update",
because the `base.dat` hash differs in every release. That does not follow: `base.dat` also
contains the header and the first 416 bytes of the compressed body. Comparing only the
flashed bootstrap region shows it unchanged from v1.12 to v1.42 (see
[boot-chain.md](boot-chain.md)). So the first row is the normal case, as the emulator's stock
1.41 → 1.42 run shows: nothing erased in sector 0, the marker last. jeskko's note has since been
corrected (icom-emu commit `2af59fd`).

## IC-9700

The updater has been run in the emulator with official files and SQ6EMM's patched file, and it
has since been read in full from the code of E1.50 and SQ6EMM's v14 (icom-emu
`machines/ic9700/notes/firmware/11-storage-update.md`, study `97d124a`; **confirmed (static)**
unless marked). The checks, in order:

1. **Acceptance.** Magic `33 99 11 33` at the start and the model `39 13` in the last two bytes.
   A junk file, or one with a correct header and nothing else, gives "invalid data" (emulator).
2. **Unit versions.** Each version field in the header (front CPU `2.00-000`, sub CPU
   `2.10-E00`, DV DSP `3.62`, FPGA `3.27` in E1.50) is checked against a character set, then
   compared with what the unit reports. **Any** difference flags the unit for rewriting, older
   as well as newer, so downgrades are allowed. On a J radio whose slot does not carry "JSP" the
   sub-CPU field is skipped; J files carry no sub-CPU image at all.
3. **Image ID.** The first `0x80` bytes of the new main image are decoded, and the 16-character
   ID at image `+0x40` must equal the running image's or a **universal** ID. E images carry one
   ID and J images another in all 31 releases, so an E radio refuses a J file and the reverse.
   A file carrying the universal ID installs on any radio, and a radio *running* a
   universal-ID image accepts any file and then **erases its old slot** after the install (on the
   ordinary path only, not when the bootstrap changed). The universal ID's purpose, probably
   factory or service images, is inferred; none of this has been run.
4. **MD5 per domain, over the file's encoded bytes**, not the decoded image: main always, aux 1+2
   only if the sub CPU is flagged, aux 3 only if the DV DSP or FPGA is.
5. Nothing else: no signature, no CRC over the image, no check of the trailer's version beyond
   summing it for the descrambler, no downgrade protection, and **no read-back** of any flash
   after writing it. The main MD5 is computed over the file stream, never the flash.

**The order of writes** (`fwupd_write_all`, E1.50 `0x2005f860`; the slot steps also
**confirmed (emulator)**):

1. set the boot flash's quad-enable bit;
2. the bootstrap, compared per 64 KiB and written only if it differs; then the inactive slot
   (`0x10000` or `0x800000`, `0x7f0000` bytes), sector by sector where different. If the
   bootstrap changed, the slot marker is written straight after the slot;
3. the main MD5 is checked (−14 on a mismatch);
4. the sub CPU, if flagged;
5. IC331, if flagged, with its own MD5: the DV DSP's part (below `0x40000`) only if its version
   differs, the speech data and FPGA bitstream above it only if the FPGA's does, each compared
   per 64 KiB;
6. the slot marker at `0xff0000` (`SX3913 V0.10-000` for slot B, erased for slot A), if not
   already written, and the old-slot erase after a universal-ID install;
7. the front CPU, if flagged (never the case with an official file);
8. a restart by watchdog. The radio then powers itself back on, because a "was on" flag in
   EEPROM (`0x3fb40` bit 7) records that it was running when the reset came (emulator).

So in an ordinary update the marker is committed after the sub CPU and IC331 and before the
front unit. A bad main MD5 stops the update with the new slot written but not selected, so the
old slot still boots; when the bootstrap changed, the marker has already moved by then. A power
cut during the sub-CPU or IC331 stage leaves the old main image running with a half-written
unit, which the unit check at power-up reports. A file whose bootstrap carries a marker string
other than Icom's (a loader with another scheme) takes a third path: the marker is erased and
the whole main domain is written from flash address 0, over bootstrap and slot A.

In the emulator an update from E1.50 to SQ6EMM's v14 erased 44 × 64 KiB blocks and programmed
10,490 pages; slot B came out byte-identical to the expected image, and updating back returned
to slot A. Only the marker sector changed when the file already matched both slots. An E1.50 to
E1.50 update erased only the marker sector (`0xff0000`), while E1.50 to v14 and back each
erased sector 0, as the bootstrap compare predicts. The bootstrap is identical in all 31
releases (see [boot-chain.md](boot-chain.md)), so an official-to-official update never touches
it.

**Watched on a real IC-9700 (E1.50), 2 Dec 2026.** Three official SD updates were observed.
Every one wrote the slot that was *not* running and flipped the marker even where the sectors
already matched, so the landing slot followed the parity of the update count — the
slot-switch-on-every-update rule, now **confirmed (radio)**. The same runs settle what "the
slot" means on hardware: an install **erases and programs only the slot's image sectors, not the
whole ~8 MiB slot**. For E1.50 slot B that was **43 × 64 KiB from `0x800000` up to about
`0xAB0000`**; sectors further up the slot (for example `0xBD0000`) were left alone. The count
scales with the release's image size — about 43 for the IC-9700's E1.50 image, more for a larger
one — so the figures in the IC-705 three-pass table above, which name "all of slot B", mean the
image's sectors and not the full slot (**confirmed (radio)** for the image-only behaviour).

**The units' bootloader.** The sub CPU (over SCIF3) and the front MCU (over SCIF4) are
reprogrammed the same way, through a small bootloader in each, driven by a 24-state machine
stepped about once a tick. The main CPU sends an "enter loader" frame and resends a 9-byte magic
every 3 ticks (`ICOM3913S` for the sub CPU, `ICOM3913F` for the front) until the unit answers; a
short handshake keys a byte scrambler from a code byte; a RAM loader follows (aux 2 for the sub
CPU), then the 32 KiB image in 256-byte page frames, each acknowledged, ending with a 16-bit sum.
Neither unit has a read or dump command in the main CPU's code, so neither image can be read
back this way, and the only verification is the per-frame acknowledgement and the final sum.
None of this has been run in the emulator. See
[../links/multi-cpu-images.md](../links/multi-cpu-images.md).

The IC-9700 also has a **boot-time** update path. When the front CPU reports an unexpected
version, the main image draws "Updating FRONT CPU firmware. Please wait for 15sec." during
start-up. The image is not a container domain of its own: it rides inside the main slot, as
two LZSS streams at slot `+0x3e0000` and `+0x3e4000` carrying the strings `ICOM3913F` and
`2.00-000`, byte-identical in all 31 releases. So the SD updater installs it only as part of
the main image, and the main CPU sends it to the front MCU over SCIF4 at the next boot, from the
running slot, through the bootloader above (`front_cpu_boot_update`, E1.50 `0x2005d658`). The
SCIF4 routine reads a 16-byte header at slot `+0x3e0000` that gives the loader and image sizes,
which ties the streams to the front CPU (**confirmed (static)**). See
[../links/multi-cpu-images.md](../links/multi-cpu-images.md) and
[../links/front-panel.md](../links/front-panel.md).

## IC-705

The IC-705's updater has been run end to end in the emulator, from the menus, with every flash
erase, page program and status-register write logged (IC-705 session test results, 22 Nov 2026,
claim 7; icom-emu `machines/ic705/notes/firmware-versions-diff.md` §2, commit `2dc22fc`). That run
confirms BI1BIF's J1.40 trace on E1.40 and corrects one reading of the code.

1. **Checks before writing.** A pre-write check (`0x2006cd38`) reads the header fields and the
   MD5 of every component (main, aux, DSP flash, WLAN) before anything is written. It is the same
   code in all 24 releases.
2. **Flash set-up.** The updater writes the flash's status register as `0x42` (quad enable on,
   all block protection off) just before the first erase; the bootstrap writes `0x40` at power-on.
3. **The block writer** (E1.40 `0x20069af0`, J1.08 `0x20066878`, present in all 24 releases)
   works like the IC-7300's: each 64 KiB block is compared with the flash and erased and
   programmed only if it differs, skipping pages that are already erased. The update routine
   (`0x2006dab0`) feeds it, in order, the bootstrap block, the inactive slot (`0x10000` or
   `0x600000`, `0x5f0000` bytes) and the constant region at `0xc00000`.
4. **The marker** at `0xbf0000` comes last (`0x2006e090`, then `0x2006e0b4`): its sector is
   erased, and programmed with the 16-byte tag when slot B was written, or left erased when slot
   A was. The tag is the one stored twice in the loader sector.
5. **The other processors.** On an update whose WLAN service pack differs (E1.12 to E1.40) the
   screen then reads "Updating WLAN firmware.": the firmware powers the CC3120 and holds it in
   reset while it drives RSPI2, which nothing but the updater uses (claim 12). The bytes were not
   seen, because the emulator has no flash behind RSPI2. With the same WLAN version the step looks
   skipped. How IC553 and the sub CPU are written is not traced.
6. **End.** "Firmware updating has completed". Right after writing the marker the updater sets a
   restart request (`0x20380736` = 1, at `0x2006e098`) and switches off through the normal
   sequence (`0x20078644`). With the request set, that sequence does not enter deep standby: it
   puts the POWER LED out (PWRDS, P10_3), pulses the sub CPU's reset (SCRES, P10_7) and resets
   the chip by watchdog (`0x2007805c`, WRCSR `0x5a5f`). The next boot finds no wake reason and
   starts the new slot, so the radio restarts by itself, as Icom says. Nothing on the board is
   involved: the CPU's supply is never switched. In the emulator an E1.32 to E1.40 update reset
   at 83.2 s and came up on E1.40's main screen with no key pressed (icom-emu
   `machines/ic705/notes/bring-up.md`, "POWER key and power-off", commit `9865d8e`).

A real E1.32 to E1.40 update made 82 erases of 64 KiB, 81 in slot B (`0x600000`–`0x800000` and
`0x8d0000`–`0xbe0000`; the blocks between compared equal) and then the marker sector, and 20,633
page programs in slot B plus one 16-byte program at `0xbf0000`, about 4.4 s of emulated time. Nothing was written below
`0x600000` or in the constant region, whose fonts are the same in every release. Afterwards slot
B equalled the E1.40 image byte for byte and slot A still held E1.32. BI1BIF's J1.40 counts
(82 erases, 20,633 programs) agree to one page. E1.12 to E1.40 and the E1.40 to E1.24 downgrade
gave the same pattern.

**The updater writes the slot it is not running from, and selects it, on every update.** The code
was first read as writing the marker "only if a block changed"; the run shows otherwise. Applied
three times in a row, the same release (E1.32 in both slots to begin with) did this:

| Pass | Running from | Written | Marker | Boots |
|---|---|---|---|---|
| 1 | slot A (E1.32) | all of slot B: 82 erases, 20,633 programs | programmed: slot B | E1.40 |
| 2 | slot B (E1.40) | all of slot A: 82 erases in `0x010000`–`0x5f0000` | erased, not reprogrammed: slot A | E1.40 |
| 3 | slot A (E1.40) | nothing: slot B compares equal | programmed: slot B | E1.40 |

So installing the release a radio already runs is not a no-op: the second application rewrites
the other slot in full, and with it the previous firmware that slot held. Only once both slots
hold the release does an update write nothing but the marker. The marker sector is erased on
every update. "All of slot B" and "in full" here mean **the image's sectors** — for E1.40 the
two ranges `0x600000`–`0x800000` and `0x8d0000`–`0xbe0000`, with the sectors between left as
they were — not the entire ~6 MiB slot. The sector count tracks the image's size (82 for this
larger IC-705 image, about 43 for the IC-9700's smaller E1.50 image, as watched on a real radio
above).

**The bootstrap.** Sector 0 goes through the same compare. With one byte of it changed in the
flash, the updater erased sector 0 first and reprogrammed it (13 page programs, erased pages
skipped) before anything else, then the marker. The bootstrap's first 64 KiB is identical in all
24 releases, so an official-to-official update on a stock radio never erases sector 0; a radio
carrying SQ6EMM's loader has a different bootstrap, and any official file rewrites it.

**After the marker.** The writer recomputes each MD5 as it writes and compares at the end, but
that second compare comes after the marker has been written. A card read error during the write
pass would therefore leave the new slot selected although the first check passed (order confirmed
from the code; the consequence inferred). There is no signature, CRC or rollback check in any
release. SQ6EMM's statement that it verifies a plain MD5 per component agrees, and the format's
byte accounting leaves no room for anything else. Patched IC-705 files built with his tools have
been installed by users through the stock updater. The manual adds that confirming YES first
writes a backup file to the card, and that the final YES needs a 1-second hold. The tuner
(AH-705) has its own update entry. Its file format has not been examined.

Not known: how the J release, whose aux digest is a zero placeholder, is treated; how the sub-CPU
and DSP-flash images are transferred, and what the WLAN step sends. The Bluetooth module's
firmware is very likely not in the file at all (inferred): Icom's 1.40 notes give it as 1.12 or
2.01 "depending on when the product was shipped", so it lives in the module and the updater does
not touch it (see [../links/multi-cpu-images.md](../links/multi-cpu-images.md)).

## IC-7610

Icom's Advanced Manual says the updater "writes it to the main CPU, sub CPU, front CPU, and
FPGA": four targets, where the container has three domains. The fourth is inside domain 1: the
front CPU's package sits at flash offset `0x3f0000`, past the main image, and the updater
reprograms it only when the front unit reports a version other than the main image's (below;
[../../ic7610/firmware.md](../../ic7610/firmware.md)). Icom published one front-CPU change (1.00
to 1.01, at release 1.06). Corrected 26 Dec 2026: earlier versions of this paragraph said no
front-panel image had been found in the file.

The 7610 session read the updater statically in the decoded v1.45 image. The orchestrator
(`0x2003e6a4`) handles the three domains in file order. The updater stages chunks
in RAM at `0x202a7aa0` and computes MD5 on their stored bytes, and it has final digest
comparisons for domains 1 and 3 at `0x2003ee3c` and `0x2003f484`, after the relevant write
workers in the control flow.

**A bad stored digest is refused before anything is written** (**confirmed (emulator)**, the
1.45 file with its stored domain-1 MD5 corrupted, 26 Dec 2026; corrected 26 Dec 2026: earlier
versions said the domain-1 digest comparison follows the write worker, which is wrong at least
for a bad stored digest). The emulated radio showed "Illegal Data." about 4 s after YES, and no flash
block changed. So a check before the write worker catches it. Whether a corrupted data byte,
with the stored digest left alone, is also caught before writing is **unknown**, as is which
routine makes the early check.

**The IC-7610 updater does not check what the file is for** (**confirmed (static)**, a trace of
every branch of `0x2003e6a4` to its unwind at `0x2003f5d8` in 1.45, 25 Dec 2026). The routine's
end is **confirmed (static)** by a second reading: it unwinds its frame at `0x2003f5d8`
(`add sp, #0xf4`), returns through the `pop` at `0x2003f5e0`, and the next routine starts at
`0x2003f5e4`. Earlier text gave the end as `0x2003f0d8`; that was a typo (corrected 25 Dec
2026), since `0x2003f0d8` is an ordinary instruction inside the routine and the domain-3 digest
compare at `0x2003f484` lies past it. It rejects a file only when a
read returns fewer bytes than asked, when a domain's size field exceeds `0x400000`, or when the
running offsets do not add up, besides each domain's MD5 seal and decoding. Nothing loads the
model or version fields of the staged header and compares them, so a file built for another radio
or release is written if its sizes are sane and its digests seal. Choosing the right file is the
owner's job; the radio will not catch a mistake.

Each domain is written by a per-64 KB worker that reads a block, folds it into the running MD5,
de-obfuscates it, compares it with the current flash, and erases and programs only the blocks
that differ, so a re-run writes nothing where the flash already matches and the update is
idempotent (**confirmed (static)**, 25 Dec 2026). The main worker `0x2003b284` writes the main
CPU body to the slot the marker does **not** select — flash `0x400000` when the radio is running
from slot A, `0x10000` when it is running from slot B — and the slot selector is flipped **last**,
after the body is written, so an aborted or bad update leaves the running slot intact (**confirmed
(static)**, 25 Dec 2026). The target follows the running-slot byte `0x20200525`, which boot sets
from the same 16-byte marker compare at `0x187f0000` that the loader uses, and the orchestrator
picks `0x400000` or `0x10000` from it. The `0x7f0000` that appears near the orchestrator is a
flash-geometry table, not the selector write.

The emulator has since run it and agrees (**confirmed (emulator)**, stock 1.45 file, 26 Dec
2026). The update writes the inactive slot and switches the marker at flash `0x7f0000` (CPU
address `0x187f0000`, the 16 bytes the loader compares; [boot-chain.md](boot-chain.md#the-slots))
last, and the old image stays in the other slot. Both directions have now been exercised in the
emulator (**confirmed (emulator)**, stock 1.45 file, 26 Dec 2026). Running from slot A it writes
`0x400000` and sets the marker to the tag; running from slot B it writes `0x10000` by the same
block compare (26 of the 64 KiB blocks, the ones that differed) and **erases** the marker, which
selects slot A, as on the IC-705; slot B and sector 0 stayed byte-identical. When slot A already
matched the file, only the marker sector was written — erased, in about 5 s — the "third
installation writes nothing but the marker" case already seen on the IC-705. Three runs show what
that means for an owner:

- **The SD updater restores stock over a non-stock main image.** Stock 1.45, installed over a
  different main image, produced a slot byte-identical to a stock build's, and after a power
  cycle the radio reached operate running stock 1.45. The updater validates only each domain's
  MD5 and inspects nothing about the slot body's internal structure, so a slot whose contents
  differ from any stock build is written and booted as readily (**confirmed (emulator)**, 26 Dec
  2026).
- **A power cut during the slot write is survivable, either direction.** Cut while the Main slot
  was written from slot A, with 8 of its 64 KiB blocks done, the update left the marker untouched
  and the old slot booted; cut the same way running from slot B, with 2 blocks of slot A written,
  the marker still selected slot B and the radio booted slot B. The running slot is intact until
  the marker moves, whichever slot that is.

**The front CPU is reprogrammed only when its version differs** (**confirmed (static)**, 1.45,
26 Dec 2026). The updater formats the six version digits the front unit reports as `d.dd-ddd`
and compares them with the main image's string `3.01-000` (at `0x2003c170`, with a second copy at
`0x2003d280`). Only on a difference does it run the front-CPU updater `0x2003c578`, which sends
the package at `0x3f0000` over the panel link
([../../ic7610/front-panel.md](../../ic7610/front-panel.md)). A radio whose front unit already
runs the version the new main image carries skips the stage, which fits Icom changing the front
CPU once and carrying it unchanged since. With any other version reported, the update also tries
the front CPU. In the emulator that stage failed, showing "Failed to update FRONT CPU firmware",
after Main's slot and marker had already been written (**confirmed (emulator)**, 26 Dec 2026). So
the front stage comes after Main is switched: when a front failure appears, the next power-on
runs the new main image, and the front unit keeps whatever it then holds. What the real front
unit holds after a failed stage, and whether the new main image's power-on version check then
warns, is **unknown**; that it would warn is **inferred** from the check on
[../../ic7610/front-panel.md](../../ic7610/front-panel.md). Why the stage failed in the emulator
is not established; the emulator's front model is the likely cause (**inferred**), so the
failure itself says nothing about a radio, only the order does.


| Domain | Worker | What happens |
|---|---|---|
| 1, main | `0x2003b284` | Writes the bootstrap and the main CPU body separately to the SPI boot flash |
| 2, display CPU | `0x2003b4e0` | Descrambles the complete 4 MiB domain and passes 4,096 pages of 1,024 bytes to CS2 `0x08001bc0`. The display CPU compares and installs changed sectors into the selected IC6211 bank |
| 3, RF-FPGA and indexed data | `0x2003bca8` | Autokey then LZSS. Replays as 123 candidate 64 KiB sectors with compare-before-write on RSPI3, from offset zero through `0x7b0000` exclusive. The final sector includes `ff` padding |

The stock display sender forwards the tag from display-domain offset `0x4f00`. The
downstream receiver compares it and tests its saved marker selector to choose the
lower or upper bank. It rewrites the selector sector on the eligible matching commit
path or the unmatched recovery branch. Live interruption behaviour was outside
the replay.

**The menus, as the firmware draws them** (**confirmed (emulator)**, stock 1.45, 25 Dec 2026).
MENU is front-panel key code 8. From it the path is MENU > SET > SD Card > Firmware Update, then
two pages of precautions, YES, the file list, the final confirmation "Do you want to start
updating?", and YES. The list shows the files in `C:\IC-7610\` that end in `.dat`, without the
extension: the 1.45 file appears as `7610_145`. This agrees with Icom's Advanced Manual (§13,
p. 99), whose steps are the same: SET > SD Card, "Firmware Update", agree to the precautions and
touch [YES], pick the file (its example is `7610_*`), read the final confirmation and touch
[YES] for 1 second.

**What starts the update** (**confirmed (static)**, IC-7610 1.45, 26 Dec 2026, except where
marked; corrected 26 Dec 2026: earlier versions said the final YES ran the handler `0x2008749c`,
which started an update only when an "update-file count" at `0x202004c8` was above 0, and that
the update never starts under emulation. The final YES has to be held, and `0x2008749c` belongs
to a different route, below). The update screens are a small state machine: its state byte is
`0x202004bc`, the first byte of the update operation struct, its states run `0x27` to `0x2d`, and
its dispatcher is `0x2008406c`, the routine that also copies the update path's drive letter
(below). The start from the SD card is one chain:

1. Touching the final YES calls `0x2004b430`, which arms a pending start: it stores a target of
   200 ticks at `0x202c34c4`+1 and zeroes the elapsed-tick byte `0x202cc72e`.
2. The tick task `0x2008ea4c` increments the elapsed byte, and the runner at
   `0x2004b3d8`–`0x2004b3ec` fires the callback `0x200529ec` once the elapsed count reaches the
   target. Lifting the finger first cancels the pending start, so a tap does nothing.
3. The callback sets state `0x29`, and the dispatcher `0x2008406c` steps it `0x29` → `0x2a` →
   `0x2b`.
4. The operate loop picks the state up: `0x20074a7c`, when the bytes `0x202014fb` and
   `0x202002b1` are both 0, calls `0x20074630`, which dispatches on `0x202004bc` (`0x18` is its
   stop case) and at `0x2b` branches to `0x200470b0` (the call is at `0x200470c0`), which calls
   `0x200465e8`.
5. `0x200465e8` sets the start gate `0x202014f7` to 1, at `0x2004678c`. That is the only store of
   1 to the byte; its only other writer, `0x200464a8`, clears it to 0.
6. In state `0x2b`, with `0x202014f7` at 1, the screens post file-task command 11 through
   `0x2003917c`, which stores it in the command word at `[0x202001c8]+0x4c`; the file task
   (`0x20040ad0`) runs the orchestrator `0x2003e6a4` from its command-11 case, the
   orchestrator's only caller (the call is at `0x20040bdc`).

The 200-tick hold is the manual's "touch [YES] for 1 second". At the manual's 1 s it would be a
5 ms tick, but that is **inferred** from the manual; the real tick rate is **unknown** (the
IC-9700 counts 125 of its ticks for the same hold, above). Command 11 is `0xb`, the number of the
IC-7300 SD menu dispatcher's firmware-update case
([sd-card.md](sd-card.md#the-file-service-and-its-users-ic-7300)); whether that is shared code is
not shown.

**A second, direct route to `0x2b`** (**confirmed (static)**, 1.45, 26 Dec 2026). The routine
`0x2008749c` also posts `0x2b`, at `0x200874bc`, but it is not the SD card's YES. It is reached
from the menu entry `0x2011d1f8` (setter `0x20087538`, getter `0x2008751c`), posts `0x2b` only when
the signed count at `0x202004c8` is above 0, branches to `0x20087514` otherwise, and saves its row
at `0x202c8c28`. `0x202004c8` is a second count in the operation struct, at `+0x0c`, beside the SD
file count at `+0x10` (`0x202004cc`); `0x200879a0` resets it to −1. The SD file path does not use
it: with YES held, the update starts while `0x202004c8` stays 0 (**confirmed (emulator)**, below).
Which screen or source the direct route serves is **unknown**. Corrected 26 Dec 2026: earlier
versions called `0x202004c8` the update-file count, said `0x200874bc` was the only place `0x2b`
is posted, and took the count's only direct store to write 0.

**The gate is a handshake inside operate, not a power-on flag** (**confirmed (static)**, 1.45,
25 Dec 2026; corrected 25 Dec 2026: earlier versions said `0x202014f7` was set at the end of
power-on). `0x200465e8`, which sets `0x202014f7`, is not part of power-on. It and the power-on
session `0x20045b70` are separate routines and neither calls the other; `0x20045b70` is called
from `0x20045fc8`, in the power state machine
([../../ic7610/firmware-implementation.md](../../ic7610/firmware-implementation.md#1-boot-and-hand-over)).
`0x200465e8` is reached only from the operate loop, at state `0x2b` (step 4 above), so the gate is
set by the update's own sequence once the held YES has fired, and reads 0 at every power-on.

**Under emulation the update starts when YES is held** (**confirmed (emulator)**, stock Main
1.45 and the stock 1.45 file, 26 Dec 2026; corrected 26 Dec 2026: earlier versions said the update
never starts under emulation, because `0x2b` was never posted). Driving the real menu to the final
YES enumerates the card and lists the file. A 0.15 s press never started an update. Holds of 2.5 s
and 5 s started it every time, about 1.7 s after the touch by the host's clock, which is not the
radio's; in those runs `0x202004c8` stayed 0. The earlier run was a 0.15 s tap, which cancels the
pending start: its readings, `0x202004bc`, `0x202014f7` and `0x20201505` at 0 after YES, are what
a cancelled tap leaves, and stand as readings; their explanation through `0x202004c8` is
withdrawn.

**What the screen shows** (**confirmed (emulator)**, stock Main 1.45 and the stock 1.45 file,
26 Dec 2026). Once the start has fired, "Updating MAIN CPU firmware" stays on screen for about
100 to 170 s by the host's clock, and is followed by "Firmware updating has completed. The
IC-7610 will automatically restart." The emulator does not perform that restart, which is a gap
in its model ([../../ic7610/emulator.md](../../ic7610/emulator.md#known-gaps)), so how the real
radio restarts, and how long the stages take on it, is **unknown**.

**The update medium** (**confirmed (static)**, IC-7610 1.45, 25 Dec 2026). The byte at
`0x202b7ec4` that the updater compares with `'C'` is the first character of the update path,
copied in by the update-state dispatch `0x2008406c`: a drive letter. The orchestrator and every
domain worker (`0x2003b290`, `0x2003b4e8`, `0x2003bcb0`, `0x20040908`) reduce it to "card or
not". `'C'` is the SD card; any other letter takes the same workers through an extra network
verification step the card path skips, so the workers carry a second, non-card branch with a
network-side step. Which letter that is, and the media table at `0x2008356c`, are still
**unknown**. What feeds the non-card branch is the LAN update service (below), but that branch is
**dormant** in stock 1.45: the flag that selects it is never set (see below).

**The LAN update route is present in the code but never armed in stock 1.45** (**confirmed
(static)**, IC-7610 1.45, 25 Dec 2026). The orchestrator and the per-64 KB flash worker contain a
branch that takes their update bytes from the LAN update service instead of the SD file, selected
by the byte at `0x202013c4`. That branch never runs: the byte initialises to 0, its only accessors
are a getter (`0x200fd7b8`) and a setter (`0x200fd7c4`) reached through a single literal, and all
three setter call sites (`0x2004557c`, `0x20045eec`, `0x20084300`) pass 0, so nothing ever sets it
to 1. The getter therefore always returns 0 and the updater always reads the SD file. So stock
1.45 carries the code for a LAN firmware update but never enables it, and no path over the network
can drive a flash write. (An earlier note said flatly that "FmUpdTSv is not an update route"; that
is right in effect for stock 1.45, so it is refined here rather than reversed — the route exists,
but it is unarmed.)

The thread `0x200fe034` named "FmUpdTSv" is the generic TCP accept loop that would stand in front
of such a service: it opens a stream socket, binds, listens, and posts each accepted connection to
the RTOS queue `0x202013d4`. Its consumer is the task `0x200fd81c` (the next row of the same task
table), which reads up to 8 bytes at a time and handles commands `0`, `3`, `0x13`, `0x14` and
`0x20`, each answered with an 8-byte reply; command `0x20` checks an ASCII "Icom" magic and a type
field of 6. No branch of that chain reaches the orchestrator `0x2003e6a4`, any domain worker, the
MD5 routine or the LZSS decoder, so in itself it is a status and handshake service, not a
flash-upload path. It ends in an acknowledgement or in two small deferred writes, of 6 and 16
bytes, at offsets `0x3e40` and `0x3e80`; that those are EEPROM is **inferred** from their size.
`0x3e40` is also the non-volatile offset the LAN record's MAC address is loaded from
([../../ic7610/open-questions.md](../../ic7610/open-questions.md), claim 9), and six bytes is a
MAC's length; that this service writes the MAC is not shown. The port is taken from the task's
configuration at run time and is **unknown**, as are the final destination of the bytes commands
`0x13`/`0x14` copy and any commands outside the five.
[IC-7610 display update trace](../../ic7610/firmware.md#display-resource-banks)

## Integrity: what is checked and what is not

| Check | IC-7300 | IC-9700 | IC-705 | IC-7610 |
|---|---|---|---|---|
| Header magic / model | **yes**, on touching the file, before the YES page: magic `3wfU`, trailer `37 65`, and the three header fields digits and dots only; otherwise "Illegal Data." and nothing written (`0x200253f4`, `0x200247e4`; emulator). The file browser's own filter is open | yes | not traced | not traced |
| Unit-version compatibility | none: the header fields are compared with the DSP/FPGA identities only to choose which components to reflash; a different digit is accepted (emulator) | the fields must pass a character set; any difference, older or newer, only flags a unit for rewriting; a 16-character image ID locks E and J files apart, unless either side carries the universal ID (static) | not traced | none in the orchestrator: the staged header's model and version fields are not compared (static); the front CPU is reprogrammed only when its reported version differs from the main image's `3.01-000` (static) |
| MD5 per domain/component | yes: MD5 with the standard initial values, expected digest from the file | yes, over each domain's encoded bytes; aux 1+2 and aux 3 only when their units are flagged (SQ6EMM; code read) | yes (code read, all 24 releases) | yes (code read) |
| MD5 before writing? | **yes**, every payload, at "Checking the file." (`0x20025650`; emulator); and again while writing, compared after the slot write, and after the marker when the bootstrap changes | **no** for the main domain: checked after the bootstrap and slot are written, before the marker in the ordinary case; IC331's in its own stage (static) | **yes**, every component; and again while writing, compared after the marker is written | **yes** for a bad stored domain-1 digest: "Illegal Data." about 4 s after YES, no flash block changed (emulator); a corrupted data byte not tested |
| Signature or keyed MAC | none in the updater's call graph | none in the file | none in the file | none in the file |
| Bootstrap verified after writing | no | no | no | no |
| Slot verified at boot (stock loader) | no | no | no | no |

Every byte of each container is accounted for: header, domains, digests, trailer (see
[container-format.md](container-format.md)). There is nowhere for a signature to hide. The
algorithm is not the weakness. Any unkeyed hash would fail the same way, because the person who
builds the file also writes the expected digest. Contrast the **IC-905**: its updater verifies an
RSA-2048 signature over a SHA-256 digest for each component, against a public key in the
firmware. A modified IC-905 image cannot be made acceptable without Icom's private key.

### Practical consequence: modified firmware

- **IC-7300:** jeskko's `tools/icom_fw` repacks a modified body and recomputes the MD5. In the
  emulator the stock updater accepted such a file: slot B was written, the marker committed,
  and the radio restarted into the modified image (version shown as 9.99). This project has not
  yet done it on a real radio, but someone else has: zarthur reports that an owner installed a
  1.42 image with one menu label changed and its MD5 recomputed, through the stock SD updater,
  and that the radio restarted by itself, showed the new label, kept its component versions and
  received normally (zarthur `research/first-custom-boot.md`, 29 Sep 2026; also in HB-7300
  `docs/related-work.md`). **Reported (zarthur, via HB-7300 related-work.md).** It is the first
  field evidence that the stock updater has no signature check, agreeing with the static
  finding above. A return to stock and recovery from a failed boot were not tried. HB-7300's own
  repack and reseal tools (`tools/repack_main.py`, `tools/reseal.py`) do the same job as
  `tools/icom_fw` and are described as verified on files, not on a radio.
- **IC-9700 / IC-705:** SQ6EMM's `ic_rza1_repack.py` and `icom_patch.py` produce files the stock
  updater installs. People have installed them on real radios. Both of the author's own radios
  needed recovery with a flash programmer during development. The IC-9700 emulator installed his
  v14 file and booted it.
- **IC-7610:** an identity re-pack produces a valid-MD5 container that decodes back to the same
  image. Nobody has offered a modified file to a real radio or to an emulated updater.

## What an interruption does

| Moment | Stock loader | With SQ6EMM's loader (9700, 705) |
|---|---|---|
| While writing the inactive slot | Marker unchanged: the old slot boots. The half-written slot is never selected. On the IC-7610, a cut after 8 of the Main slot's 64 KiB blocks left the marker untouched and the old slot booted (emulator, 26 Dec 2026). | Same |
| While erasing or programming the marker | Erased or partial marker reads as "not the tag", so slot A boots. Slot A is either the old image (update A→B) or the new, completely written one (update B→A). Bootable either way, because the slot write finished first. On the IC-705 this window comes on every update, even one that writes nothing else (emulator). | Same; the loader also checks the slot's structure before booting |
| During the DSP/FPGA phase (IC-7300) | When the bootstrap is unchanged (every Icom update from 1.12), the marker has not moved: the old main image boots. When the bootstrap changed, the marker is already committed: the new main image boots with the old DSP/FPGA images and shows "DSP/FPGA firmware is wrong version" (emulator). Either way the DSP's own flash may be part-written, and how the DSP recovers from a partial image was not traced. | n/a |
| While rewriting the bootstrap (sector 0) | **Radio dark.** Single copy; needs the flash chip desoldered and reprogrammed (or JTAG on the IC-7300). On the IC-705 sector 0 is written first, before the slot (emulator). | Same; the custom loader cannot protect itself |
| Reset while the boot flash is busy erasing (any phase) | **May not boot at all**, whatever the slots hold. The boot ROM's first act is a plain `03h` read; a flash still busy with an erase ignores it. Renesas say this "may" stop the chip booting and advise a flash with its own reset pin, or cutting the flash's power on reset. A full power cut also ends the erase, so the risk is most likely (inferred) a reset with the flash still powered (watchdog, reset button, a brown-out the supervisor catches). Whether Icom's boards do either is not checked. | Same |
| Image written and committed but crashes at run time | The stock loader boots it every time. Recovery depends on the radio getting far enough to run the updater again, otherwise programmer or JTAG. | Select the other slot at power-on: on the IC-9700, switch off, unplug DC (users waited 30 s), then hold POWER while reconnecting it and for about 3 s after, with no flash to confirm; pressing POWER with DC still connected only wakes the radio from standby, and the loader never runs (IC-9700 session test results (forum claims), 22 Nov 2026, claim 18); on the IC-705, unplug USB (and DC to be safe), then hold POWER at power-on until the LED flashes; with USB connected the loader never checks POWER, and releasing early boots the same slot (SQ6EMM's instructions; IC-705 session test results (forum claims), 22 Nov 2026, claims 1–2). The other slot holds the previous firmware only until a second update: on the IC-705, applying the same file twice overwrites it (emulator) |

The bootstrap only changes when the new file's bootstrap differs, so the dangerous row is rare for
stock updates and certain for the first install of a custom loader and for the return to stock.
Recovery for each radio is covered in its `backup-and-recovery.md`.

## Disagreements and open points

- **IC-7300 "marker before checksum on every update" (resolved, 23 Nov 2026).** jeskko's note
  said so, from `base.dat` hashes that include the header. The emulator's stock 1.41 → 1.42 run
  erased nothing in sector 0 and wrote the marker last, after the compare and the DSP/FPGA phase
  (IC-7300 session test results, 23 Nov 2026, H2). The early marker exists, but only for a file
  whose bootstrap differs ("The order problem"). The note is corrected (icom-emu commit
  `2af59fd`).
- **IC-7300 "always rewrites 0–0x10000" (resolved, 23 Nov 2026).** `notes/firmware-update.md`
  said the updater "always" rewrites the bootstrap region; it always *offers* the region to the
  block writer, which writes only changed blocks. The note now says "offered" (commit `2af59fd`).
- **IC-7300 "the MD5 is compared only after the flash is written" (corrected, 23 Nov 2026).**
  Earlier versions of this page, [../../ic7300/firmware.md](../../ic7300/firmware.md),
  [../modding/risks.md](../modding/risks.md) and [../modding/patch-pipeline.md](../modding/patch-pipeline.md)
  said the IC-7300 writes flash before it checks the MD5, unlike the IC-705 and IC-7610, so that
  a file failing its checksum could still be committed when its bootstrap differed. That
  followed jeskko's trace of `firmware_update_main`, which is correct as far as it goes: the
  in-write compare does come after the writes. It missed the MD5 pass that runs before
  `firmware_update_main` is started ("Checking the file.", `0x20025650`). A file with a bad MD5,
  including one with a changed bootstrap, is refused with no flash command (IC-7300 session test
  results, 23 Nov 2026, H1). What remains of the old warning is the early commit of a *valid*
  file whose bootstrap differs.
- **HB-7300's brick windows (resolved, 23 Nov 2026).** HB-7300 (`docs/recovery.md`, "Where the
  brick risk actually is") followed jeskko's earlier note: that the single-copy bootstrap is
  rewritten first on every update, and that in the common case the marker flips before the MD5
  is checked. This page did not follow it, because the block writer skips blocks that already
  match and the bootstrap has been identical since 1.12. The test has settled it: **refuted for
  stock updates** (the emulated 1.41 → 1.42 update leaves sector 0 alone and writes the marker
  last), and **confirmed for a changed bootstrap**, where sector 0 is written first and the
  marker before the in-write MD5 compare (IC-7300 session test results, 23 Nov 2026, H2). HB-7300's
  own container notes (`docs/container-format.md`, "Integrity & flashing") describe the same
  compare-then-erase writer. HB-7300 is right that a broken but correctly sealed image is
  committed and booted.
- **HB-7300 and zarthur on the header check (resolved, 23 Nov 2026).** Both reported that
  `0x200253f4` and `0x200247e4` check the magic, the trailer and the header's "component
  identifiers" before any write, and HB-7300 that the identifiers must match. The first part is
  **confirmed (emulator)**; the second is **refuted**: a field must be digits, but a different
  digit is accepted and only decides which components are reflashed (IC-7300 session test
  results, 23 Nov 2026, H1).
- **Where the expected IC-7300 marker value comes from.** One section of jeskko's note reads it
  at file `0x4f2c`, another describes the marker generically. The two agree once `0x4f2c` is seen
  as bootstrap `+0x4f00`, the tag every radio carries.
- **IC-7610 FPGA "controller" at `0xfcfe3000`.** The updater note calls it a configuration
  controller. The same session later identified `0xfcfe3000` as the RZ/A1H GPIO block, so the
  "strobes" are bit-banged pins. IC5001 configuring the Arria V from IC9651 at power-up is
  **confirmed** by the wiring: nCE is grounded, the `RBT_*` configuration nets run only to
  IC5001, and IC9651 is wired only to IC5001 (`RFL_*`), so the Arria V cannot load itself. Who
  writes configuration data is now traced to the Main CPU's RSPI3 sector worker. The on-board bridge behavior remains untested.
- **IC-7610 `0x08001bc0` (corrected 24 Nov 2026, Advances 54 and 60).** Earlier versions of this
  page called it the FPGA configuration port, the COMM FPGA's page port, and suggested it was a
  window on IC9651 that is also read for font metrics. It is inside the dual-port RAM at CS2
  `0x08000000` that the main and display CPUs share. The main CPU reads its debug-console font
  widths there and the updater writes pages there. Display CPU receiver `0x20059830`
  copies these pages to its flash staging buffer. See
  [../../ic7610/firmware.md](../../ic7610/firmware.md).
- **IC-7610 domain 2 as the Arria V's bitstream (superseded 24 Nov 2026, Advance 54).** Earlier
  versions of this page, following the updater note, said domain 2 is a raw, uncoded FPGA
  bitstream for IC8901 (inferred by size and elimination) and domain 3 most likely the display
  CPU's image for IC6211. Domain 2 decodes with the family autokey (starting value 136, where
  domain 1 uses 137) and LZSS into an ARM image that drives VDC5, and it boots in the emulator:
  it is the display CPU's image. Domain 3 holds no ARM code and is most likely the
  Arria V's configuration (plausible). See [../../ic7610/firmware.md](../../ic7610/firmware.md).
- **IC-7610 domain 3 codec "plain LZSS, no autokey" (superseded 24 Nov 2026).** An earlier
  version of this page read domain 3 as raw LZSS with no autokey. An independent static analysis, 24 Nov 2026 verification, folded as the 7610 session's Advance 66 (icom-emu
  `feature/7610-fw` `8c1689d`), shows it is autokey (seed `0xcc`, counter `0x40`) then LZSS,
  decoding to `0x7a8690` = 8,029,840 bytes (not the old ~19.9 MB raw inflate), and programmed to a
  serial flash through RSPI3; the FPGA / IC9651 destination is plausible, not newly proven.
- **IC-7610 worker pairing.** Stock replay confirms domain 2 uses `0x2003b4e0` and domain 3
  uses `0x2003bca8`. Both workers run the autokey routine before their destination consumes
  the payload. [IC-7610 firmware audit](../../ic7610/firmware.md#display-resource-banks)
- **IC-7300 FPGA configuration.** Earlier versions of this page said "most likely by the DSP".
  The DSP program's code that streams the bitstream from its flash has been found, so it is
  confirmed statically; it has not been watched on hardware.
- **IC-9700 front-CPU image.** Earlier versions of this page said no image had been found, then
  that the cross-version report's streams in the main slot were it by inference. The firmware
  study ties them to the front CPU's update routine, which reads their sizes from a header at
  slot `+0x3e0000` (confirmed, static; 24 Nov 2026).
- **IC-9700: the updater "watched rather than traced" (superseded 24 Nov 2026).** Earlier versions
  of this page described the IC-9700's updater from emulator runs alone, said its MD5 order
  relative to the writes and its delivery of the sub-CPU, DV-DSP and FPGA images were not known,
  gave the acceptance routine `0x2005e8c0` as "location inferred", and said the bootstrap compare
  had not been located. The firmware study reads the whole path (icom-emu
  `machines/ic9700/notes/firmware/11-storage-update.md` §3–§6): the main MD5 is checked after the
  slot is written, the bootstrap is compared per 64 KiB, the marker follows the sub CPU and IC331,
  and the units are reached through their bootloaders. The emulator observations all stand. See
  [../../ic9700/firmware.md](../../ic9700/firmware.md).
- **IC-9700: MD5 over the decoded image or the file.** SQ6EMM's statement and this page agree that
  each domain carries a plain MD5; the study adds that it is computed over the file's encoded
  (scrambled) bytes, which is why a re-packer must re-seal after scrambling.
- **IC-9700 YES hold: 125 ticks, but how long a tick is remains open.** Icom's Advanced Manual
  (May 2026, §14, p. 14-4) says touch [YES] "for 1 second". The firmware's threshold is 125
  ticks, and the 6–9 s seen earlier was the emulator running slower than real time (IC-9700
  session test results, 22 Nov 2026, claim 20). That report, and earlier versions of this page,
  took 125 ticks to be 1 s. The tick's rate has not been measured: the IC-9700 notes say only
  that the counter steps on every second MTU2 ch3 compare of a 250 µs interrupt, and on the
  IC-7300 the same 125-tick constant turned out to be 0.5 s once its UI tick was measured at
  250 a second ([ui-and-graphics.md](ui-and-graphics.md), "M.SCOPE's hold time"). This page
  follows the tick count and leaves the duration inferred until the IC-9700's divider is read
  or a real radio is timed. (Audit, 23 Nov 2026.)
- **IC-705 "marker only if a block changed" (corrected).** icom-emu's
  `machines/ic705/notes/firmware-versions-diff.md` §2 and earlier versions of this page read the
  update routine as writing the marker only when some block had changed. The emulated update
  flips it on every update, to the slot just written (IC-705 session test results, 22 Nov 2026,
  claim 7), and the note was corrected in commit `2dc22fc`. BI1BIF's "no marker write" for a
  matching file is not contradicted: his fixture stopped at the digest compare, before the marker
  step.
- **The IC-705 and IC-9700 behave the same (resolved).** The IC-9700 was then run from slot A =
  E1.50, slot B = E1.31: the update rewrote all 42 sectors of slot B and selected it; the same
  update again erased only the marker sector, wrote nothing, and booted slot A; with one byte
  flipped in slot B, only that sector was rewritten (IC-9700 session test results, 22 Nov 2026,
  follow-up on inactive-slot rewrite). That is the IC-705's rule exactly: write the slot not
  running, skip sectors that already match, and switch slots every time. The IC-705's "second
  application rewrites the other slot in full" happened because that slot still held E1.32, not
  because the 705 rewrites unconditionally. One reading of the 9700 result called the 705 "the
  odd one out"; the two runs, compared pass for pass, do not support that. The IC-7300's chunked
  writer skips unchanged blocks too, so all three traced radios share the design. The practical
  rule for owners holds on all three: the second install of a release overwrites whatever older
  firmware the other slot held.
- **An install erases only the image sectors, not the whole slot (corrected, 2 Dec 2026).**
  This page described a full install as erasing "all of slot B" (the IC-705 three-pass table) and
  the IC-9700 emulator run as erasing 44 blocks, which could be read as the whole ~8 MiB slot.
  Three official updates watched on a real IC-9700 (E1.50), 2 Dec 2026 show the erase and program
  cover **only the slot's image sectors** — 43 × 64 KiB from `0x800000` to about `0xAB0000` for
  E1.50 slot B — and leave the sectors above the image (for example `0xBD0000`) untouched. The
  count scales with the release's image size (about 43 for the IC-9700, 82 for the IC-705's larger
  image), and the slot-switch-on-every-update rule is confirmed on hardware too (**confirmed
  (radio)**; the emulator figures stand, read as image sectors).
- **IC-705 restart after an update (resolved).** Icom's manual says the radio restarts. Earlier
  versions of this page reported that the emulated E1.40 switched off instead, after releasing
  its "power hold" (PWRDS), and that a POWER press was needed (IC-705 session test results,
  22 Nov 2026, claim 7). That reading is superseded: PWRDS drives the POWER LED (service
  manual block diagram, Q81), the CPU's regulators are always enabled, and the board model that
  cut the CPU's power when the LED went out was what stopped the restart. The firmware restarts
  itself by watchdog, as BI1BIF described, and the emulator, corrected, now does too (icom-emu
  commit `9865d8e`). The progress (`0xA0`) and done (`0xA6`) states he describes were still not
  reproduced.
- **IC-7610: four update targets or three domains (resolved).** Icom's Advanced Manual names four
  targets (main CPU, sub CPU, front CPU, FPGA); the container has three domains: main, the display
  CPU (Icom's Sub CPU) and, most likely, the FPGA. (Earlier versions of this item read them as
  main, FPGA and display CPU; superseded 24 Nov 2026, Advance 54.) Both of this item's
  possibilities turned out true: the front CPU's image is inside domain 1, at flash offset
  `0x3f0000` (an independent static analysis, 24 Nov 2026), and the updater sends it only
  when the front unit's version differs from the main image's `3.01-000` (**confirmed (static)**,
  26 Dec 2026; "IC-7610", above).
- **IC-7610: the emulator's final YES (resolved 26 Dec 2026).** Earlier versions said the last
  YES did nothing under emulation: first that the screens reached state `0x2b` and dropped out,
  then that `0x2008749c` found an update-file count `0x202004c8` at 0 and never posted `0x2b`.
  Both were readings of a 0.15 s tap. The YES arms a 200-tick pending start that a release
  cancels, and held for 2.5 s or 5 s it starts the update every time, with `0x202004c8` still 0
  ("IC-7610", above; **confirmed (emulator)** and **confirmed (static)**). `0x2008749c` and
  `0x202004c8` belong to a second, direct route to `0x2b`; which screen or source uses it is
  still open.

## Evidence

| Claim | Source | Confidence |
|---|---|---|
| Folder and procedure, IC-7300 | IC-7300 Full Manual (English) §15, pp. 15-2–15-5; icom-emu `notes/firmware-update.md:254-266` | confirmed |
| Folder and procedure, IC-705 | IC-705 Advanced Manual (English) §17, pp. 17-1–17-3; icom-emu `machines/ic705/notes/sdcard.md:54-55` | confirmed |
| IC-9700 menu item; folder; any `*.dat` listed | IC-9700 Basic Manual p. 8-18; icom-emu `machines/ic9700/notes/bring-up.md:312-314` | confirmed |
| IC-7610 SD and USB flash drive update items | IC-7610 Basic Manual pp. 8-9, 8-10 | confirmed (menu items only) |
| IC-7610 procedure, `IC-7610` folder, 1 s YES, four targets, power-loss warning | Icom, *IC-7610 Advanced Manual* A7380-2EX-6a, §13, pp. 98–100 | confirmed |
| IC-7610 menu path drawn by the firmware: MENU (key code 8) > SET > SD Card > Firmware Update > two precaution pages > YES > file list (`C:\IC-7610\*.dat`, shown without the extension) > "Do you want to start updating?" > YES; agrees with the manual's steps | an emulator run, 25 Dec 2026, stock Main 1.45 and the stock 1.45 file; IC-7610 Advanced Manual A7380-2EX-6a, §13, p. 99 | confirmed (emulator); confirmed (manual) for the steps |
| IC-9700 procedure, 1 s YES, backup on [YES], power-loss warning | Icom, *IC-9700 Advanced Manual* A7508-2EX-3 (May 2026), §14, pp. 14-2–14-4 | confirmed |
| IC-7300 backup dialog from v1.40 | Icom, *IC-7300 Firmware Update Information* (V1.40/1.41 sheet A7292-10EX-2), p. 6 | confirmed |
| IC-7610 stepping stones (1.06, 1.11) | Icom Japan IC-7610 firmware release pages (1.11 onwards, 1.20) | confirmed (official web page; copy not held) |
| IC-7610 settings kept after update, not after downgrade (1.30) | Icom Japan IC-7610 1.30 release page | confirmed (official web page; copy not held) |
| IC-705 serial-number downgrade limits | Icom Japan IC-705 firmware pages 3343 (E1.26) to 4422 (E1.40), English and Japanese, text saved with the firmware | confirmed |
| IC-705 Bluetooth version depends on shipping date | Icom Japan IC-705 E1.40 release page (4422) | confirmed |
| IC-7300 downgrade from 1.41 may lose data | Icom America IC-7300 1.41 firmware page (3339) | confirmed (official web page; copy not held) |
| Reset during a flash erase may stop mode-3 boot | Renesas, *RZ/A1H Group, RZ/A1M Group User's Manual: Hardware*, R01UH0403EJ0700 Rev. 7.00, §3.6.3, p. 3-9 | confirmed (Renesas warning); not seen on a radio |
| Real IC-7300 on-screen sequence | icom-emu `notes/firmware-update.md:28-67` (from a video) | confirmed |
| `firmware_update_main` takes no arguments, path from browser buffer | icom-emu `notes/firmware-update.md:240-252` | confirmed |
| Block writer: `0xff` fill, MD5 fold, compare, `0xD8` erase, page program | icom-emu `notes/firmware-update.md:156-183`; the fold is MD5, `:330-338` | confirmed |
| Slot choice `0x10000` / `0x400000` | icom-emu `notes/firmware-update.md:218-223` | confirmed |
| Marker tag read from file `0x4f2c` | icom-emu `notes/firmware-update.md:204-213`; boot-chain C4 | confirmed |
| MD5 range and timing (in-write compare); marker before that compare when the bootstrap changes | icom-emu `notes/firmware-update.md:279-313`; IC-7300 session test results, 23 Nov 2026, H2 | confirmed (static, emulator) |
| "Every release has bVar12 true" | icom-emu `notes/firmware-update.md`, before commit `2af59fd` | refuted (boot-chain C5; IC-7300 session test results, 23 Nov 2026, H2); withdrawn in the note |
| IC-7300 header check on touching the file: magic, trailer, digits-only fields, "Illegal Data.", no flash command | IC-7300 session test results, 23 Nov 2026, H1; icom-emu `notes/firmware-update.md`, "Tested in the emulator" (commit `2af59fd`) | confirmed (emulator, static) |
| A different digit in a header field is accepted and sets the components to reflash | the same, H1 | confirmed (emulator, static) |
| MD5 checked before any flash write ("Checking the file.", `0x20025650`) | the same, H1 | confirmed (emulator) |
| `0x200253f4`/`0x20025650` are the update file's checks, not factory-file routines | icom-emu `notes/kernel-rtos.md`, `notes/multi-cpu-images.md` (commit `2af59fd`) | confirmed (static) |
| Stock 1.41 → 1.42: 28 erases, none in sector 0; marker last | IC-7300 session test results, 23 Nov 2026, H2; tools `machines/ic7300/tools/sd_update.py` (icom-emu commit `a85c765`), `flash_update_summary.py` (`69d22a9`) | confirmed (emulator) |
| Changed bootstrap: sector 0 first; marker before the in-write MD5 compare and the DSP/FPGA phase; power cycle boots the new main with the old DSP/FPGA | the same, H2; static reading of `0x20025ae4`; icom-emu `notes/firmware-update.md` (commit `cb58640`) | confirmed (emulator, static) |
| Erase routine: WREN, WRSR `0x00`, WREN, `D8`, before every erase; page program skips all-`ff` words | IC-7300 session test results, 23 Nov 2026, H3; static reading of `0x20024bb8`, `0x20024a60` | confirmed (static, emulator) |
| A DSP/FPGA failure in the normal path stops the update with the marker unwritten | the same, H1 | confirmed (emulator) |
| MD5 with standard IV, no keying, no signature | icom-emu `notes/firmware-update.md:330-354` | confirmed |
| Components sent over SCIF5, page-verified, reload command | icom-emu `notes/multi-cpu-images.md:98-106`; `notes/firmware-update.md:48-60` | confirmed |
| DSP/FPGA phase in same session, flag handshake | icom-emu `notes/firmware-update.md:41-60`, `:121-130` | confirmed |
| Restart: LED off, EGL teardown, `Fup_AutoEnd_3765`, watchdog | icom-emu `notes/firmware-update.md:433-446` | confirmed (emulator) |
| Modified IC-7300 file installed by stock updater in emulator | icom-emu `notes/firmware-update.md:423-446` | confirmed (emulator) |
| Not yet done on a real IC-7300 | icom-emu `notes/status.md:93-95` | confirmed, for this project |
| Display-only modified, MD5-resealed 1.42 installed by the stock updater on a real IC-7300; restarted and ran | zarthur `research/first-custom-boot.md` (owner's report and photograph, 29 Sep 2026, not published); HB-7300 `docs/related-work.md` | reported (zarthur, via HB-7300 related-work.md) |
| IC-7300 magic and trailer check (`0x200253f4`, `0x200247e4`); refusal of altered magic or trailer | zarthur `research/updater-emulation.md` ("Fixed envelope tag"; original instructions run in Unicorn 2.1.4); `research/container.md`; HB-7300 `docs/modding-feasibility.md`, `docs/container-format.md` | reported (zarthur, HB-7300); since confirmed (emulator), IC-7300 session test results, 23 Nov 2026, H1 |
| Header identifiers must match | HB-7300 `docs/modding-feasibility.md` | refuted (IC-7300 session test results, 23 Nov 2026, H1) |
| Bootstrap rewritten on every update; marker before MD5 in the common case | HB-7300 `docs/recovery.md`, following `notes/firmware-update.md` | refuted for stock updates; confirmed for a changed bootstrap (IC-7300 session test results, 23 Nov 2026, H2) |
| IC-9700 acceptance check, unit versions, descramble | icom-emu `machines/ic9700/notes/bring-up.md:315-318`; IC-9700 session handover §2 | confirmed (behaviour), inferred (routine address) |
| IC-9700 checks: character set, any-difference rule, JSP rule, image ID and universal ID with old-slot erase, MD5 over encoded bytes, no read-back, error codes | icom-emu `machines/ic9700/notes/firmware/11-storage-update.md` §3 (study `97d124a`) | confirmed (static); not run |
| IC-9700 order of writes; main MD5 after the slot; marker after the sub CPU and IC331, before the front unit; early when the bootstrap changes | same, §4 | confirmed (static); slot steps also confirmed (emulator) |
| IC-9700 sub-CPU and front-unit bootloader: magics, handshake, page frames, sum, no read-back; front image header at slot `+0x3e0000` | same, §6 | confirmed (static); not run |
| IC-9700 slot rewrite counts, round trip, marker values | icom-emu `machines/ic9700/notes/bring-up.md:319-333`; SQ6EMM `IC9700_FLASH_LAYOUT.md` | confirmed (emulator) |
| IC-9700 writes the slot not running and flips the marker on every update (landing slot follows update-count parity) | three official updates on a real IC-9700 (E1.50), 2 Dec 2026 | confirmed (radio) |
| IC-9700 install erases/programs only the image's sectors (E1.50 slot B: 43 × 64 KiB, `0x800000`–~`0xAB0000`), not the whole ~8 MiB slot; sectors above the image (e.g. `0xBD0000`) untouched; count scales with image size | three official updates on a real IC-9700 (E1.50), 2 Dec 2026 | confirmed (radio) |
| IC-9700 auto power-on via EEPROM flag | icom-emu `machines/ic9700/notes/bring-up.md:324-327`; handover §2 | confirmed (emulator) |
| IC-9700 YES hold is 125 ticks; the 6–9 s was emulator slowness | IC-9700 session test results, 22 Nov 2026, claim 20; icom-emu `machines/ic9700/notes/front-panel.md:102-109` | confirmed (125 ticks; emulator slowness); 125 ticks = 1 s inferred, tick rate not measured |
| IC-9700 power cut during slot-B erase/write or marker rewrite boots slot A | IC-9700 session test results, 22 Nov 2026, claim 21 | confirmed (emulator) |
| IC-9700 boot-time front-CPU update screen | icom-emu `machines/ic9700/notes/bring-up.md:97-101` | confirmed (emulator) |
| IC-9700 front-CPU image in the main slot at `+0x3e0000`/`+0x3e4000`, unchanged in 31 releases | `machines/ic9700/notes/firmware-versions-diff.md:50-66` | confirmed (decode); attribution inferred (strings, size) |
| IC-9700 front-CPU update over SCIF4 | `machines/ic9700/notes/bring-up.md:121-144` | confirmed (static) |
| IC-7300 FPGA configured by the DSP from IC902 | icom-emu `notes/dsp-protocol.md:174-201` | confirmed (static) |
| Stock 9700 updater rewrites sector 0 only when it differs | IC-9700 emulator erase logs (E1.50→E1.50: marker sector only; E1.50↔v14: sector 0), relayed by the IC-7300 session, 22 Nov 2026; question raised in internal reverse-engineering notes | confirmed (behaviour); code not located |
| IC-9700 slot select needs DC unplugged and POWER held through reconnection for about 3 s; no flash; skipped after a watchdog reset | IC-9700 session test results (forum claims), 22 Nov 2026, claim 18; mikrofale.cafe thread 1296, #67, #71 | confirmed (disassembly, emulator); timing on a radio inferred |
| IC-9700 updater writes sector 0 when it differs: v14 installs SQ6EMM's loader, a return to stock restores Icom's | icom-emu `machines/ic9700/notes/bring-up.md`, gate 21, commit `5357e8a` | confirmed (emulator erase logs) |
| IC-705/9700 updater checks a plain MD5 per component | SQ6EMM `README.md` (Re-packing, note under the status table) | confirmed (SQ6EMM's statement) |
| SQ6EMM files installed on real radios; developer needed programmer recovery | `SQ6EMM-REVIEW.md:152-170` | confirmed (SQ6EMM: his own account and forum reports, not re-checked) |
| IC-7610 orchestrator, staging, MD5-before-write, workers | icom-emu feature/7610-fw `notes/ic7610-updater.md:8-27` | confirmed (static) |
| IC-7610 the 1.45 file with its stored domain-1 MD5 corrupted gives "Illegal Data." about 4 s after YES and changes no flash block (corrects "the domain-1 digest comparison follows the write worker", at least for a bad stored digest) | an emulator run, 26 Dec 2026, stock Main 1.45 | confirmed (emulator); a corrupted data byte unknown |
| IC-7610 writes the main body to the inactive slot (`0x400000` if slot B runs, else `0x10000`), selector flipped last; per-64 KB worker folds MD5, de-obfuscates, compares before erase/program, so re-runs are idempotent | static read of the 1.45 updater (`0x2003b284`), 25 Dec 2026 | confirmed (static) |
| IC-7610 the update writes the inactive slot and switches the marker at flash `0x7f0000` (`0x187f0000`) last; the old image stays in the other slot; stock 1.45 installed over a different main image gives a slot byte-identical to a stock build's and, after a power cycle, reaches operate running stock 1.45 (confirms the static reading above) | an emulator run, 26 Dec 2026, the stock 1.45 file | confirmed (emulator) |
| IC-7610 a power cut while the Main slot was written (8 of its 64 KiB blocks done) left the marker untouched, and the old slot booted | an emulator run, 26 Dec 2026, the stock 1.45 file | confirmed (emulator) |
| IC-7610 the front CPU is reprogrammed (`0x2003c578`) only when its reported six version digits, formatted `d.dd-ddd`, differ from the main image's `3.01-000` (`0x2003c170`, also `0x2003d280`) | a static reading of Main 1.45, 26 Dec 2026 | confirmed (static) |
| IC-7610 with another front version reported, the update tries the front CPU; in the emulator that stage failed ("Failed to update FRONT CPU firmware") after Main's slot and marker were written | an emulator run, 26 Dec 2026, the stock 1.45 file | confirmed (emulator) for the order; the cause of the failure inferred (the front model); the real front's state after a failure unknown |
| IC-7610 FmUpdTSv `0x200fe034` is a TCP accept loop feeding `0x200fd81c`, a five-command status/handshake service that reaches no update orchestrator, worker, MD5 or LZSS code | the IC-7610 Emulator session, icom-emu `notes/ic7610-platform-for-docs.md` at `7925d5d`, the two FmUpdTSv sections of 25 Dec (`:139-171`) | confirmed (static); the `0x3e40`/`0x3e80` writes as EEPROM inferred; the port unknown |
| IC-7610 a LAN-update branch exists in the orchestrator and flash worker, gated by the byte `0x202013c4`, but is dormant in 1.45: the byte inits to 0, its accessors are the getter `0x200fd7b8` / setter `0x200fd7c4`, and all setter sites (`0x2004557c`, `0x20045eec`, `0x20084300`) pass 0, so the updater always reads the SD card | static read of the 1.45 updater, 25 Dec 2026 | confirmed (static) |
| IC-7610 orchestrator `0x2003e6a4` ends at `0x2003f5d8` (`add sp, #0xf4`), returns via `pop` at `0x2003f5e0`, next routine at `0x2003f5e4`; `0x2003f0d8` is inside it (earlier end address a typo) | a static reading of Main 1.45, 25 Dec 2026 | confirmed (static) |
| IC-7610 update start gate: state byte `0x202004bc` (states `0x27`–`0x2d`, dispatcher `0x2008406c`) posts file-task command 11 (`0x2003917c` → `[0x202001c8]+0x4c`) only from state `0x2b` and only when `0x202014f7` = 1; the file task `0x20040ad0` calls the orchestrator `0x2003e6a4` (only caller, `0x20040bdc`); `0x202014f7` set at the end of `0x200465e8` (superseded in part: "the power-on sequence" was wrong, see the next row) | a static reading of Main 1.45, 25 Dec 2026 | confirmed (static) |
| IC-7610 `0x200465e8` and the power-on session `0x20045b70` are separate, neither calls the other; `0x20045b70` is called from `0x20045fc8` (power state machine); `0x200465e8` is reached from the operate loop: `0x20074a7c` (guarded by `0x202014fb` = 0 and `0x202002b1` = 0) → `0x20074630` (reads `0x202004bc`; at state `0x2b`) → `0x200470b0` → `0x200465e8`, which ends by setting `0x202014f7` = 1; so the gate is a handshake inside operate, not a power-on flag | a static reading of Main 1.45, 25 Dec 2026 | confirmed (static) |
| IC-7610 under emulation `0x202014f7` and `0x20201505` read 0 at operate and the final YES does nothing, unmodified firmware; the emulator skipping the end of the power-on sequence | an emulator run, 25 Dec 2026, stock Main 1.45 | confirmed (emulator) for the bytes and the dead YES; the cause superseded (next row) |
| IC-7610 under emulation the update state byte `0x202004bc` reads 0 after the final YES: the state machine drops out before or at state `0x2b`; why is unknown | an emulator run, 25 Dec 2026, stock Main 1.45 | confirmed (emulator) for the byte; "drops out" superseded (next rows): `0x2b` is never posted |
| IC-7610 start chain: YES → handler `0x2008749c` (wrapper `0x2008751c`) → posts `0x2b` at `0x200874bc` only if the signed count `0x202004c8` (`0x202004bc` + `0x0c`) > 0, else `0x20087514` "not started"; `0x2b` posted nowhere else → operate loop `0x20074630` (stop case `0x18`) → `0x200470b0` → `0x200465e8` → `0x202014f7` = 1 at `0x2004678c` (only other writer `0x200464a8`, which clears it) → command 11 → orchestrator `0x2003e6a4` | a static reading of Main 1.45, 25 Dec 2026 | confirmed (static) from `0x20074630` on; the YES → `0x2008749c` link and "`0x2b` posted nowhere else" superseded for the SD path (rows below) |
| IC-7610 the only direct store to `0x202004c8` writes 0 (`0x200879c0`); a count > 0 is written through the operation-struct pointer, by the card file scan or the selected-file validation | a static reading of Main 1.45, 25 Dec 2026 | superseded (rows below): `0x202004c8` is not the SD file count, and `0x200879a0` resets it to −1 |
| IC-7610 under emulation the real menu enumerates the card and lists the file; YES reaches `0x2008749c` with `0x202004c8` = 0, so `0x2b` is never posted; `0x202004bc`, `0x202004c8`, `0x202014f7` stay 0 (corrects "reached `0x2b` and dropped out") | an emulator run, 25 Dec 2026, stock Main 1.45 | confirmed (emulator) for the readings, which a 0.15 s tap leaves; the count as the cause superseded (next rows) |
| IC-7610 the final YES must be held: touching it calls `0x2004b430` (200-tick target at `0x202c34c4`+1, elapsed byte `0x202cc72e` zeroed); the tick task `0x2008ea4c` counts; the runner `0x2004b3d8`–`0x2004b3ec` fires `0x200529ec` at the target, and a release first cancels it; the callback sets state `0x29`, and `0x2008406c` steps `0x29` → `0x2a` → `0x2b` | a static reading of Main 1.45, 26 Dec 2026 | confirmed (static); the real tick rate unknown |
| IC-7610 `0x2008749c` is a second, direct route to `0x2b`: menu entry `0x2011d1f8` (set `0x20087538`, get `0x2008751c`), posts `0x2b` only if `0x202004c8` (struct `+0x0c`) > 0, saves its row at `0x202c8c28`; `0x202004c8` sits beside the SD file count `+0x10` (`0x202004cc`) and is reset to −1 by `0x200879a0`; the SD path does not use it | a static reading of Main 1.45, 26 Dec 2026; an emulator run, 26 Dec 2026, for the SD path | confirmed (static); confirmed (emulator) for the SD path; the screen or source the route serves unknown |
| IC-7610 under emulation a 0.15 s press on the final YES never starts an update; 2.5 s and 5 s holds start it every time, about 1.7 s after the touch (host clock), with `0x202004c8` at 0; the earlier dead-YES run was a 0.15 s tap (corrects "the update never starts under emulation") | an emulator run, 26 Dec 2026, stock Main 1.45 and the stock 1.45 file | confirmed (emulator) |
| IC-7610 on screen during an update: "Updating MAIN CPU firmware" for about 100–170 s (host clock), then "Firmware updating has completed. The IC-7610 will automatically restart."; the emulator does not perform the restart | an emulator run, 26 Dec 2026, stock Main 1.45 and the stock 1.45 file | confirmed (emulator); the real radio's timings and restart unknown |
| `0xfcfe3000` is GPIO, not a controller | feature/7610-fw `notes/ic7610-emulation.md:32-38` | confirmed |
| IC-7610 domain 2 = Arria V GX IC8901's bitstream | IC-7610 Service Manual, parts list, MAIN unit (PDF page 19) | superseded (Advance 54) |
| IC-7610 domain 2 = the display CPU's ARM image; domain 3 non-ARM FPGA/DDC data | icom-emu branch feature/7610-fw at fdc56d4, `notes/ic7610-emulation.md:2513-2533` (Advance 54); [../../ic7610/firmware.md](../../ic7610/firmware.md) | confirmed (static and emulator); domain 3 as the FPGA's image plausible |
| IC-7610 domain 3 codec: autokey (seed `0xcc`, counter `0x40`) then LZSS, `0x7a8690` = 8,029,840 B; programmed to serial flash via RSPI3 — supersedes "plain LZSS, no autokey, ~19.9 MB" | an independent static analysis, 24 Nov 2026 verification, folded as the 7610 session's Advance 66 (icom-emu `feature/7610-fw` `8c1689d`) | confirmed (static, independent analysis) |
| IC-7610 worker pairing off by one | same, `:2541-2548` (Advance 54) | superseded: stock replay pairs domain 2 with `0x2003b4e0` and domain 3 with `0x2003bca8` ([../../ic7610/firmware.md](../../ic7610/firmware.md#display-resource-banks); confirmed (static)) |
| IC-7610 IC5001 loads the Arria V from IC9651 at power-up | IC-7610 Service Manual, MAIN 11/11 (RF-FPGA sheet, IC9651's `RFL_*`/`RBT_*` nets, PDF page 94) and MAIN 6/11 (IC5001's end of the same nets, PDF page 89); [../links/fpga-link.md](../links/fpga-link.md) | confirmed (wiring) |
| `0x08001bc0` as font-metric source | feature/7610-fw `notes/ic7610-emulation.md:696-697` | confirmed (static); the address is inside the CS2 dual-port RAM (Advance 60) |
| No signature material in any container | container-format C1; feature/7610-fw `notes/ic7610-container.md:45-67`; icom-emu `notes/status.md:18-27` | confirmed |
| IC-905 RSA-2048/SHA-256 | SQ6EMM `README.md` (IC-905 is RSA-signed) | confirmed (SQ6EMM) |
| SQ6EMM loader behaviour on interruption | `SQ6EMM-REVIEW.md:94-111` | confirmed (disassembly in review) |
| Icom's warning about power loss | IC-705 Advanced Manual p. 17-3; IC-9700 Advanced Manual p. 14-4; IC-7610 Advanced Manual p. 99 | confirmed |
| IC-705 block writer skips unchanged blocks; bootstrap identical in 24 releases | icom-emu `machines/ic705/notes/firmware-versions-diff.md:93` (commit fc8e190) | confirmed (static) |
| IC-705 write order; pre-write MD5 check of every component; second compare after the marker | icom-emu `machines/ic705/notes/firmware-versions-diff.md` §2, §8 | confirmed (code); the consequence of a late mismatch inferred |
| IC-705 emulated update: WRSR `0x42`, 82 erases and 20,633 page programs in slot B, marker last, nothing below `0x600000` or in the constant region | IC-705 session test results, 22 Nov 2026, claim 7; icom-emu `machines/ic705/notes/firmware-versions-diff.md` §2 (commit `2dc22fc`), `machines/ic705/tools/sd_update.sh` (commit `49f6727`) | confirmed (emulator) |
| IC-705 writes the other slot and flips the marker on every update; the same release twice rewrites the other slot | the same, claim 7 (three passes); `firmware-versions-diff.md` §2 (commit `2dc22fc`) | confirmed (emulator) |
| IC-705 bootstrap compared and rewritten when it differs, sector 0 first | IC-705 session test results, 22 Nov 2026, claim 7 (one bootstrap byte changed) | confirmed (emulator) |
| IC-705 WLAN step: CC3120 powered and held in reset, RSPI2 used only by the updater | IC-705 session test results, 22 Nov 2026, claim 12 | confirmed (static and emulator); bytes not seen |
| IC-705 downgrade E1.40 to E1.24 accepted; no downgrade gate | IC-705 session test results, 22 Nov 2026, claim 10 | confirmed (emulator, blank EEPROMs) |
| IC-705 emulated radio powers off after an update | IC-705 session test results, 22 Nov 2026, claim 7 | superseded (an artefact of the power-hold model) |
| IC-705 restart: `0x20380736` set at `0x2006e098`, SCRES pulse and watchdog reset at the end of `0x20078644`; E1.32 to E1.40 restarts with no key press | icom-emu `machines/ic705/notes/bring-up.md` ("POWER key and power-off"), commit `9865d8e` | confirmed (emulator) |
| IC-705 PWRDS drives the POWER LED; CPU regulators always enabled | IC-705 Service Manual Addendum S-15707XZ-C1, block diagram (PDF page 167) and MAIN UNIT (1/8) (PDF page 40) | confirmed |
| IC-7610 display-CPU update staging: 1,024-byte area at CS2 `+0x1bc0`, software writer `0x2003b6c8`, DMA writers `0x2008dd28`/`0x2008dd4c`, in the shared dual-port RAM | an independent static analysis, 24 Nov 2026 (C08, D05) | confirmed (static); physical FPGA not identified |

Credits: the IC-7300 updater trace and the MD5 finding are jeskko's (icom-emu `notes/`, MIT).
The real-radio install of a modified IC-7300 image and the emulated magic/trailer check are
zarthur's (`ic-7300_firmware`, MIT); HB-7300 (VK3TR; no licence, paraphrased only) summarises the
first and describes the second. The tests of the file checks, the write order and the erase
routine (H1–H3) are the 7300 Emulator session's, made to check claims from VK3TR's HB-7300 and
zarthur. See [../../SOURCES.md](../../SOURCES.md).
The IC-9700 and IC-705 format, re-packer and statements about their updaters are SQ6EMM's
(cited, not copied). The IC-9700 and IC-7610 updater observations come from the 9700 and
7610 Emulator sessions.
