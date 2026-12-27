# CI-V command reference: the family table

The four radios share one command numbering, `00` to `2A`, and most commands mean the same on
each. They differ in which commands and sub-commands exist: the D-STAR commands appear only on
the IC-9700 and IC-705, antenna selection and the Main/Sub prefix only on the IC-7610, and so
on. This page puts the whole family in one table, with a column per radio. Each radio's set
is not taken from Icom's guides alone. It was read out of the command table inside each
radio's firmware, which lists every (command, sub-command) pair the radio will accept. That
gives an exact count per radio and shows what the guides leave out. It does not replace Icom's
CI-V Reference Guides. They give the data formats, which are not repeated here; read this page
to find out whether a command exists on a radio, then the guide for how to use it.

See also: [overview.md](overview.md) (framing and transports),
[undocumented.md](undocumented.md) (what the table holds that the guides do not),
[civ-engine.md](civ-engine.md) (the table itself). Every entry, with its meaning, data lengths,
permission bits, handler addresses and the guide page that documents it, is listed per radio
in [../../ic7300/civ-commands.md](../../ic7300/civ-commands.md),
[../../ic9700/civ-commands.md](../../ic9700/civ-commands.md),
[../../ic705/civ-commands.md](../../ic705/civ-commands.md) and
[../../ic7610/civ-commands.md](../../ic7610/civ-commands.md).

## How to read the counts

The firmware's table has one entry per accepted (command, sub-command) pair. A command with no
sub-command is one entry. A few commands take a two-byte sub-command (`20`, `24`), and each
pair is one entry. The firmware's own count is used throughout, so the numbers here can be
checked against the table.

Two things the count does not show:

- **`1A 05` is one entry.** Its four-digit menu index (hundreds of SET-mode items) is decoded by
  the handler, not by the table. So a new menu item reachable by CI-V does not change the count.
- **Data formats and ranges** are in the handler code, not the table.

| | IC-7300 | IC-9700 | IC-705 | IC-7610 |
|---|---|---|---|---|
| Firmware read | 1.42 | E1.50 | E1.40 | 1.45 |
| Command slots in the table | 43 (`00`–`2A`) | 41 (`00`–`28`) | 41 (`00`–`28`) | 43 (`00`–`2A`) |
| Commands implemented | 33 | 39 | 39 | 34 |
| (command, sub) entries | **143** | **192** | **190** | **165** |
| Dispatcher (independently confirmed) | `0x2000b03c` | `0x2000fa58` | `0x2001b648` | `0x2000e924` |
| Highest documented `1A 05` index | 0217 (2021 manual; 1.41 notice) | 0350 (guide A7508-3EX-4) | 0385 (guide A7560-8EX-6) | 0310 (guide A7380-7EX-4) |
| Highest `1A 05` item in the firmware | 217 | **351** (from 1.40) | **386** (from 1.30) | 310 (from 1.44) |

## The family table

Cells give the number of table entries for that command; "—" means the command is absent from
the radio's table, and the radio answers NG. The "Documented" column says whether Icom's
current guides list the command for the radios that have it.

| Cmd | What it does | 7300 | 9700 | 705 | 7610 | Documented | Notes |
|---|---|---|---|---|---|---|---|
| `00` | Frequency, as broadcast by transceive | 1 | 1 | 1 | 1 | yes | |
| `01` | Mode, as broadcast by transceive | 1 | 1 | 1 | 1 | yes | |
| `02` | Read band-edge frequencies | 1 | 1 | 1 | 1 | yes | |
| `03` | Read operating frequency | 1 | 1 | 1 | 1 | yes | |
| `04` | Read operating mode | 1 | 1 | 1 | 1 | yes | |
| `05` | Set operating frequency | 1 | 1 | 1 | 1 | yes | |
| `06` | Set operating mode (and filter) | 1 | 1 | 1 | 1 | yes | |
| `07` | VFO and band selection | 5 | 8 | 5 | 9 | yes | 7300/705: A, B, equalise, exchange. 9700 adds Main/Sub `D0`–`D2`. 7610 has no `00`/`01`/`A0` entries and instead `B1`, `C0`–`C2` (Dualwatch) and `D0`–`D2` |
| `08` | Select memory channel | 1 | 1 | 2 | 1 | yes | 705 adds `A0` (memory group) |
| `09` | Memory write | 1 | 1 | 1 | 1 | yes | |
| `0A` | Memory to VFO | 1 | 1 | 1 | 1 | yes | |
| `0B` | Memory clear | 1 | 1 | 1 | 1 | yes | |
| `0C` | Read duplex offset | — | 1 | 1 | — | yes | repeater radios only |
| `0D` | Set duplex offset | — | 1 | 1 | — | yes | |
| `0E` | Scan control | 14 | 15 | 15 | 14 | yes | 9700/705 add `24` |
| `0F` | Split and duplex | 3 | 7 | 6 | 3 | yes | 9700 adds `10`–`13` (DD-mode simplex/duplex); 705 adds `10`–`12` |
| `10` | Tuning step | 1 | 1 | 1 | 1 | yes | step list differs per radio |
| `11` | Attenuator | 1 | 1 | 1 | 1 | yes | values differ per radio |
| `12` | Antenna selection | — | — | — | 1 | yes | 7610 only (ANT1/ANT2, RX-ANT) |
| `13` | Speech (voice synthesiser) | 3 | 3 | 3 | 3 | yes | |
| `14` | Levels (AF, RF, squelch, PBT, power ...) | 18 | 18 | 18 | 21 | yes | 7610 adds `05` (APF), `13` (DIGI-SEL), `14` (drive) |
| `15` | Meters and status | 10 | 10 | 10 | 10 | yes | |
| `16` | Functions (preamp, AGC, NB, NR, VOX ...) | 19 | 25 | 21 | 24 | yes, apart from 7300 `66` (below) | the largest per-radio differences; see below |
| `17` | Send CW message | 1 | 1 | 1 | 1 | yes | |
| `18` | Power off/on | 2 | 2 | 2 | 2 | yes | `18 01` needs a `FE` preamble ([overview.md](overview.md)) |
| `19` | Read transceiver ID (address) | 1 | 1 | 1 | 1 | yes | |
| `1A` | Memory contents, band stacking, keyer memory, filter, AGC, SET menu (`05`), data mode and more, **plus the service block** | 20 | 26 | 29 | 25 | partly | see the `1A` table below |
| `1B` | Tone, tone squelch, DTCS | 2 | 4 | 4 | 2 | yes | 9700/705 add `02` (DTCS), `07` (CSQL) |
| `1C` | Transmit, tuner, XFC, TX frequency | 5 | 3 | 4 | 6 | yes, apart from 7610 `05` (unknown) | `01` (tuner) absent on the 9700; `04` (CI-V output for ANT) on 7300 and 7610; `05` on 7610 only |
| `1D` | (unused) | — | — | — | — | — | absent everywhere |
| `1E` | TX band edges | 4 | 4 | 4 | 4 | yes | |
| `1F` | D-STAR call signs and TX message | — | 3 | 3 | — | yes | DV radios only |
| `20` | D-STAR received data | — | 15 | 15 | — | yes | two-byte sub-commands |
| `21` | RIT and ΔTX | 3 | 2 | 3 | 3 | yes | the 9700 has no ΔTX (`02`) |
| `22` | D-STAR data path | — | 6 | 6 | — | yes | data escaped as `FF n` |
| `23` | GPS position | — | 3 | 3 | — | yes | |
| `24` | TX output power setting | — | 2 | 2 | — | yes (per the current guides) | two-byte sub-commands `00 00`, `00 01` |
| `25` | Unselected VFO frequency | 1 | 1 | 1 | 1 | yes | the sub-byte (`00`/`01`) is read by the handler, not the table; 9700: MAIN band only, `FA` in satellite mode |
| `26` | Unselected VFO mode | 1 | 1 | 1 | 1 | yes | as `25` |
| `27` | Spectrum scope | 16 | 16 | 16 | 17 | yes | 7610 adds `1F` (RBW) for its two scopes; waveform framing differs by port (below) |
| `28` | Voice TX memory | 1 | 1 | 1 | 1 | yes | |
| `29` | Main/Sub prefix for the next command | — | — | — | (outside the table) | yes, 7610 | see below |
| `2A` | (not published) | 1 | n/a | n/a | 3 | **no** | see [undocumented.md](undocumented.md) |

"n/a" means the command number is beyond the radio's table: the dispatcher refuses it before
the lookup.

### `07` on the IC-7610

The IC-7610's table has no entries for `07 00`, `07 01` or `07 A0`. Its `07` has a fallback row
(the frame with no sub-command, which selects VFO mode), and the 2025 guide lists no VFO A/B
commands for this radio either, so VFO A/B selection by CI-V is absent rather than hidden.

### `29` on the IC-7610

`29` is the IC-7610's way of saying "the next command is for the Main (or Sub) receiver". It
has no table entry. The lookup consumes it before the bound check: the byte after `29` must be
`00` or `01`, the frame is shifted down two bytes, and the inner command is accepted only if its
entry carries flag bit 9, whereupon the Main/Sub choice is stored for its handler. **Confirmed
from the code** (static; not run). Bit 9 sits on 37 entries, which match the guide's `29`
markings with one exception: the guide marks `15 07` (overflow status) but its entry lacks the
bit, so `29 0x 15 07` would be refused.

### `16`: functions

The `16` sub-commands present on one radio but not all four:

| Sub | 7300 | 9700 | 705 | 7610 |
|---|---|---|---|---|
| `32` | | | | yes |
| `4A` | | yes | | |
| `4B` | | yes | yes | |
| `4E` | | | | yes |
| `53` | | | | yes |
| `59`, `5A` | | yes | | |
| `5B`, `5C`, `5D` | | yes | yes | |
| `5E` | | | | yes |
| `65` | yes | yes | | yes |
| `66` | yes (from 1.42) | | | yes |
| `67` | | | | yes |

The other seventeen (`02`, `12`, `22`, `40`–`48`, `4F`, `50`, `56`–`58`) are common to all four.
The meanings are in each radio's guide; `65` is IP+ on the IC-7300, `66` is TX Inhibit and `67`
DPD. The IC-9700 guide (p. 5) prints the `16 5D` row (tone-squelch function type) without its
`5D` label, so it is easily missed there.

### `25` and `26` on the IC-9700

The IC-9700 guide marks both "Only MAIN band": the SUB band's frequency and mode cannot be set
this way. In satellite mode, and in memory, call-channel or DR operation where `01` (unselected
VFO) makes no sense, the radio answers `FA`. The emulator bears out the satellite case: after
`16 5A 01` every `25` and `26` form, read or set, answered `FA`, and so did `07 01`
(IC-9700 session test results, 22 Nov 2026, claim 9).

### Other IC-9700 behaviour seen in the emulator

Run on the emulated IC-9700 (E1.50) over its [REMOTE] and USB (A) ports; none of this has been
tried on a radio (IC-9700 session test results, 22 Nov 2026, claims as given).

| Command | Behaviour | Claim |
|---|---|---|
| `05` | A frequency in the other receiver's band is refused with `FA`; MAIN and SUB are not swapped | 10 |
| `06` | With no filter byte, the filter becomes FIL2, whatever it was | 13 |
| `07` | Only `07 D2` can be read (`00` MAIN, `01` SUB). `07`, `07 00`, `07 01` are set-only; no command reads which of VFO A and B is selected | 14 |
| `18 01` | From standby: `FB` at once, normal replies about 5.7 s (emulated) later; every other command gets `FA` until then | 11 |
| `1A 00` | Groups `01`–`03`, channels 0001–0107: 0001–0099 memories, 0100–0105 program-scan edges 1A–3B, 0106–0107 call channels C1 and C2. 0000 and 0108 answer `FA`; a blank channel answers with an `FF` select byte. A filled record is 67 bytes, as the guide's p. 14 | 16 |
| `1A 01` | Band code `01`–`03`, register `01`–`03`, then 47 bytes of memory-content fields, as the guide's p. 15 (so documented, despite Hamlib); band codes `00` and `04` answer `FA`. Registers default to 145.0/145.1/145.2, 433.0/433.1/433.2 and 1295.0/1295.1/1295.2 MHz | 12 |
| `1A 07` | Satellite memories 0001–0099 (blank = `FF`); 0100 answers `FA` | 16 |
| `27 00` | Over USB, eleven frames per sweep: division 1 a 12-byte header (centre or fixed, frequency, span), divisions 2–10 of 50 points, division 11 of 25 | 15 |
| `27 11` | `FA` on USB unless the port runs at 115200; refused from [REMOTE]; accepted from USB and LAN | 15 |

### `27 00`: scope waveform data by port

The waveform is a header (main or sub scope, division number, division count, mode, edges,
out-of-range flag) followed by amplitude samples. Over the LAN it arrives in one frame; over USB
it is split into numbered divisions sent one after another. The [REMOTE] jack cannot carry it
at all. On the IC-7300 and IC-9700, USB output needs the port unlinked from [REMOTE] and the
CI-V baud rate at 115200 (the IC-9700 LAN needs neither).

| | IC-7300 | IC-9700 | IC-7610 |
|---|---|---|---|
| Points per sweep | 475 | 475 | 689 |
| Amplitude range | 0–160 | 0–160 | 0–200 |
| USB divisions | 11 | 11: the first carries the header only (12 bytes), then 9 of 50 and a last of 25 (IC-9700, emulator) | 15: the first carries the header only (length 15), then 13 of 53 and a last of 42 |
| LAN | — | 1 division | 1 division, length 704 |
| [REMOTE] | no | no | no |

The IC-705 has no [REMOTE] jack; its scope output over USB and WLAN is in its own guide and
was not tabulated here.

### `1A`: the sub-command map

| Sub | 7300 | 9700 | 705 | 7610 | Meaning |
|---|---|---|---|---|---|
| `00`–`07` | yes | yes | yes | yes | memory contents, band stacking, keyer memory, filter width, AGC time constant, SET menu (`05 nnnn`), data mode, IP+ (exact set per radio's guide) |
| `08`–`0B` | — | yes | yes | yes | further settings. On the 9700: `08` NTP server access, `09` NTP access result (read), `0A` OVF indicator (read), `0B` Picture TX (`00` off, `01` on, `02` repeat); `0B` arrived at 1.20 |
| `0C` | — | yes (from 1.40) | yes (from 1.30) | — | RPT MONI (repeater monitor) on/off; documented in the IC-9700 and IC-705 guides |
| `D0`–`E7` | 12 codes | 13 codes | 16 codes | 13 codes | **factory service block; not published.** See [undocumented.md](undocumented.md) before sending any of them |

### `1C`: transmit and tuner

| Sub | 7300 | 9700 | 705 | 7610 | Meaning |
|---|---|---|---|---|---|
| `00` | yes | yes | yes | yes | TX/RX state (the usual CAT PTT) |
| `01` | yes | — | yes | yes | antenna tuner off/on/tune; the 9700 has no tuner |
| `02` | yes | yes | yes | yes | transmit frequency monitor (XFC) |
| `03` | yes | yes | yes | yes | read transmit frequency |
| `04` | yes | — | — | yes | CI-V output for the antenna controller |
| `05` | — | — | — | yes | **undocumented**: the September 2025 IC-7610 guide lists only `1C 00`–`1C 04`; meaning unknown |

## How the sets grew

The table grows by additions only. No release of any of the four radios has removed an entry.

| Radio | Releases read | Entries | Additions |
|---|---|---|---|
| IC-7300 | 1.11 → 1.42 (all 10) | 137 → 143 | 1.20: `15 07` (OVF status), `16 65` (IP+), `28 00` (voice TX); 1.40: `27 20` (marker position, with Scroll mode); 1.42: `16 66`, `2A 01` |
| IC-9700 | J1.02 → E/J1.50 (all 31) | 188 → 192 | 1.20: `1A 0B`; 1.30: `27 20`; 1.40: `1A 0C`; 1.50: `1A D7` |
| IC-705 | E1.10 → 1.40, J1.08 → 1.40 (all 24) | 185 → 190 | 1.20: `1A D3`, `1A D7`, `1A D8`; 1.24: `27 20`; 1.30: `1A 0C` |
| IC-7610 | 1.30, 1.44, 1.45 | 158 → 165 | 1.30 → 1.44: `16 66` (TX Inhibit), `16 67` (DPD), `1A D7`, `1C 05`, `2A 00`–`02` (releases in between not held); none from 1.44 to 1.45 |

E and J builds of the same version carry identical sets on the IC-9700 and IC-705.

Two patterns are worth noting. `27 20` (scope marker position) reached all three radios that
have it with the Scroll-mode scope update: 7300 1.40, 705 1.24 and 9700 1.30. And the IC-705
gained three service-block codes at 1.20, the same release in which its `EX-4255 Adjust`
password string first appears.

## Disagreements and open points

- **In the firmware, not in the guides.** Besides the service block and `2A`: the IC-9700's
  `27 13` (single/dual scope), which has had set and read handlers since J1.02 but is absent
  from the 2023 guide (its meaning is taken from the IC-705 and IC-7300 guides, **inferred**);
  the IC-9700's `1A 05 0351` (from 1.40) and the IC-705's `1A 05 0386` (from 1.30), one SET
  item each beyond the guides' last; and the IC-7610's `1C 05`.

- **Which "documented" set.** The "Documented" column now rests on Icom's own documents, held
  here: the CI-V Reference Guides for the IC-9700 (A7508-3EX-4, March 2023), IC-705
  (A7560-8EX-6, January 2023) and IC-7610 (A7380-7EX-4, September 2025, with `1A 0B` in the
  I/Q Output Reference Guide), checked entry by entry in the per-radio lists. The CIV-reference
  transcription, which earlier versions of this page relied on, is superseded. The IC-7300 column was checked against the August
  2021 Full Manual and Icom's 1.42 notice, which adds `16 66` (TX Inhibit). `2A 01` appears in
  no Icom document. There is no separate CI-V guide for the original IC-7300.
- **IC-7300 `27 1C`.** The 2021 manual documents it (scope centre type) and the 1.42 table has
  it. The emulator's command sweep of 24 Sep 2026 got NG for it and recorded it as "not an
  IC-7300 command". The likely cause is the scope's mode at the time, since the handler can
  refuse; not re-tested.
- **IC-705 `26` and WFM.** A Hamlib commit says WFM cannot be set with `26` (`FA`), only with
  `06`. In E1.40 both commands end in the same mode setter (`0x2001d748`): `06` passes data mode
  `0xFF`, `26` its data byte (refused if 2 or more) after checking its VFO selector (0 or 1), and
  nothing specific to `26` and WFM was found before the setter; its later checks were not traced.
  Once the emulator had CI-V over USB, `26 00`, `26 01` (the unselected VFO) and `06` all set WFM
  on E1.40, both at 98 MHz and at 14.1 MHz, outside the WFM range (icom-emu commit `0f011a8`). The claim is **refuted** for E1.40 in the emulator; other releases
  and a real radio were not tried (IC-705 session test results, 22 Nov 2026, claim 6).
- **`24` (resolved).** SQ6EMM lists the IC-705's `24` as undocumented. The IC-9700 and IC-705
  guides both document `24 00 00` (send/read the TX output power setting) and `24 00 01`; it is
  documented.
- **The IC-7610 before 1.44 (resolved).** An earlier version of this page had not read 1.30;
  it has since been read (158 entries, 42 slots) and the growth to 1.44 is in the table above.
  Releases between 1.30 and 1.44 are not held, so which of them brought each addition is still
  not known.
- **`1A 05` index maxima.** All four are now from Icom's own documents and from the firmware.
  The IC-9700 guide's range runs `0001`–`0350`, the last three being the fourth fixed scope edge
  for each band; the firmware accepts one more (`0351`). The IC-705 likewise has `0386` beyond
  the guide's `0385`. The IC-7300 (217) and IC-7610 (310) firmware and documents agree.

## Evidence

| Claim | Source | Confidence |
|---|---|---|
| Per-radio entry counts, slots, sub-command lists, growth (7300, 705, 7610) | table read of the decoded main images: 7300 1.11–1.42, 705 E1.10–E1.40 and J1.08–J1.40, 7610 1.30, 1.44 and 1.45 (Icom Docs session, 22 Nov 2026); method in [civ-engine.md](civ-engine.md) | confirmed (static) |
| IC-9700 table, 188 → 192, additions per release, E = J | icom-emu `machines/ic9700/notes/firmware-versions-diff.md` §5; IC-9700 session handover, 22 Nov 2026 (relayed message); re-read of E1.50 here, 192 entries | confirmed |
| IC-7300 documented commands and `1A 05` range | IC-7300 Full Manual (English), 2021 edition, §19, pp. 19-3 to 19-8 (PDF pages 161-166) | confirmed |
| Every unimplemented IC-7300 slot is a gap in the manual | icom-emu `sdk/api/serial-civ.md` (jeskko, against the 2017 manual pp. 19-2 to 19-13) | confirmed (secondary) |
| Documented status for 9700/705/7610 | Icom, *IC-9700 CI-V Reference Guide* A7508-3EX-4; *IC-705 CI-V Reference Guide* A7560-8EX-6; *IC-7610 CI-V Reference Guide* A7380-7EX-4 and *I/Q Output Reference Guide* A7380-10EX; entry by entry in [../../ic9700/civ-commands.md](../../ic9700/civ-commands.md), [../../ic705/civ-commands.md](../../ic705/civ-commands.md), [../../ic7610/civ-commands.md](../../ic7610/civ-commands.md) | confirmed |
| `1A 05` maxima in the firmware (217, 351, 386, 310) and when each was reached | the per-radio civ-commands pages ("The `1A 05` SET menu"); `tools/civ_tables.py` | confirmed (static) |
| IC-9700 `27 13` in the firmware, not in the guide; `16 5D` printed unlabelled | [../../ic9700/civ-commands.md](../../ic9700/civ-commands.md) (notes) | confirmed |
| IC-7610 additions 1.30 → 1.44; `29` prefix and bit 9 | [../../ic7610/civ-commands.md](../../ic7610/civ-commands.md) ("How the set grew", "The `29` prefix") | confirmed (static) |
| IC-9700 `1A 05` 0001–0350; 0348–0350 fixed edge No. 4 | Icom, *IC-9700 CI-V Reference Guide* A7508-3EX-4 (Mar 2023), printed pp. 4–11 | confirmed |
| IC-9700 `1A 08`–`0C`, `24 00`, `28 00`, `27 20` documented | A7508-3EX-4, printed pp. 11–12 | confirmed |
| IC-9700 `25`/`26` MAIN band only; `FA` in satellite mode | A7508-3EX-4, printed p. 12 (table) and p. 24 (formats) | confirmed |
| IC-9700 `27 00`: 475 points, 0–160, USB 11 divisions, LAN 1; USB needs Unlink and 115200; not on [REMOTE] | A7508-3EX-4, printed p. 12 note *8, p. 25 | confirmed |
| IC-9700 `25`/`26` and `07 01` `FA` in satellite mode | IC-9700 session test results, 22 Nov 2026, claim 9 | confirmed (emulator) |
| IC-9700 `05`, `06`, `07`, `18 01`, `1A 00`, `1A 01`, `1A 07`, `27 00`, `27 11` behaviour | the same, claims 10–16 (per row) | confirmed (emulator) |
| IC-9700 `1A 01` and `1A 00` record formats | Icom, A7508-3EX-4, printed pp. 14–15 | confirmed |
| IC-7300 `27 00`: 475 points, 0–160, 11 USB divisions; `1A 05` 0198–0217 | Icom, *IC-7300 Firmware Update Information*, V1.40/1.41 sheet (A7292-10EX-2), pp. 7–10 | confirmed |
| IC-7300 `16 66` TX Inhibit added at 1.42 | the same document, V1.42 sheet (A7292-13EX), p. 1 | confirmed |
| IC-7610 `27 00`: 689 points, 0–200, USB 15 divisions (15/53/42), LAN 1 (704) | Icom, *IC-7610 Firmware Update Information*, V1.30 sheet (A7380-11EX-1), p. 8 of the combined file | confirmed |
| IC-7610 `1C` limited to `00`–`04` in the guide | Icom, *IC-7610 CI-V Reference Guide* A7380-7EX-4 (Sep 2025), printed p. 9 | confirmed |
| IC-705 `1A 05` up to 0385; `24 00` documented | Icom, *IC-705 CI-V Reference Guide* A7560-8EX-6 (Jan 2023) | confirmed |
| 7610 tests `29` before the bound check | IC-7610 1.45 dispatcher, compare sequence ahead of the table literal at `0x2000eaf4` | confirmed (static) |
| `27 1C` NG in the sweep | icom-emu `notes/civ-dsp-fpga-catalogue.md:49-52` | confirmed (emulator) |
| IC-705 `06` and `26` share one mode setter; no `26`-specific WFM refusal found | IC-705 session test results, 22 Nov 2026, claim 6 | confirmed (static) as far as traced |
| IC-705 `26 00`, `26 01` and `06` all set WFM at 98 and 14.1 MHz (E1.40) | icom-emu commit `0f011a8`; `machines/ic705/tools/civ_check.py` | confirmed (emulator); the Hamlib claim refuted for E1.40 |
| Release-note ties (`1A 0C` repeater monitor, `27 20` scroll mode) | `machines/ic9700/notes/firmware-versions-diff.md` §3, §5; `machines/ic7300/notes/firmware-versions-diff.md` §3 (1.40) | inferred |

Credits: the IC-7300 table and its cross-check against the manual are jeskko's work (icom-emu,
MIT). The IC-9700 cross-version table is the 9700 Emulator session's. The documented-command
transcription for the 9700, 705 and 7610 is GM4BRI's CIV-reference. The 705 and 7610 tables
and the 7300 growth were read for this page. The note on `24` cites SQ6EMM's list of
undocumented commands (MIT). Command meanings are summarised from Icom's manuals and guides,
not copied.
