# IC-705 CI-V commands, read from the firmware

Every CI-V command the IC-705 accepts is listed in a table inside its main firmware image
(see [../common/civ/civ-engine.md](../common/civ/civ-engine.md)). This page is that table, read out
of every IC-705 release held here and set against Icom's own documentation: one row per
(command, sub-command) the firmware will dispatch, what it does, whether Icom documents it, the
release it first appears in, the data lengths and permission bits the firmware enforces, and the
handler that runs it. A second table covers the SET-menu items reached through `1A 05`, which
the firmware keeps in a table of their own. For data formats, read Icom's guide; this page says
what exists and where the firmware deals with it.

## Summary

- **190 entries** in 39 commands, in a table of 41 command slots (`00`-`28`),
  in E1.40 (E1.40 and J1.40 are identical). Behind `1A 05` there are **386 SET-menu items**
  (`0001` to `0386`).
- **Releases scanned:** all 24 held: J1.08, J1.09, and E and J builds of 1.10, 1.11, 1.12, 1.20, 1.24, 1.26, 1.27, 1.30, 1.31, 1.32 and 1.40. E and J builds of one version have identical entries and the same number of `1A 05` items.
- **Documented:** 174 of the 190 entries appear in Icom, *IC-705 CI-V Reference Guide*, A7560-8EX-6 (January 2023);
  16 do not. All of them are the `1A D0`-`E7` service block, which on this radio has 16 codes. The guide lists `1A 05` items `0001` to
  `0385`; the firmware has one more, `0386`, from 1.30 on.
- **Meaning:** 177 rows confirmed (by Icom's documentation or a traced handler), 13 inferred,
  0 unknown.
- **How it was produced:** [`tools/civ_tables.py`](../tools/civ_tables.py), run over the user's
  own decoded images, plus the annotation on this page. To regenerate the raw rows:

  ```
  python3 tools/civ_tables.py history --radio ic705 <dir>/705*.main.bin > ic705-civ.csv
  python3 tools/civ_tables.py dump --radio ic705 <dir>/705E140.main.bin --format json
  ```

  `<dir>` holds one decoded main image per release, named like `705E140.main.bin` or `705J108.main.bin`. The script contains no firmware bytes; it finds the tables
  by their shape (see its header and civ-engine.md).

> **Warning.** Rows marked **Danger** reset the radio, open factory alignment, or write
> calibration. Several need no password. Read
> [../common/civ/undocumented.md](../common/civ/undocumented.md) before sending any of them; the
> safe course is not to.

## How to read the table

- **Bytes**: the command and sub-command as sent after the addresses. A row "`07` (no
  sub-command, or any other)" is the list's fallback: the firmware sends a frame there when the
  byte after the command is missing or matches none of the listed sub-commands, and then treats
  every byte after the command as data. Commands without a list (`00`-`06`, `25`, `26` ...) take
  their data straight after the command byte.
- **In guide**: the page of the 2023 CI-V Reference Guide that lists the entry (printed page numbers),
  or **no**. Where the guide documents values that reach the firmware through a fallback row (the ΔF spans `0E A1`-`A7`), that row is counted as documented.
- **First**: the first release held that has the entry; J1.08 is the earliest held, so it
  means "present from the start of what is held". Where E and J builds gained an entry at different versions, both are named.
- **S/R**: which handlers the row has. S: a set handler, called when the frame carries data of
  an accepted length. R: a read handler, called when the data length equals the read length.
  "-": no handler at all. Such rows are answered NG if sent; most are the frames the radio itself
  sends by transceive (`27 00` scope data, `20 xx 01` DV receive output), which have a row so that
  the numbering stays aligned.
- **Data (set / read)**: the data lengths the firmware enforces, in bytes after the
  sub-command: the minimum and maximum for a set, and the exact length that selects the read
  (usually 0; 3 for `1A 00`, where the channel number comes with the read). "-" means no handler
  of that kind. These come from the flags word; the field positions are read from the lookup
  code of each release.
- **Flags**: the permission and condition bits of the flags word.
  - **N**, **S**, **P**, **b5**, **b6**: as on the IC-9700 (bits 0, 1, 4, 5, 6), with the same
    carriers: N on ordinary commands, S on `1A E1`-`E6`, both on `1A D5`/`D6`, P on `18 00`/`01`,
    b5 on the scan starts, `1A 09` and `27 10`, b6 on `18 00`, `1A D0`, `D1`, `E0`, `E1`. The mode
    and state bytes are tested by the lookup at `0x2001b648` (E1.40). Readings **inferred** as for
    the IC-9700.
  - **b2**: bit 2, carried only by `1C 01` (the tuner). Not tested in the lookup; where it is
    tested has not been traced.
- **Set handler / Read handler**: addresses in E1.40. A third pointer, the read precheck, is in
  the script's output.
- **Conf.**: confirmed (Icom's documentation or a traced handler gives the meaning), inferred
  (from handler behaviour, strings, other radios' guides or SQ6EMM), unknown.

## The commands

| Bytes | Meaning | In guide | First | S/R | Data (set / read) | Flags | Set handler | Read handler | Conf. |
|---|---|---|---|---|---|---|---|---|---|
| `00` | Frequency, sent by transceive (accepted as a set) | yes, p. 3 | J1.08 | S | 1-5 / - | N | `2001d700` | - | confirmed |
| `01` | Mode and filter, sent by transceive (accepted as a set) | yes, p. 3 | J1.08 | S | 1-2 / - | N | `2001dbb8` | - | confirmed |
| `02` | Read band-edge frequencies | yes, p. 3 | J1.08 | R | - / 0 | N | - | `20024e50` | confirmed |
| `03` | Read operating frequency | yes, p. 3 | J1.08 | R | - / 0 | N | - | `20024ef0` | confirmed |
| `04` | Read operating mode and filter | yes, p. 3 | J1.08 | R | - / 0 | N | - | `20024f30` | confirmed |
| `05` | Set operating frequency | yes, p. 3 | J1.08 | S | 1-5 / - | N | `2001d71c` | - | confirmed |
| `06` | Set operating mode (and filter) | yes, p. 3 | J1.08 | S | 1-2 / - | N | `2001dbd0` | - | confirmed |
| `07` (no sub-command, or any other) | Select VFO mode (`07` with no sub-command) | yes, p. 3 | J1.08 | S | 0 / - | N | `2001dd54` | - | confirmed |
| `07 00` | Select VFO A | yes, p. 3 | J1.08 | S | 0 / - | N | `2001ddb4` | - | confirmed |
| `07 01` | Select VFO B | yes, p. 3 | J1.08 | S | 0 / - | N | `2001ddc8` | - | confirmed |
| `07 A0` | Equalise VFO A and VFO B | yes, p. 3 | J1.08 | S | 0 / - | N | `2001dddc` | - | confirmed |
| `07 B0` | Exchange VFO A and VFO B | yes, p. 3 | J1.08 | S | 0 / - | N | `2001de94` | - | confirmed |
| `08` (no sub-command, or any other) | Select memory mode, or a memory channel (no sub-command) | yes, p. 3 | J1.08 | S | 0-2 / - | N | `2001df0c` | - | confirmed |
| `08 A0` | Select memory group | yes, p. 3 | J1.08 | S | 1-2 / - | N | `2001e1ec` | - | confirmed |
| `09` | Memory write | yes, p. 3 | J1.08 | S | 0 / - | N | `2001e430` | - | confirmed |
| `0A` | Memory to VFO | yes, p. 3 | J1.08 | S | 0 / - | N | `2001e4f0` | - | confirmed |
| `0B` | Memory clear | yes, p. 3 | J1.08 | S | 0 / - | N | `2001e568` | - | confirmed |
| `0C` | Read duplex offset | yes, p. 3 | J1.08 | R | - / 0 | N | - | `20024f80` | confirmed |
| `0D` | Set duplex offset | yes, p. 3 | J1.08 | S | 1-3 / - | N | `2001e600` | - | confirmed |
| `0E` (no sub-command, or any other) | Scan: any sub-byte not listed, which is how the documented ΔF span codes `A1`–`A7` arrive | yes, p. 3 (as `0E A1`-`A7`) | J1.08 | S | 1 / - | N | `2001e8a4` | - | confirmed |
| `0E 00` | Stop scan | yes, p. 3 | J1.08 | S | 0 / - | N | `2001e738` | - | confirmed |
| `0E 01` | Start programmed/memory scan | yes, p. 3 | J1.08 | S | 0 / - | N b5 | `2001e83c` | - | confirmed |
| `0E 02` | Start programmed scan | yes, p. 3 | J1.08 | S | 0 / - | N b5 | `2001e86c` | - | confirmed |
| `0E 03` | Start ΔF scan | yes, p. 3 | J1.08 | S | 0 / - | N b5 | `2001e874` | - | confirmed |
| `0E 12` | Start fine programmed scan | yes, p. 3 | J1.08 | S | 0 / - | N b5 | `2001e87c` | - | confirmed |
| `0E 13` | Start fine ΔF scan | yes, p. 3 | J1.08 | S | 0 / - | N b5 | `2001e884` | - | confirmed |
| `0E 22` | Start memory scan | yes, p. 3 | J1.08 | S | 0 / - | N b5 | `2001e88c` | - | confirmed |
| `0E 23` | Start select-memory scan | yes, p. 3 | J1.08 | S | 0 / - | N b5 | `2001e894` | - | confirmed |
| `0E 24` | Start mode-select scan | yes, p. 3 | J1.08 | S | 0 / - | N b5 | `2001e89c` | - | confirmed |
| `0E B0` | Clear select-channel mark | yes, p. 3 | J1.08 | S | 0 / - | N | `2001e9a8` | - | confirmed |
| `0E B1` | Mark as select channel | yes, p. 3 | J1.08 | S | 0-1 / - | N | `2001e9b0` | - | confirmed |
| `0E B2` | Set select-memory scan channel group | yes, p. 3 | J1.08 | S | 1 / - | N | `2001e9f4` | - | confirmed |
| `0E D0` | Scan resume off | yes, p. 3 | J1.08 | S | 0 / - | N | `2001ea98` | - | confirmed |
| `0E D3` | Scan resume on | yes, p. 3 | J1.08 | S | 0 / - | N | `2001eaa0` | - | confirmed |
| `0F` (no sub-command, or any other) | Read split/duplex state (`0F` with no sub-command) | yes, p. 3 | J1.08 | R | - / 0 | N | - | `20024fd0` | confirmed |
| `0F 00` | Split off | yes, p. 3 | J1.08 | S | 0 / - | N | `2001eaa8` | - | confirmed |
| `0F 01` | Split on | yes, p. 3 | J1.08 | S | 0 / - | N | `2001eaa8` | - | confirmed |
| `0F 10` | Simplex | yes, p. 3 | J1.08 | S | 0 / - | N | `2001ed14` | - | confirmed |
| `0F 11` | Duplex minus | yes, p. 3 | J1.08 | S | 0 / - | N | `2001ed1c` | - | confirmed |
| `0F 12` | Duplex plus | yes, p. 3 | J1.08 | S | 0 / - | N | `2001ed24` | - | confirmed |
| `10` | Set/read tuning step | yes, p. 3 | J1.08 | SR | 1 / 0 | N | `2001ed2c` | `200250bc` | confirmed |
| `11` | Set/read attenuator | yes, p. 3 | J1.08 | SR | 1 / 0 | N | `2001ee9c` | `20025128` | confirmed |
| `13 00` | Announce all (S-meter, frequency, mode) | yes, p. 3 | J1.08 | S | 0 / - | N | `2001eddc` | - | confirmed |
| `13 01` | Announce frequency and S-meter | yes, p. 3 | J1.08 | S | 0 / - | N | `2001eddc` | - | confirmed |
| `13 02` | Announce mode | yes, p. 3 | J1.08 | S | 0 / - | N | `2001ee54` | - | confirmed |
| `14 01` | AF level | yes, p. 3 | J1.08 | SR | 1-2 / 0 | N | `2001efb0` | `20025174` | confirmed |
| `14 02` | RF gain | yes, p. 3 | J1.08 | SR | 1-2 / 0 | N | `2001efbc` | `20025190` | confirmed |
| `14 03` | Squelch level | yes, p. 3 | J1.08 | SR | 1-2 / 0 | N | `2001efc8` | `2002519c` | confirmed |
| `14 06` | NR level | yes, p. 3 | J1.08 | SR | 1-2 / 0 | N | `2001efd4` | `200251a8` | confirmed |
| `14 07` | Twin PBT inner | yes, p. 3 | J1.08 | SR | 1-2 / 0 | N | `2001f25c` | `20025360` | confirmed |
| `14 08` | Twin PBT outer | yes, p. 3 | J1.08 | SR | 1-2 / 0 | N | `2001f264` | `20025368` | confirmed |
| `14 09` | CW pitch | yes, p. 4 | J1.08 | SR | 1-2 / 0 | N | `2001eff8` | `200251dc` | confirmed |
| `14 0A` | RF power | yes, p. 4 | J1.08 | SR | 1-2 / 0 | N | `2001f004` | `20025218` | confirmed |
| `14 0B` | MIC gain | yes, p. 4 | J1.08 | SR | 1-2 / 0 | N | `2001f010` | `20025250` | confirmed |
| `14 0C` | Keying speed | yes, p. 4 | J1.08 | SR | 1-2 / 0 | N | `2001f01c` | `2002525c` | confirmed |
| `14 0D` | Notch position | yes, p. 4 | J1.08 | SR | 1-2 / 0 | N | `2001f028` | `20025268` | confirmed |
| `14 0E` | Compressor level | yes, p. 4 | J1.08 | SR | 1-2 / 0 | N | `2001f04c` | `2002529c` | confirmed |
| `14 0F` | Break-in delay | yes, p. 4 | J1.08 | SR | 1-2 / 0 | N | `2001f058` | `200252c8` | confirmed |
| `14 12` | NB level | yes, p. 4 | J1.08 | SR | 1-2 / 0 | N | `2001f064` | `20025370` | confirmed |
| `14 15` | Monitor gain | yes, p. 4 | J1.08 | SR | 1-2 / 0 | N | `2001f088` | `2002537c` | confirmed |
| `14 16` | VOX gain | yes, p. 4 | J1.08 | SR | 1-2 / 0 | N | `2001f094` | `20025388` | confirmed |
| `14 17` | Anti-VOX gain | yes, p. 4 | J1.08 | SR | 1-2 / 0 | N | `2001f0a0` | `20025394` | confirmed |
| `14 19` | Display brightness | yes, p. 4 | J1.08 | SR | 1-2 / 0 | N | `2001f118` | `200253a0` | confirmed |
| `15 01` | Read squelch (noise/S-meter) status | yes, p. 4 | J1.08 | R | - / 0 | N | - | `200253ac` | confirmed |
| `15 02` | Read S-meter | yes, p. 4 | J1.08 | R | - / 0 | N | - | `20025424` | confirmed |
| `15 05` | Read tone/other squelch status | yes, p. 4 | J1.08 | R | - / 0 | N | - | `2002545c` | confirmed |
| `15 07` | Read OVF (overflow) status | yes, p. 4 | J1.08 | R | - / 0 | N | - | `200254a4` | confirmed |
| `15 11` | Read Po meter | yes, p. 4 | J1.08 | R | - / 0 | N | - | `200254e8` | confirmed |
| `15 12` | Read SWR meter | yes, p. 4 | J1.08 | R | - / 0 | N | - | `200254f0` | confirmed |
| `15 13` | Read ALC meter | yes, p. 4 | J1.08 | R | - / 0 | N | - | `200254f8` | confirmed |
| `15 14` | Read COMP meter | yes, p. 4 | J1.08 | R | - / 0 | N | - | `20025500` | confirmed |
| `15 15` | Read Vd meter | yes, p. 4 | J1.08 | R | - / 0 | N | - | `20025508` | confirmed |
| `15 16` | Read Id meter | yes, p. 4 | J1.08 | R | - / 0 | N | - | `20025510` | confirmed |
| `16 02` | Preamp | yes, p. 4 | J1.08 | SR | 1 / 0 | N | `2001f26c` | `20025518` | confirmed |
| `16 12` | AGC time constant | yes, p. 4 | J1.08 | SR | 1 / 0 | N | `2001f2d4` | `2002553c` | confirmed |
| `16 22` | Noise blanker | yes, p. 4 | J1.08 | SR | 1 / 0 | N | `2001f39c` | `2002555c` | confirmed |
| `16 40` | Noise reduction | yes, p. 4 | J1.08 | SR | 1 / 0 | N | `2001f3a8` | `2002556c` | confirmed |
| `16 41` | Auto notch | yes, p. 4 | J1.08 | SR | 1 / 0 | N | `2001f510` | `20025590` | confirmed |
| `16 42` | Repeater tone | yes, p. 4 | J1.08 | SR | 1 / 0 | N | `2001f65c` | `200255b0` | confirmed |
| `16 43` | Tone squelch | yes, p. 4 | J1.08 | SR | 1 / 0 | N | `2001f66c` | `200255d0` | confirmed |
| `16 44` | Speech compressor | yes, p. 4 | J1.08 | SR | 1 / 0 | N | `2001f3e0` | `200255f8` | confirmed |
| `16 45` | Monitor | yes, p. 4 | J1.08 | SR | 1 / 0 | N | `2001f3e8` | `20025608` | confirmed |
| `16 46` | VOX | yes, p. 4 | J1.08 | SR | 1 / 0 | N | `2001f3f0` | `20025620` | confirmed |
| `16 47` | Break-in | yes, p. 4 | J1.08 | SR | 1 / 0 | N | `2001f6d4` | `20025638` | confirmed |
| `16 48` | Manual notch | yes, p. 4 | J1.08 | SR | 1 / 0 | N | `2001f518` | `20025648` | confirmed |
| `16 4B` | DTCS | yes, p. 4 | J1.08 | SR | 1 / 0 | N | `2001f67c` | `20025668` | confirmed |
| `16 4F` | Twin peak filter | yes, p. 4 | J1.08 | SR | 1 / 0 | N | `2001f3f8` | `20025690` | confirmed |
| `16 50` | Dial lock | yes, p. 4 | J1.08 | SR | 1 / 0 | N | `2001f428` | `200256a0` | confirmed |
| `16 56` | DSP IF filter shape (sharp/soft) | yes, p. 4 | J1.08 | SR | 1 / 0 | N | `2001f6fc` | `20025718` | confirmed |
| `16 57` | Manual notch width | yes, p. 4 | J1.08 | SR | 1 / 0 | N | `2001f788` | `20025770` | confirmed |
| `16 58` | SSB transmit bandwidth | yes, p. 4 | J1.08 | SR | 1 / 0 | N | `2001f8ac` | `200257b4` | confirmed |
| `16 5B` | DSQL/CSQL (digital squelch) | yes, p. 4 | J1.08 | SR | 1 / 0 | N | `2001f8d4` | `200257cc` | confirmed |
| `16 5C` | GPS TX mode | yes, p. 4 | J1.08 | SR | 1 / 0 | N | `2001f9a4` | `200257e0` | confirmed |
| `16 5D` | Tone squelch function type | yes, p. 4 | J1.08 | SR | 1 / 0 | N | `2001f9b0` | `200257f0` | confirmed |
| `17` (no sub-command, or any other) | Send CW message (text as data) | yes, p. 4 | J1.08 | S | 1-30 / - | N | `2001fa18` | - | confirmed |
| `18 00` | Power off | yes, p. 4 | J1.08 | S | 0 / - | N P b6 | `2001fb2c` | - | confirmed |
| `18 01` | Power on (needs a run of `FE` first) | yes, p. 4 | J1.08 | S | 0 / - | N P | `2001fbbc` | - | confirmed |
| `19 00` | Read transceiver ID | yes, p. 5 | J1.08 | R | - / 0 | N | - | `20025834` | confirmed |
| `1A 00` | Memory contents | yes, p. 5 | J1.08 | SR | 5-115 / 4 | N | `2001fca8` | `20025844` | confirmed |
| `1A 01` | Band stacking register | yes, p. 5 | J1.08 | SR | 49 / 2 | N | `2001ff38` | `2002592c` | confirmed |
| `1A 02` | Memory keyer contents | yes, p. 5 | J1.08 | SR | 2-71 / 1 | N | `2001ffb0` | `20025970` | confirmed |
| `1A 03` | IF filter width | yes, p. 5 | J1.08 | SR | 1 / 0 | N | `200200e0` | `200259a4` | confirmed |
| `1A 04` | AGC time constant | yes, p. 5 | J1.08 | SR | 1 / 0 | N | `200201b0` | `200259fc` | confirmed |
| `1A 05` | SET-menu item `05 nnnn` (see the 1A 05 section) | yes, p. 5 | J1.08 | SR | 3-66 / 2 | N | `20021c74` | `200261e8` | confirmed |
| `1A 06` | DATA mode (with filter) | yes, p. 14 | J1.08 | SR | 1-2 / 0 | N | `20021cf8` | `20026258` | confirmed |
| `1A 07` | NTP server access | yes, p. 14 | J1.08 | SR | 1 / 0 | N | `20021e34` | `200262b8` | confirmed |
| `1A 08` | Read NTP access result | yes, p. 14 | J1.08 | R | - / 0 | N | - | `200262d0` | confirmed |
| `1A 09` | Read OVF indicator | yes, p. 14 | J1.08 | R | - / 0 | N b5 | - | `200262e8` | confirmed |
| `1A 0A` | Share Pictures | yes, p. 14 | J1.08 | SR | 1 / 0 | N | `20021eac` | `20026350` | confirmed |
| `1A 0B` | Read power-supply type | yes, p. 14 | J1.08 | R | - / 0 | N | - | `200263a8` | confirmed |
| `1A 0C` | RPT MONI (DV repeater monitor) | yes, p. 14 | 1.30 | SR | 1 / 0 | N | `20021f0c` | `20026394` | confirmed |
| `1A D0` | Factory reset: all settings to defaults; no password. **Danger: erases all settings (EEPROM write), no password.** | **no** | J1.08 | S | 0 / - | N b6 | `20021f40` | - | inferred |
| `1A D1` | Sets a service flag kept beside the region code. **Danger: writes a persistent flag beside the region code (EEPROM, inferred).** | **no** | J1.08 | S | 1 / - | N b6 | `20021f54` | - | inferred |
| `1A D2` | D-STAR self-test; password `SX-4075 DV Check` | **no** | J1.08 | S | 16 / - | N | `20021f94` | - | confirmed |
| `1A D3` | Runs a service diagnostic and replies with the result | **no** | 1.20 | S | 0 / - | N | `20021fd8` | - | inferred |
| `1A D5` | Read region (destination) code | **no** | J1.08 | R | - / 0 | N S | - | `200263d8` | inferred |
| `1A D6` | Read an internal measurement, 0-255 | **no** | J1.08 | R | - / 0 | N S | - | `20026428` | inferred |
| `1A D7` | Second adjustment entry; password `EX-4255 Adjust` (14 data bytes, the password's length). **Danger: opens a further adjustment mode, which may write alignment data.** | **no** | 1.20 | S | 14 / - | N | `2002200c` | - | inferred |
| `1A D8` | Read one internal status byte | **no** | 1.20 | R | - / 0 | N | - | `20026450` | inferred |
| `1A E0` | Enter factory alignment mode; password `SX-4075 Adjust`. **Danger: opens alignment mode, whose menu writes calibration.** | **no** | J1.08 | S | 14 / - | N b6 | `20022078` | - | confirmed |
| `1A E1` | Reset/clear variant; data byte must be 0. **Danger: erases settings.** | **no** | J1.08 | S | 0 / - | S b6 | `200220ac` | - | inferred |
| `1A E2` | Select a service sub-mode (6, 7, 8 select alignment steps). **Danger: selects alignment steps.** | **no** | J1.08 | S | 1-2 / - | S | `200220d0` | - | inferred |
| `1A E3` | Select the band/channel the next service operation acts on | **no** | J1.08 | S | 0 / - | S | `2002211c` | - | inferred |
| `1A E4` | Read a minor service value | **no** | J1.08 | R | - / 0 | S | - | `20026468` | inferred |
| `1A E5` | Write a service (calibration) value. **Danger: writes calibration (EEPROM).** | **no** | J1.08 | S | 2-4 / - | S | `2002213c` | - | inferred |
| `1A E6` | Table entry with no handler: always NG | **no** | J1.08 | - | - / - | S | - | - | confirmed |
| `1A E7` | Toggles an audio/DSP option, re-initialising the DSP blocks if it changes (SQ6EMM) | **no** | J1.08 | S | 1 / - | N | `200221ac` | - | inferred |
| `1B 00` | Repeater tone frequency | yes, p. 14 | J1.08 | SR | 2-3 / 0 | N | `20022348` | `20026478` | confirmed |
| `1B 01` | TSQL tone frequency | yes, p. 14 | J1.08 | SR | 2-3 / 0 | N | `20022350` | `20026484` | confirmed |
| `1B 02` | DTCS code and polarity | yes, p. 14 | J1.08 | SR | 2-3 / 0 | N | `20022358` | `20026490` | confirmed |
| `1B 07` | CSQL code (DV) | yes, p. 14 | J1.08 | SR | 1 / 0 | N | `20022424` | `200264b0` | confirmed |
| `1C 00` | TX/RX state (CAT PTT) | yes, p. 14 | J1.08 | SR | 1 / 0 | N | `200224f0` | `200264d0` | confirmed |
| `1C 01` | Antenna tuner off/on/tune | yes, p. 14 | J1.08 | SR | 1 / 0 | N b2 | `20022680` | `200264e4` | confirmed |
| `1C 02` | Transmit frequency monitor (XFC) | yes, p. 14 | J1.08 | SR | 1 / 0 | N | `200226ec` | `200264fc` | confirmed |
| `1C 03` | Read transmit frequency | yes, p. 14 | J1.08 | R | - / 0 | N | - | `20026510` | confirmed |
| `1E 00` | Read number of TX bands | yes, p. 14 | J1.08 | R | - / 0 | N | - | `20026564` | confirmed |
| `1E 01` | Read TX band edges | yes, p. 14 | J1.08 | R | - / 1 | N | - | `20026580` | confirmed |
| `1E 02` | Read number of user TX bands | yes, p. 14 | J1.08 | R | - / 0 | N | - | `200265d4` | confirmed |
| `1E 03` | User TX band edges | yes, p. 14 | J1.08 | SR | 2-12 / 1 | N | `20022728` | `20026644` | confirmed |
| `1F 00` | My call sign (DV) | yes, p. 15 | J1.08 | SR | 12 / 0 | N | `200229dc` | `200266b0` | confirmed |
| `1F 01` | UR/R1/R2 call signs (DV) | yes, p. 15 | J1.08 | SR | 8-24 / 0 | N | `20022aa0` | `200266d4` | confirmed |
| `1F 02` | TX message (DV) | yes, p. 15 | J1.08 | SR | 1-20 / 0 | N | `20022e4c` | `20026730` | confirmed |
| `20 00 00` | Auto DV RX call-sign output on/off | yes, p. 15 | J1.08 | SR | 1 / 0 | N | `20022f30` | `20026768` | confirmed |
| `20 00 01` | DV RX call signs (transceive output) | yes, p. 15 | J1.08 | - | - / - | N | - | - | confirmed |
| `20 00 02` | Read DV RX call signs | yes, p. 15 | J1.08 | R | - / 0 | N | - | `200267a0` | confirmed |
| `20 01 00` | Auto DV RX message output on/off | yes, p. 15 | J1.08 | SR | 1 / 0 | N | `20022f88` | `200267b0` | confirmed |
| `20 01 01` | DV RX message (transceive output) | yes, p. 15 | J1.08 | - | - / - | N | - | - | confirmed |
| `20 01 02` | Read DV RX message | yes, p. 15 | J1.08 | R | - / 0 | N | - | `200267e8` | confirmed |
| `20 02 00` | Auto DV RX status output on/off | yes, p. 15 | J1.08 | SR | 1 / 0 | N | `20022fe0` | `200267f8` | confirmed |
| `20 02 01` | DV RX status (transceive output) | yes, p. 15 | J1.08 | - | - / - | N | - | - | confirmed |
| `20 02 02` | Read DV RX status | yes, p. 15 | J1.08 | R | - / 0 | N | - | `20026830` | confirmed |
| `20 03 00` | Auto DV RX GPS/D-PRS output on/off | yes, p. 15 | J1.08 | SR | 1 / 0 | N | `2002306c` | `20026840` | confirmed |
| `20 03 01` | DV RX GPS/D-PRS data (transceive output; the guide's third byte selects position, object, item or weather) | yes, p. 15 | J1.08 | - | - / - | N | - | - | confirmed |
| `20 03 02` | Read DV RX GPS/D-PRS data (third byte as `0301`) | yes, p. 15 | J1.08 | R | - / 0 | N | - | `20027790` | confirmed |
| `20 04 00` | Auto DV RX D-PRS message output on/off | yes, p. 15 | J1.08 | SR | 1 / 0 | N | `200230f8` | `20026878` | confirmed |
| `20 04 01` | DV RX D-PRS message (transceive output) | yes, p. 15 | J1.08 | - | - / - | N | - | - | confirmed |
| `20 04 02` | Read DV RX D-PRS message | yes, p. 15 | J1.08 | R | - / 0 | N | - | `200268b0` | confirmed |
| `21 00` | RIT frequency | yes, p. 15 | J1.08 | SR | 1-3 / 0 | N | `20023184` | `20027828` | confirmed |
| `21 01` | RIT on/off | yes, p. 15 | J1.08 | SR | 1 / 0 | N | `200232c0` | `20027850` | confirmed |
| `21 02` | ΔTX on/off | yes, p. 15 | J1.08 | SR | 1 / 0 | N | `20023338` | `20027874` | confirmed |
| `22 00` | Send DV data (up to 30 bytes) | yes, p. 15 | J1.08 | S | 1-60 / - | N | `20024354` | - | confirmed |
| `22 01` | Auto DV RX data output | yes, p. 15 | J1.08 | SR | 2 / 1 | N | `200244a4` | `20027898` | confirmed |
| `22 02` | DV data TX setting | yes, p. 15 | J1.08 | SR | 1 / 0 | N | `20024514` | `200278d0` | confirmed |
| `22 03` | DV fast data | yes, p. 15 | J1.08 | SR | 1 / 0 | N | `20024544` | `200278e4` | confirmed |
| `22 04` | DV fast data: GPS data speed | yes, p. 15 | J1.08 | SR | 1 / 0 | N | `20024574` | `200278f8` | confirmed |
| `22 05` | DV fast data: TX delay | yes, p. 15 | J1.08 | SR | 1 / 0 | N | `200245a4` | `2002790c` | confirmed |
| `23 00` | Read GPS position | yes, p. 15 | J1.08 | R | - / 0 | N | - | `20027930` | confirmed |
| `23 01` | GPS select | yes, p. 15 | J1.08 | SR | 1 / 0 | N | `200245e0` | `20027e58` | confirmed |
| `23 02` | Manual position | yes, p. 15 | J1.08 | SR | 15 / 0 | N | `20024624` | `20027e80` | confirmed |
| `24 00 00` | TX output power setting | yes, p. 15 | J1.08 | SR | 1 / 0 | N | `200249b4` | `20027f98` | confirmed |
| `24 00 01` | TX output power for transceive | yes, p. 15 | J1.08 | R | - / 0 | N | - | `20027fd0` | confirmed |
| `25` | Selected/unselected VFO frequency; the `00`/`01` byte is read by the handler | yes, p. 15 | J1.08 | SR | 2-6 / 1 | N | `200233ac` | `20027fe0` | confirmed |
| `26` | Selected/unselected VFO mode and filter; the `00`/`01` byte is read by the handler | yes, p. 15 | J1.08 | SR | 2-4 / 1 | N | `20023448` | `2002805c` | confirmed |
| `27 00` | Scope waveform data | yes, p. 15 | J1.08 | - | - / - | N | - | - | confirmed |
| `27 10` | Scope on/off | yes, p. 15 | J1.08 | SR | 1 / 0 | N b5 | `200234f4` | `200280c0` | confirmed |
| `27 11` | Scope data output on/off | yes, p. 15 | J1.08 | SR | 1 / 0 | N | `2002353c` | `200280d4` | confirmed |
| `27 12` | Main/Sub scope | yes, p. 15 | J1.08 | SR | 1 / 0 | N | `200235b8` | `20028118` | confirmed |
| `27 13` | Single/dual scope | yes, p. 15 | J1.08 | SR | 1 / 0 | N | `200235f4` | `20028124` | confirmed |
| `27 14` | Scope mode (centre/fixed/scroll) | yes, p. 15 | J1.08 | SR | 2 / 1 | N | `20023630` | `20028130` | confirmed |
| `27 15` | Scope span | yes, p. 15 | J1.08 | SR | 2-6 / 1 | N | `20023680` | `20028180` | confirmed |
| `27 16` | Scope edge number | yes, p. 15 | J1.08 | SR | 2 / 1 | N | `20023760` | `200281a0` | confirmed |
| `27 17` | Scope hold | yes, p. 16 | J1.08 | SR | 2 / 1 | N | `200238b4` | `20028218` | confirmed |
| `27 19` | Scope reference level | yes, p. 16 | J1.08 | SR | 4 / 1 | N | `20023910` | `20028244` | confirmed |
| `27 1A` | Scope sweep speed | yes, p. 16 | J1.08 | SR | 2 / 1 | N | `200239d0` | `200282d0` | confirmed |
| `27 1B` | Scope during TX | yes, p. 16 | J1.08 | SR | 1 / 0 | N | `20023a1c` | `200282e8` | confirmed |
| `27 1C` | Scope centre type | yes, p. 16 | J1.08 | SR | 1 / 0 | N | `20023a64` | `200282f8` | confirmed |
| `27 1D` | Scope VBW | yes, p. 16 | J1.08 | SR | 2 / 1 | N | `20023ac0` | `20028308` | confirmed |
| `27 1E` | Scope fixed edge frequencies | yes, p. 16 | J1.08 | SR | 12 / 2 | N | `20023b14` | `20028320` | confirmed |
| `27 20` | Scope marker position (fixed/scroll) | yes, p. 16 | 1.24 | SR | 1 / 0 | N | `20023ca0` | `200283a0` | confirmed |
| `28 00` | Voice TX memory (send T1–T8, or cancel) | yes, p. 16 | J1.08 | S | 1 / - | N | `20023ce0` | - | confirmed |

### Notes on particular entries

- **The service block is the largest of the four radios**: 16 codes, with `D3`, `D7` and `D8`
  arriving at 1.20. The data lengths the table enforces match the passwords exactly: `D2` 16
  bytes (`SX-4075 DV Check`), `D7` 14 (`EX-4255 Adjust`), `E0` 14 (`SX-4075 Adjust`). `D1` takes
  one byte. `E7` is the only `E` code carrying the normal-state bit rather than the service bit,
  so unlike `E1`-`E6` it can be sent without first entering alignment mode (**inferred** from the
  flags).
- **`08`** has a fallback row (memory mode or a channel number, as data) and `08 A0` (memory
  group); the other radios have `08` without a list.
- **`0E` fallback.** As on the IC-9700: the ΔF span codes `0E A1`-`A7` reach the fallback row.
- **Two-byte sub-commands** `20` and `24`, as on the IC-9700.
- **`1C 01`** (tuner) is present, carrying flag bit 2 like the IC-7300's.
- **Commands `F0` and above** are dropped without a reply, as on the IC-9700.

## The `1A 05` SET menu

`1A 05` is one row of the table above, but behind it is a second table. Its set and read
handlers both pass the item number (two BCD bytes) to a lookup (`0x20020254` in E1.40; set handler `0x20021c74`, read handler `0x200261e8`) that
converts it to binary, refuses 0 and anything above a bound, and indexes a table of 4-byte
entries by item number minus one. Each entry holds a parameter byte, a kind and a 16-bit
identifier. Kind 0 items are stored settings, handled by one routine and looked up by the
identifier; kind 1 items have code of their own (in E1.40: `0356`-`0360`); any other kind is answered
NG. The lookup's bound is therefore the highest item the firmware accepts, and the table holds
exactly that many entries. [`civ_tables.py`](../tools/civ_tables.py) reads both by following the
handler's first call. The items this page has identified individually, with their ranges and
firmware defaults, are collected in [civ-set-items.md](civ-set-items.md).

| Version | Highest `1A 05` item | Kind 0 | Kind 1 | Table address (first build at that count) |
|---|---|---|---|---|
| 1.08 | 0362 | 357 | 5 | `202cc09a` (J1.08) |
| 1.12 | 0364 | 359 | 5 | `202cf7be` (E1.12) |
| 1.20 | 0385 | 380 | 5 | `202df8ae` (E1.20) |
| 1.30 | 0386 | 381 | 5 | `202ea506` (E1.30) |

Icom's January 2023 guide lists `0001`-`0385`, the 1.20-1.27 table. 1.30 (October 2022)
added `0386`, a kind-0 item, which the guide does not list although it was printed three months
later. The 1.30 release notes describe log and WLAN changes and the `1F 01` fix, none of them
obviously a new menu item. Meaning **unknown**. The five kind-1 items, `0356`-`0360`, are the NB
level, depth and width and the two VOX delays in the guide.

Item numbers are taken to be kept from release to release, new items being appended, as the
IC-9700's two guide editions and the IC-7300's information sheets show for those radios. Only
one IC-705 guide is held, so this is **inferred** for the IC-705. The identifiers inside the
entries change between releases and cannot be compared across versions.

## How the set grew

| Step | Entries after | Added | `1A 05` items |
|---|---|---|---|
| 1.11 → 1.12 | 185 | — | 362 → 364 |
| 1.12 → 1.20 | 188 | `1A D3`, `1A D7`, `1A D8` | 364 → 385 |
| 1.20 → 1.24 | 189 | `27 20` | unchanged (385) |
| 1.27 → 1.30 | 190 | `1A 0C` | 385 → 386 |

Five entries in 24 releases, all at feature releases: the three service codes `1A D3`, `D7`
and `D8` at 1.20 (the release in which the `EX-4255 Adjust` string first appears), `27 20` with
the scope's scroll mode at 1.24, and `1A 0C` (RPT MONI) at 1.30. The menu grew at 1.12 (+2),
1.20 (+21) and 1.30 (+1). Nothing was removed.

## Where the tables are, release by release

| Release | Command table | Handler table | Lookup function | Slots | Entries | `1A 05` items | `1A 05` table |
|---|---|---|---|---|---|---|---|
| J1.08 | `202cc68c` | `202cc7d4` | `2001ae80` | 41 | 185 | 362 | `202cc09a` |
| J1.09 | `202ce58c` | `202ce6d4` | `2001b054` | 41 | 185 | 362 | `202cdf9a` |
| E1.10 | `202ce93c` | `202cea84` | `2001b0b0` | 41 | 185 | 362 | `202ce34a` |
| J1.10 | `202ce824` | `202ce96c` | `2001b1a4` | 41 | 185 | 362 | `202ce232` |
| E1.11 | `202cf3ec` | `202cf534` | `2001b1dc` | 41 | 185 | 362 | `202cedfa` |
| J1.11 | `202cf304` | `202cf44c` | `2001b2d0` | 41 | 185 | 362 | `202ced12` |
| E1.12 | `202cfdb8` | `202cff00` | `2001b628` | 41 | 185 | 364 | `202cf7be` |
| J1.12 | `202cfcd0` | `202cfe18` | `2001b71c` | 41 | 185 | 364 | `202cf6d6` |
| E1.20 | `202dff0c` | `202e0054` | `2001b640` | 41 | 188 | 385 | `202df8ae` |
| J1.20 | `202dfe24` | `202dff6c` | `2001b734` | 41 | 188 | 385 | `202df7c6` |
| E1.24 | `202e015c` | `202e02a4` | `2001b640` | 41 | 189 | 385 | `202dfafe` |
| J1.24 | `202e0074` | `202e01bc` | `2001b734` | 41 | 189 | 385 | `202dfa16` |
| E1.26 | `202e157c` | `202e16c4` | `2001b63c` | 41 | 189 | 385 | `202e0f1e` |
| J1.26 | `202e1494` | `202e15dc` | `2001b730` | 41 | 189 | 385 | `202e0e36` |
| E1.27 | `202e1584` | `202e16cc` | `2001b63c` | 41 | 189 | 385 | `202e0f26` |
| J1.27 | `202e14a4` | `202e15ec` | `2001b730` | 41 | 189 | 385 | `202e0e46` |
| E1.30 | `202eab68` | `202eacb0` | `2001b5c8` | 41 | 190 | 386 | `202ea506` |
| J1.30 | `202eaa80` | `202eabc8` | `2001b6bc` | 41 | 190 | 386 | `202ea41e` |
| E1.31 | `202eadc0` | `202eaf08` | `2001b61c` | 41 | 190 | 386 | `202ea75e` |
| J1.31 | `202eace0` | `202eae28` | `2001b710` | 41 | 190 | 386 | `202ea67e` |
| E1.32 | `202eeac0` | `202eec08` | `2001b630` | 41 | 190 | 386 | `202ee45e` |
| J1.32 | `202ee9e0` | `202eeb28` | `2001b724` | 41 | 190 | 386 | `202ee37e` |
| E1.40 | `202daa00` | `202dab48` | `2001b648` | 41 | 190 | 386 | `202da39e` |
| J1.40 | `202da920` | `202daa68` | `2001b73c` | 41 | 190 | 386 | `202da2be` |

The "lookup function" is the start of the function that indexes the command table (its literal
pool holds the table's address); civ-engine.md's dispatch addresses for the IC-9700 are the bound
test inside it. Slots are taken from the lookup's bound compare and confirmed by the handler
table's address in the same literal pool.

## Cross-check against civ-engine.md

- **Counts agree.** civ-engine.md and command-reference.md give 185 entries at J1.08 and E1.10,
  rising to 190 at 1.40, in 41 slots; the additions per release match the table above.
- **Addresses agree.** All 24 command-table addresses in civ-engine.md match, as do the E1.40 and
  J1.40 lookup functions (`0x2001b648`, `0x2001b73c`) and the handler table at +0x148.
- **`1A 05` maximum.** command-reference.md has "about 0385". The firmware's figure is 386 from
  1.30 (385 in 1.20-1.27, 364 in 1.12, 362 before), and the guide's is 0385.

## Disagreements and open points

- **`1A 05 0386`**: undocumented, meaning unknown.
- **What `EX-4255` is** (the `D7` password) is still unidentified.
- **The P, b2, b5 and b6 readings** are inferred from the entries that carry them.
- **Not sent to a radio.** The meanings of documented rows rest on the guide; SQ6EMM's real-radio
  evidence covers `E0` only.

## Evidence

| Claim | Source | Confidence |
|---|---|---|
| Entries, sub-command lists, data lengths, flags and handler addresses in all 24 releases | `tools/civ_tables.py` over the 24 decoded main images (this page, 22 Nov 2026) | confirmed (static) |
| Flag-field positions and permission tests | lookup function `0x2001b648` (E1.40) | confirmed (static) |
| Meanings and "In guide" column | Icom, *IC-705 CI-V Reference Guide*, A7560-8EX-6 (January 2023), pp. 3-16 | confirmed |
| `1A 05` lookup, bound and entry layout; `0386` at 1.30 | `0x20020254` and the `1A 05` handlers (E1.40); the script over all 24 releases | confirmed (static) |
| 1.30 release date and changes | Icom's download page for 705E130 (text held with the firmware) | confirmed |
| Service-code meanings | SQ6EMM, `UNDOCUMENTED_CIV.md`; [undocumented.md](../common/civ/undocumented.md) | SQ6EMM's reading; `E0` confirmed by SQ6EMM on hardware |
| Table addresses per release | [civ-engine.md](../common/civ/civ-engine.md) | confirmed; agrees with this page |

Credits: the two-table design of the CI-V engine, the handler-row layout and the first reading of
the flags word are jeskko's IC-7300 work (icom-emu, MIT). The numbering and first description of
the `1A D0`-`E7` service codes are SQ6EMM's (MIT). SQ6EMM also confirmed `1A E0` on a real IC-705. The IC-705 table addresses were first read for civ-engine.md by the Icom Docs session. Command meanings are
summarised from Icom's documentation, not copied.
