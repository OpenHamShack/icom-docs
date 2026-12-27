# IC-9700 CI-V commands, read from the firmware

Every CI-V command the IC-9700 accepts is listed in a table inside its main firmware image
(see [../common/civ/civ-engine.md](../common/civ/civ-engine.md)). This page is that table, read out
of every IC-9700 release held here and set against Icom's own documentation: one row per
(command, sub-command) the firmware will dispatch, what it does, whether Icom documents it, the
release it first appears in, the data lengths and permission bits the firmware enforces, and the
handler that runs it. A second table covers the SET-menu items reached through `1A 05`, which
the firmware keeps in a table of their own. For data formats, read Icom's guide; this page says
what exists and where the firmware deals with it.

## Summary

- **192 entries** in 39 commands, in a table of 41 command slots (`00`-`28`),
  in E1.50 (E1.50 and J1.50 are identical). Behind `1A 05` there are **351 SET-menu items**
  (`0001` to `0351`).
- **Releases scanned:** all 31 held: J1.02, J1.03, E/J 1.05, 1.06, 1.10, 1.11, 1.13, 1.20, 1.21, E1.23, E/J 1.24, 1.30, 1.31, J1.32, J1.40-J1.44, E/J 1.50. E and J builds of one version have identical entries and the same number of `1A 05` items.
- **Documented:** 178 of the 192 entries appear in Icom, *IC-9700 CI-V Reference Guide*, A7508-3EX-4 (March 2023);
  14 do not. Thirteen of those are the `1A D0`-`E7` service block; the fourteenth is `27 13` (single/dual scope), which the firmware has had since J1.02 but the guide does not list. The guide lists `1A 05` items `0001` to
  `0350`; the firmware has one more, `0351`, from 1.40 on.
- **Meaning:** 183 rows confirmed (by Icom's documentation or a traced handler), 8 inferred,
  1 unknown.
- **How it was produced:** [`tools/civ_tables.py`](../tools/civ_tables.py), run over the user's
  own decoded images, plus the annotation on this page. To regenerate the raw rows:

  ```
  python3 tools/civ_tables.py history --radio ic9700 <dir>/*/main.bin > ic9700-civ.csv
  python3 tools/civ_tables.py dump --radio ic9700 <dir>/1.50-E/main.bin --format json
  ```

  `<dir>` holds one directory per release named like `1.50-E` or `1.02-J`, each holding that release's decoded main image as `main.bin`. The script contains no firmware bytes; it finds the tables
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
- **In guide**: the page of the 2023 CI-V Reference Guide that lists the entry (printed page numbers),
  or **no**. Where the guide documents values that reach the firmware through a fallback row (the ΔF spans `0E A1`-`A7`), that row is counted as documented.
- **First**: the first release held that has the entry; J1.02 is the earliest held, so it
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
  - **N** and **S**: bits 0 and 1. The lookup requires bit 0 when the mode byte (`0x2041061b` in
    E1.50) is 0 and bit 1 when it is 1; with any other value it tests neither. Ordinary commands carry N only;
    `1A E1`-`E7` carry S only; `1A D5` and `D6` carry both. Reading them as "normal state" and
    "service (alignment) state" is **inferred** (see [undocumented.md](../common/civ/undocumented.md)).
  - **P**: bit 4. Required when the radio-state byte (`0x2041039a`) is 1 or 4. Only `18 00` and
    `18 01` carry it, so states 1 and 4 are most likely "off" and "standby", in which only the power
    commands are accepted. **Inferred.**
  - **b5**: bit 5. Tested in the set path (`0x2000f6c4`, E1.50), which refuses the set while a
    per-band status bit or a mode byte (`0x2041073c` = `0x2c` or `0x17`) says so. Carried by the scan
    starts, `16 5A` (satellite mode), `1A 0A` and `27 10`. The state has not been identified.
  - **b6**: bit 6. Refused while a second status bit is set, and after a successful set the
    dispatcher calls `0x2003c59c`. Carried by `18 00`, `1A D0`, `1A E0` and `1A E1`, each of which
    ends in a shutdown, a reset or a mode change. Read as "action that restarts the radio's
    state": **inferred**.
- **Set handler / Read handler**: addresses in E1.50. A third pointer, the read precheck, is in
  the script's output.
- **Conf.**: confirmed (Icom's documentation or a traced handler gives the meaning), inferred
  (from handler behaviour, strings, other radios' guides or SQ6EMM), unknown.

## The commands

| Bytes | Meaning | In guide | First | S/R | Data (set / read) | Flags | Set handler | Read handler | Conf. |
|---|---|---|---|---|---|---|---|---|---|
| `00` | Frequency, sent by transceive (accepted as a set) | yes, p. 4 | J1.02 | S | 1-5 / - | N | `200124f8` | - | confirmed |
| `01` | Mode and filter, sent by transceive (accepted as a set) | yes, p. 4 | J1.02 | S | 1-2 / - | N | `20012938` | - | confirmed |
| `02` | Read band-edge frequencies | yes, p. 4 | J1.02 | R | - / 0 | N | - | `2001a10c` | confirmed |
| `03` | Read operating frequency | yes, p. 4 | J1.02 | R | - / 0 | N | - | `2001a204` | confirmed |
| `04` | Read operating mode and filter | yes, p. 4 | J1.02 | R | - / 0 | N | - | `2001a244` | confirmed |
| `05` | Set operating frequency | yes, p. 4 | J1.02 | S | 1-5 / - | N | `20012514` | - | confirmed |
| `06` | Set operating mode (and filter) | yes, p. 4 | J1.02 | S | 1-2 / - | N | `20012950` | - | confirmed |
| `07` (no sub-command, or any other) | Select VFO mode (`07` with no sub-command) | yes, p. 4 | J1.02 | S | 0 / - | N | `20012af4` | - | confirmed |
| `07 00` | Select VFO A (in satellite mode, VFO mode) | yes, p. 4 | J1.02 | S | 0 / - | N | `20012b34` | - | confirmed |
| `07 01` | Select VFO B | yes, p. 4 | J1.02 | S | 0 / - | N | `20012b48` | - | confirmed |
| `07 A0` | Equalise VFO A and VFO B | yes, p. 4 | J1.02 | S | 0 / - | N | `20012b5c` | - | confirmed |
| `07 B0` | Exchange Main and Sub bands | yes, p. 4 | J1.02 | S | 0 / - | N | `20012c14` | - | confirmed |
| `07 D0` | Select the Main band | yes, p. 4 | J1.02 | S | 0 / - | N | `20012d50` | - | confirmed |
| `07 D1` | Select the Sub band | yes, p. 4 | J1.02 | S | 0 / - | N | `20012d58` | - | confirmed |
| `07 D2` | Set/read Main/Sub band selection | yes, p. 4 | J1.02 | SR | 1 / 0 | N | `20012d60` | `2001a294` | confirmed |
| `08` | Select memory mode, or a memory/satellite channel | yes, p. 4 | J1.02 | S | 0-2 / - | N | `20012d80` | - | confirmed |
| `09` | Memory write | yes, p. 4 | J1.02 | S | 0 / - | N | `20013148` | - | confirmed |
| `0A` | Memory to VFO | yes, p. 4 | J1.02 | S | 0 / - | N | `20013208` | - | confirmed |
| `0B` | Memory clear | yes, p. 4 | J1.02 | S | 0 / - | N | `200132a0` | - | confirmed |
| `0C` | Read duplex offset | yes, p. 4 | J1.02 | R | - / 0 | N | - | `2001a2a8` | confirmed |
| `0D` | Set duplex offset | yes, p. 4 | J1.02 | S | 1-3 / - | N | `20013340` | - | confirmed |
| `0E` (no sub-command, or any other) | Scan: any sub-byte not listed, which is how the documented ΔF span codes `A1`–`A7` arrive | yes, p. 4 (as `0E A1`-`A7`) | J1.02 | S | 1 / - | N | `20013614` | - | confirmed |
| `0E 00` | Stop scan | yes, p. 4 | J1.02 | S | 0 / - | N | `2001348c` | - | confirmed |
| `0E 01` | Start programmed/memory scan | yes, p. 4 | J1.02 | S | 0 / - | N b5 | `200135ac` | - | confirmed |
| `0E 02` | Start programmed scan | yes, p. 4 | J1.02 | S | 0 / - | N b5 | `200135dc` | - | confirmed |
| `0E 03` | Start ΔF scan | yes, p. 4 | J1.02 | S | 0 / - | N b5 | `200135e4` | - | confirmed |
| `0E 12` | Start fine programmed scan | yes, p. 4 | J1.02 | S | 0 / - | N b5 | `200135ec` | - | confirmed |
| `0E 13` | Start fine ΔF scan | yes, p. 4 | J1.02 | S | 0 / - | N b5 | `200135f4` | - | confirmed |
| `0E 22` | Start memory scan | yes, p. 4 | J1.02 | S | 0 / - | N b5 | `200135fc` | - | confirmed |
| `0E 23` | Start select-memory scan | yes, p. 4 | J1.02 | S | 0 / - | N b5 | `20013604` | - | confirmed |
| `0E 24` | Start mode-select scan | yes, p. 4 | J1.02 | S | 0 / - | N b5 | `2001360c` | - | confirmed |
| `0E B0` | Clear select-channel mark | yes, p. 4 | J1.02 | S | 0 / - | N | `200136f4` | - | confirmed |
| `0E B1` | Mark as select channel | yes, p. 4 | J1.02 | S | 0-1 / - | N | `200136fc` | - | confirmed |
| `0E B2` | Set select-memory scan channel group | yes, p. 4 | J1.02 | S | 1 / - | N | `20013740` | - | confirmed |
| `0E D0` | Scan resume off | yes, p. 4 | J1.02 | S | 0 / - | N | `200137f4` | - | confirmed |
| `0E D3` | Scan resume on | yes, p. 4 | J1.02 | S | 0 / - | N | `200137fc` | - | confirmed |
| `0F` (no sub-command, or any other) | Read split/duplex state (`0F` with no sub-command) | yes, p. 4 | J1.02 | R | - / 0 | N | - | `2001a2f8` | confirmed |
| `0F 00` | Split off | yes, p. 4 | J1.02 | S | 0 / - | N | `20013804` | - | confirmed |
| `0F 01` | Split on | yes, p. 4 | J1.02 | S | 0 / - | N | `20013804` | - | confirmed |
| `0F 10` | Simplex | yes, p. 4 | J1.02 | S | 0 / - | N | `20013a58` | - | confirmed |
| `0F 11` | Duplex minus | yes, p. 4 | J1.02 | S | 0 / - | N | `20013a60` | - | confirmed |
| `0F 12` | Duplex plus | yes, p. 4 | J1.02 | S | 0 / - | N | `20013a68` | - | confirmed |
| `0F 13` | DD repeater simplex (RPS) | yes, p. 4 | J1.02 | S | 0 / - | N | `20013a70` | - | confirmed |
| `10` | Set/read tuning step | yes, p. 4 | J1.02 | SR | 1 / 0 | N | `20013a78` | `2001a3fc` | confirmed |
| `11` | Set/read attenuator | yes, p. 4 | J1.02 | SR | 1 / 0 | N | `20013bdc` | `2001a468` | confirmed |
| `13 00` | Announce all (S-meter, frequency, mode) | yes, p. 4 | J1.02 | S | 0 / - | N | `20013b1c` | - | confirmed |
| `13 01` | Announce frequency and S-meter | yes, p. 4 | J1.02 | S | 0 / - | N | `20013b1c` | - | confirmed |
| `13 02` | Announce mode | yes, p. 4 | J1.02 | S | 0 / - | N | `20013b94` | - | confirmed |
| `14 01` | AF level | yes, p. 4 | J1.02 | SR | 1-2 / 0 | N | `20013cec` | `2001a494` | confirmed |
| `14 02` | RF gain | yes, p. 4 | J1.02 | SR | 1-2 / 0 | N | `20013d2c` | `2001a4ac` | confirmed |
| `14 03` | Squelch level | yes, p. 4 | J1.02 | SR | 1-2 / 0 | N | `20013d5c` | `2001a4c4` | confirmed |
| `14 06` | NR level | yes, p. 4 | J1.02 | SR | 1-2 / 0 | N | `20013e08` | `2001a4dc` | confirmed |
| `14 07` | Twin PBT inner | yes, p. 4 | J1.02 | SR | 1-2 / 0 | N | `20014084` | `2001a694` | confirmed |
| `14 08` | Twin PBT outer | yes, p. 4 | J1.02 | SR | 1-2 / 0 | N | `2001408c` | `2001a69c` | confirmed |
| `14 09` | CW pitch | yes, p. 4 | J1.02 | SR | 1-2 / 0 | N | `20013e2c` | `2001a510` | confirmed |
| `14 0A` | RF power | yes, p. 4 | J1.02 | SR | 1-2 / 0 | N | `20013e38` | `2001a54c` | confirmed |
| `14 0B` | MIC gain | yes, p. 4 | J1.02 | SR | 1-2 / 0 | N | `20013e44` | `2001a584` | confirmed |
| `14 0C` | Keying speed | yes, p. 4 | J1.02 | SR | 1-2 / 0 | N | `20013e50` | `2001a590` | confirmed |
| `14 0D` | Notch position | yes, p. 4 | J1.02 | SR | 1-2 / 0 | N | `20013e5c` | `2001a59c` | confirmed |
| `14 0E` | Compressor level | yes, p. 4 | J1.02 | SR | 1-2 / 0 | N | `20013e80` | `2001a5d0` | confirmed |
| `14 0F` | Break-in delay | yes, p. 4 | J1.02 | SR | 1-2 / 0 | N | `20013e8c` | `2001a5fc` | confirmed |
| `14 12` | NB level | yes, p. 4 | J1.02 | SR | 1-2 / 0 | N | `20013e98` | `2001a6a4` | confirmed |
| `14 15` | Monitor gain | yes, p. 4 | J1.02 | SR | 1-2 / 0 | N | `20013ebc` | `2001a6c8` | confirmed |
| `14 16` | VOX gain | yes, p. 4 | J1.02 | SR | 1-2 / 0 | N | `20013ec8` | `2001a6d4` | confirmed |
| `14 17` | Anti-VOX gain | yes, p. 4 | J1.02 | SR | 1-2 / 0 | N | `20013ed4` | `2001a6e0` | confirmed |
| `14 19` | Display brightness | yes, p. 4 | J1.02 | SR | 1-2 / 0 | N | `20013f4c` | `2001a6ec` | confirmed |
| `15 01` | Read squelch (noise/S-meter) status | yes, p. 4 | J1.02 | R | - / 0 | N | - | `2001a6f8` | confirmed |
| `15 02` | Read S-meter | yes, p. 4 | J1.02 | R | - / 0 | N | - | `2001a750` | confirmed |
| `15 05` | Read tone/other squelch status | yes, p. 4 | J1.02 | R | - / 0 | N | - | `2001a758` | confirmed |
| `15 07` | Read OVF (overflow) status | yes, p. 4 | J1.02 | R | - / 0 | N | - | `2001a774` | confirmed |
| `15 11` | Read Po meter | yes, p. 4 | J1.02 | R | - / 0 | N | - | `2001a7b8` | confirmed |
| `15 12` | Read SWR meter | yes, p. 5 | J1.02 | R | - / 0 | N | - | `2001a7c0` | confirmed |
| `15 13` | Read ALC meter | yes, p. 5 | J1.02 | R | - / 0 | N | - | `2001a7c8` | confirmed |
| `15 14` | Read COMP meter | yes, p. 5 | J1.02 | R | - / 0 | N | - | `2001a7d0` | confirmed |
| `15 15` | Read Vd meter | yes, p. 5 | J1.02 | R | - / 0 | N | - | `2001a7d8` | confirmed |
| `15 16` | Read Id meter | yes, p. 5 | J1.02 | R | - / 0 | N | - | `2001a7e0` | confirmed |
| `16 02` | Preamp / external preamp | yes, p. 5 | J1.02 | SR | 1 / 0 | N | `20014094` | `2001a7e8` | confirmed |
| `16 12` | AGC time constant | yes, p. 5 | J1.02 | SR | 1 / 0 | N | `20014210` | `2001a830` | confirmed |
| `16 22` | Noise blanker | yes, p. 5 | J1.02 | SR | 1 / 0 | N | `200142d0` | `2001a850` | confirmed |
| `16 40` | Noise reduction | yes, p. 5 | J1.02 | SR | 1 / 0 | N | `200142dc` | `2001a874` | confirmed |
| `16 41` | Auto notch | yes, p. 5 | J1.02 | SR | 1 / 0 | N | `20014450` | `2001a898` | confirmed |
| `16 42` | Repeater tone | yes, p. 5 | J1.02 | SR | 1 / 0 | N | `20014590` | `2001a8d0` | confirmed |
| `16 43` | Tone squelch | yes, p. 5 | J1.02 | SR | 1 / 0 | N | `200145a0` | `2001a8f0` | confirmed |
| `16 44` | Speech compressor | yes, p. 5 | J1.02 | SR | 1 / 0 | N | `20014314` | `2001a918` | confirmed |
| `16 45` | Monitor | yes, p. 5 | J1.02 | SR | 1 / 0 | N | `2001431c` | `2001a928` | confirmed |
| `16 46` | VOX | yes, p. 5 | J1.02 | SR | 1 / 0 | N | `20014324` | `2001a940` | confirmed |
| `16 47` | Break-in | yes, p. 5 | J1.02 | SR | 1 / 0 | N | `20014608` | `2001a958` | confirmed |
| `16 48` | Manual notch | yes, p. 5 | J1.02 | SR | 1 / 0 | N | `20014458` | `2001a968` | confirmed |
| `16 4A` | AFC | yes, p. 5 | J1.02 | SR | 1 / 0 | N | `20014630` | `2001a9c8` | confirmed |
| `16 4B` | DTCS | yes, p. 5 | J1.02 | SR | 1 / 0 | N | `200145b0` | `2001a9a0` | confirmed |
| `16 4F` | Twin peak filter | yes, p. 5 | J1.02 | SR | 1 / 0 | N | `2001432c` | `2001a9f4` | confirmed |
| `16 50` | Dial lock | yes, p. 5 | J1.02 | SR | 1 / 0 | N | `2001435c` | `2001aa1c` | confirmed |
| `16 56` | DSP IF filter shape (sharp/soft) | yes, p. 5 | J1.02 | SR | 1 / 0 | N | `20014678` | `2001aa40` | confirmed |
| `16 57` | Manual notch width | yes, p. 5 | J1.02 | SR | 1 / 0 | N | `20014704` | `2001aa98` | confirmed |
| `16 58` | SSB transmit bandwidth | yes, p. 5 | J1.02 | SR | 1 / 0 | N | `20014780` | `2001aadc` | confirmed |
| `16 59` | Sub band (Dualwatch) on/off | yes, p. 5 | J1.02 | SR | 1 / 0 | N | `200147a8` | `2001aaf4` | confirmed |
| `16 5A` | Satellite mode | yes, p. 5 | J1.02 | SR | 1 / 0 | N b5 | `20014800` | `2001ab08` | confirmed |
| `16 5B` | DSQL/CSQL (digital squelch) | yes, p. 5 | J1.02 | SR | 1 / 0 | N | `20014880` | `2001ab1c` | confirmed |
| `16 5C` | GPS TX mode | yes, p. 5 | J1.02 | SR | 1 / 0 | N | `20014940` | `2001ab30` | confirmed |
| `16 5D` | Tone squelch function type (the guide prints the row without its `5D` label) | yes, p. 5 (row printed without its `5D` label) | J1.02 | SR | 1 / 0 | N | `2001494c` | `2001ab40` | confirmed |
| `16 65` | IP+ | yes, p. 5 | J1.02 | SR | 1 / 0 | N | `200149b4` | `2001ab84` | confirmed |
| `17` (no sub-command, or any other) | Send CW message (text as data) | yes, p. 5 | J1.02 | S | 1-30 / - | N | `200149fc` | - | confirmed |
| `18 00` | Power off | yes, p. 5 | J1.02 | S | 0 / - | N P b6 | `20014b10` | - | confirmed |
| `18 01` | Power on (needs a run of `FE` first) | yes, p. 5 | J1.02 | S | 0 / - | N P | `20014b88` | - | confirmed |
| `19 00` | Read transceiver ID | yes, p. 5 | J1.02 | R | - / 0 | N | - | `2001aba8` | confirmed |
| `1A 00` | Memory contents | yes, p. 5 | J1.02 | SR | 4-67 / 3 | N | `20014c14` | `2001abb8` | confirmed |
| `1A 01` | Band stacking register | yes, p. 5 | J1.02 | SR | 17-49 / 2 | N | `20014dc0` | `2001ac84` | confirmed |
| `1A 02` | Memory keyer contents | yes, p. 5 | J1.02 | SR | 2-71 / 1 | N | `20014e50` | `2001acc8` | confirmed |
| `1A 03` | IF filter width | yes, p. 5 | J1.02 | SR | 1 / 0 | N | `20014f80` | `2001acfc` | confirmed |
| `1A 04` | AGC time constant | yes, p. 5 | J1.02 | SR | 1 / 0 | N | `200150d8` | `2001ad64` | confirmed |
| `1A 05` | SET-menu item `05 nnnn` (see the 1A 05 section) | yes, p. 5 | J1.02 | SR | 3-66 / 2 | N | `20016a4c` | `2001b57c` | confirmed |
| `1A 06` | DATA mode (with filter) | yes, p. 11 | J1.02 | SR | 1-2 / 0 | N | `20016ad0` | `2001b5ec` | confirmed |
| `1A 07` | Satellite memory contents | yes, p. 11 | J1.02 | SR | 3-106 / 2 | N | `20016e24` | `2001b64c` | confirmed |
| `1A 08` | NTP server access | yes, p. 11 | J1.02 | SR | 1 / 0 | N | `20016f70` | `2001b6dc` | confirmed |
| `1A 09` | Read NTP access result | yes, p. 11 | J1.02 | R | - / 0 | N | - | `2001b6f4` | confirmed |
| `1A 0A` | Read OVF indicator | yes, p. 11 | J1.02 | R | - / 0 | N b5 | - | `2001b70c` | confirmed |
| `1A 0B` | Picture TX (Share Pictures) | yes, p. 11 | 1.20 | SR | 1 / 0 | N | `20016fe4` | `2001b774` | confirmed |
| `1A 0C` | RPT MONI (DV repeater monitor) | yes, p. 11 | J1.40, E1.50 | SR | 1 / 0 | N | `20017044` | `2001b7b8` | confirmed |
| `1A D0` | Factory reset: all settings to defaults; no password (traced: calls the service-state routine with 3). **Danger: erases all settings (EEPROM write), no password.** | **no** | J1.02 | S | 0 / - | N b6 | `20017078` | - | confirmed |
| `1A D2` | D-STAR self-test; password `SX-3913 DV Check` (traced) | **no** | J1.02 | S | 16 / - | N | `2001708c` | - | confirmed |
| `1A D5` | Read region (destination) code | **no** | J1.02 | R | - / 0 | N S | - | `2001b7cc` | inferred |
| `1A D6` | Read an internal measurement, 0-255 | **no** | J1.02 | R | - / 0 | N S | - | `2001b81c` | inferred |
| `1A D7` | Arms a write of the Ethernet MAC address; password `SX-3913 MAC Write` (traced; see the notes). **Danger: arms a change of the network identity (MAC).** | **no** | 1.50 | S | 17 / - | N | `200170d0` | - | confirmed |
| `1A E0` | Enter factory alignment mode; password `SX-3913 Adjust` (traced). **Danger: opens alignment mode, whose menu writes calibration.** | **no** | J1.02 | S | 14 / - | N b6 | `20017118` | - | confirmed |
| `1A E1` | Reset/clear variant; data byte must be 0. **Danger: erases settings.** | **no** | J1.02 | S | 0 / - | S b6 | `2001714c` | - | inferred |
| `1A E2` | Select a service sub-mode (6, 7, 8 select alignment steps). **Danger: selects alignment steps.** | **no** | J1.02 | S | 1-2 / - | S | `20017170` | - | inferred |
| `1A E3` | Select the band/channel the next service operation acts on | **no** | J1.02 | S | 0 / - | S | `200171bc` | - | inferred |
| `1A E4` | Read a minor service value | **no** | J1.02 | R | - / 0 | S | - | `2001b844` | inferred |
| `1A E5` | Write a service (calibration) value. **Danger: writes calibration (EEPROM).** | **no** | J1.02 | S | 2-4 / - | S | `200171dc` | - | inferred |
| `1A E6` | Table entry with no handler: always NG | **no** | J1.02 | - | - / - | S | - | - | confirmed |
| `1A E7` | Service read; meaning unknown | **no** | J1.02 | R | - / 0 | S | - | `2001b854` | unknown |
| `1B 00` | Repeater tone frequency | yes, p. 11 | J1.02 | SR | 2-3 / 0 | N | `20017388` | `2001b8bc` | confirmed |
| `1B 01` | TSQL tone frequency | yes, p. 11 | J1.02 | SR | 2-3 / 0 | N | `20017390` | `2001b8c8` | confirmed |
| `1B 02` | DTCS code and polarity | yes, p. 11 | J1.02 | SR | 2-3 / 0 | N | `20017398` | `2001b8d4` | confirmed |
| `1B 07` | CSQL code (DV) | yes, p. 11 | J1.02 | SR | 1 / 0 | N | `200174a0` | `2001b8f4` | confirmed |
| `1C 00` | TX/RX state (CAT PTT) | yes, p. 11 | J1.02 | SR | 1 / 0 | N | `20017560` | `2001b914` | confirmed |
| `1C 02` | Transmit frequency monitor (XFC) | yes, p. 11 | J1.02 | SR | 1 / 0 | N | `200175bc` | `2001b928` | confirmed |
| `1C 03` | Read transmit frequency | yes, p. 11 | J1.02 | R | - / 0 | N | - | `2001b93c` | confirmed |
| `1E 00` | Read number of TX bands | yes, p. 11 | J1.02 | R | - / 0 | N | - | `2001b990` | confirmed |
| `1E 01` | Read TX band edges | yes, p. 11 | J1.02 | R | - / 1 | N | - | `2001b9ac` | confirmed |
| `1E 02` | Read number of user TX bands | yes, p. 11 | J1.02 | R | - / 0 | N | - | `2001ba00` | confirmed |
| `1E 03` | User TX band edges | yes, p. 11 | J1.02 | SR | 2-12 / 1 | N | `20017618` | `2001ba1c` | confirmed |
| `1F 00` | My call sign (DV) | yes, p. 11 | J1.02 | SR | 12 / 0 | N | `2001786c` | `2001ba8c` | confirmed |
| `1F 01` | UR/R1/R2 call signs (DV) | yes, p. 11 | J1.02 | SR | 8-24 / 0 | N | `2001794c` | `2001baec` | confirmed |
| `1F 02` | TX message (DV) | yes, p. 11 | J1.02 | SR | 1-20 / 0 | N | `20017ce8` | `2001bb48` | confirmed |
| `20 00 00` | Auto DV RX call-sign output on/off | yes, p. 11 | J1.02 | SR | 1 / 0 | N | `20017dc8` | `2001bb80` | confirmed |
| `20 00 01` | DV RX call signs (transceive output) | yes, p. 11 | J1.02 | - | - / - | N | - | - | confirmed |
| `20 00 02` | Read DV RX call signs | yes, p. 11 | J1.02 | R | - / 0 | N | - | `2001bbf4` | confirmed |
| `20 01 00` | Auto DV RX message output on/off | yes, p. 11 | J1.02 | SR | 1 / 0 | N | `20017e94` | `2001bc04` | confirmed |
| `20 01 01` | DV RX message (transceive output) | yes, p. 11 | J1.02 | - | - / - | N | - | - | confirmed |
| `20 01 02` | Read DV RX message | yes, p. 11 | J1.02 | R | - / 0 | N | - | `2001bc78` | confirmed |
| `20 02 00` | Auto DV RX status output on/off | yes, p. 11 | J1.02 | SR | 1 / 0 | N | `20017f60` | `2001bc88` | confirmed |
| `20 02 01` | DV RX status (transceive output) | yes, p. 11 | J1.02 | - | - / - | N | - | - | confirmed |
| `20 02 02` | Read DV RX status | yes, p. 11 | J1.02 | R | - / 0 | N | - | `2001bcfc` | confirmed |
| `20 03 00` | Auto DV RX GPS/D-PRS output on/off | yes, p. 11 | J1.02 | SR | 1 / 0 | N | `20018078` | `2001bd0c` | confirmed |
| `20 03 01` | DV RX GPS/D-PRS data (transceive output; the guide's third byte selects position, object, item or weather) | yes, p. 11 | J1.02 | - | - / - | N | - | - | confirmed |
| `20 03 02` | Read DV RX GPS/D-PRS data (third byte as `0301`) | yes, p. 11 | J1.02 | R | - / 0 | N | - | `2001cd00` | confirmed |
| `20 04 00` | Auto DV RX D-PRS message output on/off | yes, p. 11 | J1.02 | SR | 1 / 0 | N | `20018184` | `2001bd80` | confirmed |
| `20 04 01` | DV RX D-PRS message (transceive output) | yes, p. 11 | J1.02 | - | - / - | N | - | - | confirmed |
| `20 04 02` | Read DV RX D-PRS message | yes, p. 11 | J1.02 | R | - / 0 | N | - | `2001bdf4` | confirmed |
| `21 00` | RIT frequency | yes, p. 11 | J1.02 | SR | 1-3 / 0 | N | `20018290` | `2001cdbc` | confirmed |
| `21 01` | RIT on/off | yes, p. 11 | J1.02 | SR | 1 / 0 | N | `20018420` | `2001cde4` | confirmed |
| `22 00` | Send DV data (up to 30 bytes) | yes, p. 11 | J1.02 | S | 1-60 / - | N | `200194b8` | - | confirmed |
| `22 01` | Auto DV RX data output | yes, p. 11 | J1.02 | SR | 2 / 1 | N | `20019608` | `2001ce08` | confirmed |
| `22 02` | DV data TX setting | yes, p. 11 | J1.02 | SR | 1 / 0 | N | `200196ec` | `2001ce7c` | confirmed |
| `22 03` | DV fast data | yes, p. 11 | J1.02 | SR | 1 / 0 | N | `2001971c` | `2001ce90` | confirmed |
| `22 04` | DV fast data: GPS data speed | yes, p. 11 | J1.02 | SR | 1 / 0 | N | `2001974c` | `2001cea4` | confirmed |
| `22 05` | DV fast data: TX delay | yes, p. 11 | J1.02 | SR | 1 / 0 | N | `2001977c` | `2001ceb8` | confirmed |
| `23 00` | Read GPS position | yes, p. 12 | J1.02 | R | - / 0 | N | - | `2001cedc` | confirmed |
| `23 01` | GPS select | yes, p. 12 | J1.02 | SR | 1 / 0 | N | `200197b8` | `2001d440` | confirmed |
| `23 02` | Manual position | yes, p. 12 | J1.02 | SR | 15 / 0 | N | `200197fc` | `2001d468` | confirmed |
| `24 00 00` | TX output power setting | yes, p. 12 | J1.02 | SR | 1 / 0 | N | `20019b28` | `2001d580` | confirmed |
| `24 00 01` | TX output power for transceive | yes, p. 12 | J1.02 | R | - / 0 | N | - | `2001d5f4` | confirmed |
| `25` | Selected/unselected VFO frequency; the `00`/`01` byte is read by the handler | yes, p. 12 | J1.02 | SR | 2-6 / 1 | N | `200184f4` | `2001d604` | confirmed |
| `26` | Selected/unselected VFO mode and filter; the `00`/`01` byte is read by the handler | yes, p. 12 | J1.02 | SR | 2-4 / 1 | N | `200185a0` | `2001d680` | confirmed |
| `27 00` | Scope waveform data | yes, p. 12 | J1.02 | - | - / - | N | - | - | confirmed |
| `27 10` | Scope on/off | yes, p. 12 | J1.02 | SR | 1 / 0 | N b5 | `2001865c` | `2001d6e4` | confirmed |
| `27 11` | Scope data output on/off | yes, p. 12 | J1.02 | SR | 1 / 0 | N | `200186a4` | `2001d70c` | confirmed |
| `27 12` | Main/Sub scope | yes, p. 12 | J1.02 | SR | 1 / 0 | N | `20018730` | `2001d750` | confirmed |
| `27 13` | Single/dual scope | **no** | J1.02 | SR | 1 / 0 | N | `200187a8` | `2001d760` | inferred |
| `27 14` | Scope mode (centre/fixed/scroll) | yes, p. 12 | J1.02 | SR | 2 / 1 | N | `200187e4` | `2001d76c` | confirmed |
| `27 15` | Scope span | yes, p. 12 | J1.02 | SR | 2-6 / 1 | N | `2001883c` | `2001d7c4` | confirmed |
| `27 16` | Scope edge number | yes, p. 12 | J1.02 | SR | 2 / 1 | N | `2001892c` | `2001d7ec` | confirmed |
| `27 17` | Scope hold | yes, p. 12 | J1.02 | SR | 2 / 1 | N | `20018a38` | `2001d86c` | confirmed |
| `27 19` | Scope reference level | yes, p. 12 | J1.02 | SR | 4 / 1 | N | `20018a94` | `2001d89c` | confirmed |
| `27 1A` | Scope sweep speed | yes, p. 12 | J1.02 | SR | 2 / 1 | N | `20018b5c` | `2001d92c` | confirmed |
| `27 1B` | Scope during TX | yes, p. 12 | J1.02 | SR | 1 / 0 | N | `20018bac` | `2001d94c` | confirmed |
| `27 1C` | Scope centre type | yes, p. 12 | J1.02 | SR | 1 / 0 | N | `20018bf4` | `2001d95c` | confirmed |
| `27 1D` | Scope VBW | yes, p. 12 | J1.02 | SR | 2 / 1 | N | `20018c50` | `2001d96c` | confirmed |
| `27 1E` | Scope fixed edge frequencies | yes, p. 12 | J1.02 | SR | 12 / 2 | N | `20018ca4` | `2001d988` | confirmed |
| `27 20` | Scope marker position (fixed/scroll) | yes, p. 12 | 1.30 | SR | 1 / 0 | N | `20018e20` | `2001da08` | confirmed |
| `28 00` | Voice TX memory (send T1–T8, or cancel) | yes, p. 12 | J1.02 | S | 1 / - | N | `20018e7c` | - | confirmed |

### Notes on particular entries

- **`1A D7`, the MAC write (1.50).** The handler (`0x200170d0`) refuses the command when byte 6
  of the CI-V context at `0x20410054` is 1, compares the 17 data bytes with `SX-3913 MAC Write`,
  and on a match sets one byte (`0x20410681`) to 1 and answers OK. The flags word allows exactly
  17 data bytes, so the frame carries the password and nothing more: the address itself does not
  travel in this command. The flag is cleared in the power-sequence function (`0x2006a0c8`) and
  read at `0x201f9a04`, which has not been identified. So `D7` arms a MAC write rather than
  performing it, and how the new address arrives is open. **Confirmed (static)** for the handler
  and the length; the rest unknown.
- **The password lengths are enforced by the table.** `1A D2` takes exactly 16 data bytes, `D7`
  17 and `E0` 14: the lengths of `SX-3913 DV Check`, `SX-3913 MAC Write` and `SX-3913 Adjust`.
  That is an independent check that the password is the whole payload of each.
- **`27 12 01` (SUB scope) needs dualwatch on.** With dualwatch off, stock E1.50 answers `FA` and
  keeps the MAIN scope: `FE FE A2 E0 27 12 01 FD` gets `FE FE E0 A2 FA FD`, and a read of `27 12`
  gives `00` before and after (**confirmed (emulator)**). With dualwatch on it switches the scope;
  what that writes to the FPGA is in [firmware.md](firmware.md).
- **`27 13` (single/dual scope)** has set and read handlers in every release but is not in the
  2023 guide. The meaning is taken from the IC-705 and IC-7300 guides, which list it. **Inferred.**
- **`16 5D`** is in the guide (p. 5) as the tone-squelch function type, but the row is printed
  without its sub-command label.
- **`0E` fallback.** The scan list has no `A1`-`A7`; the guide's ΔF span codes reach the
  fallback row's handler (`0x20013614`), which takes one data byte.
- **Two-byte sub-commands.** `20` and `24` have a sub-command length of 2 in their table entry,
  and the IC-9700's lookup compares that many bytes (the IC-7300's compares one). The guide's
  three-byte forms `20 03 01 xx` and `20 03 02 xx` are the table's `20 03 01` and `20 03 02` with
  one data byte.
- **`25` and `26`** have no sub-command list; the handler reads the `00`/`01` itself.
- **`1C 01`** (tuner) and **`21 02`** (ΔTX) are absent: the radio has neither.
- **Commands `F0` and above** are dropped by the lookup without any reply (the `cmp #0xF0` at
  `0x2000fa90` branches to the common exit, not to the NG path). **Confirmed (static).**

## The `1A 05` SET menu

`1A 05` is one row of the table above, but behind it is a second table. Its set and read
handlers both pass the item number (two BCD bytes) to a lookup (`0x20015174` in E1.50; set handler `0x20016a4c`, read handler `0x2001b57c`) that
converts it to binary, refuses 0 and anything above a bound, and indexes a table of 4-byte
entries by item number minus one. Each entry holds a parameter byte, a kind and a 16-bit
identifier. Kind 0 items are stored settings, handled by one routine and looked up by the
identifier; kind 1 items have code of their own (in E1.50: `0321`-`0337`); any other kind is answered
NG. The lookup's bound is therefore the highest item the firmware accepts, and the table holds
exactly that many entries. [`civ_tables.py`](../tools/civ_tables.py) reads both by following the
handler's first call.

| Version | Highest `1A 05` item | Kind 0 | Kind 1 | Table address (first build at that count) |
|---|---|---|---|---|
| 1.02 | 0339 | 322 | 17 | `20288502` (J1.02) |
| 1.10 | 0340 | 323 | 17 | `2028e59a` (E1.10) |
| 1.20 | 0342 | 325 | 17 | `202c74a2` (E1.20) |
| 1.30 | 0350 | 333 | 17 | `202d3ac2` (E1.30) |
| 1.40 | 0351 | 334 | 17 | `202e0af2` (J1.40) |

Icom's 2023 guide lists `0001`-`0350`, which is exactly the 1.30-1.32 table. 1.40 added
`0351`, a kind-0 item, at the end of the table; the guide does not list it although it is
contemporary with J1.40 (March 2023). 1.40 brought the DV Repeater Monitor function (IC-9700
Firmware Update Information, version 1.40 page), so `0351` is probably one of its settings:
**inferred**, meaning unknown. The 17 kind-1 items, `0321`-`0337`, are the per-band NB level,
depth and width, the VOX delays and the per-band TX power limits in the guide: values held per
band rather than as single settings, which explains why they need code of their own.

Item numbers are kept from release to release: new items are appended at the end. The 2019
edition of the IC-9700 guide (A7508-3EX-2) and the 2023 edition give the same menu path for every
number they share (`0001`-`0342`, where the 2019 edition stops). The identifiers inside the
entries are another matter: they change between releases as the settings store is reorganised,
so the identifier column of the script's output cannot be compared across versions; the item
numbers can.

Every item, `0001` to `0351`, with its menu path, data format and the release that added it,
is listed in [civ-set-items.md](civ-set-items.md).

## How the set grew

| Step | Entries after | Added | `1A 05` items |
|---|---|---|---|
| 1.06 → 1.10 | 188 | — | 339 → 340 |
| 1.13 → 1.20 | 189 | `1A 0B` | 340 → 342 |
| 1.24 → 1.30 | 190 | `27 20` | 342 → 350 |
| 1.32 → 1.40 | 191 | `1A 0C` | 350 → 351 |
| 1.44 → 1.50 | 192 | `1A D7` | unchanged (351) |

Four entries in 31 releases, and every one arrives at a feature release: `1A 0B` with Share
Pictures (1.20), `27 20` with the scope's scroll mode (1.30), `1A 0C` with the DV Repeater
Monitor (1.40 in J; E has no build between 1.31 and 1.50), and `1A D7` at 1.50. Nothing was
ever removed. The `1A 05` menu grew in step: 1.10 (+1), 1.20 (+2), 1.30 (+8), 1.40 (+1).

## Where the tables are, release by release

| Release | Command table | Handler table | Lookup function | Slots | Entries | `1A 05` items | `1A 05` table |
|---|---|---|---|---|---|---|---|
| J1.02 | `20288a98` | `20288be0` | `2000f894` | 41 | 188 | 339 | `20288502` |
| J1.03 | `20288c78` | `20288dc0` | `2000f8a0` | 41 | 188 | 339 | `202886e2` |
| E1.05 | `2028a010` | `2028a158` | `2000f848` | 41 | 188 | 339 | `20289a7a` |
| J1.05 | `2028a020` | `2028a168` | `2000f8a0` | 41 | 188 | 339 | `20289a8a` |
| E1.06 | `2028a110` | `2028a258` | `2000f86c` | 41 | 188 | 339 | `20289b7a` |
| J1.06 | `2028a120` | `2028a268` | `2000f8c4` | 41 | 188 | 339 | `20289b8a` |
| E1.10 | `2028eb34` | `2028ec7c` | `2000f898` | 41 | 188 | 340 | `2028e59a` |
| J1.10 | `2028eb44` | `2028ec8c` | `2000f8f0` | 41 | 188 | 340 | `2028e5aa` |
| E1.11 | `2028eb3c` | `2028ec84` | `2000f898` | 41 | 188 | 340 | `2028e5a2` |
| J1.11 | `2028eb4c` | `2028ec94` | `2000f8f0` | 41 | 188 | 340 | `2028e5b2` |
| E1.13 | `2028fb7c` | `2028fcc4` | `2000f89c` | 41 | 188 | 340 | `2028f5e2` |
| J1.13 | `2028fb8c` | `2028fcd4` | `2000f8f4` | 41 | 188 | 340 | `2028f5f2` |
| E1.20 | `202c7a44` | `202c7b8c` | `2000f89c` | 41 | 189 | 342 | `202c74a2` |
| J1.20 | `202c7a54` | `202c7b9c` | `2000f8f4` | 41 | 189 | 342 | `202c74b2` |
| E1.21 | `202c7dd4` | `202c7f1c` | `2000f89c` | 41 | 189 | 342 | `202c7832` |
| J1.21 | `202c7de4` | `202c7f2c` | `2000f8f4` | 41 | 189 | 342 | `202c7842` |
| E1.23 | `202c811c` | `202c8264` | `2000f89c` | 41 | 189 | 342 | `202c7b7a` |
| E1.24 | `202c811c` | `202c8264` | `2000f89c` | 41 | 189 | 342 | `202c7b7a` |
| J1.24 | `202c812c` | `202c8274` | `2000f8f4` | 41 | 189 | 342 | `202c7b8a` |
| E1.30 | `202d4084` | `202d41cc` | `2000f990` | 41 | 190 | 350 | `202d3ac2` |
| J1.30 | `202d4094` | `202d41dc` | `2000f9e8` | 41 | 190 | 350 | `202d3ad2` |
| E1.31 | `202d53e4` | `202d552c` | `2000f990` | 41 | 190 | 350 | `202d4e22` |
| J1.31 | `202d53f4` | `202d553c` | `2000f9e8` | 41 | 190 | 350 | `202d4e32` |
| J1.32 | `202d5854` | `202d599c` | `2000f9fc` | 41 | 190 | 350 | `202d5292` |
| J1.40 | `202e10b8` | `202e1200` | `2000fab0` | 41 | 191 | 351 | `202e0af2` |
| J1.41 | `202e10c8` | `202e1210` | `2000fab0` | 41 | 191 | 351 | `202e0b02` |
| J1.42 | `202e1110` | `202e1258` | `2000fab0` | 41 | 191 | 351 | `202e0b4a` |
| J1.43 | `202e1110` | `202e1258` | `2000fab0` | 41 | 191 | 351 | `202e0b4a` |
| J1.44 | `202e1138` | `202e1280` | `2000fab0` | 41 | 191 | 351 | `202e0b72` |
| E1.50 | `202e8e4c` | `202e8f94` | `2000fa58` | 41 | 192 | 351 | `202e8872` |
| J1.50 | `202e8e5c` | `202e8fa4` | `2000fab0` | 41 | 192 | 351 | `202e8882` |

The "lookup function" is the start of the function that indexes the command table (its literal
pool holds the table's address); civ-engine.md's dispatch addresses for the IC-9700 are the bound
test inside it. Slots are taken from the lookup's bound compare and confirmed by the handler
table's address in the same literal pool.

## Cross-check against civ-engine.md

- **Counts agree.** civ-engine.md and command-reference.md give 188 entries at J1.02 rising to
  192 at 1.50, in 41 slots, with the four additions above. The script finds the same in all 31
  releases, and E and J identical.
- **Addresses agree.** Every command-table address in civ-engine.md and in the IC-9700 session's
  `firmware-versions-diff.md` §6 matches the table above (J1.02 `0x20288a98` through J1.50
  `0x202e8e5c`; J1.03, which neither lists, is `0x20288c78`). civ-engine.md's "dispatch"
  addresses are the bound compare inside each lookup function (for E1.50 `0x2000faac`, inside
  `0x2000fa58`), so they differ from this page's function starts by design.
- **The service-row arithmetic agrees.** undocumented.md gives `1A` base `0x6a` and rows `0x77`
  (`D0`) to `0x7c` (`E0`) with handlers `0x20017078`, `0x2001708c`, `0x200170d0`, `0x20017118`;
  the script prints the same rows and handlers.
- **`1A 05` maximum.** command-reference.md has "about 0350" from the CIV-reference
  transcription. The firmware's exact figure is 351 from 1.40 (350 in 1.30-1.32), and the guide's
  is 0350.

## Disagreements and open points

- **What `1A D7` writes.** The CIV-reference note and undocumented.md describe the handler as
  storing frame bytes into a configuration structure. The 1.50 handler stores a single flag and
  the table limits the data to the 17-byte password (above). Needs correcting there.
- **`27 13`** is in the firmware but not in the guide. Whether the IC-9700 really offers a
  dual scope over CI-V has not been tried.
- **`1A 05 0351`**: undocumented, meaning unknown.
- **The P, b5 and b6 readings** come from which entries carry each bit and the code that tests
  them; the states they test have not been identified. Not run on a radio.
- **Not sent to a radio.** Nothing on this page was tried on hardware or in the emulator; the
  meanings of documented rows rest on the guide, not on a run.

## Evidence

| Claim | Source | Confidence |
|---|---|---|
| Entries, sub-command lists, data lengths, flags and handler addresses in all 31 releases | `tools/civ_tables.py` over the 31 decoded main images (this page, 22 Nov 2026) | confirmed (static) |
| Flag-field positions; permission tests; `F0` drop | lookup function `0x2000fa58` (E1.50): its `ubfx`, `tst` and compare instructions | confirmed (static) |
| Meanings and "In guide" column | Icom, *IC-9700 CI-V Reference Guide*, A7508-3EX-4 (March 2023), pp. 4-12 | confirmed |
| P, b5, b6 readings | carriers of each bit; set path `0x2000f740` and `0x2000f6c4` (E1.50) | inferred |
| `1A 05` lookup, bound, entry layout, kinds | `0x20015174`, set handler `0x20016a4c`, read handler `0x2001b57c` (E1.50) | confirmed (static) |
| `1A 05` counts per release; `0351` at 1.40 | the same script over all 31 releases | confirmed (static) |
| Item numbers stable, new items appended | Icom, *IC-9700 CI-V Reference Guide*, A7508-3EX-2 (2019) against A7508-3EX-4 (2023), item by item | confirmed |
| `0351` belongs to the repeater monitor | timing only: IC-9700 Firmware Update Information (A7508-17EX), version 1.40 page | inferred |
| `1A D7` arms a flag; 17-byte data limit | handler `0x200170d0` and row `0x7b` flags (E1.50) | confirmed (static) |
| Service-code meanings (`D1`-`D8`, `E1`-`E7`) | SQ6EMM, `UNDOCUMENTED_CIV.md`; [undocumented.md](../common/civ/undocumented.md) | SQ6EMM's reading |
| Cross-version addresses | icom-emu `machines/ic9700/notes/firmware-versions-diff.md` §5-6 (9700 Emulator session) | confirmed; agrees with this page |

Credits: the two-table design of the CI-V engine, the handler-row layout and the first reading of
the flags word are jeskko's IC-7300 work (icom-emu, MIT). The numbering and first description of
the `1A D0`-`E7` service codes are SQ6EMM's (MIT). The IC-9700 cross-version table (all 31 releases, table and dispatch addresses) and the decoded images read here are the 9700 Emulator session's. Command meanings are
summarised from Icom's documentation, not copied.
