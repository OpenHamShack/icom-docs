# Undocumented CI-V commands

> **Warning.** Several commands on this page reset the radio, put it into factory alignment
> mode, write calibration data or flags kept beside the region code, or arm a change of the
> Ethernet MAC address. Some need no password. A wiped settings store can be restored from an SD-card settings
> file; misaligned calibration generally cannot be put right without test equipment and the
> original values. SQ6EMM lost his radio's settings by probing these codes blind. Do not send
> any write or action command here to a radio you care about. If you must, back up the EEPROM
> itself first (an SD settings save does not hold calibration: on the IC-9700 that is now read
> from the firmware, and on the others it is not known to), and treat the reads as the only safe
> part. On the IC-9700 only `1A D5` and `1A D6` are reads that need no key (see "The IC-9700's
> service block: what is safe").

Each radio's firmware holds a table of every CI-V command it accepts (see
[civ-engine.md](civ-engine.md)). Comparing that table with Icom's published guides leaves a
short list of commands that work but are not published. Almost all of them sit in one place:
sub-commands `D0` to `E7` of command `1A`, a factory service block present on all four
radios. The rest are command `2A` on the IC-7300 and IC-7610, and two or three stray
sub-commands. This page lists them per radio with the evidence for each, marks what they do
as far as it is known, and says which are dangerous. Nothing here was sent to a real radio
by us. The only real-radio evidence is SQ6EMM's, on an IC-705.

See also: [command-reference.md](command-reference.md) (the documented set),
[../hardware/debug-access.md](../hardware/debug-access.md). Each radio's full list, with the
undocumented rows marked, is in [../../ic7300/civ-commands.md](../../ic7300/civ-commands.md),
[../../ic9700/civ-commands.md](../../ic9700/civ-commands.md),
[../../ic705/civ-commands.md](../../ic705/civ-commands.md) and
[../../ic7610/civ-commands.md](../../ic7610/civ-commands.md).

## The `1A` service block

### Which codes each radio has

From each radio's command table (7300 1.42, 9700 E1.50, 705 E1.40, 7610 1.45). "Set" and
"read" say which handler slots the firmware fills: a set-only code acts and answers OK/NG, a
read-only code returns data. "Accepted in" is inferred from the permission bits in the handler
flags (see "How sure is 'accepted in'" below).

| Code | 7300 | 9700 | 705 | 7610 | Kind | Accepted in | What it does | Risk |
|---|---|---|---|---|---|---|---|---|
| `D0` | yes | yes | yes | yes | set | normal state | **Factory reset.** All settings to defaults. No password. | **High: erases all settings (EEPROM write)** |
| `D1` | yes | — | yes | yes | set | normal state | Sets a service/test flag kept beside the region code; needs an internal permission bit | **High: writes a persistent flag (EEPROM, inferred)** |
| `D2` | — | yes | yes | — | set | normal state | D-STAR self-test; password `<model> DV Check` | medium: test mode |
| `D3` | yes | — | yes (from 1.20) | yes | set | normal state | Runs a service diagnostic and replies with the result | medium |
| `D5` | yes | yes | yes | yes | read | normal and service | Reads the region (destination) code | none: read |
| `D6` | yes | yes | yes | yes | read | normal and service | Reads an internal measurement, 0–255 | none: read |
| `D7` | — | yes (from 1.50) | yes (from 1.20) | yes (after 1.30) | set | normal state | 9700 and 7610: **arm a write of the Ethernet MAC address**, password `<model> MAC Write`; the frame carries the password only, and the handler sets a flag rather than storing an address. 705: a second adjustment, password `EX-4255 Adjust` | **High: arms a change of the network identity (MAC), or opens alignment** |
| `D8` | — | — | yes (from 1.20) | — | read | normal state | Reads one internal status byte | none: read |
| `E0` | yes | yes | yes | yes | set | normal state | **Enters factory alignment mode**, password `<model> Adjust`. The on-screen service menu opens | **High: the alignment menu writes calibration** |
| `E1` | yes | yes | yes | yes | set | service state | A second reset/clear variant; a data byte must be 0 | **High: erases settings** |
| `E2` | yes | yes | yes | yes | set | service state | Selects a service sub-mode; values 6, 7 and 8 select alignment steps | **High: alignment** |
| `E3` | yes | yes | yes | yes | set | service state | Selects the band or channel the next service operation acts on | medium: steers `E5` |
| `E4` | yes | yes | yes | yes | read | service state | Reads a minor service value | none: read, but only after `E0` |
| `E5` | yes | yes | yes | yes | set | service state | **Writes a service (calibration) value** at an address given in the command | **High: writes calibration (EEPROM)** |
| `E6` | yes | yes | yes | yes | none in the table | 9700: service | Listed in the table with no handler. On the IC-9700 the dispatcher intercepts it in adjust mode as a read and write window on the calibration record (below); whether the other radios intercept it is unknown | 9700: **High: writes calibration (EEPROM)**; others unknown |
| `E7` | — | yes (read) | yes (set) | — | 9700: read; 705: set | 9700: service; 705: normal | 705: toggles an audio/DSP option, re-initialising the DSP blocks if it changes. 9700: a read, meaning unknown | 705: medium |

Totals: IC-7300 12 codes, IC-9700 13, IC-705 16, IC-7610 13. Codes `D4`, `D9`–`DF` and
`E8`–`EF` are not in any of the four tables. The IC-905 (not covered here) has `D9`, `DA` and
`E9`, per SQ6EMM.

The "What it does" column is SQ6EMM's reading of the handlers, except where the evidence
column below says it was checked here.

### Passwords

The password is sent as the data bytes after the sub-command. A wrong or missing password
returns NG and does nothing. Each is a fixed ASCII string compared over its full length.

| Radio | `D2` | `D7` | `E0` |
|---|---|---|---|
| IC-7300 | — | — | `SX-3765 Adjust` |
| IC-9700 | `SX-3913 DV Check` | `SX-3913 MAC Write` | `SX-3913 Adjust` |
| IC-705 | `SX-4075 DV Check` | `EX-4255 Adjust` | `SX-4075 Adjust` |
| IC-7610 | — | `SX-3864 MAC Write` | `SX-3864 Adjust` |

The IC-705 image also holds `AH-705 Adjust`, the tuner's alignment item. It appears as a menu
label and is not tied to a CI-V code. `EX-4255` first appears in 705 1.20, the release that
added `D7`. What EX-4255 is has not been identified.

Publishing these strings adds little risk: they have been public in SQ6EMM's notes since 2026,
and the dangerous code, `D0`, needs no password at all.

### How the codes were tied to their actions on the IC-9700

The earlier community analysis could not tie the sub-command bytes to their handlers. It found
the password-checking handlers as rows of a 16-byte table but saw no `D0`–`EF` decode, and so
left the numbering unverified. The command table settles it. Each `(command, sub-command)`
entry selects a row of the handler table by position: the row number is the command's base
index plus the sub-command's position in its list. For `1A` on the IC-9700 E1.50 the base is
`0x6a`. The rows then fall exactly on the handlers the earlier work had found:

| Sub | Row | Handler | What the handler does |
|---|---|---|---|
| `D0` | `0x77` | `0x20017078` | calls the service-state routine `0x2006c2f0` with 3; no string compare |
| `D2` | `0x78` | `0x2001708c` | compares 16 bytes with `SX-3913 DV Check` |
| `D5`, `D6` | `0x79`, `0x7a` | read handlers only | the two "non-service rows" the earlier work saw between DV Check and MAC Write |
| `D7` | `0x7b` | `0x200170d0` | refuses if byte 6 of the CI-V context (`0x20410054`) is 1; compares the 17 data bytes with `SX-3913 MAC Write`; on a match sets one byte (`0x20410681`) to 1 and answers OK |
| `E0` | `0x7c` | `0x20017118` | compares 14 bytes with `SX-3913 Adjust`, then calls `0x2006c2f0` with 1 |

So on the IC-9700 the numbering SQ6EMM reported is confirmed from the firmware, and `D7` is
the MAC write, not a second adjustment. Earlier versions of this page said the `D7` handler
"stores frame bytes into a configuration structure". It does not: the table allows exactly 17
data bytes, the length of the password, so no address travels in the frame, and the handler
only sets a flag. The flag is cleared in the power sequence (`0x2006a0c8`) and read at
`0x201f9a04`, which has not been identified. `D7` therefore **arms** a MAC write; how the new
address then arrives is unknown. It stays high-risk because what it arms is a change of the
radio's network identity. The IC-7610's `D7` (`SX-3864 MAC Write`, also exactly 17 bytes) very
probably works the same way (**inferred**). On the other three radios the codes are confirmed from
their tables, and the passwords from their strings, but the row-to-password link has not been
traced.

### The IC-9700's service block: what is safe

The 9700 Emulator session mapped every `1A D0`–`E7` handler in E1.50, first for a study of
whether stock firmware can back up the EEPROM (icom-emu `machines/ic9700/notes/eeprom-backup.md`,
commits `c261fab`, `ac48470`), then in its firmware study (`machines/ic9700/notes/firmware/04-civ.md`
§8 and `05-settings-eeprom-cal.md` §7, commit `97d124a`). The reads were sent to the emulator
over USB CI-V; nothing was sent to a radio. The backup note keeps the service-command passwords
out of its text and this section adds none; the `<model> Adjust` strings are in the table above.

| Code | Gate on the IC-9700 | What it does | Safe? |
|---|---|---|---|
| `D0` | **none: no password** | **All Reset**: restarts the radio into the reset path, which defaults every setting and clears the memories and lists (it keeps the calibration, the MAC and the destination) | **No.** Destroys everything not saved to a card, from one unguarded frame |
| `D2` | password | D-STAR self-test | no: a test mode |
| `D5` | none | reads the destination record as six one-nibble bytes (`00`–`0F`) | **yes: read** |
| `D6` | none | reads one ADC channel, scaled from 0–1023 to 0–255, as two BCD bytes | **yes: read** |
| `D7` | password; refused over the LAN | arms the MAC-address write (from 1.50) | no |
| `E0` | password | restarts into adjust mode | **No**: the doorway to every write below |
| `E1` | adjust mode only | leaves adjust mode without saving: reloads settings and calibration from the EEPROM | no harm in itself, but only reachable after `E0` |
| `E2` | adjust mode only | selects an adjust item (`0000`–`0255`); 6–9 start test sequences | **No**: test sequences drive the hardware |
| `E3` | adjust mode only | runs the selected item's action (the routine is not fully read) | **No**: it changes service state, and many adjust items transmit (inferred) |
| `E4` | adjust mode only | reads the adjust state | read, but only after `E0` |
| `E5` | adjust mode only | **writes a calibration value**: an item index and a 16-bit value | **No** |
| `E6` | adjust mode only | a read **and write** window of 1–16 bytes (`addr + len` ≤ `0xce`) on the RAM copy of the 206-byte calibration record at `0x20482d23`; a write is copied in and `cal_save(1)` stores the whole record at EEPROM `0x3fd00` | **No**: writes calibration |
| `E7` | adjust mode only | reads an ADC for the band of the current item (the thermistor items) | read, but only after `E0` |

So **`1A D0` is the one to fear**: it needs no password and erases settings and memories at
once. **`1A E5` and `E6` write the alignment, and `E2` and `E3` change the service state** (the
backup note groups `E5`, `E2` and `E3` as the calibration and service-state writes); `E2` can
also start test sequences. None of them works without `E0` first, but `E0`'s password has been public since SQ6EMM's notes.
**`1A D5` and `1A D6` are the only reads that need no key, and neither returns EEPROM contents**:
one region record and one live measurement. So the service block is not a backup route on stock
firmware, and calibration cannot be read out without entering adjust mode, where a wrong byte
rewrites it ([../../ic9700/eeprom.md](../../ic9700/eeprom.md)). In adjust mode every ordinary
command answers `FA`, so a controller left running will see the radio go silent.

The study corrects several readings in this page's first table for the IC-9700: `E1` takes no
data and is a reload, not "a second reset" that erases settings; `E2` selects any adjust item,
not only 6–8; `E3` runs an item rather than choosing a band; `E5` takes an item index and a
value, not an address; `E6` is the calibration window, not a no-op (**confirmed (static, E1.50)**,
and since 24 Nov 2026 agreed by the backup note at `4b5377b`); `E7` is the thermistor ADC.
SQ6EMM's readings for the IC-705 and IC-7610 are left as they are, since those images have not
been re-read.

### How sure is "accepted in"

Every handler-table row starts with a flags word. jeskko's IC-7300 work found that the
dispatcher checks it against the radio's current mode before calling the handler. Across all
four radios its two low bits fall into a clean pattern:

- `1`: every ordinary command, and `D0`–`D3`, `D7`, `D8`, `E0`.
- `2`: `E1`–`E6` (and `E7` on the 9700).
- `3`: only `D5` and `D6`.

The natural reading is bit 0 = "allowed in normal operation", bit 1 = "allowed in service
state". That fits the design: `E0` is the door into the service state, and the `E` codes that
act on alignment work only once inside. On the IC-7610 the same two bits follow the same
pattern with bit 3 also set. **Inferred, not run** on the other radios. On the IC-9700 the
firmware study read the dispatcher and confirms it: in normal state only bit-0 commands are
taken, in adjust mode only bit-1 commands, so `E1` cannot be sent cold, and SQ6EMM's "unprotected
resets `D0` and `E1`" overstates `E1` (**confirmed (static)**; the emulator answered `E4` and
`E7` with NG outside adjust mode). `D0` remains unprotected either way. `E6` is a special case:
its table row has no handlers, and `civ_dispatch` intercepts it after the adjust-mode gate and
before the handler lookup (E1.50 `civ_is_1a_e6` `0x2000fa14`, window `0x2000f888`), which is why
a reading of the table alone took it for a no-op. Whether the IC-7300, IC-705 and IC-7610
dispatchers intercept `E6` the same way is unknown: their tables show the same empty slot, and
their dispatchers have not been read for it.

## Command `2A`

Outside the `1A` block, the clearest undocumented command is `2A`. It is past the end of the
IC-9700 and IC-705 tables, so those radios refuse it before the lookup.

| Radio | Subs | Since | What is known |
|---|---|---|---|
| IC-7300 | `01` | 1.42 | Handler `0x20010710` (1.42). Two data bytes: one arms, sharing the tuner's frequency and TX-state check with the documented `1C 01`; the other engages, calling the same tuner-engage routine as `1C 01`. Refused above 60 MHz. Its own state machine. jeskko read it as a factory shortcut. It arrived in 1.42, the release whose notes add IC-PW2 linked tuning, so it is more likely the amplifier link (**inferred**). |
| IC-7610 | `00`, `01`, `02` | after 1.30, by 1.44 | SQ6EMM: `00` reads and writes 13-byte VFO/frequency records, a ring of four; `01` extended antenna/tuner control; `02` a further sub-level. Only `00` has a read handler. An independent static analysis, 24 Nov 2026, confirms the ring: the `2A 00` record (`0x20116a78`) copies 13-byte records and wraps the index at four, and the producer (`0x200163f8`) builds records of VFO state, read out at `0x20016470`. It did **not** find `2A 00` taking an arbitrary incoming 13-byte record into the ring, so the ring and readout are confirmed (static) but the **write** half of SQ6EMM's reading is unconfirmed (inferred). |

**Risk: medium to high.** `2A 01` on the IC-7300 drives the same hardware as a tuner start, and
a tuner start transmits a carrier to tune. Treat it as a transmit command.

## Smaller items

| Item | Radio | Since | Status |
|---|---|---|---|
| `1C 05` | IC-7610 | after 1.30, by 1.44 | Read-only, absent from Icom's September 2025 IC-7610 guide (which lists `1C 00`–`1C 04` only). An independent static analysis, 24 Nov 2026, found it **aliases the `1E 00` record-count reader**: `1C 05` and `1E 00` share capability index 135 (`0x201168c8`), so it reads the same count. Undocumented, meaning now inferred. |
| `1A D7` | IC-9700 | 1.50 | The MAC write (service block, above). Icom's IC-9700 guide A7508-3EX-4 documents every other command added after launch (`1A 0B` at 1.20, `27 20` at 1.30, `1A 0C` at 1.40), so `1A D7` is the only IC-9700 addition left undocumented. |

`16 66`, listed here in earlier versions as "meaning unknown", is **documented**: Icom's 1.42
notice for the IC-7300 and the 1.41 notice for the IC-7610 both add it as "Send/read the TX
Inhibit function" (`00` off, `01` on), part of the IC-PW2 Transmitter Lockout feature, and the
September 2025 IC-7610 guide lists it. The 1.42 IC-7300 notice mentions no other CI-V change,
so `2A 01`, which arrived in the same release, remains undocumented.

## Community claims that turned out to be documented

SQ6EMM's list of undocumented commands includes several that Icom's current guides do list,
per the CIV-reference cross-check. They are documented, not hidden:

| Claim | Status |
|---|---|
| IC-9700 `28 00` is a band/preset recall | `28` is voice-TX memory in the current guide. The 9700 table has `28 00`. An overload was not seen. |
| IC-9700 `1C 02`/`1C 03` undocumented, `1C 01` "read TX frequency" absent | `1C 02` (XFC) and `1C 03` (read TX frequency) are documented. `1C 01` is the tuner, absent because the 9700 has none. |
| IC-9700 `0D` is a memory/bank operation | `0D` sets the duplex offset; documented. |
| IC-705 `24`, `28` | Both documented (transmit power setting; voice-TX memory). |
| IC-7300 and IC-7610 `16 66` meaning unknown (this page, earlier) | TX Inhibit, documented in Icom's 1.42 (7300) and 1.41 (7610) notices and the IC-7610 guide. |
| IC-9700 `1A 0B`, `1A 0C`, `27 20`, `1A 09`, `1A 0A`, `28 00` | All in the IC-9700 guide A7508-3EX-4. |
| IC-7610 `1A 0B` | I/Q output on/off (Main or Sub) on [USB 2]; in Icom's *IC-7610 I/Q Output Reference Guide* A7380-10EX, though not in the CI-V guide. Accepted only on [USB 2]. An independent static analysis, 24 Nov 2026, read the handler (`0x20012fa8`, record `0x20116778`): it takes value 0, 1 or 2 and writes `(0,0)`, `(1,0)` or `(1,1)` to `0x202002c2`/`+1` through the setter `0x2004a9d4` — software state, not a direct FT601 register write, and the label does not by itself prove the emitted data format (confirmed, static). |

## Disagreements and open points

- **`D7` on the IC-705.** SQ6EMM calls the 705's `D7` a secondary adjustment
  (`EX-4255 Adjust`), the 7610 note calls the 7610's `D2` the MAC write, and the CIV-reference
  note first had `D7` as the IC-7610's alone. The tables say: `D7` exists on the 9700, 705 and
  7610; the 7610 has no `D2`; the 9700's `D7` is the MAC write (confirmed above). The 7610's
  `D7` is the MAC write by password evidence. The 705's by its string.
- **The IC-9700 MAC write arrived only at 1.50.** The 9700 has had a LAN port since launch, so
  earlier units had their MAC written some other way, probably at the factory over a path that
  is not CI-V.
- **`1A` service rows "of the `1A 05` SET table".** The CIV-reference note describes the
  service handlers as rows of the SET-menu table near `0x202e9000`. They are rows of the CI-V
  handler table at `0x202e8f94`, which every command uses. The SET menu is decoded inside the
  `1A 05` handler.
- **What `E5` writes (resolved for the IC-9700).** SQ6EMM says a service value addressed by a
  byte. On the IC-9700 it is an adjust-item index and a 16-bit value, stored into the
  calibration record by the item's save path. The IC-705 and IC-7610 are not traced.
- **What `D6` measures.** On the IC-9700, one ADC channel scaled to 0–255 (study 04). icom-emu's
  backup note says "the maximum of three live ADC channels"; study 04, which read the handler in
  full, is followed. Which input the channel is has not been named.
- **`E1` reachable cold (resolved for the IC-9700).** It is not; see "How sure is 'accepted in'".
- **`E6` a no-op or a window (resolved for the IC-9700).** This page, the backup note and study
  05's command list called it a table entry with no handler; study 04's dispatcher reading
  (checked by its verifier) showed the calibration window. Settled 24 Nov 2026: the IC-9700
  session traced the dispatcher in E1.50 and corrected the backup note (icom-emu
  `machines/ic9700/notes/eeprom-backup.md` at `4b5377b`); study 04 was right. The handlers in the
  table slot are null, but the dispatcher special-cases `E6` once adjust mode is on, reads or
  writes 1–16 bytes of the calibration work copy, and on a write saves the 206-byte record to
  `0x3fd00`. **Confirmed (static, E1.50)**: read from the code by two separate passes; it has not
  been sent in the emulator, because it is reachable only after `1A E0`. Whether the other
  radios' `E6` is intercepted the same way is unknown.

## Evidence

| Claim | Source | Confidence |
|---|---|---|
| Service-block codes per radio, set/read slots, flags | table and handler-table read: 7300 1.42 (and 1.11), 9700 E1.50, 705 E1.40 (and E1.10), 7610 1.45 (Icom Docs session, 22 Nov 2026) | confirmed (static) |
| Additions by release (705 `D3`/`D7`/`D8` at 1.20; 9700 `D7` at 1.50) | as above, all 24 IC-705 builds; icom-emu `machines/ic9700/notes/firmware-versions-diff.md` §5 | confirmed |
| Password strings and their presence per version | strings in each decoded image (7300 1.11, 1.42; 705 E1.10, E1.40; 7610 1.45); `CIV-reference.md` §4.1 | confirmed |
| 9700 handler behaviour (string compares, service-state routine 1 and 3) | internal reverse-engineering notes | confirmed (static); its "MAC store" reading superseded (see `D7` above) |
| 9700 sub-code to handler mapping | row arithmetic on the E1.50 tables, this page | confirmed (static) |
| Meanings of `D1`, `D3`, `D5`, `D6`, `D8`, `E1`–`E5`, `E7` | SQ6EMM, `UNDOCUMENTED_CIV.md` (ic705-ic9700-ic905 repo, a91231f; ic7610 repo, f950094) | SQ6EMM's reading; re-traced for the IC-9700 only (next rows) |
| IC-9700 `D0`–`E7`: gates, actions, `E6` window, permission check; `D0` keeps calibration, MAC, destination | icom-emu `machines/ic9700/notes/firmware/04-civ.md` §3, §8 and verifier items 15–16; `05-settings-eeprom-cal.md` §7 (commit `97d124a`) | confirmed (static) |
| IC-9700 `E6` intercepted by the dispatcher in adjust mode; a calibration read and write window; a write saved to `0x3fd00` | icom-emu `machines/ic9700/notes/eeprom-backup.md` (commit `4b5377b`); `firmware/04-civ.md` §8 (commit `97d124a`) | confirmed (static, E1.50); not sent in the emulator |
| IC-9700 `D5`/`D6` the only key-free reads, neither an EEPROM read; `E0` refused without its password; `E4`/`E7` refused outside adjust mode | icom-emu `machines/ic9700/notes/eeprom-backup.md` (commits `c261fab`, `ac48470`) | confirmed (static + emulator) |
| `E0` opens the service menu on a real IC-705; blind probing wiped a radio | SQ6EMM, as above; IC-705 session handover, 22 Nov 2026, §4 | confirmed by SQ6EMM on hardware |
| Permission-bit meaning | flags pattern across the four tables; dispatcher behaviour per icom-emu `notes/kernel-rtos.md:182-185` | inferred |
| IC-7300 `2A 01` handler and tuner path | icom-emu `notes/kernel-rtos.md:177-198` (jeskko) | confirmed (static, 1.42) |
| `2A 01` arrived at 1.42; IC-PW2 linkage in 1.42 | table read of all ten 7300 releases; `machines/ic7300/notes/firmware-versions-diff.md` §3 (1.42 row) | confirmed; tie inferred |
| IC-7610 `2A` sub meanings | SQ6EMM, ic7610 `UNDOCUMENTED_CIV.md` | SQ6EMM's reading |
| IC-7610 `2A 00` ring of four 13-byte VFO records and readout (`0x20116a78`, `0x200163f8`, `0x20016470`); arbitrary record writes not shown | an independent static analysis, 24 Nov 2026 (B12) | confirmed (static) for the ring/readout; the write half inferred |
| IC-7610 `1A 0B` handler writes `(0,0)/(1,0)/(1,1)` to `0x202002c2`/`+1` (`0x20012fa8`, `0x2004a9d4`); software state, not an FT601 register | an independent static analysis, 24 Nov 2026 (B3) | confirmed (static); emitted data format not proved by the label |
| IC-7610 `2A`, `1C 05`, `1A D7` absent in 1.30, present in 1.44 | [../../ic7610/civ-commands.md](../../ic7610/civ-commands.md) ("How the set grew") | confirmed (static) |
| IC-9700 `D7` arms a flag; 17-byte limit; flag cleared and read elsewhere | [../../ic9700/civ-commands.md](../../ic9700/civ-commands.md) (notes on `1A D7`); handler `0x200170d0` (E1.50) | confirmed (static); the reader at `0x201f9a04` unknown |
| IC-7610 `1A 0B` documented | Icom, *IC-7610 I/Q Output Reference Guide* A7380-10EX (2018), p. 8; [../../ic7610/civ-commands.md](../../ic7610/civ-commands.md) | confirmed |
| `16 66` not in the 2021 manual | IC-7300 Full Manual (English), 2021 edition, pp. 19-3 to 19-4 (PDF pages 161-162) | confirmed |
| `16 66` = TX Inhibit, added at IC-7300 1.42; the only CI-V change in that notice | Icom, *IC-7300 Firmware Update Information*, V1.42 sheet (A7292-13EX), p. 1 | confirmed |
| `16 66` = TX Inhibit on the IC-7610 (1.41), with `16 67` DPD and `1A 05 0310` IC-PW2 Dual Connection | Icom, *IC-7610 Firmware Update Information*, V1.41 sheet (A7380-12EX), p. 5; *IC-7610 CI-V Reference Guide* A7380-7EX-4 (Sep 2025), printed pp. 4, 8 | confirmed |
| IC-7610 guide has `1C 00`–`04` only | A7380-7EX-4, printed p. 9 | confirmed |
| IC-9700 additions after launch documented, `1A D7` absent | Icom, *IC-9700 CI-V Reference Guide* A7508-3EX-4 (Mar 2023), printed pp. 11–12 | confirmed |
| Community claims resolved as documented | `CIV-reference.md` §4.0 rows 10-12, §4.3 | confirmed (secondary) |

Credits: the `1A` service block was found and first described by SQ6EMM (MIT), who also
confirmed `E0` on a real IC-705. The IC-9700 handler analysis and the cross-check of
SQ6EMM's claims are GM4BRI's CIV-reference work; the full IC-9700 safety map is the 9700 Emulator
session's. The IC-7300 `2A` handler is jeskko's
(icom-emu, MIT). The per-radio tables and the 9700 row mapping were read for this page.
