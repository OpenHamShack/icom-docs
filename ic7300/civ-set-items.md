# IC-7300 CI-V `1A 05`: the SET-menu items

`1A 05` reads and writes the IC-7300's menu settings one item at a time. Its frame is

```
FE FE 94 E0 1A 05 <item hi> <item lo> [data] FD
```

where `94` is the radio's default address and the item number, `0001` to `0217`, is sent as two
BCD bytes: item 134 is `01 34`, item 23 is `00 23`. With no data the frame is a read, and the
radio answers with the same command, the same two item bytes and the current value. With data it
is a set, and the radio answers `FB` (OK) or `FA` (NG). The lookup converts the item number to
binary, refuses `0000` and any number above its bound, and answers NG for an item kind it does
not handle; a kind-0 item out of range is refused without storing anything
(**confirmed (static)**,
[firmware-implementation.md](firmware-implementation.md#7-settings-eeprom-sd-and-update)).
How the firmware dispatches the items, and how many each release accepts, is in
[civ-commands.md](civ-commands.md#the-1a-05-set-menu); framing and addressing are in
[../common/civ/overview.md](../common/civ/overview.md).

Two examples (controller at `E0`):

```
FE FE 94 E0 1A 05 00 75 FD             read CI-V USB Echo Back
FE FE E0 94 1A 05 00 75 00 FD          reply: OFF
FE FE 94 E0 1A 05 00 75 01 FD          set CI-V USB Echo Back ON
FE FE E0 94 FB FD                      OK
```

Unlike the IC-9700, IC-7610 and IC-705, **the original IC-7300 has no CI-V Reference Guide**:
Icom's published list of the `1A 05` items, with each item's menu path, range and value format, is
section 19 of the *IC-7300 Full Manual* (A7292-4EX-11, August 2021), which lists `0001`-`0217`
([README.md](README.md), [civ-commands.md](civ-commands.md#the-1a-05-set-menu)). This page does
not reproduce that list. It records what the firmware itself does with `1A 05` — the item table,
how values are carried on the wire, how the set grew from release to release — and the individual
items whose encoding, range and firmware default have been read out of the image here. For the
menu name, range and format of an item not listed below, read the Full Manual.

The IC-7300MK2 (2025) is a different radio: it renumbers the `1A 05` items and uses address
`B6h`. Software written for the original sends the wrong settings to an MK2. The renumbering is in
[civ.md](civ.md#the-ic-7300mk2); none of the numbers on this page apply to it.

## How the item table works

Behind `1A 05` is a second table, separate from the command table. The set and read handlers pass
the item number to a lookup, which indexes a table of **4-byte entries** by item number minus one.
Each entry holds a parameter byte, a **kind** and a 16-bit **identifier**
([civ-commands.md](civ-commands.md#the-1a-05-set-menu), **confirmed (static)**):

- **Kind 0** items are stored settings. One routine handles them all, looking the setting up by the
  entry's identifier. The firmware keeps the settings in a table of **326 descriptors** at
  `0x20190eec`, one 64-byte record per field (RAM pointer, width, default, lower and upper limit,
  apply callback). The item table at `0x2018a6b8` maps each item to its descriptor; **item numbers
  are not descriptor numbers**, and the identifiers change between releases, so they cannot be
  compared across versions.
- **Kind 1** items (`0189`-`0192` in 1.42: NB depth, NB width and the two VOX delays) have code of
  their own rather than a descriptor.
- Any other kind is answered NG.

Two rules the firmware enforces on top of an item's own limits: **CI-V may not write the CI-V USB
Port (Link) setting** (`0074` is read only over CI-V), and **USB CW/RTTY keying may not be set
equal to USB SEND**. The setter is `0x2000d470` and the reader `0x2000fd48`; a set applies through
`0x2003ec4c` and is scheduled for saving by `0x2003fee4` (**confirmed (static)**,
[firmware-implementation.md](firmware-implementation.md#7-settings-eeprom-sd-and-update)).

## How values are encoded

The firmware carries `1A 05` values in **twelve wire cases** (**confirmed (static)**,
[firmware-implementation.md](firmware-implementation.md#7-settings-eeprom-sd-and-update)).
In the Full Manual's terms:

- **BCD throughout.** Plain numbers are packed BCD, two decimal digits per byte, most significant
  byte first. The split offset and the scope's fixed edges are the exception: like the frequency
  data of commands `00`, `03` and `05`, they put the low digits first.
- The cases are: one byte; BCD `0000`-`0255` (the levels); a 16-bit value; time; a signed UTC
  offset (±168 in 5-minute steps); date; the split offset; a TBW nibble pair; text; an HPF/LPF
  pair; the scope fixed edges, quantised to 1 kHz with a span of 5-1000 kHz; and RGB colour.
- **ON/OFF** is `00`=OFF, `01`=ON in one byte. **List indices** run from `00` in the order the menu
  shows them. **Levels** (`0000`-`0255`) map linearly onto the control's range.

## Items per release, and how the set grew

The lookup's bound is the highest item the firmware accepts, and the table holds exactly that many
entries (**confirmed (static)**, [civ-commands.md](civ-commands.md#the-1a-05-set-menu)). Across the
ten releases held here:

| Version | Highest item | Kind 0 | Kind 1 |
|---|---|---|---|
| 1.11 | 0193 | 189 | 4 |
| 1.20 | 0195 | 191 | 4 |
| 1.30 | 0197 | 193 | 4 |
| 1.40 | 0216 | 212 | 4 |
| 1.41–1.42 | 0217 | 213 | 4 |

Item numbers are kept from release to release; new items are appended. The 1.40/1.41 information
sheet (*IC-7300 Firmware Update Information*, 2024) introduced `0198`-`0217`: the front-key and
microphone-key customisation, the fourth fixed-edge set, and, at 1.41, the PTT Port Function
(`0217`). The four kind-1 items `0189`-`0192` are the NB depth and width and the two VOX delays.
The August 2021 Full Manual lists `0001`-`0217`, matching 1.41 and 1.42.

## Items read out of the image here

These are the items whose encoding, range and firmware default have been read from the firmware (or
confirmed against the Full Manual) in the repository's other pages. Ranges are raw wire values;
"Default" is the value the firmware loads on a reset, in the units it stores, not a user's saved
setting. Every row is **confirmed (static)** unless marked otherwise.

### Receive tone and bandwidth

The RX HPF/LPF pairs and the bass/treble tones ([firmware-implementation.md](firmware-implementation.md#3-receive-chain-control), units **confirmed (manual)**, Full 12-3):

| Item | Menu item | Data | Default |
|---|---|---|---|
| `0001` | SSB RX HPF/LPF | HPF/LPF pair | HPF 0, LPF 25 |
| `0002` | SSB RX Tone (Bass) | 00–10 (shown as raw − 5) | 5 |
| `0003` | SSB RX Tone (Treble) | 00–10 (shown as raw − 5) | 5 |
| `0004` | AM RX HPF/LPF | HPF/LPF pair | HPF 0, LPF 25 |
| `0005` | AM RX Tone (Bass) | 00–10 | 5 |
| `0006` | AM RX Tone (Treble) | 00–10 | 5 |
| `0007` | FM RX HPF/LPF | HPF/LPF pair | HPF 0, LPF 25 |
| `0008` | FM RX Tone (Bass) | 00–10 | 5 |
| `0009` | FM RX Tone (Treble) | 00–10 | 5 |
| `0010` | CW RX HPF/LPF | HPF/LPF pair | HPF 0, LPF 25 |
| `0011` | RTTY RX HPF/LPF | HPF/LPF pair | HPF 0, LPF 25 |

The HPF/LPF pair is two bytes: HPF `00`=Through, `01`-`20`=100-2000 Hz; LPF `05`-`24`=500-2400 Hz,
`25`=Through, in 100 Hz steps. The setter (`0x2000d9d4`) requires HPF below LPF before storing
either. The pair and the tone are **coupled**: for SSB/AM/FM a non-through filter resets bass and
treble to 5, and a non-flat tone resets the pair to 0/25, so one write can change three other
fields. A rejected request leaves the values unchanged.

### Noise blanker and VOX (kind 1)

| Item | Menu item | Data | Default |
|---|---|---|---|
| `0189` | NB depth | raw 0–9 (menu 1–10) | 7 |
| `0190` | NB width | raw 0–255 | 128 (the manual's default is 50) |
| `0191` | VOX delay | *not established here* | *unknown* |
| `0192` | VOX voice delay | *not established here* | *unknown* |

NB depth and width are stored at `0x203de740`/`0x203de741`
([firmware-implementation.md](firmware-implementation.md#3-receive-chain-control), units
**confirmed (manual)**, Full 4-8/4-9). `0191` and `0192` are the two VOX delays; their ranges and
defaults are not read out in the repository's pages, so they are **unknown** here.

### Scope fixed edges

The fixed scope edges are SET items **`0112`-`0150`** (13 bands × slots 1-3) and **`0204`-`0216`**
(the slot-4 set added at E1.43). Each takes two little-endian BCD3 values in 100 Hz units; the
setter (`0x2000d884`) rounds each edge down to 1 kHz, requires lower below upper and a span of
5,000-1,000,000 Hz, and stores only after every check passes
([firmware-implementation.md](firmware-implementation.md#5-scope-and-iq), **confirmed (static)**; the
first three slots are also in the Full Manual). Their per-band values are not listed here.

### CI-V and USB port

The five SET > Connectors USB items sit in consecutive configuration bytes
([civ.md](civ.md#the-ci-v-usb-settings-in-the-configuration-block), **confirmed (static, 1.42)**;
the read-backs **confirmed (emulator)**):

| Item | Menu item | Data | Notes |
|---|---|---|---|
| `0074` | CI-V USB Port | 0=Link to [REMOTE], 1=Unlink | read only over CI-V; default 1 (Unlink) from 1.40 |
| `0075` | CI-V USB Echo Back | OFF/ON | the echo is the firmware's own, not the wire's |
| `0076` | USB Serial Function | 0=CI-V, 1=RTTY Decode | non-zero makes SCIF1 transmit-only |
| `0077` | RTTY Decode Baud Rate | 0–3 = 4800/9600/19200/38400 bps | used in RTTY Decode mode |
| `0078` | USB SEND | 0=OFF, 1=DTR, 2=RTS | the original IC-7300 has no separate USB CW/RTTY keying item |

The CI-V USB Baud Rate, which sits in the byte between `0074` and `0075`, has **no `1A 05` item**;
nor do the [REMOTE] baud rate, address or transceive settings. Changing those over CI-V would risk
cutting the link that sent the change (**inferred**).

### Item numbers whose control is known, data not read here

The IC-7300MK2 renumbering table pins these original-radio item numbers to their controls
(**confirmed** against the MK2 guide and Hamlib, [civ.md](civ.md#the-ic-7300mk2)); their ranges and
defaults are in the Full Manual, not read out here:

`0023` Beep, `0071` CI-V Transceive, `0081` LCD Backlight, `0089` Screen Saver, `0095` Time,
`0164` Key Type, `0217` PTT Port Function.

## What this page does not reproduce

- **The full item list.** `0001`-`0217`, with each item's menu path, range and value format, is the
  *IC-7300 Full Manual*, section 19. The items not in the tables above are **not yet documented**
  individually here; their data is in the manual. The item → descriptor join that the
  [IC-7610 page](../ic7610/civ-set-items.md) publishes (every item's descriptor, default and limit)
  has not been produced for the IC-7300, although the firmware keeps the same kind of descriptor
  table (326 records at `0x20190eec`).
- **Nothing was sent to a radio.** The item mechanics and the items above are from static reading
  of the firmware image; the CI-V USB read-backs (`0074`-`0077`) are from the emulator. No menu
  value on this page was set on hardware.
- **The MK2.** None of these numbers apply to the IC-7300MK2 ([civ.md](civ.md#the-ic-7300mk2)).

## Evidence

| Claim | Source | Confidence |
|---|---|---|
| Frame, item range `0001`-`0217`, lookup behaviour, 4-byte entries, kind 0/1, counts per release, growth | [civ-commands.md](civ-commands.md#the-1a-05-set-menu) (lookup `0x2000d380`, set `0x2000dcb4`, read `0x2000ffb0`, 1.42) | confirmed (static) |
| Descriptor table (326 at `0x20190eec`), item table `0x2018a6b8`, setter `0x2000d470`, reader `0x2000fd48`, twelve wire cases, USB-Link and keying rules | [firmware-implementation.md](firmware-implementation.md#7-settings-eeprom-sd-and-update) | confirmed (static) |
| RX HPF/LPF and tone (`0001`-`0011`), their coupling and defaults | [firmware-implementation.md](firmware-implementation.md#3-receive-chain-control); Icom, *IC-7300 Full Manual*, 12-3 | confirmed (static); confirmed (manual) |
| NB depth/width (`0189`/`0190`), kind-1 items `0189`-`0192` | [firmware-implementation.md](firmware-implementation.md#3-receive-chain-control); [civ-commands.md](civ-commands.md#the-1a-05-set-menu); Full 4-8/4-9 | confirmed (static); confirmed (manual) |
| Fixed scope edges `0112`-`0150`, `0204`-`0216`; format and checks | [firmware-implementation.md](firmware-implementation.md#5-scope-and-iq) | confirmed (static) |
| CI-V/USB items `0074`-`0078`, their values and storage | [civ.md](civ.md#the-ci-v-usb-settings-in-the-configuration-block) | confirmed (static, 1.42); read-backs confirmed (emulator) |
| `0198`-`0217` added at 1.40/1.41 (`0217` PTT Port) | Icom, *IC-7300 Firmware Update Information* (2024), V1.40/1.41 sheet; [civ-commands.md](civ-commands.md#the-1a-05-set-menu) | confirmed; confirmed (static) |
| Item numbers for `0023`, `0071`, `0081`, `0089`, `0095`, `0164`, `0217` | the IC-7300MK2 renumbering table, [civ.md](civ.md#the-ic-7300mk2) | confirmed |
| No CI-V Reference Guide for the original IC-7300; full list is Full Manual §19 | [README.md](README.md); [civ-commands.md](civ-commands.md#the-1a-05-set-menu) | confirmed |
