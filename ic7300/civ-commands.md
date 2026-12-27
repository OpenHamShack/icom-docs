# IC-7300 CI-V commands, read from the firmware

Every CI-V command the IC-7300 accepts is listed in a table inside its main firmware image
(see [../common/civ/civ-engine.md](../common/civ/civ-engine.md)). This page is that table, read out
of every IC-7300 release held here and set against Icom's own documentation: one row per
(command, sub-command) the firmware will dispatch, what it does, whether Icom documents it, the
release it first appears in, the data lengths and permission bits the firmware enforces, and the
handler that runs it. A second table covers the SET-menu items reached through `1A 05`, which
the firmware keeps in a table of their own. For data formats, read Icom's guide; this page says
what exists and where the firmware deals with it.

## Summary

- **143 entries** in 33 commands, in a table of 43 command slots (`00`-`2A`, with `29` empty),
  in 1.42. Behind `1A 05` there are **217 SET-menu items**
  (`0001` to `0217`).
- **Releases scanned:** all 10 held: 1.11, 1.12, 1.13, 1.14, 1.20, 1.21, 1.30, 1.40, 1.41 and 1.42 (releases before 1.11 are not held). The IC-7300 has one build per version.
- **Documented:** 130 of the 143 entries appear in Icom, *IC-7300 Full Manual*, A7292-4EX-11 (August 2021), section 19 and the 1.40-1.42 information sheets (*IC-7300 Firmware Update Information*, 2024);
  13 do not. Twelve are the `1A D0`-`E6` service block; the other is `2A 01`. The guide lists `1A 05` items `0001` to
  `0217`; the firmware has the same, `0217`, from 1.41.
- **Meaning:** 132 rows confirmed (by Icom's documentation or a traced handler), 11 inferred,
  0 unknown.
- **How it was produced:** [`tools/civ_tables.py`](../tools/civ_tables.py), run over the user's
  own decoded images, plus the annotation on this page. To regenerate the raw rows:

  ```
  python3 tools/civ_tables.py history --radio ic7300 <dir>/*/main.bin > ic7300-civ.csv
  python3 tools/civ_tables.py dump --radio ic7300 <dir>/1.42/main.bin --format json
  ```

  `<dir>` holds one directory per release named like `1.42`, each holding the decoded main body as `main.bin` (icom-emu `tools/icom_fw` writes it as `body.bin`; rename or pass `1.42=<path>`). The script contains no firmware bytes; it finds the tables
  by their shape (see its header and civ-engine.md).

> **Warning.** Rows marked **Danger** reset the radio, open factory alignment, or write
> calibration or the network MAC address. Several need no password. Read
> [../common/civ/undocumented.md](../common/civ/undocumented.md) before sending any of them; the
> safe course is not to.

## How to read the table

- **Bytes**: the command and sub-command as sent after the addresses. A row "`07` (no
  sub-command, or any other)" is the list's fallback: the firmware sends a frame there when the
  byte after the command is missing or matches none of the listed sub-commands, and then treats
  every byte after the command as data. Commands without a list (`00`-`06`, `25`, `26` ...) take
  their data straight after the command byte.
- **In guide**: the page of the 2021 Full Manual that lists the entry (printed page numbers),
  or **no**. Where the manual documents values that reach the firmware through a fallback row (the ΔF spans `0E A1`-`A7`), that row is counted as documented. There is no separate CI-V guide for the original IC-7300; the IC-7300MK2 guide numbers its menu items differently and is not used here.
- **First**: the first release held that has the entry; 1.11 is the earliest held, so it
  means "present from the start of what is held".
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
  - **N**, **S**: bits 0 and 1, tested against the mode byte `0x203902de` (1.42) as on the
    other radios. N on ordinary commands, S on `1A E1`-`E6`, both on `1A D5`/`D6` and, on this
    radio only, on `02`, `03`, `04` and `19 00` as well.
  - **P**: bit 4 in 1.42 (bit 3 up to 1.41), required when the byte at `0x2039030f` is 3. Carried
    only by `18 00`/`01`. **Inferred** "accepted while off".
  - **b5**, **b6**: as on the IC-9700: b5 on the scan starts and `27 10`; b6 on `18 00`, `1A D0`,
    `D1`, `E0`, `E1`.
  - **b2** on `1C 01` and **b3** on `2A 01`: the two tuner commands. Not tested in the lookup;
    not traced.
  - The whole field layout moved up one bit at 1.42 (read length from bit 6 to 7, set limits from
    8/13 to 9/14, the power bit from 3 to 4). The script reads the positions from each release's
    lookup code, so the decoded values are comparable across releases although the raw words are
    not.
- **Set handler / Read handler**: addresses in 1.42. A third pointer, the read precheck, is in
  the script's output.
- **Conf.**: confirmed (Icom's documentation or a traced handler gives the meaning), inferred
  (from handler behaviour, strings, other radios' guides or SQ6EMM), unknown.

## The commands

| Bytes | Meaning | In guide | First | S/R | Data (set / read) | Flags | Set handler | Read handler | Conf. |
|---|---|---|---|---|---|---|---|---|---|
| `00` | Frequency, sent by transceive (accepted as a set) | yes, p. 19-3 | 1.11 | S | 1-5 / - | N | `2000be24` | - | confirmed |
| `01` | Mode and filter, sent by transceive (accepted as a set) | yes, p. 19-3 | 1.11 | S | 1-2 / - | N | `2000c064` | - | confirmed |
| `02` | Read band-edge frequencies | yes, p. 19-3 | 1.11 | R | - / 0 | N S | - | `2000f5a0` | confirmed |
| `03` | Read operating frequency | yes, p. 19-3 | 1.11 | R | - / 0 | N S | - | `2000f604` | confirmed |
| `04` | Read operating mode and filter | yes, p. 19-3 | 1.11 | R | - / 0 | N S | - | `2000f630` | confirmed |
| `05` | Set operating frequency | yes, p. 19-3 | 1.11 | S | 1-5 / - | N | `2000be30` | - | confirmed |
| `06` | Set operating mode (and filter) | yes, p. 19-3 | 1.11 | S | 1-2 / - | N | `2000c074` | - | confirmed |
| `07` (no sub-command, or any other) | Select VFO mode (`07` with no sub-command) | yes, p. 19-3 | 1.11 | S | 0 / - | N | `2000c0ac` | - | confirmed |
| `07 00` | Select VFO A | yes, p. 19-3 | 1.11 | S | 0 / - | N | `2000c0bc` | - | confirmed |
| `07 01` | Select VFO B | yes, p. 19-3 | 1.11 | S | 0 / - | N | `2000c0c4` | - | confirmed |
| `07 A0` | Equalise VFO A and VFO B | yes, p. 19-3 | 1.11 | S | 0 / - | N | `2000c0cc` | - | confirmed |
| `07 B0` | Exchange VFO A and VFO B | yes, p. 19-3 | 1.11 | S | 0 / - | N | `2000c13c` | - | confirmed |
| `08` | Select memory mode, or a memory channel | yes, p. 19-3 | 1.11 | S | 0-2 / - | N | `2000c16c` | - | confirmed |
| `09` | Memory write | yes, p. 19-3 | 1.11 | S | 0 / - | N | `2000c2a4` | - | confirmed |
| `0A` | Memory to VFO | yes, p. 19-3 | 1.11 | S | 0 / - | N | `2000c2e8` | - | confirmed |
| `0B` | Memory clear | yes, p. 19-3 | 1.11 | S | 0 / - | N | `2000c324` | - | confirmed |
| `0E` (no sub-command, or any other) | Scan: any sub-byte not listed, which is how the documented ΔF span codes `A1`–`A7` arrive | yes, p. 19-3 (as `0E A1`-`A7`) | 1.11 | S | 1 / - | N | `2000c434` | - | confirmed |
| `0E 00` | Stop scan | yes, p. 19-3 | 1.11 | S | 0 / - | N | `2000c368` | - | confirmed |
| `0E 01` | Start programmed/memory scan | yes, p. 19-3 | 1.11 | S | 0 / - | N b5 | `2000c3e8` | - | confirmed |
| `0E 02` | Start programmed scan | yes, p. 19-3 | 1.11 | S | 0 / - | N b5 | `2000c404` | - | confirmed |
| `0E 03` | Start ΔF scan | yes, p. 19-3 | 1.11 | S | 0 / - | N b5 | `2000c40c` | - | confirmed |
| `0E 12` | Start fine programmed scan | yes, p. 19-3 | 1.11 | S | 0 / - | N b5 | `2000c414` | - | confirmed |
| `0E 13` | Start fine ΔF scan | yes, p. 19-3 | 1.11 | S | 0 / - | N b5 | `2000c41c` | - | confirmed |
| `0E 22` | Start memory scan | yes, p. 19-3 | 1.11 | S | 0 / - | N b5 | `2000c424` | - | confirmed |
| `0E 23` | Start select-memory scan | yes, p. 19-3 | 1.11 | S | 0 / - | N b5 | `2000c42c` | - | confirmed |
| `0E B0` | Clear select-channel mark | yes, p. 19-3 | 1.11 | S | 0 / - | N | `2000c4b0` | - | confirmed |
| `0E B1` | Mark as select channel | yes, p. 19-3 | 1.11 | S | 0-1 / - | N | `2000c4b8` | - | confirmed |
| `0E B2` | Set select-memory scan channel group | yes, p. 19-3 | 1.11 | S | 1 / - | N | `2000c4fc` | - | confirmed |
| `0E D0` | Scan resume off | yes, p. 19-3 | 1.11 | S | 0 / - | N | `2000c558` | - | confirmed |
| `0E D3` | Scan resume on | yes, p. 19-3 | 1.11 | S | 0 / - | N | `2000c560` | - | confirmed |
| `0F` (no sub-command, or any other) | Read split/duplex state (`0F` with no sub-command) | yes, p. 19-3 | 1.11 | R | - / 0 | N | - | `2000f708` | confirmed |
| `0F 00` | Split off | yes, p. 19-3 | 1.11 | S | 0 / - | N | `2000c568` | - | confirmed |
| `0F 01` | Split on | yes, p. 19-3 | 1.11 | S | 0 / - | N | `2000c568` | - | confirmed |
| `10` | Set/read tuning step | yes, p. 19-3 | 1.11 | SR | 1 / 0 | N | `2000c5ac` | `2000f71c` | confirmed |
| `11` | Set/read attenuator | yes, p. 19-3 | 1.11 | SR | 1 / 0 | N | `2000c674` | `2000f764` | confirmed |
| `13 00` | Announce all (S-meter, frequency, mode) | yes, p. 19-3 | 1.11 | S | 0 / - | N | `2000c608` | - | confirmed |
| `13 01` | Announce frequency and S-meter | yes, p. 19-3 | 1.11 | S | 0 / - | N | `2000c608` | - | confirmed |
| `13 02` | Announce mode | yes, p. 19-3 | 1.11 | S | 0 / - | N | `2000c650` | - | confirmed |
| `14 01` | AF level | yes, p. 19-3 | 1.11 | SR | 1-2 / 0 | N | `2000c774` | `2000f784` | confirmed |
| `14 02` | RF gain | yes, p. 19-3 | 1.11 | SR | 1-2 / 0 | N | `2000c77c` | `2000f790` | confirmed |
| `14 03` | Squelch level | yes, p. 19-3 | 1.11 | SR | 1-2 / 0 | N | `2000c784` | `2000f79c` | confirmed |
| `14 06` | NR level | yes, p. 19-3 | 1.11 | SR | 1-2 / 0 | N | `2000c7e4` | `2000f7a8` | confirmed |
| `14 07` | Twin PBT inner | yes, p. 19-3 | 1.11 | SR | 1-2 / 0 | N | `2000c97c` | `2000f904` | confirmed |
| `14 08` | Twin PBT outer | yes, p. 19-3 | 1.11 | SR | 1-2 / 0 | N | `2000c984` | `2000f90c` | confirmed |
| `14 09` | CW pitch | yes, p. 19-3 | 1.11 | SR | 1-2 / 0 | N | `2000c7ec` | `2000f7d4` | confirmed |
| `14 0A` | RF power | yes, p. 19-3 | 1.11 | SR | 1-2 / 0 | N | `2000c7f4` | `2000f810` | confirmed |
| `14 0B` | MIC gain | yes, p. 19-3 | 1.11 | SR | 1-2 / 0 | N | `2000c7fc` | `2000f81c` | confirmed |
| `14 0C` | Keying speed | yes, p. 19-3 | 1.11 | SR | 1-2 / 0 | N | `2000c804` | `2000f828` | confirmed |
| `14 0D` | Notch position | yes, p. 19-3 | 1.11 | SR | 1-2 / 0 | N | `2000c80c` | `2000f834` | confirmed |
| `14 0E` | Compressor level | yes, p. 19-3 | 1.11 | SR | 1-2 / 0 | N | `2000c814` | `2000f854` | confirmed |
| `14 0F` | Break-in delay | yes, p. 19-3 | 1.11 | SR | 1-2 / 0 | N | `2000c81c` | `2000f880` | confirmed |
| `14 12` | NB level | yes, p. 19-3 | 1.11 | SR | 1-2 / 0 | N | `2000c824` | `2000f914` | confirmed |
| `14 15` | Monitor gain | yes, p. 19-3 | 1.11 | SR | 1-2 / 0 | N | `2000c82c` | `2000f920` | confirmed |
| `14 16` | VOX gain | yes, p. 19-3 | 1.11 | SR | 1-2 / 0 | N | `2000c834` | `2000f92c` | confirmed |
| `14 17` | Anti-VOX gain | yes, p. 19-3 | 1.11 | SR | 1-2 / 0 | N | `2000c83c` | `2000f938` | confirmed |
| `14 19` | Display brightness | yes, p. 19-3 | 1.11 | SR | 1-2 / 0 | N | `2000c8ac` | `2000f944` | confirmed |
| `15 01` | Read squelch (noise/S-meter) status | yes, p. 19-3 | 1.11 | R | - / 0 | N | - | `2000f65c` | confirmed |
| `15 02` | Read S-meter | yes, p. 19-3 | 1.11 | R | - / 0 | N | - | `2000f6a0` | confirmed |
| `15 05` | Read tone/other squelch status | yes, p. 19-3 | 1.11 | R | - / 0 | N | - | `2000f6a8` | confirmed |
| `15 07` | Read OVF (overflow) status | yes, p. 19-3 | 1.20 | R | - / 0 | N | - | `2000f6b8` | confirmed |
| `15 11` | Read Po meter | yes, p. 19-3 | 1.11 | R | - / 0 | N | - | `2000f6c8` | confirmed |
| `15 12` | Read SWR meter | yes, p. 19-3 | 1.11 | R | - / 0 | N | - | `2000f6d0` | confirmed |
| `15 13` | Read ALC meter | yes, p. 19-3 | 1.11 | R | - / 0 | N | - | `2000f6d8` | confirmed |
| `15 14` | Read COMP meter | yes, p. 19-3 | 1.11 | R | - / 0 | N | - | `2000f6e0` | confirmed |
| `15 15` | Read Vd meter | yes, p. 19-3 | 1.11 | R | - / 0 | N | - | `2000f6e8` | confirmed |
| `15 16` | Read Id meter | yes, p. 19-3 | 1.11 | R | - / 0 | N | - | `2000f6f0` | confirmed |
| `16 02` | Preamp | yes, p. 19-3 | 1.11 | SR | 1 / 0 | N | `2000c98c` | `2000f950` | confirmed |
| `16 12` | AGC time constant | yes, p. 19-3 | 1.11 | SR | 1 / 0 | N | `2000c9b4` | `2000f968` | confirmed |
| `16 22` | Noise blanker | yes, p. 19-3 | 1.11 | SR | 1 / 0 | N | `2000ca34` | `2000f97c` | confirmed |
| `16 40` | Noise reduction | yes, p. 19-3 | 1.11 | SR | 1 / 0 | N | `2000ca3c` | `2000f98c` | confirmed |
| `16 41` | Auto notch | yes, p. 19-3 | 1.11 | SR | 1 / 0 | N | `2000cb10` | `2000f99c` | confirmed |
| `16 42` | Repeater tone | yes, p. 19-3 | 1.11 | SR | 1 / 0 | N | `2000cb9c` | `2000f9bc` | confirmed |
| `16 43` | Tone squelch | yes, p. 19-3 | 1.11 | SR | 1 / 0 | N | `2000cba4` | `2000f9dc` | confirmed |
| `16 44` | Speech compressor | yes, p. 19-3 | 1.11 | SR | 1 / 0 | N | `2000ca44` | `2000fa04` | confirmed |
| `16 45` | Monitor | yes, p. 19-3 | 1.11 | SR | 1 / 0 | N | `2000ca4c` | `2000fa14` | confirmed |
| `16 46` | VOX | yes, p. 19-3 | 1.11 | SR | 1 / 0 | N | `2000ca54` | `2000fa24` | confirmed |
| `16 47` | Break-in | yes, p. 19-3 | 1.11 | SR | 1 / 0 | N | `2000cbac` | `2000fa38` | confirmed |
| `16 48` | Manual notch | yes, p. 19-3 | 1.11 | SR | 1 / 0 | N | `2000cb18` | `2000fa48` | confirmed |
| `16 4F` | Twin peak filter | yes, p. 19-4 | 1.11 | SR | 1 / 0 | N | `2000ca5c` | `2000fa68` | confirmed |
| `16 50` | Dial lock | yes, p. 19-4 | 1.11 | SR | 1 / 0 | N | `2000ca88` | `2000fa78` | confirmed |
| `16 56` | DSP IF filter shape (sharp/soft) | yes, p. 19-4 | 1.11 | SR | 1 / 0 | N | `2000cbd4` | `2000fa9c` | confirmed |
| `16 57` | Manual notch width | yes, p. 19-4 | 1.11 | SR | 1 / 0 | N | `2000cc4c` | `2000fae0` | confirmed |
| `16 58` | SSB transmit bandwidth | yes, p. 19-4 | 1.11 | SR | 1 / 0 | N | `2000cca0` | `2000fb08` | confirmed |
| `16 65` | IP+ | yes, p. 19-4 | 1.20 | SR | 1 / 0 | N | `2000de28` | `20010080` | confirmed |
| `16 66` | TX inhibit (for SO2R through the IC-PW2) | yes, 1.42 information sheet | 1.42 | SR | 1 / 0 | N | `2000ccc8` | `2000fb24` | confirmed |
| `17` (no sub-command, or any other) | Send CW message (text as data) | yes, p. 19-4 | 1.11 | S | 1-30 / - | N | `2000cd48` | - | confirmed |
| `18 00` | Power off | yes, p. 19-4 | 1.11 | S | 0 / - | N P b6 | `2000f0dc` | - | confirmed |
| `18 01` | Power on (needs a run of `FE` first) | yes, p. 19-4 | 1.11 | S | 0 / - | N P | `2000f108` | - | confirmed |
| `19 00` | Read transceiver ID | yes, p. 19-4 | 1.11 | R | - / 0 | N S | - | `2000f6f8` | confirmed |
| `1A 00` | Memory contents | yes, p. 19-4 | 1.11 | SR | 3-41 / 2 | N | `2000ce48` | `2000fb38` | confirmed |
| `1A 01` | Band stacking register | yes, p. 19-4 | 1.11 | SR | 16 / 2 | N | `2000cfc8` | `2000fbd8` | confirmed |
| `1A 02` | Memory keyer contents | yes, p. 19-4 | 1.11 | SR | 2-71 / 1 | N | `2000d034` | `2000fc1c` | confirmed |
| `1A 03` | IF filter width | yes, p. 19-4 | 1.11 | SR | 1 / 0 | N | `2000d194` | `2000fc50` | confirmed |
| `1A 04` | AGC time constant | yes, p. 19-4 | 1.11 | SR | 1 / 0 | N | `2000d2fc` | `2000fc98` | confirmed |
| `1A 05` | SET-menu item `05 nnnn` (see the 1A 05 section) | yes, p. 19-4 | 1.11 | SR | 3-66 / 2 | N | `2000dcb4` | `2000ffb0` | confirmed |
| `1A 06` | DATA mode (with filter) | yes, p. 19-7 | 1.11 | SR | 1-2 / 0 | N | `2000dd38` | `20010020` | confirmed |
| `1A 07` | IP+ (as `16 65`) | yes, p. 19-7 | 1.11 | SR | 1 / 0 | N | `2000de28` | `20010080` | confirmed |
| `1A D0` | Factory reset: all settings to defaults; no password. **Danger: erases all settings (EEPROM write), no password.** | **no** | 1.11 | S | 0 / - | N b6 | `2000de50` | - | inferred |
| `1A D1` | Sets a service flag kept beside the region code. **Danger: writes a persistent flag beside the region code (EEPROM, inferred).** | **no** | 1.11 | S | 1 / - | N b6 | `2000de64` | - | inferred |
| `1A D3` | Runs a service diagnostic and replies with the result | **no** | 1.11 | S | 0 / - | N | `2000d36c` | - | inferred |
| `1A D5` | Read region (destination) code | **no** | 1.11 | R | - / 0 | N S | - | `20010098` | inferred |
| `1A D6` | Read an internal measurement, 0-255 | **no** | 1.11 | R | - / 0 | N S | - | `200100e8` | inferred |
| `1A E0` | Enter factory alignment mode; password `SX-3765 Adjust`. **Danger: opens alignment mode, whose menu writes calibration.** | **no** | 1.11 | S | 14 / - | N b6 | `2000dea4` | - | confirmed |
| `1A E1` | Reset/clear variant; data byte must be 0. **Danger: erases settings.** | **no** | 1.11 | S | 0 / - | S b6 | `2000ded8` | - | inferred |
| `1A E2` | Select a service sub-mode (6, 7, 8 select alignment steps). **Danger: selects alignment steps.** | **no** | 1.11 | S | 1-2 / - | S | `2000defc` | - | inferred |
| `1A E3` | Select the band/channel the next service operation acts on | **no** | 1.11 | S | 0 / - | S | `2000df48` | - | inferred |
| `1A E4` | Read a minor service value | **no** | 1.11 | R | - / 0 | S | - | `20010114` | inferred |
| `1A E5` | Write a service (calibration) value. **Danger: writes calibration (EEPROM).** | **no** | 1.11 | S | 2-4 / - | S | `2000df68` | - | inferred |
| `1A E6` | Table entry with no handler: always NG | **no** | 1.11 | - | - / - | S | - | - | confirmed |
| `1B 00` | Repeater tone frequency | yes, p. 19-7 | 1.11 | SR | 2-3 / 0 | N | `2000e074` | `20010124` | confirmed |
| `1B 01` | TSQL tone frequency | yes, p. 19-7 | 1.11 | SR | 2-3 / 0 | N | `2000e07c` | `20010130` | confirmed |
| `1C 00` | TX/RX state (CAT PTT) | yes, p. 19-7 | 1.11 | SR | 1 / 0 | N | `2000e084` | `2000b478` | confirmed |
| `1C 01` | Antenna tuner off/on/tune | yes, p. 19-7 | 1.11 | SR | 1 / 0 | N b2 | `2000e318` | `2001013c` | confirmed |
| `1C 02` | Transmit frequency monitor (XFC) | yes, p. 19-7 | 1.11 | SR | 1 / 0 | N | `2000e3bc` | `20010154` | confirmed |
| `1C 03` | Read transmit frequency | yes, p. 19-7 | 1.11 | R | - / 0 | N | - | `2000b438` | confirmed |
| `1C 04` | CI-V output for an antenna controller | yes, p. 19-7 | 1.11 | SR | 1 / 0 | N | `2000e418` | `20010168` | confirmed |
| `1E 00` | Read number of TX bands | yes, p. 19-7 | 1.11 | R | - / 0 | N | - | `20010178` | confirmed |
| `1E 01` | Read TX band edges | yes, p. 19-7 | 1.11 | R | - / 1 | N | - | `20010194` | confirmed |
| `1E 02` | Read number of user TX bands | yes, p. 19-7 | 1.11 | R | - / 0 | N | - | `200101e8` | confirmed |
| `1E 03` | User TX band edges | yes, p. 19-7 | 1.11 | SR | 2-12 / 1 | N | `2000e448` | `20010204` | confirmed |
| `21 00` | RIT frequency | yes, p. 19-7 | 1.11 | SR | 1-3 / 0 | N | `2000e678` | `20010270` | confirmed |
| `21 01` | RIT on/off | yes, p. 19-7 | 1.11 | SR | 1 / 0 | N | `2000e770` | `2001027c` | confirmed |
| `21 02` | ΔTX on/off | yes, p. 19-7 | 1.11 | SR | 1 / 0 | N | `2000e7bc` | `20010290` | confirmed |
| `25` | Selected/unselected VFO frequency; the `00`/`01` byte is read by the handler | yes, p. 19-7 | 1.11 | SR | 2-6 / 1 | N | `2000e818` | `200102a4` | confirmed |
| `26` | Selected/unselected VFO mode and filter; the `00`/`01` byte is read by the handler | yes, p. 19-7 | 1.11 | SR | 2-4 / 1 | N | `2000e8a0` | `20010324` | confirmed |
| `27 00` | Scope waveform data | yes, p. 19-7 | 1.11 | - | - / - | N | - | - | confirmed |
| `27 10` | Scope on/off | yes, p. 19-7 | 1.11 | SR | 1 / 0 | N b5 | `2000e940` | `2001038c` | confirmed |
| `27 11` | Scope data output on/off | yes, p. 19-7 | 1.11 | SR | 1 / 0 | N | `2000e970` | `200103a0` | confirmed |
| `27 12` | Main/Sub scope | yes, p. 19-7 | 1.11 | SR | 1 / 0 | N | `2000e9d4` | `200103cc` | confirmed |
| `27 13` | Single/dual scope | yes, p. 19-7 | 1.11 | SR | 1 / 0 | N | `2000e9f0` | `200103d8` | confirmed |
| `27 14` | Scope mode (centre/fixed/scroll) | yes, p. 19-7 | 1.11 | SR | 2 / 1 | N | `2000ea0c` | `200103e4` | confirmed |
| `27 15` | Scope span | yes, p. 19-7 | 1.11 | SR | 2-6 / 1 | N | `2000ea44` | `20010438` | confirmed |
| `27 16` | Scope edge number | yes, p. 19-7 | 1.11 | SR | 2 / 1 | N | `2000eb10` | `2001045c` | confirmed |
| `27 17` | Scope hold | yes, p. 19-7 | 1.11 | SR | 2 / 1 | N | `2000ebe8` | `200104c4` | confirmed |
| `27 19` | Scope reference level | yes, p. 19-7 | 1.11 | SR | 4 / 1 | N | `2000ec2c` | `200104f4` | confirmed |
| `27 1A` | Scope sweep speed | yes, p. 19-7 | 1.11 | SR | 2 / 1 | N | `2000ece0` | `20010584` | confirmed |
| `27 1B` | Scope during TX | yes, p. 19-7 | 1.11 | SR | 1 / 0 | N | `2000ed14` | `200105a0` | confirmed |
| `27 1C` | Scope centre type | yes, p. 19-8 | 1.11 | SR | 1 / 0 | N | `2000ed3c` | `200105b0` | confirmed |
| `27 1D` | Scope VBW | yes, p. 19-8 | 1.11 | SR | 2 / 1 | N | `2000ed7c` | `200105c0` | confirmed |
| `27 1E` | Scope fixed edge frequencies | yes, p. 19-8 | 1.11 | SR | 12 / 2 | N | `2000edb0` | `200105dc` | confirmed |
| `27 20` | Scope marker position (fixed/scroll) | yes, p. 19-8 | 1.40 | SR | 1 / 0 | N | `2000ef1c` | `20010654` | confirmed |
| `28 00` | Voice TX memory (send T1–T8, or cancel) | yes, p. 19-8 | 1.20 | S | 1 / - | N | `20010664` | - | confirmed |
| `2A 01` | Arm/engage the tuner path (same routine as `1C 01`); refused above 60 MHz. Probably the IC-PW2 link (1.42). **Transmits: drives the tuner, which keys a carrier.** | **no** | 1.42 | S | 1 / - | N b3 | `20010710` | - | inferred |

### Notes on particular entries

- **`2A 01`** (1.42) is the clearest undocumented command outside the service block. jeskko traced
  its handler (`0x20010710`): one data byte arms and another engages the same tuner routine that
  `1C 01` uses, refused above 60 MHz. The table gives it one data byte and flag bit 3, which only
  it carries. It arrived in the release that added linked manual tuning with the IC-PW2 (1.42
  information sheet), so it is most likely that link. **Inferred.** Treat it as a transmit command.
- **`16 66`** (1.42) is TX inhibit, documented in the 1.42 information sheet though not in the
  2021 manual.
- **Reads allowed in the service state.** `02`, `03`, `04` and `19 00` carry both permission
  bits on this radio only, so a controller can still read the frequency, mode and ID while the
  radio is in alignment mode (**inferred** from the flags).
- **The lookup ignores the sub-command length byte.** It matches one byte against the list and
  treats a null list pointer as "no sub-commands"; the IC-9700 and IC-705 use the length byte
  for both. Harmless, since the IC-7300 has no two-byte sub-commands.
- **`29`** has a slot (the table is indexed by command byte, and `2A` needed one) but no entry:
  the radio answers NG.
- **`27 1C`** is in the table and the manual; an emulator sweep in September 2026 got NG for it
  (see command-reference.md). The handler can refuse; not re-tested.
- **Commands `F0` and above** are dropped without a reply (`0x2000b054`).

## The `1A 05` SET menu

`1A 05` is one row of the table above, but behind it is a second table. Its set and read
handlers both pass the item number (two BCD bytes) to a lookup (`0x2000d380` in 1.42; set handler `0x2000dcb4`, read handler `0x2000ffb0`) that
converts it to binary, refuses 0 and anything above a bound, and indexes a table of 4-byte
entries by item number minus one. Each entry holds a parameter byte, a kind and a 16-bit
identifier. Kind 0 items are stored settings, handled by one routine and looked up by the
identifier; kind 1 items have code of their own (in 1.42: `0189`-`0192`); any other kind is answered
NG. The lookup's bound is therefore the highest item the firmware accepts, and the table holds
exactly that many entries. [`civ_tables.py`](../tools/civ_tables.py) reads both by following the
handler's first call. The items this page has identified individually, with their ranges and
firmware defaults, are collected in [civ-set-items.md](civ-set-items.md).

| Version | Highest `1A 05` item | Kind 0 | Kind 1 | Table address (first build at that count) |
|---|---|---|---|---|
| 1.11 | 0193 | 189 | 4 | `2017a908` (1.11) |
| 1.20 | 0195 | 191 | 4 | `2017c6c8` (1.20) |
| 1.30 | 0197 | 193 | 4 | `2017d838` (1.30) |
| 1.40 | 0216 | 212 | 4 | `20188a80` (1.40) |
| 1.41 | 0217 | 213 | 4 | `20189ee0` (1.41) |

The August 2021 Full Manual lists `0001`-`0217`, which matches 1.41 and 1.42. The 1.40/1.41
information sheet introduced `0198`-`0217` (the front-key and microphone-key customisation, the
fourth fixed-edge set and, at 1.41, the PTT port function), and the firmware's counts follow it:
197 at 1.30, 216 at 1.40, 217 at 1.41. The four kind-1 items, `0189`-`0192`, are the NB depth and
width and the two VOX delays.

Item numbers are kept from release to release: the 1.40/1.41 information sheet adds its
items at the end (`0198`-`0217`), leaving the earlier numbers alone. The identifiers inside the
entries change between releases and cannot be compared across versions.

## How the set grew

| Step | Entries after | Added | `1A 05` items |
|---|---|---|---|
| 1.14 → 1.20 | 140 | `15 07`, `16 65`, `28 00` | 193 → 195 |
| 1.21 → 1.30 | 140 | — | 195 → 197 |
| 1.30 → 1.40 | 141 | `27 20` | 197 → 216 |
| 1.40 → 1.41 | 141 | — | 216 → 217 |
| 1.41 → 1.42 | 143 | `16 66`, `2A 01` | unchanged (217) |

Six entries in ten releases: `15 07` (overflow status), `16 65` (IP+) and `28 00` (voice TX)
at 1.20, `27 20` with the scope's scroll mode at 1.40, and `16 66` (TX inhibit) and `2A 01` at
1.42. The table grew from 40 to 41 slots at 1.20 to make room for `28`, and from 41 to 43 at 1.42
for `2A`, leaving `29` empty. The `1A 05` menu grew at 1.20 (+2), 1.30 (+2), 1.40 (+19) and
1.41 (+1). Nothing was removed.

The flags word itself changed shape at 1.42: every field moved up one bit (see the flags legend).
A tool reading the raw words across releases would see every entry change; reading the field
positions from the code, as the script does, shows they did not.

## Where the tables are, release by release

| Release | Command table | Handler table | Lookup function | Slots | Entries | `1A 05` items | `1A 05` table |
|---|---|---|---|---|---|---|---|
| 1.11 | `2017ac3c` | `2017ad7c` | `2000a32c` | 40 | 137 | 193 | `2017a908` |
| 1.12 | `2017b284` | `2017b3c4` | `2000ad3c` | 40 | 137 | 193 | `2017af50` |
| 1.13 | `2017b294` | `2017b3d4` | `2000ad3c` | 40 | 137 | 193 | `2017af60` |
| 1.14 | `2017b32c` | `2017b46c` | `2000ad94` | 40 | 137 | 193 | `2017aff8` |
| 1.20 | `2017ca04` | `2017cb4c` | `2000ae64` | 41 | 140 | 195 | `2017c6c8` |
| 1.21 | `2017cbec` | `2017cd34` | `2000ae78` | 41 | 140 | 195 | `2017c8b0` |
| 1.30 | `2017db7c` | `2017dcc4` | `2000ae78` | 41 | 140 | 197 | `2017d838` |
| 1.40 | `20188e10` | `20188f58` | `2000b024` | 41 | 141 | 216 | `20188a80` |
| 1.41 | `2018a274` | `2018a3bc` | `2000b024` | 41 | 141 | 217 | `20189ee0` |
| 1.42 | `2018aa2c` | `2018ab84` | `2000b03c` | 43 | 143 | 217 | `2018a698` |

The "lookup function" is the start of the function that indexes the command table (its literal
pool holds the table's address); civ-engine.md's dispatch addresses for the IC-9700 are the bound
test inside it. Slots are taken from the lookup's bound compare and confirmed by the handler
table's address in the same literal pool.

## Cross-check against civ-engine.md

- **Counts agree.** civ-engine.md and command-reference.md give 137 entries at 1.11 rising to
  143 at 1.42 and the slot counts 40, 41 and 43; the additions match.
- **Addresses agree.** All ten command-table addresses in civ-engine.md match, as does jeskko's
  1.42 lookup (`0x2000b03c`) and handler table (`0x2018ab84`).
- **The flags word.** civ-engine.md says the length fields "have been decoded only on the
  IC-7300". jeskko's description is right for 1.42; the positions differ before 1.42 and on the
  other radios, and are given on each radio's page.

## Disagreements and open points

- **`16 66`** is listed in undocumented.md as "meaning unknown". The 1.42 information sheet
  documents it as TX inhibit.
- **`2A 01`'s purpose** is inferred from timing and the shared tuner routine.
- **The P, b2, b3, b5 and b6 readings** are inferred from the entries that carry them.

## Evidence

| Claim | Source | Confidence |
|---|---|---|
| Entries, sub-command lists, data lengths, flags and handler addresses in all ten releases | `tools/civ_tables.py` over the ten decoded main bodies (this page, 22 Nov 2026) | confirmed (static) |
| Lookup behaviour: one-byte match, `FE` fallback, permission tests, field positions, `F0` drop | lookup `0x2000b03c` (1.42) and its predecessors | confirmed (static) |
| Meanings and "In guide" column | Icom, *IC-7300 Full Manual*, A7292-4EX-11 (August 2021), pp. 19-3 to 19-8 | confirmed |
| `16 66` TX inhibit; `1A 05 0198`-`0217` | Icom, *IC-7300 Firmware Update Information* (2024), version 1.42 page and version 1.40/1.41 page 7 | confirmed |
| Dispatch chain, handler-row layout, `2A 01` handler | icom-emu `sdk/api/serial-civ.md`; `notes/kernel-rtos.md` (jeskko) | confirmed (static) |
| `2A 01` and the IC-PW2 | 1.42 information sheet (linked manual tuning) | inferred |
| Service-code meanings | SQ6EMM, `UNDOCUMENTED_CIV.md`; [undocumented.md](../common/civ/undocumented.md) | SQ6EMM's reading |

Credits: the two-table design of the CI-V engine, the handler-row layout and the first reading of
the flags word are jeskko's IC-7300 work (icom-emu, MIT). The numbering and first description of
the `1A D0`-`E7` service codes are SQ6EMM's (MIT). The IC-7300 dispatch chain, the `2A 01` handler and the cross-check of the table against the manual are jeskko's. Command meanings are
summarised from Icom's documentation, not copied.
