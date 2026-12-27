# Settings, EEPROM layout and calibration

Every radio in the family keeps two kinds of non-volatile state in I²C EEPROM: the user's
settings (menus, memories, VFO state, band edges) and the factory alignment (meter curves,
power and reference-oscillator trims). A firmware file carries neither, so an update has to live
with whatever the EEPROM already holds. Icom solve this the same way on all four radios. The
EEPROM carries a 16-byte **layout signature**, a text string in Icom's `SX<model> V<x.yy>-<rrr>`
form, and the firmware compares it at boot with its own. A match means "load the blocks as they
are". Anything else means either a conversion (only in newer firmware, which knows the older
layouts) or an **All Reset** to that firmware's defaults. That one mechanism explains every
settings behaviour Icom describe in their release notes: settings kept within a layout, kept on
an upgrade once the firmware has learnt to convert, and lost on a downgrade across a layout
change, because older firmware cannot know a newer layout. Calibration sits outside the settings
blocks, at fixed addresses near the top of the EEPROM, which is why an All Reset does not undo
the factory alignment. The parts themselves, their sizes and buses are in
[../hardware/flash-eeprom.md](../hardware/flash-eeprom.md) and are not repeated here.

See also: [../hardware/flash-eeprom.md](../hardware/flash-eeprom.md) (parts, buses, backup
advice), [update-mechanism.md](update-mechanism.md) (the settings-backup prompt during an
update), [sd-card.md](sd-card.md) (folders and file names), [version-history.md](version-history.md)
(every release), [rtos-and-tasks.md](rtos-and-tasks.md) (the tasks that write the EEPROM),
[ui-and-graphics.md](ui-and-graphics.md) (menu structure),
[../civ/undocumented.md](../civ/undocumented.md) (the service commands that reach the alignment
menus).

## The family at a glance

| | IC-7300 | IC-9700 | IC-705 | IC-7610 |
|---|---|---|---|---|
| EEPROM | 16 KiB, one chip | 256 KiB, two chips, addressed linearly | 256 KiB, two chips | 16 KiB on the main unit, plus small parts on other units |
| Model code in signatures | `SX3765` | `SX3913` | `SX4075` | `SX3864` |
| Settings signature at | `0x3e80` | `0x3fcc0` | `0x3fcc0` | `0x3e00` or `0x3fc0` (which of the two is which is not settled) |
| Region in the signature | no (`-000`) | yes (`-E00`, `-J00`) | yes (`-E00`, `-J00`) | no (`-000`) |
| How settings are stored | parameter IDs (byte addresses) read and written through one get/set routine | five RAM blocks, each with a shadow copy, written lazily | five RAM blocks with shadows, as the IC-9700 | not traced |
| When written | menu items on change; VFO state only at power-off | 32-byte chunks that differ from the shadow, in the background; everything at power-off | as the IC-9700 (inferred from the same table design) | not traced |
| Layout signatures seen | 5 (V3.41 to V4.81) | 7 (V2.92 to V5.41) | 6 (V1.94 to V4.51) | V4.21 (1.30), V4.40 (1.44, 1.45); V1.90 and V3.94 known as older layouts |
| Converts older layouts on an update | from 1.41 (Icom); 1.42 converts from every older signature, confirmed in the emulator from 1.14, 1.30 and 1.40 | from 1.31 (Icom); a table of every older signature from 1.31, conversion seen in the emulator | from 1.26 | from 1.30 (Icom); 1.30 knows V1.90 and V3.94 |
| Downgrade across a layout change | All Reset (seen in the emulator) | All Reset (inferred from code) | All Reset (inferred from code) | settings lost (Icom) |
| Calibration known | meter adjustment block `0x3ec0` (`0xb4` bytes) | alignment record `0x3fd00` (206 bytes) | S-meter record `0x3fd00` (404 bytes) | DPD values (Icom); location not found |
| SD settings file | `IC-7300\Setting\Set<date>_<nn>.dat` | `IC-9700\Setting\…icf` | `IC-705\Setting\Set<date>_<nn>.icf` | `IC-7610\Setting\…dat`, SD card or USB flash drive |

The table's "not traced" entries are gaps in the analysis, not differences between the radios.

## How the firmware decides what the EEPROM holds

The boot sequence is the same in outline on the three radios where it has been traced:

```mermaid
flowchart TD
  A[Read the 16-byte signature] --> B{Equal to this firmware's own,<br/>or a 'Partial' marker?}
  B -- yes --> L[Load the blocks; a Partial marker<br/>first resets the operating settings only]
  B -- no --> C{Signature in this firmware's<br/>table of older layouts?}
  C -- yes --> V[Convert to the current layout,<br/>write the new signature]
  C -- no --> R[All Reset: load defaults,<br/>write every block and the new signature]
  V --> L
  R --> L
```

- **The "Partial" marker.** A Partial Reset from the menu does not rewrite the settings at once.
  It writes a marker into the signature slot (`Partial` on the IC-7300, where the firmware
  compares the first seven bytes; `Partial`/`VFO Rst` on the IC-9700; a `Partial4.71` template on
  the IC-7610), and the next boot treats that as "current layout, reset the operating settings".
  On the IC-7300 the decision between full and partial reset at cold boot also reads two bits of
  the front-panel status, which is how a key combination held at power-on can force a reset.
- **The conversion table** is what changed over the family's life, and it arrived at one moment.
  IC-705 1.26, IC-9700 1.31 and IC-7300 1.41 were all published on 9 July 2021, each with Icom's
  statement that it "will not reset settings and memories" when updating from an earlier release;
  the IC-7610 had done the same at 1.30 (April 2021). Before them, Icom's notes warn that an update
  across a layout change initialises the settings (IC-7300 1.40; IC-9700 1.10, 1.13 and 1.30;
  IC-705 1.20). The IC-705's table (from 1.26) holds each older signature with its converters.
  The IC-9700's main image carries a table of every older signature from 1.31 on and in no earlier
  release. The IC-7300's 1.42 has a table of four older signatures (V3.41, V4.41, V4.61, V4.71),
  each with its own loader. The IC-7610's 1.30 knows V1.90 and V3.94, and 1.44 adds V4.21. The
  IC-9700's table is a boot-time converter: the conversion path has been traced in 1.31 and run in
  the emulator (1.30 → 1.31 and 1.24 → 1.31 kept the settings; icom-emu
  `machines/ic9700/notes/firmware-versions-diff.md:194-202`). That the IC-7610's is one too is
  inferred from Icom's statement and the other radios' design; its code has not been read.
- **No release knows a newer layout,** on any radio, so a downgrade across a signature change
  always takes the All Reset path. In the IC-7300 emulator an older release that finds a newer
  signature first clears the "was on" bit (`0x3e00` bit 7) and waits for POWER. Once switched on
  it rewrites the EEPROM in its own layout with its own defaults, about 3,400 bytes. Writing an
  old signature over newer contents, to fool it, was tried: the release reads the contents as its
  own layout and the main screen comes up garbled. There is no field-level compatibility between
  layouts, only the converters.
- **A "V0.9x" string** turns up beside the signature on three radios: the IC-7300 stamps
  `SX3765 V0.9H-000` at `0x3df0` at every cold boot, the IC-9700's All Reset writes a
  `V0.9P-000` marker, and the IC-7610 compares a `SX3864 V0.9D-000` template at boot. What it
  marks is not known; a "reset in progress" or "initialised by this family of firmware" flag would
  fit all three (inferred).

## IC-7300

The IC-7300's EEPROM is reached through one pair of routines that take a parameter ID, a buffer
and a length; the ID is simply the byte address in the 16 KiB part. The getter has 73 call sites
and only about a quarter have been sampled, so the map below is a catalogue, not a layout.

| Address | Size | Content | Confidence |
|---|---|---|---|
| `0x0040` | `0x129c` | settings block (the largest) | confirmed (read by the V3.41 loader); content not traced |
| `0x12e0` | `0x338` | settings block | as above |
| `0x1620` | `0x468` | settings block | as above |
| `0x1a78`–`0x1a81` | 1 byte each | a run of single-byte settings, `0x1a7b` skipped | confirmed (load); purpose not traced |
| `0x3df0` | 16 | `SX3765 V0.9H-000`, written at every cold boot | confirmed (single writer; seen twice per boot) |
| `0x3e00` | 1 | power flags: bit 7 = auto power-on rather than wait for POWER | confirmed |
| `0x3e40` | 1 | a selector 0–7 into an 8-entry table of further parameter IDs | confirmed (read); purpose unknown |
| `0x3e44` | 4 | the front-panel diode-matrix scan result (region and options) | confirmed |
| `0x3e80` | 16 | **settings layout signature** | confirmed |
| `0x3ec0` | `0xb4` | **meter adjustment block** (below) | confirmed |
| `0x3fc0` | 16 | `SX3765 V0.30-000`, compared at boot | confirmed (compare); purpose unknown |

The loader for the V3.41 layout reads the blocks above into one combined structure of about
`0x1a80` bytes. Menu settings are written as they change; the frequency and the rest of the VFO
state are written only at power-off, so a radio that loses power without a proper switch-off
comes back with the previous session's VFO.

**Signatures per release:**

| Releases | Signature at `0x3e80` |
|---|---|
| 1.11, 1.12, 1.13, 1.14 | `SX3765 V3.41-000` |
| 1.20, 1.21 | `SX3765 V4.41-000` |
| 1.30 | `SX3765 V4.61-000` |
| 1.40 | `SX3765 V4.71-000` |
| 1.41, 1.42 | `SX3765 V4.81-000` |

1.11 to 1.14 share one signature, and 1.20 and 1.21 another, although every main image differs,
so the settings layout is versioned separately from the firmware. (Each image also carries its
own build tag at `+0x40`, `V4.01` to `V4.96`, which is not a settings signature; see
[version-history.md](version-history.md).) In practice: moving between 1.41 and 1.42 keeps
settings; moving down from either to 1.40 or earlier resets them. Icom say 1.40 initialises the
settings when updating from an earlier release, and that 1.41 does not when updating from 1.40
or earlier but may when going back to 1.41 from a later one. The 1.40/1.41 update notice adds a
settings backup to the update screen for that reason.

**Calibration.** The meter adjustment block at `0x3ec0` holds, in order, the S-meter points
(`+0`, `+2`, `+4`), the forward-power (Po) points for three band groups of five (`+0x06`–`+0x23`),
RF POWER per point (`+0x24`–`+0x32`), ALC (`+0x38`–`+0x49`) and SWR (`+0x4a`–`+0x61`). It is
the whole of the adjust mode's stored alignment, not only the meters: tune power and POWER DOWN
(`+0x33`–`+0x36`), the DRIVE and TX gain rows (`+0x62`–`+0x8b`), receive Total Gain, DSP TX
gain, the factory REF OSC trim (`+0x91`), idling-current references and steps, APC, AM ratio and
the tuner's IREFV table follow, up to `+0xae`; `+0xaf`–`+0xb3` is unaccounted for. The adjust
mode writes only the changed span back (IC-7300 session test results, 22 Nov 2026, claim 2; the
per-item table is on [../../ic7300/eeprom.md](../../ic7300/eeprom.md)). The firmware copies it to RAM at boot and scales the DSP's S-meter word and the ADC readings through
it. The emulator's EEPROM image seeds plausible values here, because the captured factory image
has none. Whether an All Reset or a downgrade preserves it on a real radio is discussed under
"Disagreements" below. The reference-oscillator trim ("REF Adjust") is also preserved by a
Partial Reset per Icom's manual; whether that user trim is the adjust mode's REF OSC byte or a
separate setting has not been traced.

## IC-9700

The IC-9700's 256 KiB of EEPROM (two chips, linear addresses `0x00000`–`0x3ffff`) holds the
settings as five blocks, each kept in RAM with a shadow copy. At boot each block is read into
both. While the radio runs, a background routine compares the RAM copy with its shadow in
32-byte chunks and writes only the chunks that differ; at power-off everything is written.
Each write is a blocking, interrupt-driven RIIC0 transfer of at most 64 bytes, but most reads
(at boot among them) bit-bang the same pins as GPIO (see
[../hardware/peripheral-map.md](../hardware/peripheral-map.md)). A model that answers only the
RIIC reads every block as blank and takes the defaults path on every boot.

Fixed locations outside the blocks: the power flags at `0x3fb40` (bit 7: the radio was on, so it
powers itself back on after a watchdog reset, which is how it returns after an update), the
signature at `0x3fcc0`, the destination record at `0x3fc81`, the MAC at `0x3fcd0`, the alignment
record at `0x3fd00`, and an EEPROM format marker ("Chip2") at `0x3ff80`. The operating state
(VFOs and the like) is a sixth record, wear-levelled over eight slots from `0x38ec0`; the byte at
`0x39d46` that changes at once with the System Language lies in one of those slots (inferred).
The memories and lists fill the space below the blocks, from `0x00000`. The whole map is on
[../../ic9700/eeprom.md](../../ic9700/eeprom.md), from the 9700 Emulator session's firmware study
(icom-emu `machines/ic9700/notes/firmware/05-settings-eeprom-cal.md`, commit `97d124a`).

**Layouts per release** (the five blocks as EEPROM address : size, hexadecimal):

| Releases | Signature | Blocks |
|---|---|---|
| J1.02–1.06, E1.05–1.06 | V2.92 | `32d40:8ec 33640:4c6 33b40:e53 349c0:a53 35440:1e16` |
| 1.10–1.13 | V3.62 | `32d40:8ec 33640:4c9 33b40:e53 349c0:a53 35440:1e19` |
| 1.20–1.24 | V3.91 | `32d40:8ec 33640:4ef 33b40:e53 349c0:a53 35440:1e19` |
| 1.30 | V4.62 | `33140:8ec 33a40:4f1 33f40:e56 34dc0:a53 35840:1e19` |
| 1.31–1.32 | V4.72 | `33140:8ec 33a40:4f1 33f40:e56 34dc0:a53 37200:1c89` |
| J1.40–1.44 | V4.92 | `33180:8ec 33a80:4f1 33f80:e57 34e00:a53 37200:1c89` |
| 1.50 | V5.41 | same blocks as 1.40 |

Seven signatures, six distinct block layouts: 1.50 bumped the signature without moving a block.
The suffix is `-E00` or `-J00`. Every one of the 31 releases checks the signature the same way and
sends **any** mismatch, older or newer, to the All Reset, which writes the defaults, the marker
and the new signature. So up to 1.30 even an upgrade across a layout change resets settings, as Icom's 1.10, 1.13 and
1.30 pages warn. Icom first answered this with the SD settings file: 1.10 added saving in an
older-readable format, 1.13 added the "save settings?" prompt to the update dialog. Then 1.31
added conversion: Icom's page says it "will not reset settings and memories" when updating from
1.30 or earlier, though going back to 1.31 from a later release may. From 1.31, and in no earlier
release, the main image carries a table of every older signature (V2.92 to V4.92 by J1.40, with
V5.41 in 1.50). It is the converter table, as on the IC-705: each entry carries an up-converter
used at boot and on SD Load Setting, and a down-converter that SD Save Setting runs when "Save
Form" asks for an older layout (the firmware study, 05 §8 and 11 §9; **confirmed (static)**). The E1.50 compare-and-reset path read by the cross-version report
is what remains after any conversion.

Moving between an E and a J build of the same version would also mismatch on the suffix, and so
most likely resets (inferred; not tried).

**Calibration: a 206-byte record at `0x3fd00`** (corrects this page, which said "not found").
The firmware study reads it whole: loaded at boot into a shadow and a working copy, written back
only by the hidden adjust mode, item by item, and filled from a default table (identical in all
31 releases) only when the "Chip2" marker at `0x3ff80` is missing, that is on a blank or replaced
EEPROM. Neither the All Reset nor the Partial Reset writes it, and no settings conversion does
(05 §7, §11, **confirmed (static)**). This page's earlier reasoning took the All Reset's write set
to be the five blocks, `0x3a6f0`, the power flags and the signature; the All Reset in fact also
clears the memories and lists, so the "candidates" it gave were never well founded. The IC-705
keeps its S-meter calibration at the same logical address, `0x3fd00`. Icom's manuals add two
facts about what must be stored: the service manual's adjustment mode (a shorted plug in [REMOTE] and MENU+FUNCTION held at
power-on) offers FRONT, TX/ID, RX and REF menus, and "Sync to REF IN" persists through power-off
and locks out manual REF adjustment until cancelled, so it is a stored flag.

## IC-705

The IC-705 uses the IC-9700's design (five blocks with shadows, a table of {RAM, shadow, EEPROM,
size}) with its own addresses. The two 128 KiB chips are addressed logically, with one address
bit choosing the chip and A16 riding in the I²C device address. Its boot-time reads bit-bang
RIIC0's pins too. On the IC-9700 the scheme is now pinned down: logical addresses interleave
across the two chips in 64-byte blocks, bit 6 choosing the chip, so a raw dump of either chip has
to be de-interleaved before it reads as settings (formula in
[../../ic9700/eeprom.md](../../ic9700/eeprom.md); icom-emu `machines/ic9700/notes/bring-up.md`,
EEPROM address mapping). Whether the IC-705's chip-select bit is the same bit 6 is not yet checked.

| Releases | Signature | Blocks | Converts at boot from |
|---|---|---|---|
| J1.08–1.12, E1.10–1.12 | V1.94 | `35180:2190 37340:90a 37c80:1098 38d40:165 38ec0:1d34` | — |
| 1.20–1.24 | V3.39 | `35580:2190 37740:90b 38080:1098 39140:165 392c0:1d34` | — |
| 1.26–1.27 | V4.01 | `35580:2190 37740:90b 392c0:1098 3a780:14c 3ab80:1c7f` | V1.94, V3.39 |
| 1.30–1.31 | V4.21 | `355c0:2190 37780:90b 392c0:1099 3a780:14c 3ab80:1c7f` | + V4.01 |
| 1.32 | V4.41 | as 1.30 | + V4.21 |
| 1.40 | V4.51 | as 1.30 | + V4.41 |

So the block layout changed at 1.20, 1.26 and 1.30; 1.32 and 1.40 bumped the signature only.
Before 1.26 every signature change reset everything, which Icom's 1.20 notes warn of. From 1.26 a
boot-time converter looks the stored signature up in a table of older layouts (signature, index,
file size and four converters each) and converts; only then is the signature compared, with the
partial-reset markers accepted. Anything still unmatched goes to the All Reset. The file-size
field suggests the same table serves SD "Load Setting" of older files (inferred).

**Downgrades:** within one signature (1.20↔1.24, 1.26↔1.27, 1.30↔1.31, or within 1.12 and
earlier) settings are kept. To an older signature, the older image cannot know the newer layout
and most likely resets (inferred from the code path). Separately, Icom forbid going below 1.26 on
later serial numbers (#31 J from 31001001, and #32, #33, #36, #37), because audio then fails. That
limit is about hardware, not settings: 1.26 is where the IF-DSP program went from 3.02 to 3.03,
and later boards carry a different codec (AK4951 or TLV320AIC3105), so an older file would
overwrite the DSP program the new board needs (inferred). The firmware does not enforce the limit:
in the emulator, E1.40 installed 705E124.dat without a warning, the image has no downgrade or
serial-number message among its update strings, and the main CPU never addresses either codec on
its I²C buses, which fits the codec hanging off the DSP (confirmed (emulator), but the emulated
radio's EEPROM holds no serial number, so a serial gate would not have fired anyway). See
[update-mechanism.md](update-mechanism.md).

**Fixed locations and calibration:**

| Address (logical) | Content | Confidence |
|---|---|---|
| `0x3fcc0` | settings layout signature | confirmed (all 24 releases) |
| `0x3fd00` | S-meter record, 404 bytes: three points per band (HF, 50, 144, 430 MHz) mapping to S0, S9 and S9+60 | confirmed; same address in all 24 releases |
| `0x3ff80` | a per-chip version record, `SX4075 V1.91-000` followed by `Chip2` (IC705) or `Chip1` (IC706, at `0x3ffc0`), padded to 64 bytes; unchanged in every release, and not the settings signature | confirmed |

With an all-zero S-meter record the interpolation divides zero by zero and returns S9 whatever
the input, which is how a blank EEPROM shows itself in the emulator. On first power-up the
firmware writes its own default record, so a blank chip does not stay broken; but the defaults
are not this radio's alignment. SQ6EMM reached the on-screen alignment menu of a real IC-705
through a password-protected CI-V service command (see [../civ/undocumented.md](../civ/undocumented.md)),
and warns that two unprotected service commands reset the radio.

## IC-7610

Less is known. The main unit's 16 KiB EEPROM (IC4211, on RIIC0 at `0x50`) holds an operate byte
at `0x3d80` from which the power/operate state is loaded at boot, and two version markers at
`0x3e00` and `0x3fc0`. The release run by the 7610 emulator compares them with three templates:
`SX3864 V4.40-000`, `SX3864 V0.9D-000` and `Partial4.71`. With a blank EEPROM nothing matches and
the radio stays off; seeding these three fields was enough to reach operate mode. The other EEPROMs
(two on the DIGISEL preselector units, one more on the main unit) have no known contents.

The layout signature is `SX3864 V4.21-000` in 1.30 and `V4.40-000` in 1.44 and 1.45 (read from
the images for this page; `V4.40` is the template the emulated release compares). Both releases
carry a table of older layouts, `V1.90` and `V3.94`, to which 1.44 adds `V4.21`, so the layout
changed between 1.30 and 1.44 (in releases not held) and was converted on update, as Icom's 1.30
note promises. The cross-version analysis (1.30, 1.44, 1.45) could not tie the EEPROM defaults to
offsets and saw no structural change in the use of `0x3d80`, `0x3e00` and `0x3fc0`. The data-memory layout in
RAM did move by a fixed amount between 1.30 and 1.44, so anything seeded by RAM address must be
per release.

The settings are driven by a table of **434 descriptors** at `0x2011e248`, each `0x28` bytes: the
live-RAM pointer, the field width, the default, the limits, and an apply-callback at `+4`. Between
1.44 and 1.45 every word of all 434 records is identical *except* that apply-callback, and the
callbacks did not move by one fixed amount — so no single PC offset relocates the table, and any
tool that rewrites it between those two releases must follow each callback individually. (The main
image was rebuilt around one small fix between 1.44 and 1.45; see
[version-history.md](version-history.md).) An independent static analysis, 24 Nov 2026 read
all 434 records against the firmware (**confirmed (static)**).

What Icom say:

- **1.30:** settings are kept after an update, but not after a downgrade (release page).
- **1.10:** the SD and USB "Save Form" item: save in the current format or an older one, listed as
  "Old Ver (x.xx – x.xx)". A function added by a newer layout is not saved in the old form, and a
  file in the current form cannot be loaded by earlier firmware.
- **1.41:** DPD (digital pre-distortion). Its per-band adjustment, plus the IC-PW2 linked values
  at 100 V and 200 V, is stored, can be cleared per band, and is saved and loaded with the
  settings file as a separate "DPD Adjust" load option. Radios shipped with 1.41 or later are
  DPD-adjusted at the factory. This is a calibration block introduced by firmware; where it lives
  in the EEPROM is not known.
- **Adjustment mode:** a shunt plug in [REMOTE] and MENU+M.SCOPE held at power-on (service
  manual).

## Resets that erase settings

| | Menu | Forced at power-on (a key combination) |
|---|---|---|
| IC-7300 | SET > Others > Reset: Partial (keeps memories, MY CALL, keyer and RTTY memories, user band edges, REF Adjust, fixed edges, presets) or All | CLEAR + V/M at power-on or on connecting external DC (added in 1.42) |
| IC-9700 | Partial or All Reset | PBT + V/M on DC connect (added in 1.32) |
| IC-705 | Partial or All Reset | RIT + XFC, extended to the DC-connect path in 1.27 |
| IC-7610 | Partial or All Reset | MAIN/SUB + CHANGE at power-on; from 1.41 also on external-supply power-up |

The forced resets exist for a radio whose settings stop it reaching the menu, which is exactly the
state a bad conversion or a hand-edited EEPROM produces. None of them touches the calibration
areas listed above, as far as the code has been read; on the IC-9700 that is now read in full
(the All Reset keeps the alignment record, the MAC and the destination, and rebuilds the user's
REF Adjust from the record's oscillator trims).

## SD settings files

Every radio saves "settings" (all menu items and memory channels) through MENU > SET > SD Card >
Save Setting (the IC-7610 also to a USB flash drive), and reloads them with Load Setting. The
default name is `Setyyyymmdd_xx` (date and a serial number). The folders are in
[sd-card.md](sd-card.md).

| | Extension | Size seen | Older-format save | Notes |
|---|---|---|---|---|
| IC-7300 | `.dat` | 8,224 bytes (emulator) | "Save Form": Old Ver (xxx – xxx), from 1.40 | Icom: a file in the current form cannot be loaded into earlier firmware |
| IC-9700 | `.icf` | 555,801 bytes (emulator, E1.50) | from 1.10 ("Save Form", by the down-converters) | the update dialog offers a save first from 1.13; the writer and reader are decoded ([sd-card.md](sd-card.md)) |
| IC-705 | `.icf` | 589,697 bytes (emulator) | not checked | Load Setting of older files probably goes through the 1.26 converter table (inferred) |
| IC-7610 | `.dat` | not recorded | "Save Form", from 1.10 | DPD values travel with it (1.41); Load offers ALL or Select, with REF and DPD as options |

**A settings file is not a full EEPROM backup.** It is an export of the part of the EEPROM that the
firmware chooses to write, in a format the firmware converts on loading; it carries none of the
calibration areas above. The `.icf` files of the IC-9700 and IC-705 are hex text: each line a
logical EEPROM address, a length and 32 bytes, with an MD5 seeded by the model's file magic and
model code ([sd-card.md](sd-card.md)). The IC-705's 589,697-byte file decodes to records covering
its logical `0x00000`–`0x3c9bf`; the IC-9700's, saved in its emulator, covers `0x00000`–`0x391ff`,
about 89 %, with all the memories and settings (**confirmed (emulator, E1.50)**; icom-emu
`machines/ic9700/notes/eeprom-backup.md` at `1cdb4dc`, which corrects that note's earlier count of
the five settings blocks alone, about 6.5 %; see [../../ic9700/eeprom.md](../../ic9700/eeprom.md)).
So on the IC-9700 it is a good backup of settings and memories. On both radios the alignment
record at `0x3fd00` lies above what the file covers, and so on the IC-9700 do the destination and
the MAC address. To preserve a radio's alignment, read the EEPROM chips themselves (see
[../hardware/flash-eeprom.md](../hardware/flash-eeprom.md)).

The IC-7300's and IC-7610's `.dat` files are binary and were not decoded earlier. The IC-7610's
saved record is now partly read: it is `0x1e1c` bytes and carries an optional 16-bit checksum at
`+0x1e18`, the negated byte-sum of the record, verified by the checker at `0x2003a8dc` (which
rejects a mutation in the covered data, accepts a verification-disabled call, and excludes EEPROM
block 3). It is a per-record integrity field, not an EEPROM CRC — the background persistence path
carries no block checksum of its own (an independent static analysis, 24 Nov 2026,
**confirmed (emulator)**; see [sd-card.md](sd-card.md)).

## Disagreements and open points

- **Does the IC-7300's adjustment block survive a downgrade? (resolved in the emulator)**
  `notes/firmware-versions.md` said it survives and the cross-version report said unknown;
  neither had evidence, because the tracked EEPROM's block is synthetic. icom-emu's
  `machines/ic7300/tools/eeprom_downgrade_check.py` now writes a distinctive pattern into
  `0x3ec0`–`0x3f73` and downgrades over it: 1.42 → 1.14 (3,422 bytes rewritten, V3.41) and
  1.42 → 1.30 (3,429 bytes, V4.61) both left the block byte-identical, and both notes now agree
  (commit `33a526e`). Still open: a real radio, and whether the older release *interprets* the
  block as the newer one wrote it.
- **The IC-7300's All Reset and MY CALL.** The 7300 session found that an All Reset on a blank
  EEPROM leaves MY CALL (item `0x71`) and items `0x90`–`0xf6` unwritten, and needed a Partial Reset
  as well to make a usable factory image. Icom's Full Manual says the All Reset "clears all data"
  and lists MY CALL among the things a Partial Reset keeps. Both readings fit a firmware that
  initialises those items on the Partial path only; it has not been checked on a real radio.
- **IC-7300 1.41 notes (resolved).** The cross-version report quotes Icom's 1.41 note as keeping
  settings on an upgrade "from 1.40 or later". Icom America's page says "from version 1.40 or
  earlier": 1.41 is where conversion began, and 1.40's own page says it initialises settings.
- **IC-7300 signature at 1.14 (resolved).** The cross-version report's table gave 1.14 as `V4.41`;
  the boot sweep in `notes/firmware-versions.md` gives `V3.41`. The 1.14 image has `V3.41` after the
  `V0.30` marker, and the emulator's 1.14 writes `V3.41` to `0x3e80`; the report had grouped 1.14
  with 1.20 and is corrected on icom-emu main (commit `4afa906`).
- **IC-705: "five layouts" or six.** The 705 cross-version summary speaks of five layouts; its own
  table lists six signatures and four block layouts. This page counts signatures and block
  layouts separately.
- **IC-7610: the EEPROM path.** The 7610 cross-version note says configuration and EEPROM access
  "ride on" the sub-CPU mailbox. The emulator trace shows the main CPU reading IC4211 itself on
  RIIC0, and the service manual puts IC4211 on the main CPU's bus. The direct path is followed
  here; the mailbox may carry other configuration.
- **IC-7610 signature slots.** Which of `0x3e00` and `0x3fc0` holds the layout signature and which
  the `V0.9D` marker was not recorded; the 7300's pattern (`0x3e80` layout, `0x3fc0` a second,
  fixed string) suggests the layout is the lower one (inferred).
- **IC-9700: "any mismatch resets, in all 31 releases".** The cross-version report infers this
  from E1.50's compare. Icom's 1.31 page says 1.31 "will not reset settings and memories" when
  updating from 1.30 or earlier, and from 1.31 the image carries a table of every older
  signature. So 1.31 and later convert before they compare, as the IC-705 does; the report's
  reading holds for 1.02 to 1.30 only. **Resolved in Icom's favour:** 1.31 added an
  up-conversion table of older signatures (V2.92 to V4.72; 1.50 adds V4.92) with a converter for
  each, and in the emulator 1.30 → 1.31 and 1.24 → 1.31 kept frequency, display type, backlight
  and language, while 1.24 → 1.30 reset them. Downgrades still reset (inferred from the code, not
  run). The cross-version report has been corrected (IC-9700 session test results, 22 Nov 2026,
  follow-up on 1.30 → 1.31 settings).
- **IC-9700 calibration (found)** and **IC-7610 DPD storage** (not found). The IC-9700's record is at
  `0x3fd00` (above).
- **The GT24C128B Identification Page** (IC-7300, IC-7610): the IC-7300's 1.42 firmware never
  addresses it (IC-7300 session test results, 22 Nov 2026, claim 9); whether the factory wrote
  anything there is unknown. The IC-7610's settings driver addresses only `0x50` (firmware study
  of Main 1.45, 8 Dec 2026, [../../ic7610/eeprom.md](../../ic7610/eeprom.md)), withdrawing an
  earlier emulator-comment reading that it uses the page; see [../hardware/flash-eeprom.md](../hardware/flash-eeprom.md).

## Evidence

Line numbers for icom-emu `machines/ic705/notes/firmware-versions-diff.md` are at commit
`fc8e190`; on main, lines after 112 of that file sit 20 lines lower (lines 15-100 one lower;
checked in the audit of 23 Nov 2026).

| Claim | Source | Confidence |
|---|---|---|
| IC-7300 get/set API by parameter ID; 73 getter call sites; catalogue of IDs | icom-emu `notes/eeprom-catalogue.md:1-30` (jeskko) | confirmed (sampled, not exhaustive) |
| IC-7300 signature dispatch to per-layout loaders; 1.42 table V3.41/V4.41/V4.61/V4.71; current V4.81; `Partial` compare | `notes/eeprom-catalogue.md:22`, `:32-45` | confirmed (static) |
| IC-7300 `0x3df0` V0.9H written each cold boot; `0x3fc0` V0.30 compared | `notes/eeprom-catalogue.md:24-25` | confirmed |
| IC-7300 signatures per release | icom-emu `notes/firmware-versions.md:164-172`; checked in the ten decoded images for this page (1.14 = V3.41) | confirmed (boot sweep and static) |
| IC-7300 1.14 = V4.41, since corrected to V3.41 | `machines/ic7300/notes/firmware-versions-diff.md` §4 (commit `4afa906`) | corrected |
| IC-7300 1.40 initialises settings; 1.41 keeps them when updating from 1.40 or earlier | Icom America IC-7300 pages 3248 (1.40) and 3339 (1.41) | confirmed (official web pages; copies not held) |
| IC-7300 downgrade: power bit cleared, wait for POWER, rewrite in own layout; old signature on new contents garbles | `machines/ic7300/notes/firmware-versions-diff.md:188-199`; `notes/firmware-versions.md:178-194` | confirmed (emulator) |
| IC-7300 cold-boot full/partial reset decision reads front-panel bits | icom-emu `notes/kernel-rtos.md:494-495`, `:520` (commit `3e858c0`; 13 lines lower from `dbc5900` on) | confirmed (static) |
| IC-7300 `0x3e00` bit 7; menu items on change, VFO at power-off; adjustment block `0x3ec0` contents | IC-7300 session handover, 22 Nov 2026, §1 | confirmed (emulator) |
| IC-7300 All Reset skips MY CALL and `0x90`–`0xf6` on a blank EEPROM | IC-7300 session handover, 22 Nov 2026, §1 | confirmed (emulator) |
| IC-7300 adjust items stored in the `0x3ec0` block; save writes the changed span | IC-7300 session test results, 22 Nov 2026, claim 2 | confirmed (static) |
| IC-7300 `0x3ec0` block byte-identical after 1.42 → 1.14 and 1.42 → 1.30 | icom-emu `machines/ic7300/tools/eeprom_downgrade_check.py`; `notes/firmware-versions.md` (commit `33a526e`) | confirmed (emulator) |
| IC-7300 firmware never addresses the GT24C128B Identification Page | IC-7300 session test results, 22 Nov 2026, claim 9 | confirmed (static) |
| IC-7300 Partial and All Reset scope | Icom, *IC-7300 Full Manual* A7292-4EX-11, §14, p. 14-4 | confirmed |
| IC-7300 Save Setting, file name, Save Form and its limits | *IC-7300 Full Manual* A7292-4EX-11, §8, p. 8-4; Setting folder in "dat" format, p. 8-8 | confirmed |
| IC-7300 backup offered in the update screen from 1.40 | Icom, *IC-7300 Firmware Update Information* (V1.40/1.41 sheet A7292-10EX-2), p. 6 | confirmed |
| IC-7300 downgrade from 1.41 may lose data | Icom America IC-7300 1.41 firmware page (3339) | confirmed (official web page; copy not held) |
| IC-7300 CLEAR+V/M reset added at 1.42 | icom-emu `machines/ic7300/notes/firmware-versions-diff.md:108` (Icom's 1.42 release-note item) | confirmed (release notes); code tie inferred |
| IC-7300 SD settings file name and size | icom-emu `machines/ic7300/README.md:191-193` | confirmed (emulator) |
| IC-9700 five blocks with shadows, lazy 32-byte writer, bit-banged boot reads, `0x3fb40`, `0x3fcc0`, `0x39d46` | icom-emu `machines/ic9700/notes/bring-up.md:300-306`, `:337-355`; IC-9700 session handover, 22 Nov 2026, §2 | confirmed (gdb, dumps) |
| IC-9700 seven signatures, block layouts per release | icom-emu `machines/ic9700/notes/firmware-versions-diff.md:168-184` | confirmed (table scan of all 31 mains) |
| IC-9700 compare and All Reset; markers | `machines/ic9700/notes/firmware-versions-diff.md:186-190` at commit `1becd90` (compare, `Partial`/`VFO Rst` markers, `V0.9P-000`); `:186-206` on main (reset up to 1.30, conversion from 1.31) | confirmed (present in all 31; reset up to 1.30 and conversion from 1.31 seen in the emulator); downgrade reset inferred |
| IC-9700 converts from 1.31; table of older signatures in 1.31 and later only | Icom America IC-9700 1.31 page (3338); strings read from all 31 mains for this page; icom-emu `machines/ic9700/notes/firmware-versions-diff.md:194-202` (commit `cc5ae1e`) | confirmed (Icom; table present; conversion seen in the emulator) |
| IC-9700 updates up to 1.30 initialise settings | Icom America IC-9700 pages 2402 (1.10), 2404 (1.13), 3251 (1.30) | confirmed (official web pages) |
| IC-9700 calibration not found; All Reset write set | `machines/ic9700/notes/firmware-versions-diff.md:210-212` | superseded |
| IC-9700 alignment record `0x3fd00`, life cycle, default table; resets and conversions do not write it; All Reset scope; wear-levelled record; markers; blocking writes | icom-emu `machines/ic9700/notes/firmware/05-settings-eeprom-cal.md` §2, §4, §6–§9, §11 (commit `97d124a`) | confirmed (static) |
| IC-9700 converter table also serves Load Setting and, downwards, Save Form | `05-settings-eeprom-cal.md` §8 (verifier); `11-storage-update.md` §9 | confirmed (static) |
| `.icf` record format and seeded MD5; the IC-705 file's range | [sd-card.md](sd-card.md) | confirmed (static for the IC-9700; bytes for the IC-705) |
| IC-9700 file size, range `0x00000`–`0x391ff`, header and `#CD` reproduced from a file saved in the emulator | icom-emu `machines/ic9700/notes/eeprom-backup.md` (commit `1cdb4dc`) | confirmed (emulator, E1.50) |
| IC-9700 auto power-on after the update's reset via the power flag | `machines/ic9700/notes/bring-up.md:324-327` | confirmed (emulator) |
| IC-9700 1.10 older-format save; 1.13 save prompt | Icom America IC-9700 firmware pages 2402, 2404 | confirmed (official web pages; copies not held) |
| IC-9700 1.31 "no settings reset"; J1.32 forced all-reset on DC connect | `machines/ic9700/notes/firmware-versions-diff.md:156-157` (Icom's release-note items) | confirmed (release notes) |
| IC-9700 Sync to REF IN persists, locks out REF adjustment | Icom, *IC-9700 Advanced Manual* A7508-2EX-3 (May 2026), "REF adjustment" | confirmed |
| IC-9700 adjustment mode and its menus | Icom, *IC-9700 Service Manual* S-15513XZ-C1, §4-1 to 4-3 | confirmed |
| IC-9700 Save Setting; Setting folder in "icf" format | Icom, *IC-9700 Instruction Manual (Basic)* A7508H-1EX (March 2019), pp. 6-2, 6-7 | confirmed |
| IC-705 block table, signatures per release, converters from 1.26 | icom-emu `machines/ic705/notes/firmware-versions-diff.md:143-167` | confirmed (all 24 releases; E140 disassembly) |
| IC-705 downgrade within/across signatures | `machines/ic705/notes/firmware-versions-diff.md:169-176` | confirmed (within); inferred (across) |
| IC-705 "five layouts" summary | `machines/ic705/notes/firmware-versions-diff.md:20-22` | disputed (count) |
| IC-705 1.26 "settings no longer reset"; 1.27 RIT+XFC on DC connect | `machines/ic705/notes/firmware-versions-diff.md:131-132` (Icom's release-note items) | confirmed (release notes); code tie inferred |
| IC-705 serial-number downgrade limit below 1.26 | Icom Japan IC-705 firmware pages 3343 (E1.26) to 4422 (E1.40), text saved with the firmware | confirmed |
| IC-705 limit is the IF-DSP program and codec | `machines/ic705/notes/firmware-versions-diff.md:172-176` | inferred |
| IC-705 downgrade E1.40 → E1.24 not blocked; no downgrade string; codec not addressed by the main CPU | IC-705 session test results, 22 Nov 2026, #10 | confirmed (emulator); no serial number in the emulated EEPROM |
| IC-705 logical addressing, S-meter record, `0x3ff80` signature, default record on first power-up | icom-emu `machines/ic705/notes/bring-up.md:278-296`; IC-705 session handover, 22 Nov 2026, §2 | confirmed (emulator) |
| IC-705 S-meter record address the same in all 24 | `machines/ic705/notes/firmware-versions-diff.md:178-179` | confirmed |
| IC-705 alignment menu by CI-V; unprotected reset commands | SQ6EMM, ic705-ic9700-ic905-bring-your-own-firmware, `UNDOCUMENTED_CIV.md`; IC-705 session handover, 22 Nov 2026, §4 | confirmed (SQ6EMM, real radio) |
| IC-705 Save Setting; "icf" format; file size | Icom, *IC-705 Advanced Manual* A7560-7EX, pp. 4-2, 4-5; icom-emu `machines/ic705/notes/sdcard.md:58-59` | confirmed |
| IC-7610 operate byte `0x3d80`, markers `0x3e00`/`0x3fc0`, templates, blank EEPROM keeps it off | icom-emu feature/7610-fw `notes/ic7610-emulation.md:457-461`, `:487-502` | confirmed (emulator) |
| IC-7610 signatures V4.21 (1.30), V4.40 (1.44, 1.45); older V1.90, V3.94, and V4.21 from 1.44 | strings read from the three decoded main images for this page | confirmed (static); converter use inferred |
| IC-7610 no visible change at those offsets 1.30–1.45; RAM data shift | icom-emu feature/7610-fw-diff `machines/ic7610/notes/firmware-versions-diff.md:109-127` | inferred (literal counts) |
| IC-7610 EEPROM access via the sub-CPU mailbox | feature/7610-fw-diff `machines/ic7610/notes/firmware-versions-diff.md:179-183` | disputed |
| IC-7610 IC4211 on RIIC0 | [../hardware/flash-eeprom.md](../hardware/flash-eeprom.md); IC-7610 Service Manual, MAIN 5/11 (PDF page 88) | confirmed |
| IC-7610 settings kept after update, not after downgrade (1.30) | Icom Japan IC-7610 1.30 release page (3298) | confirmed (official web page; copy not held) |
| IC-7610 Save Form, Now Ver / Old Ver, current form not loadable by older firmware | Icom, *IC-7610 Firmware Update Information*, V1.10 sheet A7380-9EX-1 (PDF page 10) | confirmed |
| IC-7610 DPD values stored, cleared per band, saved with settings; factory-adjusted from 1.41 | *IC-7610 Firmware Update Information*, V1.41 sheet A7380-12EX, pp. 1–4; *IC-7610 Advanced Manual* A7380-2EX-6a, p. 39 | confirmed |
| IC-7610 Save/Load Setting, file name, ALL/Select, Setting folder in "dat" format | *IC-7610 Advanced Manual* A7380-2EX-6a, §6, pp. 64, 65, 68 | confirmed |
| IC-7610 manual All Reset keys, extended at 1.41 | Icom Japan IC-7610 1.41 release page (4101) | confirmed (official web page; copy not held) |
| IC-7610 adjustment mode | *IC-7610 Service Manual* S-15418XZ-C1, p. 13 | confirmed |
| "V0.9x" marker's meaning | the three sources above | unknown |
| Settings file not an EEPROM image; contents beyond settings | sizes above | superseded: hex records of the logical EEPROM, calibration outside ([sd-card.md](sd-card.md)) |
| IC-7610 434 settings descriptors at `0x2011e248`, stride `0x28` (RAM/width/default/limits/apply-callback); 1.44 vs 1.45 identical except the apply-callback `+4`, no uniform PC shift | an independent static analysis, 24 Nov 2026 (E01, E12) | confirmed (static) |
| IC-7610 native saved `.dat` record `0x1e1c` bytes with an optional negated 16-bit byte-sum at `+0x1e18`, checker `0x2003a8dc`, EEPROM block 3 excluded; a per-record integrity field, not an EEPROM CRC | an independent static analysis, 24 Nov 2026 (E11) | confirmed (static) |

Credits: the IC-7300 EEPROM catalogue and the signature dispatch are jeskko's (icom-emu `notes/`,
MIT); the IC-7300 boot sweep and adjustment block are the 7300 Emulator session's. The IC-9700,
IC-705 and IC-7610 layouts and boot paths come from their Emulator sessions and their
cross-version reports. SQ6EMM's CI-V research (MIT) found the IC-705's service commands. Icom's
manuals and release notices are cited by title and page.
