# IC-705 CI-V `1A 05`: the SET-menu items

`1A 05` reads and writes the IC-705's menu settings one item at a time. Its frame is

```
FE FE A4 E0 1A 05 <item hi> <item lo> [data] FD
```

where `A4` is the radio's default address and the item number, `0001` to `0386`, is sent as two
BCD bytes: item 133 is `01 33`, item 45 is `00 45`. With no data the frame is a read, and the
radio answers with the same command, the same two item bytes and the current value. With data it
is a set, and the radio answers `FB` (OK) or `FA` (NG). The lookup converts the item number to
binary, refuses `0000` and any number above its bound, and answers NG for an item kind it does
not handle; a value out of range is refused without touching the setting (**confirmed (static)**,
[firmware-implementation.md](firmware-implementation.md#7-settings-memory-eeprom-sd-and-update)).
A successful set means the value was accepted, not that it has been applied or saved. How the
firmware dispatches the items, and how many each release accepts, is in
[civ-commands.md](civ-commands.md#the-1a-05-set-menu); framing and addressing are in
[../common/civ/overview.md](../common/civ/overview.md).

Two examples (controller at `E0`):

```
FE FE A4 E0 1A 05 00 45 FD             read Quick SPLIT
FE FE E0 A4 1A 05 00 45 01 FD          reply: ON
FE FE A4 E0 1A 05 00 45 00 FD          set Quick SPLIT OFF
FE FE E0 A4 FB FD                      OK
```

Icom's *IC-705 CI-V Reference Guide*, A7560-8EX-6 (January 2023), lists the items `0001`-`0385`,
with each item's menu path, range and value format. **This page does not reproduce that list.** It
records what the firmware itself does with `1A 05` — the item table, how values are carried on the
wire, how the set grew from release to release, and which items the firmware has that the guide
does not — together with the individual items whose range and firmware default have been read out
of the image here. For the menu name, range and format of an item not covered below, read the
guide; the IC-7610's [civ-set-items.md](../ic7610/civ-set-items.md) is the fully joined example of
what a per-item table looks like once the guide and the descriptors are put side by side.

## How the item table works

Behind `1A 05` is a second table, separate from the command table. The set and read handlers pass
the item number to a lookup, which indexes a table of **4-byte entries** by item number minus one.
Each entry holds a parameter byte, a **kind** and a 16-bit **identifier**
([civ-commands.md](civ-commands.md#the-1a-05-set-menu), **confirmed (static)**):

- **Kind 0** items are stored settings, handled by one routine and looked up by the entry's
  identifier. The firmware keeps the settings as **386 records** `(kind, bank, selector)` at
  `0x202da39e`. Bank 0 uses **60-byte descriptors** at `0x202ee7b8` (field, type, bounds, apply
  callback); bank 1 uses **28-byte scalar descriptors** at `0x203032cc`, holding items `0356`-`0360`.
  The record is indexed by selector, not by kind; the identifiers change between releases and
  cannot be compared across versions.
- **Kind 1** items (`0356`-`0360`: NB level, depth and width and the two VOX delays) have code of
  their own rather than a bank-0 descriptor.
- Any other kind is answered NG.

The setter is `0x20021c74`, the reader `0x200261e8`, and a set applies through `0x200a2888`. Many
items apply through a callback that does nothing immediately (`0x200fd4d0`): the value is stored
and a redraw bit is set, and a later consumer picks it up, so a successful SET is not an immediate
retune (**confirmed (static)**,
[firmware-implementation.md](firmware-implementation.md#7-settings-memory-eeprom-sd-and-update)).

## How values are encoded

Plain numbers are packed BCD, two decimal digits per byte, most significant byte first; the split
offset and the scope's fixed edges put the low digits first. The firmware carries each item in one
of these wire kinds (**confirmed (static)**,
[firmware-implementation.md](firmware-implementation.md#7-settings-memory-eeprom-sd-and-update)):

| Kind | Carries |
|---|---|
| `00`, `02`, `03` | BCD scalars (one or two bytes; the levels are `0000`-`0255`) |
| `04`, `06` | time, date |
| `05` | signed UTC offset |
| `07` | signed split offset |
| `08` | reversed-BCD scope fixed edges, in 100 Hz units |
| `09` | nibble pairs (the TBW edges) |
| `0a` | RGB colour |
| `0f`, `10` | text |
| `13` | HPF/LPF pair |
| `14` | unit-converted value |
| `15` | region-dependent repeater offset |
| `16`, `17` | position (latitude/longitude) |
| `18` | GPS sentence bits (refuses an all-zero value) |

**ON/OFF** is `00`=OFF, `01`=ON in one byte; **list indices** run from `00` in the order the menu
shows them; **levels** map `0000`-`0255` linearly onto the control's range.

## Items per release, and how the set grew

The lookup's bound is the highest item the firmware accepts, and the table holds exactly that many
entries (**confirmed (static)**, [civ-commands.md](civ-commands.md#the-1a-05-set-menu)):

| Version | Highest item | Kind 0 | Kind 1 |
|---|---|---|---|
| 1.08 | 0362 | 357 | 5 |
| 1.12 | 0364 | 359 | 5 |
| 1.20 | 0385 | 380 | 5 |
| 1.30 | 0386 | 381 | 5 |

The January 2023 guide lists `0001`-`0385`, matching the 1.20-1.27 table. **1.30 added `0386`**, a
kind-0 item the guide does not list although it was printed three months later; its meaning is
**unknown**. The menu grew at 1.12 (+2), 1.20 (+21) and 1.30 (+1); nothing was removed. Item
numbers are taken to be kept from release to release, new items being appended — this is
**inferred** for the IC-705, as only one guide is held, though the IC-9700's two guide editions and
the IC-7300's information sheets show it for those radios.

## What the firmware covers, by item range

The static reading of the SET map places the items in these ranges
([firmware-implementation.md](firmware-implementation.md#7-settings-memory-eeprom-sd-and-update),
**confirmed (static)**). The boundaries are the firmware's, not the guide's menu order:

| Items | Area |
|---|---|
| `0001`-`0028` | tone control and TX bandwidth |
| ~`0029`-`0049` | beeps and speech, power, TX delay, time-out timer, split |
| ~`0050`-`0089` | controls and mode enables, up to reference trim (`0089`) |
| `0090`-`0106` | DV |
| `0107`-`0135` | connectors |
| ~`0136`-`0172` | display, units, time, logging |
| `0173`-`0187` | scope |
| `0188`-`0238`, `0369`-`0385` | fixed scope edges |
| ~`0239`-`0280` | recorder, keyer, scan |
| `0281`-`0354` | GPS and position |
| `0356`-`0360` | NB and VOX scalars (kind 1) |
| `0361`-`0368` | battery, tuner, buttons |

The printed guide lists 360 items; **`0040`, `0122` and `0363`-`0386` are firmware-only** (not in
the guide). Item `0321`'s wire range is `0`-`1` although it stores `1`-`2`.

## Items read out of the image here

Ranges are raw wire values; "Default" is the value the firmware loads on a reset, in the units it
stores, not a user's saved setting. Every row is **confirmed (static)**; the manual defaults agree
where noted (**confirmed (manual)**, Basic 8-4, Advanced 2-7/8-4).

### Split, notch, scan and DTMF

| Item | Menu item | Data | Default |
|---|---|---|---|
| `0045` | Quick SPLIT | 00–01 | 1 (ON) |
| `0046` | SPLIT Offset | signed offset (below) | 0 |
| `0047` | SPLIT LOCK | 00–01 | 0 (OFF) |
| `0067` | [NOTCH] Switch (SSB) | 00–02 | 2 |
| `0068` | [NOTCH] Switch (AM) | 00–02 | 2 |
| `0275` | SCAN Speed | 00–01 | 1 (Fast) |
| `0276` | SCAN Resume | 00–01 | 1 (ON) |
| `0277` | Pause Timer | 00–10 | 4 (10 s) |
| `0278` | Resume Timer | 00–06 | 2 (2 s) |
| `0279` | Temporary Skip Time | 00–04 | 0 (5 min) |
| `0280` | MAIN DIAL Operation (SCAN) | 00–01 | 1 (Up/Down) |
| `0355` | DTMF digit duration | 00–03 | 0 |

**SPLIT Offset (`0046`)** is four bytes: three BCD pairs, least-significant first, in 100 Hz units,
then a direction byte (`00`=+, `01`=−); the maximum is 99,990 units (9.999 MHz). The magnitude is
divided by ten toward zero and stored as a signed value in **kHz**, so 100 Hz remainders are lost
(+1,100 Hz reads back as +1,000 Hz) and minus zero reads back as plus zero
([firmware-implementation.md](firmware-implementation.md#7-settings-memory-eeprom-sd-and-update)).

### Noise blanker and VOX (kind 1)

| Item | Menu item | Data | Default |
|---|---|---|---|
| `0356` | NB level | 00–255 | 128 |
| `0357` | NB depth | 00–09 | 7 |
| `0358` | NB width | 00–255 | 128 |
| `0359` | VOX delay | *not established here* | *unknown* |
| `0360` | VOX voice delay | *not established here* | *unknown* |

NB level, depth and width apply through the scalar path `0x200b6b78` and rebuild the receive chain.
`0359` and `0360` are the two VOX delays; their ranges and defaults are not read out in the
repository's pages, so they are **unknown** here.

### USB SEND, keying and the USB (B) function

These are read from the USB study, not individually traced in the SET map
([civ.md](civ.md#ci-v-over-usb-port-a)):

| Item | Menu item | Data |
|---|---|---|
| `0125` | USB SEND | line → PTT mapping; off by default |
| `0126` | USB Keying (CW) | line → CW keying; off by default |
| `0127` | USB Keying (RTTY) | line → RTTY keying; off by default |
| `0133` | USB (B) Function | RTTY Decode, DV Data or GPS output |

A host that raises DTR (or RTS) when it opens a port whose `0125`-`0127` are set to that line will
key the transmitter; assert DTR only, not RTS, to be safe ([civ.md](civ.md#ci-v-over-usb-port-a)).

The keyer items (`0246`-`0256`) and the scope items (`0175`-`0187`, `0239`, `0241`) are covered in
[firmware-implementation.md](firmware-implementation.md#5-scope-audio-streams-and-iq) and its
transmit and keyer sections, and are not repeated here.

## What this page does not reproduce

- **The full item list.** `0001`-`0385`, with each item's menu path, range and value format, is
  Icom's *IC-705 CI-V Reference Guide*. The items not in the tables above are **not yet documented**
  individually here; their data is in the guide. The item → descriptor join that the
  [IC-7610 page](../ic7610/civ-set-items.md) publishes has not been produced for the IC-705,
  although the firmware keeps the same kind of descriptor table.
- **`0386`** is firmware-only and its meaning is **unknown** ([civ-commands.md](civ-commands.md#the-1a-05-set-menu)).
- **Nothing was sent to a radio.** The item mechanics and the items above are from static reading
  of the firmware image; no menu value on this page was set on hardware.

## Evidence

| Claim | Source | Confidence |
|---|---|---|
| Frame, item range `0001`-`0386`, lookup behaviour, 4-byte entries, kind 0/1, counts per release, growth, `0386` at 1.30 | [civ-commands.md](civ-commands.md#the-1a-05-set-menu) (lookup `0x20020254`, set `0x20021c74`, read `0x200261e8`, E1.40) | confirmed (static) |
| SET map: 386 records at `0x202da39e`, bank-0 descriptors `0x202ee7b8`, bank-1 scalars `0x203032cc` (`0356`-`0360`), apply `0x200a2888`, wire kinds, item ranges, firmware-only `0040`/`0122`/`0363`-`0386`, `0321` wire/store range | [firmware-implementation.md](firmware-implementation.md#7-settings-memory-eeprom-sd-and-update) | confirmed (static) |
| Split/notch/scan/DTMF contracts (`0045`-`0047`, `0067`/`0068`, `0275`-`0280`, `0355`); their defaults | [firmware-implementation.md](firmware-implementation.md#7-settings-memory-eeprom-sd-and-update); Icom *IC-705* Basic 8-4, Advanced 2-7/8-4 | confirmed (static); confirmed (manual) |
| SPLIT Offset `0046` format and kHz storage | [firmware-implementation.md](firmware-implementation.md#7-settings-memory-eeprom-sd-and-update) | confirmed (static) |
| NB level/depth/width (`0356`-`0358`); kind-1 items `0356`-`0360` | [firmware-implementation.md](firmware-implementation.md#7-settings-memory-eeprom-sd-and-update); [civ-commands.md](civ-commands.md#the-1a-05-set-menu) | confirmed (static) |
| USB SEND/keying `0125`-`0127`, USB (B) Function `0133` | [civ.md](civ.md#ci-v-over-usb-port-a) | confirmed (static) |
| Full list is Icom's *IC-705 CI-V Reference Guide*, A7560-8EX-6 (January 2023) | [civ-commands.md](civ-commands.md#the-1a-05-set-menu) | confirmed |
