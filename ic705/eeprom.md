# IC-705 EEPROM: settings, calibration, layouts and service mode

The IC-705 keeps everything that survives a power cycle, apart from the firmware itself, in two
Giantec GT24C1024 I²C EEPROMs (IC705 and IC706, 128 KiB each). The firmware treats them as one
256 KiB logical space. Near the top of that space sit the calibration (the S-meter record is
confirmed here; Open705 has located the rest), the touch calibration, a 128-byte "formatted" mark
made of two version records, and a 16-byte **settings signature**; just below them is the
operating state, in eight wear-levelled slots; below that are five settings blocks; the bulk of
the space below those holds the memory channels, the call channels, the DV receive history and
the repeater list. When the signature does not match what the running firmware expects, it
either converts the old layout (from 1.26 on) or resets everything. That rule explains Icom's
warnings about settings lost on update and on downgrade.

Parts, bus and addressing for all four radios are in
[../common/hardware/flash-eeprom.md](../common/hardware/flash-eeprom.md); the family's settings
design is summarised there and in [../common/modding/risks.md](../common/modding/risks.md). This
page is the IC-705's layout as far as it is known. Addresses are E1.40 unless stated.

## Two address conventions

The firmware addresses the EEPROMs **logically**: bit 6 of the logical address picks the chip and
the remaining bits shift down by one, so consecutive 64-byte pages alternate between IC705 and
IC706. The I²C device address is `0x50 | chip << 1 | A16` (`0x50`–`0x53`).

```
chip    = (logical >> 6) & 1
in_chip = ((logical >> 7) << 6) | (logical & 0x3f)
```

BI1BIF's notes give addresses in a different form: the two chips **concatenated** (IC705 at
`0x00000`–`0x1ffff`, IC706 at `0x20000`–`0x3ffff`). The two agree: logical `0x3ff80` is IC705 at
`0x1ffc0`, and logical `0x3fcc0` is IC706 at `0x1fe40`, concatenated `0x3fe40`. Both of those
appear in BI1BIF's list of locations read at start-up. Anyone reading a dump taken with a
programmer sees chip addresses, not logical ones, and has to interleave the two chips' pages to
reconstruct the firmware's view.

## What is where

| Logical address | Size | Content | Confidence |
|---|---|---|---|
| `0x00000`–`0x355bf` | about 213 KB | memory channels, repeater list and the other lists the Save Setting file carries (restoring a settings file writes this range) | inferred (from BI1BIF's restore trace) |
| `83·slot` | 83 B each | memory channel records, up to 500 in 100 groups: flags, two 33-byte VFO halves, a 16-byte name at `+0x43` | confirmed (static) |
| `0xa21c + 83·n` | 83 B each | call channels | confirmed (static) |
| `0x309f5` | 50 × 48 B | DV receive history, saved after a header is accepted | confirmed (static) |
| `0x355c0`– | five blocks | the settings: {RAM copy, shadow, EEPROM address, size} per block, from a table in the image (below) | confirmed |
| `0x3c800 + 0x180·slot` | 8 × `0x16b` B | operating state, wear-levelled: a LE16 counter moves it to the next slot on wrap; no checksum | confirmed (static) |
| `0x3fc80` | 1 B (0–7) | the operating-state slot selector; Open705 reads the same address as 5 bytes of factory data (see "Disagreements") | confirmed (static); disputed |
| `0x3fcc0` | 16 B | settings signature, `SX4075 V4.51-E00` in E1.40 (`-J00` on J) | confirmed |
| `0x3fd00` | 404 B | S-meter calibration at its start; Open705 reads the whole record, behind a `V0.00-000` tag at `0x3fce0`, as the factory adjustment block (below) | confirmed (S-meter); Open705's claim for the rest |
| `0x3ff30` | — | touch calibration, with its marker at `0x3ff40` | confirmed (static) |
| `0x3ff50` | 30 B | model name and serial number in ASCII, behind a tag at `0x3ff70` | Open705's claim; not independently checked |
| `0x3ff80` | 64 B (IC705) | version record `SX4075 V1.91-000Chip2`, space-padded | confirmed (static) |
| `0x3ffc0` | 64 B (IC706) | version record `SX4075 V1.91-000Chip1` | confirmed (static) |
| `0x3fd18`–`0x3fe8f` | within the 404 B | the rest of the factory adjustment, per band group (HF, 50, 70, VHF, UHF): Po table `0x3fd18`, drive `0x3fd5e`, ALC `0x3fd87`, SWR `0x3fda5`, drive correction `0x3fdcd`, receive gain `0x3fe0c`, factory REF OSC `0x3fe18`, PA bias `0x3fe24`, full-power drive/FORL `0x3fe3e`, VHF/UHF tuned band-pass `0x3fe7a`/`0x3fe84`; the full field map is in [Calibration](#calibration) | confirmed (static + emulator), the 705 Emulator session's reading of 705E140, 27 Dec 2026 |
| `0x39330` (user), `0x3fe18` (factory seed) | 2 B each | the reference trim (`REFV`, REF Adjust): the user value (0–511) in the settings region, seeded on reset from the factory REF OSC word in the adjustment block; the output path is on [hardware-reference.md](hardware-reference.md#clocks) | confirmed (static + emulator), the 705 Emulator session's reading of 705E140, 27 Dec 2026 |

**The version records.** Read together, the two records are a 128-byte "formatted" mark, which
E1.40 compares with a copy in the image at start-up (`0x20077ce0`). Open705 reports that if it
does not match, stock **formats the EEPROM** (`0x2007b3b4`): it rewrites the settings signature
and overwrites the tags in front of the factory adjustment, the touch calibration and the model
and serial record with `FF`, after which the calibration behind them is no longer used. So a
blank or foreign EEPROM image costs a radio its calibration (Open705's claim; not independently
checked; [firmware-implementation.md](firmware-implementation.md#7-settings-memory-eeprom-sd-and-update)).
On J1.40 the firmware checks both chips' records after the audio is
initialised. If the last byte of IC706's differs, it takes a branch that writes to the EEPROM;
BI1BIF stopped the replay before the first write, so what it rewrites is not known. With blank
EEPROMs the emulator takes the first-power-up path on every boot, writing the firmware's
defaults (the default S-meter record among them) and showing the battery and "RF Power (HF) 50%"
start-up screens, as a new radio does.

**A 30-byte boot record.** J1.40's board initialisation (`0x2007ba7c` in J1.40) reads a marker
from the EEPROM; if the marker matches, it reads a 30-byte record into the start-up area, and if
the EEPROM is erased it uses a 30-byte default built into the image. What the record holds is
not known, and it is not known to be calibration. An official update file cannot restore it.
Open705 reads the 30 bytes at `0x3ff50` as the model name and serial number; whether that is this
record is **unknown** (gap E2).

## Settings layouts across releases

The settings table holds five blocks. Their EEPROM addresses and sizes changed four times in 24
releases, and the signature six times:

| Releases | Signature | Blocks (logical address : size) | Converts older layouts at boot |
|---|---|---|---|
| J1.08–1.12, E1.10–1.12 | V1.94 | `35180:2190` `37340:90a` `37c80:1098` `38d40:165` `38ec0:1d34` | no |
| 1.20–1.24 | V3.39 | `35580:2190` `37740:90b` `38080:1098` `39140:165` `392c0:1d34` | no |
| 1.26–1.27 | V4.01 | `35580:2190` `37740:90b` `392c0:1098` `3a780:14c` `3ab80:1c7f` | V1.94, V3.39 |
| 1.30–1.31 | V4.21 | `355c0:2190` `37780:90b` `392c0:1099` `3a780:14c` `3ab80:1c7f` | and V4.01 |
| 1.32 | V4.41 | as 1.30 | and V4.21 |
| 1.40 | V4.51 | as 1.30 | and V4.41 |

At boot (traced in E1.40):

1. From 1.26, a converter (`0x20068d68`) reads the stored signature and looks it up in a table of
   older layouts (`0x202e2130`), each with its own converter functions, and converts a match.
2. The signature is then compared with the image's own (`0x20077d30`), allowing the
   partial-reset markers.
3. Any remaining mismatch goes to **All Reset** (`0x2007a1b0`).

Before 1.26 there was no converter, so every layout change wiped the settings. That is why Icom's
1.20 notes warn of a reset and its 1.26 notes say settings are no longer reset. The same table
probably serves "Load Setting" of older files (**inferred**).

### Updates and downgrades

| Move | Settings | Why |
|---|---|---|
| Up, within one signature (for example 1.20 → 1.24) | kept | nothing to do |
| Up, to 1.26 or later from any earlier layout | converted | the converter knows every older signature |
| Up, across a layout change before 1.26 (for example 1.12 → 1.20) | **all reset** | no converter |
| Down, within one signature (1.24 → 1.20, 1.27 → 1.26, 1.31 → 1.30, within ≤ 1.12) | kept | same signature |
| Down, to an older signature | **most likely all reset** | the older image does not know the newer signature (**inferred** from the code path) |
| Down, below 1.26, on #31 (J) from 31001001, #32, #33, #36, #37 | **audio fails** (Icom) | the later codec needs the 1.26+ DSP program (inferred; see [firmware.md](firmware.md)) |

The S-meter record's address (`0x3fd00`) is the same literal in all 24 releases, and calibration
lies outside the five settings blocks, so neither a conversion nor a reset of the settings is
expected to touch it (**inferred**; the reset routine has not been read for this).

## Calibration

| Item | What is known | Confidence |
|---|---|---|
| S-meter | 404 bytes at `0x3fd00`, read at boot by `0x200068f8`; three u16 points per band (HF, 50, 144, 430 MHz) mapped onto S0, S9 and S9+60 (0/8191/16383). Default record (written on first power-up): HF 61/252/558, 50 MHz 57/249/552, 144 MHz 117/213/519, 430 MHz 111/195/500. With all points zero the interpolation returns S9 for any signal | confirmed (emulator) |
| Reference oscillator ("REF Adjust") | a user setting (SET > Function > REF Adjust) that trims the TCXO; kept by Partial Reset; offered as a separate option by Load Setting, which then says "The new REF Adjust setting will be saved" | confirmed (manuals) |
| ALC | two-point calibration per band, applied to the sub CPU's ALC reading; two words per band group at `0x3fd87` (meter = (ALCL − A) · 8191 / (B − A)) | confirmed (static + emulator) |
| Power meter | a non-square-law curve from FORL to Po % (100/200/250/300/400/442 read 7/20/30/46/75/88 %); the Po table is at `0x3fd18` | confirmed (static + emulator) |
| SWR | four words per band group at `0x3fda5`: forward and reflected on 50 Ω and on a 2:1 load, from which stock computes the reflection coefficient | storage confirmed (static); the per-band values Open705's reading |
| Touch | a user calibration (touch a series of dots: IC-705 Advanced Manual A7560-7EX, p. 16-3), stored at `0x3ff30` with its marker at `0x3ff40`; with none stored the firmware falls back to built-in constants | confirmed (fallback; storage static); number of points unknown |
| Factory TX calibration per band, 4 m included | SQ6EMM reports complete power, ALC, SWR, APC and final-stage references for every band including 70 MHz; Open705's layout has a 70 MHz group among its five (drive values for DAC 1 channel 0 at `0x3fd5e`, PA bias at `0x3fe24`) | SQ6EMM's reading; Open705's claim |

The bring-up note gives the service manual's S-meter alignment levels as −97, −73 and −13 dBm.
The adjustment procedures are not in the May 2021 addendum held here, so that figure has not been
checked against Icom's text.

### The factory-adjustment block, field by field

One firmware read loads the whole block: at boot `0x200068f8` reads the 404 bytes (`0x194`) at
EEPROM `0x3fd00` into a shadow at RAM `0x20382190` and copies them to a working base at
`0x203ebd97`, so a field at block offset *o* lives at `0x3fd00 + o` in the EEPROM and at the
working base + *o* in RAM. Values are u16 little-endian, and the per-band tables run in the order
**HF, 50, 70, VHF, UHF** (four-band tables, such as the S-meter, drop the 70 MHz group). Each
field has a consumer and a service-adjust command in the firmware's adjustment table. The service
save goes through `0x20007d24`; the production CI-V adjustment handler (near `0x2001b4b0`) allows
a bounded raw read and write of the block, and no ordinary SET-menu write touches the RF
calibration (the 705 Emulator session's reading of 705E140, 27 Dec 2026; **confirmed (static +
emulator)**):

| Offset | Size | Field |
|---|---|---|
| `0x3fd00` | 24 B | S-meter (4 bands × S0/S9/S9+60) |
| `0x3fd18` | 70 B | power meter (Po): 5 × 7 FORL points |
| `0x3fd5e` | 40 B | drive (5 × 8) |
| `0x3fd86` | 1 B | drive multiplier |
| `0x3fd87` | 20 B | ALC (5 × low/high) |
| `0x3fd9b` | 10 B | ALC mid reference |
| `0x3fda5` | 40 B | SWR |
| `0x3fdcd` | 63 B | drive correction (21 × 3) |
| `0x3fe0c` | 12 B | receive total gain (4 × 3) |
| `0x3fe18` | 2 B | factory REF OSC |
| `0x3fe1a` | 5 B | FINAL ID reference |
| `0x3fe1f` | 5 B | DRIVER ID reference |
| `0x3fe24` | 5 B | FINAL IDV (PA bias) |
| `0x3fe29` | 5 B | DRIVER IDV (PA bias) |
| `0x3fe2e` | 5 B | ID APC |
| `0x3fe33` | 2 B | VD APC |
| `0x3fe35` | 5 B | AM ratio |
| `0x3fe3a` | 4 B | IDL/VDL capture |
| `0x3fe3e` | 20 B | full-power drive |
| `0x3fe52` | 40 B | full-power FORL |
| `0x3fe7a` | 10 B | VHF tuned band-pass |
| `0x3fe84` | 6 B | UHF band-pass |
| `0x3fe8a` | 3 B | IF trap |
| `0x3fe8d` | — | battery VD APC |
| `0x3fe8f` | — | battery ID APC |

This independently confirms Open705's storage of the S-meter, power, drive, ALC, SWR,
receive-gain and PA-bias records in this block, and **corrects one point**: Open705's "tracking
filters at `0x3fe7e`" is wrong — the record starts at `0x3fe7a` and holds the VHF tuned
band-pass, of which `0x3fe7e` is only the third VHF point. Above the mapped fields,
`0x3fe94`–`0x3ff2f` has no reader; `0x3ff30` is the 16-byte touch calibration (validity signature
at `0x3ff40`); `0x3ff50` is the 30-byte factory identity (marker at `0x3ff70`; bytes 9–14 are
probably the serial number, **inferred**); and `0x3ff80` holds two EEPROM identity strings.

## Save Setting, Load Setting and what they cover

- **Save Setting** (SET > SD Card > Save Setting) writes `\IC-705\Setting\Set<date>_NN.icf`,
  about 590 KB (589,697 bytes in the emulator), the format the CS-705 programming software reads.
  The firmware update offers to make one before it starts (AM p. 17-3).
- **Load Setting** offers ALL or Select, with options such as CI-V Address and REF Adjust; the
  Set-mode settings and memory channels are always loaded (AM p. 4-1).
- BI1BIF parsed a published Icom J settings file (248,256 bytes of setting data) and ran J1.40's
  restore routine against it: it writes the main settings over logical `0`–`0x355c0` and several
  higher ranges, in 64-byte pages, skips pages that already match, and **does not touch** the
  version records or the other start-up locations. It is a settings and memories backup; there is
  no evidence that it holds the board's calibration.

So the only complete backup of an IC-705's EEPROM is a read of both chips with a programmer; see
[backup-and-recovery.md](backup-and-recovery.md).

## Resets

| Reset | How | What it clears | Source |
|---|---|---|---|
| Partial Reset | SET > Others > Reset > Partial Reset | operating settings (VFO, menus); keeps memories, keyer and RTTY memories, call signs, GPS memories, repeater list, WLAN settings, **REF Adjust**, band edges, Bluetooth pairing, opening picture, presets | BM pp. 8-27, 10-2 |
| All Reset | SET > Others > Reset > All Reset (two confirmations) | everything, including memories and the repeater list | BM p. 10-2; AM p. 14-23 |
| All Reset without the menu | hold **RIT/ΔTX** and **XFC** and push POWER | as All Reset | BM p. 10-2 |
| All Reset on DC connect | hold RIT and XFC while connecting DC (from 1.27) | as All Reset | Icom's 1.27 notes; boot key check `0x2007b0bc` grew by 16 bytes |
| CI-V `1A D0` | over any CI-V port, **no password** | factory reset of the settings | SQ6EMM (blind probing wiped his radio); [../common/civ/undocumented.md](../common/civ/undocumented.md) |

Whether All Reset touches the calibration has not been traced; Icom's wording ("returns all
settings to their factory defaults") and the S-meter record's position outside the settings
blocks suggest not (**inferred**).

## Service and adjustment mode

No key combination is known to open the IC-705's adjustment mode. It is reached over CI-V:

| Command | Password | Effect | Evidence |
|---|---|---|---|
| `1A E0` | `SX-4075 Adjust` | enters the on-screen alignment menu | **confirmed by SQ6EMM on a real IC-705** |
| `1A D2` | `SX-4075 DV Check` | DV check mode | SQ6EMM; table lengths match |
| `1A D7` | `EX-4255 Adjust` | a second adjustment (from 1.20); what EX-4255 is, is unknown | strings and table lengths |
| `1A E1`–`E6` | (in alignment mode) | alignment reads and writes, `E1` a reset | SQ6EMM's reading |
| `1A D5`, `1A D6`, `1A D8`, `1A E4` | none | region code, a calibration reading, a status byte | SQ6EMM's reading |

The firmware also holds the label `AH-705 Adjust`, the tuner's alignment item, as a menu entry.
The table lengths, flags and the release each code arrived in are in
[civ-commands.md](civ-commands.md); meanings, risks and the other radios in
[../common/civ/undocumented.md](../common/civ/undocumented.md). **Do not send any of these to a
radio you care about**: several need no password, and alignment writes change calibration that
no file backs up.

## The QSO recorder and the red dot

The red disc that appears left of the SD icon after the first transmit is the **QSO recorder's**
indicator, not an SD error. The recorder's **PTT Auto REC** setting is at `0x203eb0f2` (0 off,
1 on), and it is on with a blank EEPROM, so on an unconfigured radio the first PTT starts a
recording that continues after the key is released. The indicator flag at `0x20380638` is
0 hidden, 1 the red disc, 2 pause. What it writes is a valid WAV under `IC-705/Voice/` on the
card, not an error. To stop a radio recording on every PTT, set Recorder Set > PTT Auto REC to
OFF. (An independent static analysis, 24 Nov 2026, confirmed in the emulator; icom-emu. This resolves open-question X2.)

## Disagreements and open points

- **The calibration map (updated 27 Dec 2026).** Earlier versions of this page said only the
  S-meter record was located, and then carried Open705's wider map as its unchecked claim. The
  705 Emulator session has since traced the single boot read (`0x200068f8`) and mapped the whole
  404-byte block field by field (the table under [Calibration](#calibration); **confirmed (static
  + emulator)**). That independently confirms Open705's storage of the S-meter, power, drive, ALC,
  SWR, receive-gain and PA-bias records, and **corrects** Open705's "tracking filters at
  `0x3fe7e`": the record there starts at `0x3fe7a` and holds the VHF tuned band-pass, with
  `0x3fe7e` only its third VHF point. The reference trim is now located too — the user value at
  `0x39330`, seeded from the factory REF OSC word at `0x3fe18` (output path on
  [hardware-reference.md](hardware-reference.md#clocks)).
- **`0x3fc80`: selector or factory data.** The static reading has the operating-state slot
  selector (0–7) here; Open705 reads 5 bytes of factory data at the same address, behind a tag at
  `0x3fc70`. Neither source settles the other, so what `0x3fc80` holds is **unknown**; see
  [firmware-implementation.md](firmware-implementation.md#7-settings-memory-eeprom-sd-and-update),
  which records both.
- **What the 30-byte boot record and the version-mismatch write do** (J1.40) is not known.
- **The region.** `1A D5` does not read pins. Its handler (`0x200263d8`) returns six nibbles,
  bit-reversed, from three bytes at `0x203804c2`, which are written only by memory copies and by a
  routine that copies them to and from the settings structure (`+0x27c`–`+0x27e`), that is, from
  the EEPROM-backed settings. With blank EEPROMs the emulator reads `00 00 00`. So the firmware
  takes the destination from stored settings; whether the factory sets those bytes from a diode
  matrix, and whether J radios limit 2 m and 70 cm in hardware, cannot be seen from the firmware
  (IC-705 session test results, 22 Nov 2026, claims 9 and 14; claim 9 partly confirmed).
- **Settings in the J and E builds.** The signatures carry `-E00`/`-J00`. Whether a settings file
  or an EEPROM moves between regions has not been tried.
- **Which record is in which chip (corrected 23 Nov 2026).** This page used to put
  `SX4075 V1.91-000Chip1` at `0x3ff80` (IC705) and `Chip2` at `0x3ffc0` (IC706). The check at
  `0x20077ce0` (E1.40) reads 128 bytes from logical `0x3ff80` and compares them with `Chip2`
  followed by `Chip1`, so `Chip2` is at `0x3ff80` and `Chip1` at `0x3ffc0`. With the mapping
  above (bit 6 clear selects the first chip) that puts the `Chip2` record in IC705, the
  reverse of what the names suggest. Which physical part answers as the first chip rests on
  BI1BIF's concatenated numbering and has not been checked against the address straps.
- **The "V1.91" version records** have not changed in any release seen. Open705 reads the pair
  as a "formatted" mark rather than a version (above); what, if anything, "V1.91" versions is
  **unknown**.

## Evidence

| Claim | Source | Confidence |
|---|---|---|
| Parts, RIIC0 and bit-banged pins, device addressing | IC-705 Service Manual Addendum S-15707XZ-C1, PDF page 45; icom-emu `machines/ic705/notes/bring-up.md` ("S-meter calibration and the bit-banged EEPROM bus") | confirmed |
| Logical addressing formula | `bring-up.md` (`0x2005c32c`, `0x2005d660`) | confirmed |
| BI1BIF's concatenated addresses and start-up reads | BI1BIF `docs/SAFETY_AND_RECOVERY.md` (settings-backup section) | confirmed by BI1BIF; equivalence by arithmetic here |
| Signature at `0x3fcc0`, block tables, signatures per release, converter, All Reset path | icom-emu `machines/ic705/notes/firmware-versions-diff.md` §4 | confirmed (static, all 24) |
| S-meter record, default points, permanent-S9 failure | `bring-up.md` | confirmed (emulator) |
| Version records `SX4075 V1.91-000Chip2` at `0x3ff80` and `Chip1` at `0x3ffc0` | `bring-up.md` (`0x20077ce0`); the routine there, read in E1.40: one 128-byte read from logical `0x3ff80` compared with the two strings, `Chip2` first | confirmed (static) |
| Version-record check and write branch; 30-byte boot record | BI1BIF `docs/SAFETY_AND_RECOVERY.md` ("启动时实际使用的板上数据" and following) | confirmed by BI1BIF (J1.40 replay) |
| Restore range and skipped records | the same ("原厂设置备份能还原什么") | confirmed by BI1BIF |
| Memories below `0x355c0` | inferred from the restore range and the first settings block | inferred |
| Memory and call-channel records, DV RX history, operating-state slots and selector, touch calibration | [firmware-implementation.md](firmware-implementation.md#7-settings-memory-eeprom-sd-and-update) (705E140) | confirmed (static) |
| Factory adjustment block and its records; formatted mark and the format on mismatch; model and serial at `0x3ff50`; `0x3fc80` as factory data | Open705 (MIT), va3bpf, `docs/ic705/BOARD.md` "Settings EEPROM" and `docs/ic705/DSP.md` "Transmit meters", commit 4fc97be, via [firmware-implementation.md](firmware-implementation.md) | Open705's claim (read on its radio); not independently checked |
| Save Setting file and size | icom-emu `machines/ic705/notes/sdcard.md` | confirmed (emulator) |
| Load Setting options, REF Adjust message | IC-705 Advanced Manual A7560-7EX, p. 4-1; Icom E1.40 release page (4422) | confirmed |
| REF Adjust setting | IC-705 Basic Manual A7560D-1EX-6, p. 8-7 | confirmed |
| Partial and All Reset, the key combination | Basic Manual pp. 8-27, 10-2 | confirmed |
| 1.27 DC-connect All Reset | Icom 1.27 release notes; `firmware-versions-diff.md` §3, §7 | confirmed (notes, diff) |
| ALC, power-meter curve, touch fallback | `bring-up.md` ("Meters", "Touch") | confirmed (emulator) |
| Service codes and passwords | SQ6EMM `UNDOCUMENTED_CIV.md` (`a91231f`); [civ-commands.md](civ-commands.md) | as there |
| Factory calibration for every band including 4 m | SQ6EMM `FREQUENCY_RANGES.md` | SQ6EMM's reading |
| `1A D5` returns settings bytes, not a pin read | IC-705 session test results, 22 Nov 2026, claim 9 | confirmed (static and an emulator watchpoint) |
| The red dot is the QSO recorder (PTT Auto REC `0x203eb0f2`; indicator flag `0x20380638`), writing a valid WAV (X2) | an independent static analysis, 24 Nov 2026 (icom-emu) | confirmed (emulator) |

## Credits

The EEPROM bus, addressing and S-meter record were found by the 705 Emulator session (icom-emu,
MIT), whose 24-release comparison gives the layouts. BI1BIF (no licence; facts used with credit)
traced the J1.40 start-up reads and the settings restore. The service codes and passwords were
first published by SQ6EMM (MIT), who confirmed `1A E0` on his own radio. The calibration layout,
the formatted mark and the model and serial record are Open705's (va3bpf, MIT).
