# IC-7610 CI-V commands, read from the firmware

Every CI-V command the IC-7610 accepts is listed in a table inside its main firmware image
(see [../common/civ/civ-engine.md](../common/civ/civ-engine.md)). This page is that table, read out
of every IC-7610 release held here and set against Icom's own documentation: one row per
(command, sub-command) the firmware will dispatch, what it does, whether Icom documents it, the
release it first appears in, the data lengths and permission bits the firmware enforces, and the
handler that runs it. A second table covers the SET-menu items reached through `1A 05`, which
the firmware keeps in a table of their own. For data formats, read Icom's guide; this page says
what exists and where the firmware deals with it.

## Summary

- **165 entries** in 34 commands, in a table of 43 command slots (`00`-`2A`),
  in 1.45 (1.44 is identical). Behind `1A 05` there are **310 SET-menu items**
  (`0001` to `0310`).
- **Releases scanned:** 1.30, 1.44 and 1.45. Earlier versions of this page said these were the only
  releases held and the 1.20 download an empty file. Releases 1.03 to 1.42 have since been
  recovered and decoded ([firmware.md](firmware.md#releases-held)), but this table has not been
  re-scanned against them, so its findings still cover 1.30, 1.44 and 1.45 only.
- **Documented:** 148 of the 165 entries appear in Icom, *IC-7610 CI-V Reference Guide*, A7380-7EX-4 (September 2025), with `1A 0B` in the *IC-7610 I/Q Output Reference Guide* (A7380-10EX);
  17 do not. Thirteen are the `1A D0`-`E6` service block; the others are `1C 05` and `2A 00`-`02`. The guide lists `1A 05` items `0001` to
  `0310`; the firmware has the same, `0310`, from 1.44.
- **Meaning:** 150 rows confirmed (by Icom's documentation or a traced handler), 14 inferred,
  1 unknown.
- **How it was produced:** [`tools/civ_tables.py`](../tools/civ_tables.py), run over the user's
  own decoded images, plus the annotation on this page. To regenerate the raw rows:

  ```
  python3 tools/civ_tables.py history --radio ic7610 <dir>/*/main.bin > ic7610-civ.csv
  python3 tools/civ_tables.py dump --radio ic7610 <dir>/out_145/main.bin --format json
  ```

  `<dir>` holds one directory per release whose name ends in the version digits, such as `out_145` or `v130`, each holding the decoded main image as `main.bin`. The script contains no firmware bytes; it finds the tables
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
- **In guide**: the page of the 2025 CI-V Reference Guide that lists the entry (printed page numbers),
  or **no**. Where the guide documents values that reach the firmware through a fallback row (the ΔF spans `0E A1`-`A7`), that row is counted as documented. The guide writes `1A 05` items as two bytes (`00 26`); they are the same numbers.
- **First**: the first release held that has the entry; 1.30 is the earliest held, so it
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
  The IC-7610's lookup (`0x2000e924`, 1.45) tests more bits than the others':

  - **N**, **S**: bits 0 and 1, as elsewhere.
  - **USB2**: bit 4. Required when the frame came in on the channel whose number (byte 6 of the
    CI-V context at `0x20200060`) is 3; any other channel requires bit 3 instead. Bit 3 is set on
    every entry except `1A 0B`, and bit 4 on 17 table entries, which correspond to the 16 items Icom's *IC-7610 I/Q Output
    Reference Guide* (p. 8) lists as the only commands accepted on the [USB 2] port, `1A 0B`
    (I/Q output) among them. So channel 3 is [USB 2] and bit 4 is its permission bit:
    **confirmed** by the guide and the code agreeing. Bit 3 is not shown in the table.
  - **P**: bit 8, required when the radio-state byte is 1 or 4; carried by `18 00`/`01` only.
  - **29**: bit 9. Required when the command arrived behind the `29 00`/`29 01` Main/Sub prefix.
    The lookup consumes the prefix itself: it checks that the byte after `29` is below 2, moves the
    rest of the frame down two bytes, remembers the prefix, and dispatches the inner command
    ([below](#the-29-prefix)). **Confirmed (static).**
  - **b2**, **b5**, **b6**, **b10**, **b11**: b10 sits on the scan starts and `27 10` and b11 on `18 00`,
    `1A D0`, `D1`, `E0`, `E1`, the same carriers as bits 5 and 6 on the other radios. b2, b5 and b6
    appear only on `16 66`, `1C 01` and the `2A` entries. Not traced.
  - Bit 12 is set on every entry except `2A 00` and `2A 02`; not shown, not traced.
  - In 1.30 the layout differs again (read length at bit 10, set limits at 12 and 17, and other
    test masks); the script reads it from the code.
- **Set handler / Read handler**: addresses in 1.45. A third pointer, the read precheck, is in
  the script's output.
- **Conf.**: confirmed (Icom's documentation or a traced handler gives the meaning), inferred
  (from handler behaviour, strings, other radios' guides or SQ6EMM), unknown.

## The commands

| Bytes | Meaning | In guide | First | S/R | Data (set / read) | Flags | Set handler | Read handler | Conf. |
|---|---|---|---|---|---|---|---|---|---|
| `00` | Frequency, sent by transceive (accepted as a set) | yes, p. 3 | 1.30 | S | 1-5 / - | N | `2000ffc8` | - | confirmed |
| `01` | Mode and filter, sent by transceive (accepted as a set) | yes, p. 3 | 1.30 | S | 1-2 / - | N | `2001023c` | - | confirmed |
| `02` | Read band-edge frequencies | yes, p. 3 | 1.30 | R | - / 0 | N | - | `20014c50` | confirmed |
| `03` | Read operating frequency | yes, p. 3 | 1.30 | R | - / 0 | N | - | `2000efe0` | confirmed |
| `04` | Read operating mode and filter | yes, p. 3 | 1.30 | R | - / 0 | N | - | `20014cb0` | confirmed |
| `05` | Set operating frequency | yes, p. 3 | 1.30 | S | 1-5 / - | N | `2000ffd0` | - | confirmed |
| `06` | Set operating mode (and filter) | yes, p. 3 | 1.30 | S | 1-2 / - | N | `20010248` | - | confirmed |
| `07` (no sub-command, or any other) | Select VFO mode (`07` with no sub-command); the 7610 has no VFO A/B sub-commands | yes, p. 3 | 1.30 | S | 0 / - | N 29 | `20010254` | - | confirmed |
| `07 B0` | Exchange Main and Sub bands | yes, p. 3 | 1.30 | S | 0 / - | N | `20010284` | - | confirmed |
| `07 B1` | Equalise Main and Sub | yes, p. 3 | 1.30 | S | 0 / - | N | `200102a4` | - | confirmed |
| `07 C0` | Dualwatch off | yes, p. 3 | 1.30 | S | 0 / - | N | `2001034c` | - | confirmed |
| `07 C1` | Dualwatch on | yes, p. 3 | 1.30 | S | 0 / - | N | `20010380` | - | confirmed |
| `07 C2` | Set/read Dualwatch | yes, p. 3 | 1.30 | SR | 1 / 0 | N USB2 | `20010388` | `20014cd8` | confirmed |
| `07 D0` | Select the Main band | yes, p. 3 | 1.30 | S | 0 / - | N | `20010420` | - | confirmed |
| `07 D1` | Select the Sub band | yes, p. 3 | 1.30 | S | 0 / - | N | `20010428` | - | confirmed |
| `07 D2` | Set/read Main/Sub band selection | yes, p. 3 | 1.30 | SR | 1 / 0 | N USB2 | `20010430` | `20014cec` | confirmed |
| `08` | Select memory mode, or a memory channel | yes, p. 3 | 1.30 | S | 0-2 / - | N | `20010450` | - | confirmed |
| `09` | Memory write | yes, p. 3 | 1.30 | S | 0 / - | N | `20010550` | - | confirmed |
| `0A` | Memory to VFO | yes, p. 3 | 1.30 | S | 0 / - | N | `20010594` | - | confirmed |
| `0B` | Memory clear | yes, p. 3 | 1.30 | S | 0 / - | N | `200105d4` | - | confirmed |
| `0E` (no sub-command, or any other) | Scan: any sub-byte not listed, which is how the documented ΔF span codes `A1`–`A7` arrive | yes, p. 3 (as `0E A1`-`A7`) | 1.30 | S | 1 / - | N | `200106f0` | - | confirmed |
| `0E 00` | Stop scan | yes, p. 3 | 1.30 | S | 0 / - | N | `20010618` | - | confirmed |
| `0E 01` | Start programmed/memory scan | yes, p. 3 | 1.30 | S | 0 / - | N b10 | `200106a4` | - | confirmed |
| `0E 02` | Start programmed scan | yes, p. 3 | 1.30 | S | 0 / - | N b10 | `200106c0` | - | confirmed |
| `0E 03` | Start ΔF scan | yes, p. 3 | 1.30 | S | 0 / - | N b10 | `200106c8` | - | confirmed |
| `0E 12` | Start fine programmed scan | yes, p. 3 | 1.30 | S | 0 / - | N b10 | `200106d0` | - | confirmed |
| `0E 13` | Start fine ΔF scan | yes, p. 3 | 1.30 | S | 0 / - | N b10 | `200106d8` | - | confirmed |
| `0E 22` | Start memory scan | yes, p. 3 | 1.30 | S | 0 / - | N b10 | `200106e0` | - | confirmed |
| `0E 23` | Start select-memory scan | yes, p. 3 | 1.30 | S | 0 / - | N b10 | `200106e8` | - | confirmed |
| `0E B0` | Clear select-channel mark | yes, p. 3 | 1.30 | S | 0 / - | N | `2001076c` | - | confirmed |
| `0E B1` | Mark as select channel | yes, p. 3 | 1.30 | S | 0-1 / - | N | `20010774` | - | confirmed |
| `0E B2` | Set select-memory scan channel group | yes, p. 3 | 1.30 | S | 1 / - | N | `200107b8` | - | confirmed |
| `0E D0` | Scan resume off | yes, p. 3 | 1.30 | S | 0 / - | N | `20010814` | - | confirmed |
| `0E D3` | Scan resume on | yes, p. 3 | 1.30 | S | 0 / - | N | `2001081c` | - | confirmed |
| `0F` (no sub-command, or any other) | Read split/duplex state (`0F` with no sub-command) | yes, p. 3 | 1.30 | R | - / 0 | N USB2 | - | `20014de4` | confirmed |
| `0F 00` | Split off | yes, p. 3 | 1.30 | S | 0 / - | N USB2 | `20010824` | - | confirmed |
| `0F 01` | Split on | yes, p. 3 | 1.30 | S | 0 / - | N USB2 | `20010824` | - | confirmed |
| `10` | Set/read tuning step | yes, p. 3 | 1.30 | SR | 1 / 0 | N | `2001083c` | `20014df8` | confirmed |
| `11` | Set/read attenuator | yes, p. 3 | 1.30 | SR | 1 / 0 | N USB2 29 | `20010944` | `20014e40` | confirmed |
| `12` | Set/read antenna selection (ANT1/ANT2, RX-ANT); the sub-byte is read by the handler | yes, p. 3 | 1.30 | SR | 1-2 / 0 | N USB2 29 | `2001099c` | `20014e68` | confirmed |
| `13 00` | Announce all (S-meter, frequency, mode) | yes, p. 3 | 1.30 | S | 0 / - | N | `200108a8` | - | confirmed |
| `13 01` | Announce frequency and S-meter | yes, p. 3 | 1.30 | S | 0 / - | N | `200108a8` | - | confirmed |
| `13 02` | Announce mode | yes, p. 3 | 1.30 | S | 0 / - | N | `2001090c` | - | confirmed |
| `14 01` | AF level | yes, p. 3 | 1.30 | SR | 1-2 / 0 | N 29 | `20010b44` | `20014ebc` | confirmed |
| `14 02` | RF gain | yes, p. 3 | 1.30 | SR | 1-2 / 0 | N USB2 29 | `20010b68` | `20014ed4` | confirmed |
| `14 03` | Squelch level | yes, p. 3 | 1.30 | SR | 1-2 / 0 | N 29 | `20010bc8` | `20014eec` | confirmed |
| `14 05` | APF position | yes, p. 3 | 1.30 | SR | 1-2 / 0 | N 29 | `20010c2c` | `20014f04` | confirmed |
| `14 06` | NR level | yes, p. 3 | 1.30 | SR | 1-2 / 0 | N 29 | `20010c4c` | `20014f40` | confirmed |
| `14 07` | Twin PBT inner | yes, p. 3 | 1.30 | SR | 1-2 / 0 | N 29 | `20010ef8` | `200150cc` | confirmed |
| `14 08` | Twin PBT outer | yes, p. 3 | 1.30 | SR | 1-2 / 0 | N 29 | `20010f00` | `200150d4` | confirmed |
| `14 09` | CW pitch | yes, p. 3 | 1.30 | SR | 1-2 / 0 | N | `20010cd0` | `20014f7c` | confirmed |
| `14 0A` | RF power | yes, p. 3 | 1.30 | SR | 1-2 / 0 | N | `20010cdc` | `20014fb8` | confirmed |
| `14 0B` | MIC gain | yes, p. 3 | 1.30 | SR | 1-2 / 0 | N | `20010ce4` | `20014fc4` | confirmed |
| `14 0C` | Keying speed | yes, p. 3 | 1.30 | SR | 1-2 / 0 | N | `20010cec` | `20014fd0` | confirmed |
| `14 0D` | Notch position | yes, p. 3 | 1.30 | SR | 1-2 / 0 | N 29 | `20010d04` | `20014fdc` | confirmed |
| `14 0E` | Compressor level | yes, p. 3 | 1.30 | SR | 1-2 / 0 | N | `20010d24` | `20015008` | confirmed |
| `14 0F` | Break-in delay | yes, p. 3 | 1.30 | SR | 1-2 / 0 | N | `20010d2c` | `20015034` | confirmed |
| `14 12` | NB level | yes, p. 3 | 1.30 | SR | 1-2 / 0 | N 29 | `20010d34` | `200150dc` | confirmed |
| `14 13` | DIGI-SEL shift | yes, p. 3 | 1.30 | SR | 1-2 / 0 | N 29 | `20010d54` | `200150f8` | confirmed |
| `14 14` | Drive gain | yes, p. 3 | 1.30 | SR | 1-2 / 0 | N | `20010d74` | `20015134` | confirmed |
| `14 15` | Monitor gain | yes, p. 3 | 1.30 | SR | 1-2 / 0 | N | `20010d7c` | `20015140` | confirmed |
| `14 16` | VOX gain | yes, p. 3 | 1.30 | SR | 1-2 / 0 | N | `20010d84` | `2001514c` | confirmed |
| `14 17` | Anti-VOX gain | yes, p. 3 | 1.30 | SR | 1-2 / 0 | N | `20010d8c` | `20015158` | confirmed |
| `14 19` | Display brightness | yes, p. 3 | 1.30 | SR | 1-2 / 0 | N | `20010e00` | `20015164` | confirmed |
| `15 01` | Read squelch (noise/S-meter) status | yes, p. 3 | 1.30 | R | - / 0 | N 29 | - | `20014d00` | confirmed |
| `15 02` | Read S-meter | yes, p. 3 | 1.30 | R | - / 0 | N 29 | - | `20014d64` | confirmed |
| `15 05` | Read tone/other squelch status | yes, p. 3 | 1.30 | R | - / 0 | N 29 | - | `20014d6c` | confirmed |
| `15 07` | Read OVF (overflow) status | yes, p. 4 | 1.30 | R | - / 0 | N | - | `20014d88` | confirmed |
| `15 11` | Read Po meter | yes, p. 4 | 1.30 | R | - / 0 | N | - | `20014da4` | confirmed |
| `15 12` | Read SWR meter | yes, p. 4 | 1.30 | R | - / 0 | N | - | `20014dac` | confirmed |
| `15 13` | Read ALC meter | yes, p. 4 | 1.30 | R | - / 0 | N | - | `20014db4` | confirmed |
| `15 14` | Read COMP meter | yes, p. 4 | 1.30 | R | - / 0 | N | - | `20014dbc` | confirmed |
| `15 15` | Read Vd meter | yes, p. 4 | 1.30 | R | - / 0 | N | - | `20014dc4` | confirmed |
| `15 16` | Read Id meter | yes, p. 4 | 1.30 | R | - / 0 | N | - | `20014dcc` | confirmed |
| `16 02` | Preamp | yes, p. 4 | 1.30 | SR | 1 / 0 | N USB2 29 | `20010f08` | `20015170` | confirmed |
| `16 12` | AGC time constant | yes, p. 4 | 1.30 | SR | 1 / 0 | N 29 | `20010f5c` | `200151b4` | confirmed |
| `16 22` | Noise blanker | yes, p. 4 | 1.30 | SR | 1 / 0 | N 29 | `20010fe4` | `200151d4` | confirmed |
| `16 32` | Audio peak filter | yes, p. 4 | 1.30 | SR | 1 / 0 | N 29 | `20010ff8` | `200151f4` | confirmed |
| `16 40` | Noise reduction | yes, p. 4 | 1.30 | SR | 1 / 0 | N 29 | `2001104c` | `2001523c` | confirmed |
| `16 41` | Auto notch | yes, p. 4 | 1.30 | SR | 1 / 0 | N 29 | `20011188` | `2001525c` | confirmed |
| `16 42` | Repeater tone | yes, p. 4 | 1.30 | SR | 1 / 0 | N 29 | `20011210` | `2001528c` | confirmed |
| `16 43` | Tone squelch | yes, p. 4 | 1.30 | SR | 1 / 0 | N 29 | `20011218` | `200152ac` | confirmed |
| `16 44` | Speech compressor | yes, p. 4 | 1.30 | SR | 1 / 0 | N | `2001108c` (route; the bit setter is `0x2004d83c`) | `200152d4` | confirmed |
| `16 45` | Monitor | yes, p. 4 | 1.30 | SR | 1 / 0 | N | `20011094` | `200152e8` | confirmed |
| `16 46` | VOX | yes, p. 4 | 1.30 | SR | 1 / 0 | N | `2001109c` | `200152f8` | confirmed |
| `16 47` | Break-in | yes, p. 4 | 1.30 | SR | 1 / 0 | N | `20011220` | `2001530c` | confirmed |
| `16 48` | Manual notch | yes, p. 4 | 1.30 | SR | 1 / 0 | N 29 | `20011190` | `2001531c` | confirmed |
| `16 4E` | DIGI-SEL | yes, p. 4 | 1.30 | SR | 1 / 0 | N USB2 29 | `200110a4` | `2001534c` | confirmed |
| `16 4F` | Twin peak filter | yes, p. 4 | 1.30 | SR | 1 / 0 | N 29 | `200110b8` | `2001536c` | confirmed |
| `16 50` | Dial lock | yes, p. 4 | 1.30 | SR | 1 / 0 | N | `200110f0` | `2001538c` | confirmed |
| `16 53` | ANT-RX I/O | yes, p. 4 | 1.30 | SR | 1 / 0 | N 29 | `20011248` | `200153b0` | confirmed |
| `16 56` | DSP IF filter shape (sharp/soft) | yes, p. 4 | 1.30 | SR | 1 / 0 | N 29 | `20011300` | `200153fc` | confirmed |
| `16 57` | Manual notch width | yes, p. 4 | 1.30 | SR | 1 / 0 | N 29 | `2001138c` | `20015454` | confirmed |
| `16 58` | SSB transmit bandwidth | yes, p. 4 | 1.30 | SR | 1 / 0 | N | `200113f4` | `20015490` | confirmed |
| `16 5E` | Main/Sub tracking | yes, p. 4 | 1.30 | SR | 1 / 0 | N | `2001141c` | `200154b0` | confirmed |
| `16 65` | IP+ | yes, p. 4 | 1.30 | SR | 1 / 0 | N USB2 29 | `200114e0` | `200154c4` | confirmed |
| `16 66` | TX inhibit | yes, p. 4 | 1.44 | SR | 1 / 0 | N b2 | `20011514` | `200154e8` | confirmed |
| `16 67` | DPD | yes, p. 4 | 1.44 | SR | 1 / 0 | N | `200115a4` | `200154fc` | confirmed |
| `17` (no sub-command, or any other) | Send CW message (text as data) | yes, p. 4 | 1.30 | S | 1-30 / - | N | `20011600` | - | confirmed |
| `18 00` | Power off | yes, p. 4 | 1.30 | S | 0 / - | N P b11 | `20014690` | - | confirmed |
| `18 01` | Power on (needs a run of `FE` first) | yes, p. 4 | 1.30 | S | 0 / - | N P | `200146f4` | - | confirmed |
| `19 00` | Read transceiver ID | yes, p. 4 | 1.30 | R | - / 0 | N | - | `20014dd4` | confirmed |
| `1A 00` | Memory contents | yes, p. 4 | 1.30 | SR | 3-27 / 2 | N | `20011700` | `20015514` | confirmed |
| `1A 01` | Band stacking register | yes, p. 4 | 1.30 | SR | 16 / 2 | N | `20011830` | `200155a4` | confirmed |
| `1A 02` | Memory keyer contents | yes, p. 4 | 1.30 | SR | 2-71 / 1 | N | `2001189c` | `200155e8` | confirmed |
| `1A 03` | IF filter width | yes, p. 4 | 1.30 | SR | 1 / 0 | N 29 | `200119fc` | `2001561c` | confirmed |
| `1A 04` | AGC time constant | yes, p. 4 | 1.30 | SR | 1 / 0 | N 29 | `20011b70` | `20015678` | confirmed |
| `1A 05` | SET-menu item `05 nnnn` (see the 1A 05 section) | yes, p. 5 | 1.30 | SR | 3-66 / 2 | N | `20012d84` | `20015c34` | confirmed |
| `1A 06` | DATA mode (with filter) | yes, p. 8 | 1.30 | SR | 1-2 / 0 | N | `20012e08` | `20015ca4` | confirmed |
| `1A 07` | NTP server access | yes, p. 8 | 1.30 | SR | 1 / 0 | N | `20012f20` | `20015d04` | confirmed |
| `1A 08` | Read NTP access result | yes, p. 8 | 1.30 | R | - / 0 | N | - | `20015d1c` | confirmed |
| `1A 09` | AF mute | yes, p. 8 | 1.30 | SR | 1 / 0 | N 29 | `20012f94` | `20015d34` | confirmed |
| `1A 0A` | Read OVF indicator | yes, p. 8 | 1.30 | R | - / 0 | N USB2 29 | - | `20015d54` | confirmed |
| `1A 0B` | I/Q data output off/Main/Sub; accepted only on [USB 2] | yes, I/Q guide p. 8 | 1.30 | SR | 1 / 0 | N USB2 | `20012fa8` | `20015da0` | confirmed |
| `1A D0` | Factory reset: all settings to defaults; no password. **Danger: erases all settings (EEPROM write), no password.** | **no** | 1.30 | S | 0 / - | N b11 | `20015ddc` | - | inferred |
| `1A D1` | Sets a service flag kept beside the region code. **Danger: writes a persistent flag beside the region code (EEPROM, inferred).** | **no** | 1.30 | S | 1 / - | N b11 | `20015df0` | - | inferred |
| `1A D3` | Runs a service diagnostic and replies with the result | **no** | 1.30 | S | 0 / - | N | `20011bf4` | - | inferred |
| `1A D5` | Read region (destination) code | **no** | 1.30 | R | - / 0 | N S | - | `20015e30` | inferred |
| `1A D6` | Read an internal measurement, 0-255 | **no** | 1.30 | R | - / 0 | N S | - | `20015e80` | inferred |
| `1A D7` | MAC-address write, password `SX-3864 MAC Write`. Takes exactly the password's 17 bytes, so like the IC-9700's it probably arms the write rather than carrying the address. **Danger: arms a change of the network identity (MAC).** | **no** | 1.44 | S | 17 / - | N | `20013004` | - | inferred |
| `1A E0` | Enter factory alignment mode; password `SX-3864 Adjust`. **Danger: opens alignment mode, whose menu writes calibration.** | **no** | 1.30 | S | 14 / - | N b11 | `2001304c` | - | confirmed |
| `1A E1` | Reset/clear variant; data byte must be 0. **Danger: erases settings.** | **no** | 1.30 | S | 0 / - | S b11 | `20013080` | - | inferred |
| `1A E2` | Select a service sub-mode (6, 7, 8 select alignment steps). **Danger: selects alignment steps.** | **no** | 1.30 | S | 1-2 / - | S | `200130a4` | - | inferred |
| `1A E3` | Select the band/channel the next service operation acts on | **no** | 1.30 | S | 0 / - | S | `200130f0` | - | inferred |
| `1A E4` | Read a minor service value | **no** | 1.30 | R | - / 0 | S | - | `20015eac` | inferred |
| `1A E5` | Write a service (calibration) value. **Danger: writes calibration (EEPROM).** | **no** | 1.30 | S | 2-4 / - | S | `20013110` | - | inferred |
| `1A E6` | Table entry with no handler: always NG | **no** | 1.30 | - | - / - | S | - | - | confirmed |
| `1B 00` | Repeater tone frequency | yes, p. 8 | 1.30 | SR | 2-3 / 0 | N 29 | `2001322c` | `20015ebc` | confirmed |
| `1B 01` | TSQL tone frequency | yes, p. 8 | 1.30 | SR | 2-3 / 0 | N 29 | `20013234` | `20015ec8` | confirmed |
| `1C 00` | TX/RX state (CAT PTT) | yes, p. 9 | 1.30 | SR | 1 / 0 | N USB2 | `2001323c` | `2000f03c` | confirmed |
| `1C 01` | Antenna tuner off/on/tune | yes, p. 9 | 1.30 | SR | 1 / 0 | N b5 | `20013460` | `20015ed4` | confirmed |
| `1C 02` | Transmit frequency monitor (XFC) | yes, p. 9 | 1.30 | SR | 1 / 0 | N USB2 | `200134cc` | `20015eec` | confirmed |
| `1C 03` | Read transmit frequency | yes, p. 9 | 1.30 | R | - / 0 | N | - | `2000f008` | confirmed |
| `1C 04` | CI-V output for an antenna controller | yes, p. 9 | 1.30 | SR | 1 / 0 | N | `20013530` | `20015f00` | confirmed |
| `1C 05` | Not in the 2025 guide; read-only; **aliases `1E 00`** (record-count reader; shares capability index 135) | **no** | 1.44 | R | - / 0 | N | - | `20015f10` | inferred (independent analysis) |
| `1E 00` | Read number of TX bands | yes, p. 9 | 1.30 | R | - / 0 | N | - | `20015f10` | confirmed |
| `1E 01` | Read TX band edges | yes, p. 9 | 1.30 | R | - / 1 | N | - | `20015f2c` | confirmed |
| `1E 02` | Read number of user TX bands | yes, p. 9 | 1.30 | R | - / 0 | N | - | `20015f80` | confirmed |
| `1E 03` | User TX band edges | yes, p. 9 | 1.30 | SR | 2-12 / 1 | N | `20013560` | `20015f9c` | confirmed |
| `21 00` | RIT frequency | yes, p. 9 | 1.30 | SR | 1-3 / 0 | N | `200137a8` | `20016008` | confirmed |
| `21 01` | RIT on/off | yes, p. 9 | 1.30 | SR | 1 / 0 | N | `200138a8` | `20016014` | confirmed |
| `21 02` | ΔTX on/off | yes, p. 9 | 1.30 | SR | 1 / 0 | N | `200138f8` | `20016028` | confirmed |
| `25` | Selected/unselected VFO frequency; the `00`/`01` byte is read by the handler | yes, p. 9 | 1.30 | SR | 2-6 / 1 | N USB2 | `20013920` | `2001603c` | confirmed |
| `26` | Selected/unselected VFO mode and filter; the `00`/`01` byte is read by the handler | yes, p. 9 | 1.30 | SR | 2-4 / 1 | N USB2 | `20013984` | `20016078` | confirmed |
| `27 00` | Scope waveform data | yes, p. 9 | 1.30 | - | - / - | N | - | - | confirmed |
| `27 10` | Scope on/off | yes, p. 9 | 1.30 | SR | 1 / 0 | N b10 | `20013a0c` | `200160dc` | confirmed |
| `27 11` | Scope data output on/off | yes, p. 9 | 1.30 | SR | 1 / 0 | N | `20013a3c` | `20016104` | confirmed |
| `27 12` | Main/Sub scope | yes, p. 9 | 1.30 | SR | 1 / 0 | N | `20013b04` | `20016148` | confirmed |
| `27 13` | Single/dual scope | yes, p. 9 | 1.30 | SR | 1 / 0 | N | `20013b50` | `20016158` | confirmed |
| `27 14` | Scope mode (centre/fixed/scroll) | yes, p. 9 | 1.30 | SR | 2 / 1 | N | `20013b8c` | `20016168` | confirmed |
| `27 15` | Scope span | yes, p. 9 | 1.30 | SR | 2-6 / 1 | N | `20013bc8` | `200161c0` | confirmed |
| `27 16` | Scope edge number | yes, p. 9 | 1.30 | SR | 2 / 1 | N | `20013c88` | `200161e8` | confirmed |
| `27 17` | Scope hold | yes, p. 9 | 1.30 | SR | 2 / 1 | N | `20013d2c` | `20016230` | confirmed |
| `27 19` | Scope reference level | yes, p. 9 | 1.30 | SR | 4 / 1 | N | `20013d70` | `20016260` | confirmed |
| `27 1A` | Scope sweep speed | yes, p. 9 | 1.30 | SR | 2 / 1 | N | `20013e38` | `200162f0` | confirmed |
| `27 1B` | Scope during TX | yes, p. 9 | 1.30 | SR | 1 / 0 | N | `20013e6c` | `20016310` | confirmed |
| `27 1C` | Scope centre type | yes, p. 9 | 1.30 | SR | 1 / 0 | N | `20013e94` | `20016320` | confirmed |
| `27 1D` | Scope VBW | yes, p. 9 | 1.30 | SR | 2 / 1 | N | `20013ed4` | `20016330` | confirmed |
| `27 1E` | Scope fixed edge frequencies | yes, p. 9 | 1.30 | SR | 12 / 2 | N | `20013f08` | `2001634c` | confirmed |
| `27 1F` | Scope RBW | yes, p. 9 | 1.30 | SR | 2 / 1 | N | `20014068` | `200163cc` | confirmed |
| `27 20` | Scope marker position (fixed/scroll) | yes, p. 9 | 1.30 | SR | 1 / 0 | N | `2001409c` | `200163e8` | confirmed |
| `28 00` | Voice TX memory (send T1-T8, or cancel) | yes, p. 9 | 1.30 | S | 1 / - | N | `200140dc` | - | confirmed |
| `2A 00` | Read/write 13-byte VFO/frequency records, a ring of four (SQ6EMM) | **no** | 1.44 | SR | 2 / 1 | N b2 | `20014214` | `20016470` | inferred |
| `2A 01` | Extended antenna/tuner control (SQ6EMM) | **no** | 1.44 | S | 1 / - | N b2 b6 | `20014240` | - | inferred |
| `2A 02` | A further sub-level (SQ6EMM) | **no** | 1.44 | S | 2-7 / - | N b2 b5 b6 | `20014474` | - | inferred |

### The `29` prefix

`29` has no table entry. The lookup (`0x2000e924`, 1.45) tests for it before the bound check:
when the command is `29`, it requires the next byte to be `00` (Main) or `01` (Sub), moves the
rest of the frame down by two bytes, notes that a prefix was given, and carries on with the inner
command. That command must have flag bit 9 set, or the answer is NG; when it has, the Main/Sub
byte is written into bit 6 of a state byte (`0x202014b7`) before the handler runs. So the prefix
selects the receiver for the one command that follows. **Confirmed (static).** Bit 9 is set on 37
entries, and they are the entries the guide marks with a superscript `29`, with one exception:
the guide marks `15 07` (overflow status), whose firmware entry lacks the bit, so `29 0x 15 07`
would be refused. Not tried on a radio.

### Notes on particular entries

- **[USB 2] has its own command set.** See the USB2 flag above: 17 table entries for the I/Q
  guide's 16 listed items, and `1A 0B` (I/Q output on/off, Main or Sub) is accepted only there.
- **`07`** has no `00`/`01`/`A0` sub-commands; VFO mode is selected with the fallback row (`07`
  alone), and the guide lists no VFO A/B commands for this radio either.
- **`12`** (antenna) has no list; its handler reads the `00`/`01` byte.
- **`1C 05`** (1.44) is read-only and in no guide. An independent static analysis, 24 Nov 2026, found it aliases the `1E 00` record-count reader (both share capability index 135 at `0x201168c8`), so it returns the same count (**inferred**).
- **`2A 00`-`02`** (1.44) are undocumented. `2A 00` has a read handler (one data byte selects the
  read) and takes two bytes to set; `2A 01` one byte; `2A 02` two to seven. SQ6EMM's readings are
  given in the table; none was re-traced here.
- **`15 11`-`15 16`** (the transmit meters) read 0 unless the transmit output phase is on. Each
  answers from its own law: Po from the forward sensor, SWR from forward and reflected, ALC, COMP
  from the RF FPGA's replies, Vd and Id from main ADC channels 3 and 4, all scaled by 255/17293;
  SWR 1.5 and 2.0 read 48 and 80, Icom's published scale. The values depend on each radio's
  calibration (**confirmed (static)**; the laws **confirmed (emulator)** against a synthetic
  calibration record; COMP's path not reached; [firmware-implementation.md](firmware-implementation.md#power-supply-and-drive)).
- **`1C 01 02`** (tune) sets the tune power reference and keys with transmit reason `0x0200`; with
  an external tuner sensed it goes to that tuner instead (**confirmed (emulator)**;
  [firmware-implementation.md](firmware-implementation.md#power-supply-and-drive)).
- **`16 66` (TX inhibit) and `16 67` (DPD)** arrived with 1.44 and are in the 2025 guide.
- **The lookup ignores the sub-command length byte**, which is 0 throughout, and matches one
  byte, as on the IC-7300.
- **Commands `F0` and above** are dropped without a reply.

## The `1A 05` SET menu

`1A 05` is one row of the table above, but behind it is a second table. Its set and read
handlers both pass the item number (two BCD bytes) to a lookup (`0x20011c08` in 1.45; set handler `0x20012d84`, read handler `0x20015c34`) that
converts it to binary, refuses 0 and anything above a bound, and indexes a table of 4-byte
entries by item number minus one. Each entry holds a parameter byte, a kind and a 16-bit
identifier. Kind 0 items are stored settings, handled by one routine and looked up by the
identifier; kind 1 items have code of their own (in 1.45: `0290`-`0295`); any other kind is answered
NG. The lookup's bound is therefore the highest item the firmware accepts, and the table holds
exactly that many entries. [`civ_tables.py`](../tools/civ_tables.py) reads both by following the
handler's first call.

| Version | Highest `1A 05` item | Kind 0 | Kind 1 | Table address (first build at that count) |
|---|---|---|---|---|
| 1.30 | 0309 | 303 | 6 | `2010b90c` (1.30) |
| 1.44 | 0310 | 304 | 6 | `201159dc` (1.44) |

The 2025 guide lists `0001`-`0310`, matching 1.44 and 1.45; `0310` (IC-PW2 dual connection)
is the item 1.44 added over 1.30's 309. The six kind-1 items, `0290`-`0295`, are the NB depth and
width, the two VOX delays and the APF type and level.

Item numbers are taken to be kept between releases, as the IC-9700's two guide editions and
the IC-7300's information sheets show for those radios; only one IC-7610 guide is held, so this
is **inferred** here. The identifiers inside the entries change between releases.

Every item, `0001` to `0310`, with its menu path, data format, the settings descriptor it reaches
and that descriptor's default, is listed in [civ-set-items.md](civ-set-items.md).

## How the set grew

| Step | Entries after | Added | `1A 05` items |
|---|---|---|---|
| 1.30 → 1.44 | 165 | `16 66`, `16 67`, `1A D7`, `1C 05`, `2A 00`, `2A 01`, `2A 02` | 309 → 310 |

1.30 to 1.44 added seven entries: `16 66` (TX inhibit), `16 67` (DPD), `1A D7` (MAC write),
`1C 05`, and `2A 00`-`02`. The table grew from 42 slots (`00`-`29`) to 43 to make room for `2A`;
in 1.30 slot `29` exists but is empty, the prefix being handled before the table as in 1.45.
Releases between 1.30 and 1.44 are held but not scanned for this table, so which of them
brought each addition is not known. 1.44 to 1.45 changed nothing in the table.

The flags word changed shape between 1.30 and 1.44 (read length from bit 10 to bit 13, set
limits from 12 and 17 to 15 and 20, and different test masks); the script reads the positions
from each release's code.

## Where the tables are, release by release

| Release | Command table | Handler table | Lookup function | Slots | Entries | `1A 05` items | `1A 05` table |
|---|---|---|---|---|---|---|---|
| 1.30 | `2010be1c` | `2010bf6c` | `2000dfdc` | 42 | 158 | 309 | `2010b90c` |
| 1.44 | `20115f00` | `20116058` | `2000e924` | 43 | 165 | 310 | `201159dc` |
| 1.45 | `20115f00` | `20116058` | `2000e924` | 43 | 165 | 310 | `201159dc` |

The "lookup function" is the start of the function that indexes the command table (its literal
pool holds the table's address); civ-engine.md's dispatch addresses for the IC-9700 are the bound
test inside it. Slots are taken from the lookup's bound compare and confirmed by the handler
table's address in the same literal pool.

## Cross-check against civ-engine.md

- **Counts agree** for 1.44 and 1.45: 165 entries in 43 slots, as in civ-engine.md and
  command-reference.md.
- **Addresses agree**: command table `0x20115f00`, handler table `0x20116058`, lookup
  `0x2000e924` (1.45).
- **New: 1.30**, which civ-engine.md lists as not read: 158 entries in 42 slots, command table
  `0x2010be1c`, handler table `0x2010bf6c`, lookup `0x2000dfdc`. So the IC-7610 set did grow,
  and `2A` arrived after 1.30, not "1.44 or earlier".
- **Bit 3** is described in civ-engine.md as always set on the IC-7610. It is set on every entry
  but `1A 0B`, and its partner bit 4 is the [USB 2] permission.
- **`1A 05` maximum**: command-reference.md has "about 0310"; the firmware and the guide both
  give 0310.

## Disagreements and open points

- **`15 07` and the `29` prefix**: the guide marks it as accepting the prefix; the 1.44 and 1.45
  tables do not.
- **`1C 05`** and the **`2A`** commands: undocumented; meanings unknown or SQ6EMM's.
- **Bit 12** and the **b2, b5, b6, b10, b11** bits are not traced.
- **Releases between 1.30 and 1.44**, and before 1.30, are held and decoded
  ([firmware.md](firmware.md#releases-held)) but not scanned for this table, so when an entry
  between 1.30 and 1.44 appeared is not narrowed.

## Evidence

| Claim | Source | Confidence |
|---|---|---|
| Entries, sub-command lists, data lengths, flags and handler addresses (1.30, 1.44, 1.45) | `tools/civ_tables.py` over the three decoded main images (this page, 22 Nov 2026) | confirmed (static) |
| `29` prefix handling, bit 9, the USB2 channel test, field positions | lookup `0x2000e924` (1.45) | confirmed (static) |
| Meanings and "In guide" column | Icom, *IC-7610 CI-V Reference Guide*, A7380-7EX-4 (September 2025), pp. 3-9 | confirmed |
| [USB 2] accepts 17 commands; `1A 0B` is I/Q output | Icom, *IC-7610 I/Q Output Reference Guide* (A7380-10EX), p. 8 | confirmed |
| `1A 05` lookup and entry layout | `0x20011c08` and the `1A 05` handlers (1.45) | confirmed (static) |
| 1.30 table | the script over the 1.30 main image, decoded for this page | confirmed (static) |
| `2A` meanings | SQ6EMM, ic7610 `UNDOCUMENTED_CIV.md` | SQ6EMM's reading |
| Service-code meanings | SQ6EMM; [undocumented.md](../common/civ/undocumented.md) | SQ6EMM's reading |

Credits: the two-table design of the CI-V engine, the handler-row layout and the first reading of
the flags word are jeskko's IC-7300 work (icom-emu, MIT). The numbering and first description of
the `1A D0`-`E7` service codes are SQ6EMM's (MIT). SQ6EMM's IC-7610 notes give the readings of `2A`. Command meanings are
summarised from Icom's documentation, not copied.
