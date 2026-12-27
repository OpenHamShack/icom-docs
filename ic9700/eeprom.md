# IC-9700 EEPROM: settings, calibration and the adjust mode

The IC-9700 keeps everything it remembers (settings, memories, lists, its identity and its
factory alignment) in two GT24C1024 EEPROMs, IC191 and IC192, 128 KiB each, on the main CPU's
RIIC0. The firmware sees them as one linear space, `0x00000`–`0x3ffff`. Settings are five RAM
blocks with shadow copies, written back lazily; a layout signature decides at every boot whether
the stored settings are usable. Up to 1.30 **any** mismatch, older or newer, reset them all; from
1.31 an upgrade from any older layout converts them first. Seven signatures have shipped in 31
releases, so moving between early releases often cost the settings, which is why Icom added an
older-format SD save and a "save settings first?" prompt. The factory alignment is a 206-byte
record at `0x3fd00`, written only by the hidden adjust mode, and **no stock backup route copies
it** (next section). The family picture (how each radio stores settings, what each reset
clears, the SD files) is in
[../common/firmware/settings-eeprom.md](../common/firmware/settings-eeprom.md); this page adds the
IC-9700's addresses, Icom's user-level procedures and the adjust mode's contents.

## What a stock backup covers, and what it cannot

> **The calibration cannot be backed up with stock firmware.** SET > SD Card > Save Setting
> is a good backup of the settings and all the memories and lists (logical `0x00000`–`0x391ff`,
> about 89 % of the EEPROM, **confirmed (emulator, E1.50)**), but it never copies the
> 206-byte alignment record at `0x3fd00`, the destination record at `0x3fc81`, the MAC address,
> the settings signature or the power flags. No documented CI-V command reads the alignment
> either, and of the undocumented service block only `1A D5` and `1A D6` can be read without a
> key, and they return a region code and a live ADC reading. A radio whose EEPROM is lost or
> corrupted cannot have its alignment restored from anything the owner can save with stock
> firmware; it needs Icom's alignment with test equipment, or an EEPROM image read some other
> way (**confirmed (static)**; icom-emu `machines/ic9700/notes/eeprom-backup.md`, commits
> `c261fab`, `beefd06`, `ac48470`, and `machines/ic9700/notes/firmware/05-settings-eeprom-cal.md`,
> commit `97d124a`; the service-block reads were also run in the emulator; the Save Setting
> coverage measured in the emulator, `eeprom-backup.md` at commit `1cdb4dc`).

| Route | What it copies | Calibration? | Risk |
|---|---|---|---|
| SET > SD Card > Save Setting (`.icf` file) | logical `0x00000`–`0x391ff`, contiguous: 233,984 bytes, **about 89 %** of the 256 KiB, holding all the memories (channels, satellite, repeater list, call-sign and GPS memories) and the five settings blocks (**confirmed (emulator, E1.50)**: a file saved in the emulator and decoded) | **no**: calibration (`0x3fd00`), destination (`0x3fc81`), signature (`0x3fcc0`) and MAC (`0x3fcd0`) all lie above `0x39200` | none; Icom's procedure |
| Documented CI-V | settings one at a time (`1A 05`), memories (`1A 00`), meters, and one stored trim: REF Adjust (`1A 05 0072`/`0073`) | no | low (reads) |
| Undocumented service block, key-free | `1A D5` (destination, as six nibbles) and `1A D6` (one ADC reading); nothing else reads without a key | no | none, but see [../common/civ/undocumented.md](../common/civ/undocumented.md) before sending anything else in the block |
| Service (adjust) mode, on screen | edits the alignment item by item; no export | not a backup | **high**: it writes calibration |
| Service block inside adjust mode: `1A E6` | a read and write window on the RAM working copy of the alignment record (`0x20482d23`), 1–16 bytes per command, `addr + len` ≤ `0xce`; a write is stored to `0x3fd00` by `cal_save(1)` (**confirmed (static, E1.50)**; study 04, backup note at `4b5377b`) | the working copy, which differs from the stored record in a few derived bytes; never sent | **high**: reaching it means entering adjust mode first (`1A E0` with its password, or the power-on key combination), and the same command writes |
| SQ6EMM's v14 firmware plus the EEBACKUP app | all 256 KiB as the chips hold them and in logical order, the 16 MiB boot flash, an identity file and a manifest | yes | needs a non-stock firmware; **emulator only**: verified byte for byte against the emulated chips on 23 Nov 2026, never run on a radio (icom-emu `machines/ic9700/apps/eebackup/README.md`, commits `beefd06`, `c152025`) |
| Desoldering IC191 and IC192 | everything | yes | board damage; see [backup-and-recovery.md](backup-and-recovery.md) |

Load Setting writes the same range back. It refuses a file whose model is not `0x3913`, but has
no serial-number or region lock, so a file from one IC-9700 restores to any other; its Load
Option "Repeater List Only" restores just the repeater list. It never writes calibration, the
destination, the signature or the MAC, because none of them is in the file: settings and memories
are portable between radios by design, the radio's identity and alignment are not, and those
need another route (the last two rows of the table).

See also: [../common/hardware/flash-eeprom.md](../common/hardware/flash-eeprom.md) (the parts),
[../common/civ/undocumented.md](../common/civ/undocumented.md) (the `1A` service block),
[backup-and-recovery.md](backup-and-recovery.md).

## The parts and addressing

| | |
|---|---|
| Parts | IC191, IC192: Giantec GT24C1024-2CLI-TR, 1 Mbit (128 KiB) each (Service Manual parts list, PDF page 22) |
| Bus | RIIC0, device addresses `0x50`–`0x53`: four 64 KiB halves, address bits 16–17 choose the device address |
| Logical map | `0x00000`–`0x3ffff` (256 KiB), interleaved across the two chips in 64-byte blocks: bit 6 of the logical address picks the chip. Physical = `((L>>6)&1)<<17 \| (L>>7)<<6 \| (L&0x3f)`; device address `0x50 \| (phys>>17)<<1 \| (phys>>16)&1`, word address `phys & 0xffff`. So logical `0x3fcc0` (the signature) is chip offset `0xfe40` and `0x3fb40` (power flags) is `0xfd80`. Transfers stop at 64-byte boundaries, so no write crosses a 256-byte page, and one logical record can span both chips. A raw dump of each chip is therefore not a readable settings image until it is de-interleaved |
| Writes | one interrupt-driven RIIC0 transfer per piece of at most 64 bytes; the caller sleeps until it finishes, so a write blocks rather than queues (study 05's verifier) |
| Reads at boot | bit-banged on P1_0/P1_1, the RIIC0 pins used as GPIO. A model or test rig that answers only the RIIC sees every block blank and the radio takes the defaults path every time |

## What is where (E1.50)

Five settings blocks, listed in a table at `0x202ebea4` as {RAM, shadow, EEPROM, size}:

| RAM | EEPROM | Size |
|---|---|---|
| `0x2047e745` | `0x33180` | `0x8ec` |
| `0x2047f031` | `0x33a80` | `0x4f1` |
| `0x204811ab` | `0x33f80` | `0xe57` |
| `0x20482002` | `0x34e00` | `0xa53` |
| `0x2047f522` | `0x37200` | `0x1c89` |

At boot the loader (around `0x200428d0`) reads each block into RAM and its shadow. While the
radio runs, `0x200429b4` compares 32-byte chunks with the shadow and writes only those that
differ; at power-off everything is written. A change made seconds before a power cut can
therefore be lost, and a setting made in the emulator needs about 30 s, or a clean power-off,
to reach the EEPROM.

The whole logical space, from the firmware study (icom-emu
`machines/ic9700/notes/firmware/05-settings-eeprom-cal.md` §4; **confirmed (static)** where the
study tags it so, otherwise as marked). Save Setting's file covers everything below `0x39200`
and nothing above it (**confirmed (emulator, E1.50)**, above):

| Logical start | Size | What |
|---|---|---|
| `0x00000` | 3 × `0x1627` | **memory channels**, one block per band (144, 430, 1200 MHz): 107 records of 53 bytes, 37 of channel data and a 16-byte name |
| `0x04275` | 99 × `0x58` | **satellite memories** (record format below) |
| `0x0647d` | | preset memories and their working copy (inferred) |
| `0x0687d` | 2500 × `0x37` | **repeater list**, followed by 2500 auxiliary 7-byte entries at `0x28199` and 50 group names at `0x2c5f5` |
| `0x2c915`, `0x2c95d`, `0x2d2bd` | | MY call signs (6), UR call signs (300) and their names (inferred) |
| `0x2e57d`–`0x307d2` | about 8.8 KB | D-STAR histories and logs (unknown in detail) |
| `0x307d3` | 300 × `0x22` | GPS memories, group names from `0x32fab` (inferred) |
| `0x3315b` | 1 | memory/layout format byte, 7; anything else forces an All Reset |
| `0x33180`–`0x38e89` | 17,168 bytes | **the five settings blocks** (above); about 6.5 % of the EEPROM, and only the settings part of the Save Setting file |
| `0x38ec0` | 8 × `0x300` | the operating state (VFOs and the like), **wear-levelled** over eight slots; the slot in use is `0x3fc80`. It moves to the next slot only when a 16-bit counter wraps, once every 65,536 saves |
| `0x3a6f0` | 16 | clone-format marker, `IcomCloneFormat3`, written by the All Reset |
| `0x3e000` | 128 | SQ6EMM's v14 only: his transverter and app record |
| `0x3fb40` | 2 | power flags; bit 7 = "was on", so the radio powers itself back on after a watchdog reset (the end of an update) |
| `0x3fb43`–`0x3fb45` | 3 | journals for the bulk writes of the repeater list, call signs and GPS memories (below) |
| `0x3fb46`, `0x3fb50` | 10, 11 | two copies of the clock, each with a byte sum, written at power-off (inferred) |
| `0x3fc80` | 1 | the wear-level slot index, 0–7 |
| `0x3fc81` | 4 | **destination record**: selects the band plan the transmit gate applies (below) |
| `0x3fcc0` | 16 | layout signature, `SX3913 V5.41-E00` in E1.50 (`-J00` in J builds) |
| `0x3fcd0` | 6 | MAC address, used only if `0x3fce0` holds its marker; without it the radio uses `00:90:C7:FF:FF:FF` |
| `0x3fd00` | 206 | **the calibration (alignment) record** (below) |
| `0x3ff80` | 128 | the EEPROM's format marker ("Chip2"); if it is missing the firmware treats the EEPROM as blank and writes the factory default calibration |

`0x39d46`, which the emulator saw written at once when System Language changes, falls inside the
wear-levelled slots (slot 4, inferred). **There are no checksums** on the settings: integrity
rests on the markers above. The reset paths first spoil the signature and write their intent
into it, so a reset interrupted by a power cut is simply done again at the next boot. A bulk
import (repeater list, call signs, GPS memories) sets its journal byte before rewriting the list
and clears it after; a byte still set at boot re-initialises that list to its defaults, so an
interrupted import costs that list, not the radio (05 §7–§9, **confirmed (static)**).

Some of the blocks' contents are recognisable from the RAM side: byte `0x204811ab+0x8a` chooses
the LAN audio source (SSIF0 or SSIF3); `0x2047f032` holds bit 1 the MAIN/SUB audio slot order,
bit 2 the Dualwatch (SUB on/off) flag that gates `07 D1` (see [civ.md](civ.md)) and bit 3 the
selected band; and `0x20481243`–`45` the external keypad's assignments (all inferred from the
code that reads them, the Dualwatch bit also confirmed in the emulator by `regress_suboff`).

**Satellite memories.** The 99 records at logical `0x04275` (stride `0x58`) are each 88 bytes: a
36-byte MAIN/downlink VFO at `+0x00`, a 36-byte SUB/uplink VFO at `+0x24`, and a 16-byte name at
`+0x48`. NOR/REV tracking is not stored per channel. The blank/used bitmap is held separately, in
RAM at `0x20482a40` (13 bytes). Other satellite state is also RAM-side: the operating-flag word
`0x2047f032` (logical `0x33a81`), the tuning-step array `0x2047f1bc` indexed as base + 7·band +
mode-group (logical base `0x33c0b`), and the entry-restore byte `0x20482a4d` (logical `0x3584b`)
that drives the screen restore on leaving satellite (**confirmed (static)**). The dial/scope
coupling selector `0x204106d2` falls outside all five settings blocks, so it is **inferred** to be
RAM-only — not persisted across a power cycle (an inference from its address, not an observed
persistence).

**The destination byte.** The main image carries a table of nine band plans, each giving three
bands' receive and transmit edges: a USA plan (144–148, 430–450 and 1240–1300 MHz), a European
one (144–146, 430–440 MHz), a segmented French one and several more restrictive Region 1
plans. The table is byte-identical in E1.50, J1.50 and SQ6EMM's v14. The byte at `0x3fc81`,
copied to RAM at boot, picks the plan through a per-build map, and the transmit gate reads it
live. The `2.10-E00`/`-J00` region string from the sub CPU is a separate consistency check, not
the selector. In the emulator, with this byte changed in RAM, an E1.50 radio that refused
147.000 and 445.000 MHz keyed on both. Every plan has the same three bands, so no setting of the
byte adds a band; the gaps in receive coverage are the hardware's (inferred). The byte is part of
the radio's identity: this project changed it only in the emulator, and these pages give no
procedure for changing it on a real radio. Transmitting outside the bands your licence allows is
illegal (IC-9700 session test results (forum claims), 22 Nov 2026, claim 21; see
[../common/modding/risks.md](../common/modding/risks.md)).

## Settings layouts and what a version change does

| Releases | Signature | Blocks moved? |
|---|---|---|
| J1.02–1.06, E1.05–1.06 | V2.92 | (first) |
| 1.10–1.13 | V3.62 | two blocks grew by 3 bytes |
| 1.20–1.24 | V3.91 | one block grew |
| 1.30 | V4.62 | all five moved |
| 1.31–1.32 | V4.72 | the last block moved and shrank |
| J1.40–1.44 | V4.92 | four moved up by `0x40`; one grew by a byte |
| 1.50 | V5.41 | none: signature only |

Block addresses per layout are in
[../common/firmware/settings-eeprom.md](../common/firmware/settings-eeprom.md). What follows for
an owner:

- **Up to 1.30, crossing a signature change resets all settings** on the first boot, upgrade
  or downgrade (the check at `0x20068014` sends any mismatch to the All Reset at `0x2006a090`).
  **From 1.31 an upgrade converts** them instead: in the emulator 1.30 → 1.31 and 1.24 → 1.31
  kept frequency, display type, backlight and language, while 1.24 → 1.30 reset them. A
  downgrade across a change still resets, as far as is known (Icom's 1.31 note says going back
  may; not run). Moving within one signature (J1.40 ↔ 1.44) keeps them.
- **Save to SD first**, in the format the *target* release can read. From 1.10, SET > SD Card >
  Save Setting has a "Save Form" item: "Now Ver" or "Old Ver (x.xx – x.xx)"; a file saved in the
  current format cannot be loaded into earlier firmware, and an older-format file omits functions
  added since (Basic Manual, p. 8-22; Save Setting p. 6-2).
- **The firmware converts the older formats in place.** From 1.31 the main image carries a table
  of every older signature (V2.92 to V4.92, with V5.41 added in 1.50), each with a size and up-
  and down-converters. At boot, 1.31 reads the signature at `0x3fcc0`, finds it in the table
  (1.31-E `0x202db3d4`), loads the old image, chains the up-converters to the current layout,
  copies the result into the RAM blocks and writes the new signature; only an unknown signature
  or a failed conversion falls into the All Reset. 1.31 → 1.50 should convert the same way (not
  run). Details in [../common/firmware/settings-eeprom.md](../common/firmware/settings-eeprom.md).
- **E and J builds differ in the signature's suffix**, so a cross-region install (which the
  updater refuses anyway) would also reset settings (inferred).

## What the owner can do

| Action | Where | What it touches |
|---|---|---|
| Save Setting | MENU > SET > SD Card > Save Setting (Basic Manual p. 6-2) | writes a `.icf` file under `IC-9700\Setting\`: settings and memories as hex records of the logical EEPROM, never the calibration, destination or MAC (above; the format is under "The settings file") |
| Load Setting | SET > SD Card > Load Setting (p. 6-3) | ALL, Repeater List only, or chosen options (CI-V address, REF Adjust, …); then a restart. Choosing REF Adjust shows "The new 'REF Adjust' setting will be saved" |
| Clone | SET > Others > Clone (p. 8-23) | clone mode for the CS-9700 programming software; restart to leave |
| Partial Reset | SET > Others > Reset (p. 8-23; p. 10-2) | operating settings only; keeps memories, call signs, messages, DTMF, GPS memories, repeater list, network settings, **REF Adjust**, fixed edges, allowed call signs, presets |
| All Reset | the same menu; or hold PBT + V/M and press POWER; or hold them while connecting DC (p. 10-2; the DC-connect path added in J1.32) | all settings and memories to factory defaults |
| REF Adjust, REF Adjust (FINE) | SET > Function > REF Adjust (p. 8-6) | the user's trim of the reference; "the default … may differ slightly, depending on the transceiver's version" |
| Sync to REF IN | the REF Adjust screen with 10 MHz on [REF IN] (Advanced Manual May 2026, p. 7-4) | a rough calibration against an external 10 MHz. It survives power-off and blocks manual REF adjustment until cancelled, so it is a stored flag |

None of these touches the alignment record, and the firmware agrees (05 §7, **confirmed
(static)**). The All Reset (SET menu, the PBT + V/M power-on combination, or CI-V `1A D0`) writes
every setting's default, clears the memory channels, satellite memories, presets, repeater list,
call-sign and GPS memories, the 16-character text at `0x3314b` and the clock, and writes the
format byte; it **keeps the calibration, the MAC and the destination**. It also sets the user's
REF Adjust and REF Adjust (FINE) from the calibration record's two reference-oscillator trims
(`+0x93`, `+0xcd`), so after an All Reset the user trim starts at the factory value. The Partial
Reset keeps REF Adjust and the network items. There is no key combination for a Partial Reset.
A change of the destination's region class, found at boot, forces an All Reset.

### The settings file (`.icf`)

The storage study decodes the file the radio writes (icom-emu
`machines/ic9700/notes/firmware/11-storage-update.md` §9; the format **confirmed (static)** by
its verifier, then **confirmed (emulator, E1.50)** on 24 Nov 2026 by saving a file in the
emulator and decoding it, icom-emu `machines/ic9700/notes/eeprom-backup.md` at `1cdb4dc`):

- ASCII text with CR LF line ends. The first line is `39130001`: model `3913` and format 1,
  checked on loading.
- `#Comment=`, `#MapRev=` (7 is the current layout; a lower number is an older one, chosen by
  Save Form) and `#EtcData=` (eight hex digits of option bits from the radio, with a 3-bit parity).
- One record per line: a 32-bit offset, the length `0x20` and 32 bytes, all in hex: an image of
  the logical EEPROM from `0x00000` up to `0x39200`, in which the five settings blocks sit at their
  own addresses.
- `#CD=`: an MD5 over every 37-byte record (offset, length and data), seeded with the six bytes
  `33 99 11 33 39 13` (the firmware file's magic and the model code; the IC-705's seed,
  `44 00 77 55 40 75`, is built the same way). The emulator's file reproduced it byte for byte. This is why a plain MD5 of the data does not match
  ([../common/firmware/sd-card.md](../common/firmware/sd-card.md)).

Loading checks the model and format, the parity of `#EtcData` and the MD5, then converts an older
layout up to the current one. It checks **no region (E/J) and no serial number**, so a file moves
between any two IC-9700s. Save Form picks the layout by running the converters downwards
(`icf_save_prepare`, E1.50 `0x2005af9c`).

## Calibration and the adjust mode

**Located (corrects this page).** The alignment is one 206-byte (`0xce`) record at logical
**`0x3fd00`** (05 §11, **confirmed (static)**). At boot `cal_load` (E1.50 `0x2000657c`) reads it
into a shadow (`0x204119f2`) and a 206-byte working copy (`0x20482d23`). In the working copy it
zeroes the 16-bit "MIN" power points at `+0x12`, `+0x1c` and `+0x26`, and copies six bytes into a
second set: `+0x1a`→`+0xb9`, `+0x24`→`+0xbf`, `+0x2e`→`+0xc9`, `+0x34`→`+0xad`, `+0x39`→`+0xb0`
and `+0x3e`→`+0xb5`. So the stored values at the six destinations never reach the running radio.
The EEPROM itself is not changed, and the record carries no checksum (**confirmed (static)**,
detail added 8 Dec 2026). Code that starts the radio without stock having run first, from
the SD card for example, therefore finds no working copy and has to build it from the record
with these same changes; OpenHamShack's replacement does so, and in the emulator its receive
calibration then reads back valid on MAIN and SUB (**confirmed (emulator)**, 25 Dec 2026). `cal_save` (`0x20007558`) writes back
whichever span differs; it is called by the adjust mode's per-item save and by the `1A E6`
window, both reachable only in adjust mode, and by the first-boot path below. A factory default record (`0x202e7f29`), byte-identical in all 31 releases, is
written only when the EEPROM's "Chip2" format marker is missing, which means a blank or replaced
EEPROM. Neither reset touches the record.

What the record holds, by the adjust items that store into it: nine S-meter points (S0, S9 and
S9+60 dB for each band, as 10-bit ADC counts); for each band the power curve at MIN, 1 %, 10 %,
50 % and 100 % and the drive set points behind it, a reduced-power drive, the total TX gain, the
RX total gain with the preamplifier off and on (two sub-bands on 1.2 GHz), the final and driver
idling-current references and their supply-voltage compensation, the current-limit APC
references and the supply fold-back points, the AM carrier ratio, the balance of each PA chain at
100 % (three on VHF, four on UHF and 1.2 GHz), and the two reference-oscillator trims, REF OSC 1
at `+0x93` and REF OSC 2 at `+0xcd`. The ALC, DRIVE, ID-APC and SWR tables, auto-measured by the
adjust mode, sit somewhere in `+0x40`–`+0x8a` and `+0xa8`–`+0xab` and are not fully resolved. Of these,
the DRIVE calibration at `+0x6a`–`+0x8a` is stored **per frequency knot**, each knot holding a
(MIN, 50 %, 100 %) triple, not as one row per power level (**confirmed (static)**, 8 Dec 2026). Loading also overwrites
some of the working copy (see `cal_load` above). The
thermistor items are displayed, not stored: temperature is measured but not calibrated
(inferred).

**How two of these reach the running radio** (**inferred**, traced in the firmware, one source,
not yet confirmed on a radio; 16 Dec 2026):

- **RX total gain and the preamplifier.** The S-meter's three-point interpolation has no
  preamplifier term. Instead, the preamplifier state chooses *which* Total Gain byte (preamp off
  or on, per band) is loaded into the receiver's gain-compensation word in the FPGA, which
  re-references the AGC so that the detector count is already independent of the preamplifier
  before it is interpolated. A firmware that leaves that word unset, or loads the preamp-off byte
  with the preamp on, will read the meter high.
- **REF adjust.** The trims drive an analogue reference-voltage trim through two port-10 DAC
  channels, coarse and fine (the "ref adjust" levels 10–11, IC2851 → REF1V/REF2V → REFV), not a
  synthesiser divider or a tuning-word correction. The user's REF Adjust menu value is a separate
  two-byte settings word (coarse and fine), seeded from the factory REF OSC records at a full
  reset and then edited by the menu. Stock writes the two DAC channels only at the cold-boot settings
  pass, on a user edit (menu or CI-V), on reference sync and in the factory override; not on band
  changes or retuning. A menu edit is applied at once, through the common settings pass, and also
  stored for the next boot. The DAC (IC2851, R2A20169SA, 12 channels of 8 bits) latches each
  channel and holds a static voltage until it is rewritten or DC power is lost, with no refresh.
  Its channels update only on the `DSTB`-strobed select-4 write, while the other port-10 banks
  load their 4094 shift registers on separate strobes (`MSTB`, `PASTB`), so re-initialising those
  banks cannot disturb the reference trim. A replacement that takes over after stock has booted
  therefore inherits the trim; only one that starts the radio from a DC power-up must write it.

The page's earlier reasoning, that the All Reset's write set confined calibration to below
`0x32d40` or the rest of the second chip, rested on an incomplete write set (see
"Disagreements").

What must be stored is clear from Icom's adjust mode, the factory alignment menu (Service Manual
§4, PDF pages 13–21). It is entered with the power off, a shunted ("shorted") 3.5 mm mono plug in
[REMOTE], and [MENU] + [FUNCTION] held while switching on (PDF page 14). Its main menu offers
four groups:

| Menu | Adjustments (each stored with [SET]) |
|---|---|
| FRONT | touch-screen calibration; LED/LCD, volume, key and SD checks (verification only) |
| TX/ID | PA idling current per band (VDL IDL, ID SET, FIDV, DIDV for VHF, UHF and 1.2 GHz); total TX gain and output power at MIN, 1 %, 10 %, 50 % and 100 % per band; TX balance (two to four PA paths per band); AM carrier ratio; ALC; drive gain; ID-APC (VHF); SWR meter at 2:1 per band |
| REF | REF OSC 1 against 10 MHz at −10 dBm on [REF IN]; the screen then moves to "REF OSC 2" |
| RX | total gain with the preamplifier off and on, and AGC, for VHF, UHF and two 1.2 GHz sub-bands (A and B) |

The firmware's table of adjust items (`0x202e7504`) has 117 entries. The values cannot be
rebuilt from anything Icom ships (the default record is a starting point, not this radio's
alignment), so they are what an EEPROM backup is for. Two notes on values outside the record:

- **Touch calibration** is applied by the front MCU (RL78) on the IC-7300, which collects the
  points from the main CPU's screen ([../common/hardware/display.md](../common/hardware/display.md));
  if the IC-9700 does the same, that value is in the RL78's own data flash, not the EEPROMs.
- **REF Adjust** is the user's trim, kept in settings block 2 (`0x33fef`, `0x33ff0`); REF OSC 1
  and 2 in the calibration record are the factory values behind it, and an All Reset copies them
  into it (above).

The same service state is reachable over CI-V: `1A E0` (password `SX-3913 Adjust`) opens it, and
`1A D0` resets settings **without a password**. Inside adjust mode `1A E2` selects an item,
`1A E3` runs it, `1A E5` writes a value into it and `1A E6` reads or writes the record's RAM copy
directly. Do not send any of them to a radio you care about; the safety map is in
[../common/civ/undocumented.md](../common/civ/undocumented.md). The power-on route (the shorted
[REMOTE] plug, read as P3_2 low, with MENU + FUNCTION) and `1A E0` lead to the same state (05,
synthesis notes, from the front-unit study; **confirmed (static)**).

## In the emulator

The two EEPROMs can be file-backed (`-drive if=none,id=eepromN`). Blank EEPROMs mean factory
state, whose language is Japanese; `machines/ic9700/tools/make_seed.py` drives a running radio to
English, powers it off the way a user would, and saves the images as the seed `panel.py` boots
from. A seed made while boot-time reads were broken has blank blocks and no signature and must be
remade. See [emulator.md](emulator.md).

## Disagreements and open points

- **Calibration location (corrected).** This page said "not located" and, from the All Reset's
  write set, placed it below `0x32d40` or in the rest of the second chip. The firmware study
  finds it at `0x3fd00`. The write set this page used (five blocks, `0x3a6f0`, the power flags and
  the signature) came from the cross-version report and was incomplete: the All Reset also clears
  the memories and lists, but it never wrote calibration, so the reasoning from it was unsound
  rather than the conclusion merely early. icom-emu's backup note guessed `0x23000`–`0x33180` for
  calibration and called `0x3fd00` "misc flags"; study 05 superseded both, and the note itself was
  corrected to `0x3fd00` at `1cdb4dc`.
- **How much of the EEPROM Save Setting copies (resolved).** icom-emu's backup note said the
  five settings blocks only, 17,168 bytes or about 6.5 %, excluding the memory channels, with a
  file signature it gave as `ICOM3913S`; the storage study read `icf_save` building records over
  logical `0x00000`–`0x391ff`, about 89 %, and gave `ICOM3913S` as the sub-CPU bootloader magic.
  Settled 24 Nov 2026 in the emulator; the storage study was right. A file saved on stock E1.50
  covers `0x00000`–`0x391ff` contiguously (233,984 bytes, 89.26 %), starts with the text
  `39130001`, and its `#CD` MD5 reproduces byte for byte with the seed above. The 6.5 % was the
  size of the settings-block descriptor table, mistaken for the whole payload (icom-emu
  `machines/ic9700/notes/eeprom-backup.md` at `1cdb4dc`). The note's guess of calibration at
  about `0x23000`–`0x33180` was wrong too: that span is memories, and calibration is the
  206-byte record at `0x3fd00`.
- **Is `1A E6` a calibration read? (resolved)** The backup note listed `1A E6` as present with
  null handlers, a no-op, and so did study 05's command table; study 04 showed the dispatcher
  intercepting it as a window on the calibration record's RAM copy. Settled 24 Nov 2026; study 04
  was right. The table slot's handlers are null, but `civ_dispatch` special-cases `E6` after the
  adjust-mode gate and hands it to a window over `0x20482d23` (length 1–16, `addr + len` ≤
  `0xce`); a write is copied in and `cal_save(1)` stores the 206-byte record at `0x3fd00` (icom-emu
  `eeprom-backup.md` at `4b5377b`, by disassembly of E1.50; the command was not sent in the
  emulator). It needs adjust mode, so "no key-free CI-V read of the calibration" stands.
- **`0x3fc80`.** The emulator's bring-up notes and the backup note call it a destination byte
  (`0x01` in the English seed). Study 05 shows it is the wear-level slot index; the destination is
  the 4-byte record from `0x3fc81`.
- **Icom's 1.31 "no settings reset"** against a signature change at 1.31: **resolved** in Icom's
  favour. 1.31 converts the older layouts at boot, confirmed in the emulator (above); see
  [../common/firmware/settings-eeprom.md](../common/firmware/settings-eeprom.md), "Disagreements".
- **The `.icf` file format (resolved statically).** The community describes CS-9700 and SD
  `.icf` files as Icom's cloning format of hex records. The storage study decodes the writer and
  the reader (above), and the clone-format marker `IcomCloneFormat3` at `0x3a6f0` fits the name.
  The settings file carries no alignment value. Not yet checked on a file the emulator has written.
- **What `0x3a6f0` and `0x39d46` hold (resolved).** The clone-format marker, and (inferred) a byte
  in wear slot 4.
- **The destination byte in a stored image.** It was changed in RAM for the test; an EEPROM
  image with it changed at `0x3fc81` was prepared but not booted, so that the boot path copies it
  unchanged is inferred.
- **Adjust mode entry and `1A E0` (resolved).** The same state, by the study's reading of the
  power-on check (above).
- **REF OSC "stored apart".** This page inferred, from the Partial Reset keeping REF Adjust, that
  the factory REF OSC is stored apart from the operating settings. True, but the link is closer
  than that implied: the All Reset rebuilds the user's REF Adjust from REF OSC 1 and 2.
- **RL78 data flash**: whether the front MCU stores the touch calibration (or anything else) on
  the IC-9700 is not known.

## Evidence

| Claim | Source | Confidence |
|---|---|---|
| EEPROM interleave in 64-byte blocks, bit 6 chooses the chip; formula | icom-emu `machines/ic9700/notes/bring-up.md` (EEPROM address mapping, before gate 23; from the main CPU's routine at `0x2004fc38`) | confirmed (static, used by the emulator's images) |
| Parts IC191/IC192 GT24C1024 | IC-9700 Service Manual S-15513XZ-C1 (March 2019), parts list (PDF page 22) | confirmed |
| RIIC0 `0x50`–`0x53`, linear map, bit-banged boot reads | icom-emu `machines/ic9700/notes/bring-up.md` gates 20, 22; IC-9700 session handover, 22 Nov 2026, §1 | confirmed (gdb + dumps) |
| Five blocks, RAM and EEPROM addresses, lazy writer | `bring-up.md` gate 22 | confirmed (emulator) |
| `0x39d46`, `0x3fb40`, `0x3fcc0` | `bring-up.md` gates 21–22 | confirmed (emulator) |
| Destination byte at `0x3fc81` selects one of nine band plans (table identical in E1.50, J1.50, v14); TX at 147.000 and 445.000 MHz with it changed; three bands per plan | IC-9700 session test results (forum claims), 22 Nov 2026, claim 21; mikrofale.cafe thread 1296, #29 | confirmed (static, emulator with the RAM copy changed); stored-byte boot and hardware receive limits inferred |
| Signatures per release; mismatch → All Reset (unconverted); All Reset write set incl. `0x3a6f0` | `machines/ic9700/notes/firmware-versions-diff.md` §4 | confirmed (table scan of 31 mains); behaviour inferred from E1.50 |
| Older signatures listed from 1.31 | `firmware-versions-diff.md` §4 | confirmed (presence) |
| 1.31 converts at boot; 1.30 → 1.31 and 1.24 → 1.31 keep settings, 1.24 → 1.30 resets; converter table and routine | IC-9700 session test results, 22 Nov 2026, follow-up on 1.30 → 1.31 settings | confirmed (emulator, breakpoints) |
| Downgrade across a signature resets | Icom's 1.31 note, via [../common/firmware/settings-eeprom.md](../common/firmware/settings-eeprom.md) | inferred (not run) |
| RAM bytes read as settings (LAN audio source, slot order, keypad) | `machines/ic9700/notes/audio-path.md` §2; `machines/ic9700/notes/front-panel.md` (Keys) | inferred |
| Save Setting, Load Setting options, REF Adjust message | Icom, *IC-9700 Basic Manual* A7508H-1EX-7 (January 2026), pp. 6-2, 6-3 | confirmed |
| Save Form, Old Ver | Basic Manual A7508H-1EX-7, p. 8-22 | confirmed |
| Clone, Partial Reset keeps list, All Reset | Basic Manual A7508H-1EX-7, p. 8-23, p. 10-2 | confirmed |
| REF Adjust and FINE; default varies by version | Basic Manual A7508H-1EX-7, p. 8-6 | confirmed |
| Sync to REF IN persists, locks manual adjustment | Icom, *IC-9700 Advanced Manual* A7508-2EX-3 (May 2026), p. 7-4 | confirmed |
| DC-connect All Reset added in 1.32 | `firmware-versions-diff.md` §3 (Icom's J1.32 note) | confirmed (release note) |
| Adjust-mode entry, menus, items | SM §4-1 to §4-5 (PDF pages 13–21) | confirmed |
| Adjust mode = `1A E0` state; the power-on route reads P3_2 | icom-emu `machines/ic9700/notes/firmware/05-settings-eeprom-cal.md` (synthesis notes), from `12-front-usb-io.md` §6 | confirmed (static) |
| `1A E0` password, `1A D0` unprotected | [../common/civ/undocumented.md](../common/civ/undocumented.md) | confirmed (static) / SQ6EMM |
| Calibration not found | `firmware-versions-diff.md` §4 | superseded |
| Calibration record at `0x3fd00`, 206 bytes; load, save, default table identical in 31 releases, written only without the Chip2 marker; field layout; 117 adjust items | `05-settings-eeprom-cal.md` §7.2, §11, §14 and verifier (commit `97d124a`) | confirmed (static); unresolved offsets unknown |
| Whole logical map; wear-levelled record; markers, no checksums; journals; MAC and its marker | `05-settings-eeprom-cal.md` §1, §4, §7–§9 | confirmed (static) as tagged there |
| Blocking writes per 64-byte piece | the same, §2 (verifier) | confirmed (static) |
| All Reset clears memories and lists, keeps calibration, MAC, destination; seeds REF Adjust from the record; Partial Reset keeps REF Adjust; region-class change forces All Reset | the same, §7, §9 | confirmed (static) |
| No stock route copies calibration; `1A D5`/`D6` the only key-free reads | icom-emu `machines/ic9700/notes/eeprom-backup.md` (commits `c261fab`, `beefd06`, `ac48470`) | confirmed (static + emulator for the reads) |
| Save Setting covers `0x00000`–`0x391ff` (233,984 bytes, 89.26 %), all memories and the five settings blocks; header `39130001`; `#CD` reproduced; calibration, destination, signature and MAC outside; Load model-checked, no serial or region lock | icom-emu `machines/ic9700/notes/eeprom-backup.md` (commit `1cdb4dc`) | confirmed (emulator, E1.50) |
| `.icf` format, MD5 seed, load checks, no E/J or serial check; Save Form by down-converters | `firmware/11-storage-update.md` §9 and verifier item 15; `05-settings-eeprom-cal.md` §8 | confirmed (static) |
| A replacement started without stock must build the working copy from the record; done, receive calibration valid on MAIN and SUB | OpenHamShack's replacement firmware in the emulator, 25 Dec 2026 | confirmed (emulator) |
| `1A E6` window on the calibration's RAM copy; a write saved to `0x3fd00` | `firmware/04-civ.md` §8 and verifier item 15; `eeprom-backup.md` (commit `4b5377b`) | confirmed (static, E1.50) |
| EEBACKUP: full EEPROM and boot flash on v14, read-only, verified byte for byte in the emulator | icom-emu `machines/ic9700/apps/eebackup/README.md` (commits `beefd06`, `c152025`) | confirmed (emulator only) |
| Emulator seed procedure | `machines/ic9700/tools/make_seed.py` (docstring); `bring-up.md` gate 20 | confirmed |

Credits: the EEPROM map, the lazy writer, the layout history, the calibration record, the backup
study and EEBACKUP are the 9700 Emulator session's (icom-emu, MIT). The service-block numbering is SQ6EMM's (MIT). Icom's procedures are summarised
from its manuals and service manual, not copied.
