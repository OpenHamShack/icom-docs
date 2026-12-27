# IC-7610 CI-V `1A 05`: every SET-menu item

`1A 05` reads and writes the IC-7610's menu settings one item at a time. Its frame is

```
FE FE 98 E0 1A 05 <item hi> <item lo> [data] FD
```

where `98` is the radio's default address and the item number, `0001` to `0310`, is sent as two
BCD bytes: item 134 is `01 34`, item 22 is `00 22`. With no data the frame is a read, and the
radio answers with the same command, the same two item bytes and the current value. With data it
is a set, and the radio answers `FB` (OK) or `FA` (NG). For the stored scalar items the firmware
refuses item `0000` or `0311`, a bad BCD nibble, a wrong length or a value outside the item's
limits, and stores nothing when it does (**confirmed (static)**,
[firmware-implementation.md](firmware-implementation.md#9-ci-v-notes-adding-to-civmd)); a value
that passes is written and the item's apply routine runs, even if the value is unchanged. Two
items are read only in the guide (`0115`, `0128`, footnote \*5). How the firmware dispatches the
items, and how many each release accepts, is in
[civ-commands.md](civ-commands.md#the-1a-05-set-menu); framing and addressing are in
[../common/civ/overview.md](../common/civ/overview.md).

Two examples (controller at `E0`):

```
FE FE 98 E0 1A 05 00 22 FD             read Beep Level
FE FE E0 98 1A 05 00 22 01 28 FD       reply: 0128, about half
FE FE 98 E0 1A 05 01 34 01 FD          set Network Control ON
FE FE E0 98 FB FD                      OK
```

The menu paths, ranges and values below are Icom's, from *IC-7610 CI-V Reference Guide*,
A7380-7EX-4 (September 2025): **confirmed** as documentation, not tried on a radio. Page numbers
are the guide's printed ones (one less than the PDF's page index). The two firmware columns are
from the stock Main 1.45 image (**confirmed (static)**): which settings descriptor each item
reaches, and that descriptor's default and limits. The default is the value the firmware loads on
a reset, not a user's saved setting.

## How the items map onto the firmware's settings

The firmware keeps its settings in a table of **434 descriptors** at `0x2011e248`, one 40-byte
record per stored field (RAM address, length and kind, default, lower and upper limit, apply
routine, label). CI-V does not number them: `1A 05` has a table of its own, at `0x201159dc` in
1.44 and 1.45, with one 4-byte entry per item number. Each entry holds a wire kind (how the value
is encoded on the wire), an owner (0 = a settings descriptor; 1 = code of its own, which
[civ-commands.md](civ-commands.md#the-1a-05-set-menu) calls the item's kind) and a 16-bit
identifier. For owner 0 the identifier is the descriptor's index, its "ID" in the table below.

Reading the item table from the image with [`civ_tables.py`](../tools/civ_tables.py) and joining
it to the descriptors gives **all 310 items** a home (**confirmed (static)**):

- **304 items** reach a descriptor. Every one whose descriptor has a label has the guide's menu
  name (allowing for abbreviation: "TX Delay (HF)" for SET > Function > TX Delay > HF). The
  unlabelled ones fit by position and value: the IP address descriptors default to 192.168.0.10,
  the colour triples hold plausible RGB values, the antenna-memory fields sit in the run the
  guide's antenna-memory items occupy. No item number on this page is a guess.
- **Six items, `0290`-`0295`** (NB depth and width, the two VOX delays, APF type and AF level),
  are owner 1: handled by code of their own rather than a descriptor. Their identifiers are
  offsets in that code's own table, not descriptor IDs, so the ID column shows "—".
- **`0127` and `0128`** share descriptors 142-145: `0127` sets the static IP address, `0128`
  reads the address in use, with a different wire kind.
- A value that spans several fields (a filter pair, a colour, an IP address, a date) names its
  first descriptor in the entry; the rest follow it. The ID column gives the whole run.

The guide's numbering and the descriptor order mostly run together but are not the same:
the fourth fixed scope edge of each range (`0298`-`0309`) sits beside the first three in the
descriptors but after every other item in CI-V, as do SSB-D TBW (`0296`) and the USB inhibit
timer (`0297`), which arrived later and were appended. Item numbers are never reused, so an item
keeps its number from release to release (**inferred** for this radio, as only one guide is held;
the IC-9700's two guide editions show it there). The descriptor IDs are those of 1.45.

## How values are encoded

- **BCD throughout.** Every number is packed BCD, two decimal digits per byte, most significant
  byte first, so it reads left to right as the guide writes it. The offset frequencies (`0035`,
  `0036`, `0040`) are the exception: like the frequency data of commands `00`, `03` and `05`,
  they put the low digits first (below).
- **Width follows the range.** The guide writes each range with as many digits as are sent:
  `00–01` is one byte, `0000–0255` is two (`02 55`), `000001–065535` is three (`06 55 35`). Send
  the full width, leading zeros included.
- **Levels.** `0000–0255` maps linearly onto the control's range: 0–100% for most levels, 1–100
  for the NB width.
- **ON/OFF.** `00`=OFF, `01`=ON, one byte. The table writes these as "OFF/ON".
- **List indices.** Any other choice is an index into the menu's list, from `00`, in the order
  the radio shows it.
- **IP addresses** (`0127`, `0128`, `0130`-`0132`) are eight bytes, each octet written as four
  BCD digits: 192.168.0.10 is `01 92 01 68 00 00 00 10`. The guide's range is `0.0.0.1` to
  `255.255.255.254`. Gateway and DNS also take a single `FF` for blank. They apply only while
  DHCP is OFF; `0128` reads back the address the DHCP server assigned (or, with DHCP OFF, the
  static one).
- **Subnet mask** (`0129`) is the prefix length, `01` (128.0.0.0) to `30` (255.255.255.252).
- **UDP ports** (`0136`-`0138`) are three bytes, `00 00 01` to `06 55 35`: 50001 is `05 00 01`.
- **Date** (`0158`) is `yyyymmdd` in four bytes, `20 00 01 01` to `20 99 12 31`; **time**
  (`0159`) is `hhmm` in two, `00 00` to `23 59`. The **UTC offsets** (`0162`, `0164`) are `hhmm`
  plus a sign byte (below).
- **Text** items (`0133`, `0140`, `0155`, `0161`, `0165`) are ASCII, one byte per character, up
  to the length the table gives (below).
- **Settings marked "valid after restart"** (most of SET > Network) take effect only after the
  radio is restarted, as the guide says.

The firmware's wire kinds, for anyone reading the item table: 0 and 1 are one BCD byte; 3 is one
or two BCD bytes within the descriptor's limits (the levels); 4 is a 16-bit value as two BCD
bytes (`0224`); 5 converts the keyboard repeat delay (`0105`) between milliseconds on the wire and
an index in store; 6 time; 7 signed UTC offset; 8 date; 9 and 10 the transverter and split
offsets; 11 a fixed scope edge; 12 a TBW nibble pair; 13 RGB; 14, 17, 19 and 20 the four IP
formats; 15, 21 and 22 text; 16 UDP port; 18 HPF/LPF pair; 23 antenna memory. Kinds 0, 1, 3,
4, 7, 8, 11, 12, 13 and 15 are as defined in
[firmware-implementation.md](firmware-implementation.md#9-ci-v-notes-adding-to-civmd)
(**confirmed (static)**); the others are named here from the items that use them (**inferred**).

## Items 0001–0310

"Data" is the range as the guide gives it, or the guide's page for a multi-field format
described in [the next section](#data-formats-referenced-by-see-p-n). "ID" is the settings
descriptor (or run of descriptors) the item reaches in 1.45. "Firmware default (limits)" is the
descriptor's default with its lower and upper limits, in the units the firmware stores, which are
the guide's for every plain item. Items `0001`-`0274` and `0296`-`0309` are listed in the guide
under the menus their paths name; `0275`-`0295` and `0310` have no SET path in the guide, being
function settings (antenna memory, TEMP-M, NB, VOX, APF, IC-PW2) that the panel reaches from
their own screens.

For Band Edge Beep (`0025`), the two calibration items (`0069`, `0070`) and the fixed scope edges
(`0182`-`0217`, `0298`-`0309`) this page lists the item, its descriptor and its menu path only;
their values, defaults and ranges are not given here. The guide gives the CI-V format of each.

### `0001`–`0021`: Tone Control/TBW

| Item | ID | Menu path | Data | Values | Firmware default (limits) |
|---|---|---|---|---|---|
| `0001` | 0, 1 | SET > Tone Control/TBW > RX > SSB RX HPF/LPF | See p. 12 | HPF/LPF pair | HPF 0 (0–20), LPF 25 (5–25) |
| `0002` | 2 | SET > Tone Control/TBW > RX > SSB RX Tone (Bass) | 00–10 | 00=−5 to 10=+5 | 5 (0–10) |
| `0003` | 3 | SET > Tone Control/TBW > RX > SSB RX Tone (Treble) | 00–10 | 00=−5 to 10=+5 | 5 (0–10) |
| `0004` | 4, 5 | SET > Tone Control/TBW > RX > AM RX HPF/LPF | See p. 12 | HPF/LPF pair | HPF 0 (0–20), LPF 25 (5–25) |
| `0005` | 6 | SET > Tone Control/TBW > RX > AM RX Tone (Bass) | 00–10 | 00=−5 to 10=+5 | 5 (0–10) |
| `0006` | 7 | SET > Tone Control/TBW > RX > AM RX Tone (Treble) | 00–10 | 00=−5 to 10=+5 | 5 (0–10) |
| `0007` | 8, 9 | SET > Tone Control/TBW > RX > FM RX HPF/LPF | See p. 12 | HPF/LPF pair | HPF 0 (0–20), LPF 25 (5–25) |
| `0008` | 10 | SET > Tone Control/TBW > RX > FM RX Tone (Bass) | 00–10 | 00=−5 to 10=+5 | 5 (0–10) |
| `0009` | 11 | SET > Tone Control/TBW > RX > FM RX Tone (Treble) | 00–10 | 00=−5 to 10=+5 | 5 (0–10) |
| `0010` | 12, 13 | SET > Tone Control/TBW > RX > CW RX HPF/LPF | See p. 12 | HPF/LPF pair | HPF 0 (0–20), LPF 25 (5–25) |
| `0011` | 14, 15 | SET > Tone Control/TBW > RX > RTTY RX HPF/LPF | See p. 12 | HPF/LPF pair | HPF 0 (0–20), LPF 25 (5–25) |
| `0012` | 16, 17 | SET > Tone Control/TBW > RX > PSK RX HPF/LPF | See p. 12 | HPF/LPF pair | HPF 0 (0–20), LPF 25 (5–25) |
| `0013` | 18 | SET > Tone Control/TBW > TX > SSB TX Tone (Bass) | 00–10 | 00=−5 to 10=+5 | 5 (0–10) |
| `0014` | 19 | SET > Tone Control/TBW > TX > SSB TX Tone (Treble) | 00–10 | 00=−5 to 10=+5 | 5 (0–10) |
| `0015` | 20, 21 | SET > Tone Control/TBW > TX > SSB TX bandwidth, WIDE | See p. 12 | TBW lower/higher edge pair | lower 0, higher 3 (each 0–3) |
| `0016` | 22, 23 | SET > Tone Control/TBW > TX > SSB TX bandwidth, MID | See p. 12 | TBW lower/higher edge pair | lower 2, higher 1 (each 0–3) |
| `0017` | 24, 25 | SET > Tone Control/TBW > TX > SSB TX bandwidth, NAR | See p. 12 | TBW lower/higher edge pair | lower 3, higher 0 (each 0–3) |
| `0018` | 28 | SET > Tone Control/TBW > TX > AM TX Tone (Bass) | 00–10 | 00=−5 to 10=+5 | 5 (0–10) |
| `0019` | 29 | SET > Tone Control/TBW > TX > AM TX Tone (Treble) | 00–10 | 00=−5 to 10=+5 | 5 (0–10) |
| `0020` | 30 | SET > Tone Control/TBW > TX > FM TX Tone (Bass) | 00–10 | 00=−5 to 10=+5 | 5 (0–10) |
| `0021` | 31 | SET > Tone Control/TBW > TX > FM TX Tone (Treble) | 00–10 | 00=−5 to 10=+5 | 5 (0–10) |

### `0022`–`0070`: Function

| Item | ID | Menu path | Data | Values | Firmware default (limits) |
|---|---|---|---|---|---|
| `0022` | 32 | SET > Function > Beep Level | 0000–0255 | 0000=minimum to 0255=maximum | 128 (0–255) |
| `0023` | 33 | SET > Function > Beep Level Limit | 00–01 | OFF/ON | 1 (0–1) |
| `0024` | 34 | SET > Function > Beep (Confirmation) | 00–01 | OFF/ON | 1 (0–1) |
| `0025` | 35 | SET > Function > Band Edge Beep | values not given here | see the guide, p. 4 | values not given here |
| `0026` | 36 | SET > Function > Beep Sound (MAIN) | 0050–0200 | 0050=500 Hz to 0200=2000 Hz | 100 (50–200) |
| `0027` | 37 | SET > Function > Beep Sound (SUB) | 0050–0200 | 0050=500 Hz to 0200=2000 Hz | 100 (50–200) |
| `0028` | 38 | SET > Function > RF/SQL Control | 00–02 | 00=Auto, 01=SQL, 02=RF+SQL | 2 (0–2) |
| `0029` | 39 | SET > Function > TX Delay > HF | 00–05 | 00=OFF, 01=10 ms, 02=15 ms, 03=20 ms, 04=25 ms, 05=30 ms | 0 (0–5) |
| `0030` | 40 | SET > Function > TX Delay > 50M | 00–05 | as 0029 | 0 (0–5) |
| `0031` | 41 | SET > Function > Time-Out Timer (CI-V) | 00–05 | 00=OFF, 01=3 min, 02=5 min, 03=10 min, 04=20 min, 05=30 min | 0 (0–5) |
| `0032` | 42 | SET > Function > Quick Dualwatch | 00–01 | OFF/ON | 1 (0–1) |
| `0033` | 43 | SET > Function > SPLIT > Quick SPLIT | 00–01 | OFF/ON (holding [SPLIT] for 1 s) | 1 (0–1) |
| `0034` | 44 | SET > Function > SPLIT > Display Keypad on Quick SPLIT | 00–01 | OFF/ON | 0 (0–1) |
| `0035` | 45 | SET > Function > SPLIT > FM SPLIT Offset (HF) | See p. 12 | offset frequency and direction | −100 (−9999 to +9999, signed; probably kHz, **inferred**) |
| `0036` | 46 | SET > Function > SPLIT > FM SPLIT Offset (50M) | See p. 12 | offset frequency and direction | −500 (−9999 to +9999, signed; probably kHz, **inferred**) |
| `0037` | 47 | SET > Function > SPLIT > SPLIT LOCK | 00–01 | OFF/ON | 0 (0–1) |
| `0038` | 48 | SET > Function > Tuner > PTT Start | 00–01 | OFF/ON | 0 (0–1) |
| `0039` | 49 | SET > Function > Transverter Function | 00–01 | 00=Auto, 01=ON | 0 (0–1) |
| `0040` | 50 | SET > Function > Transverter Offset | See p. 12 | offset frequency | 16000000 (0–99999000; probably Hz, so 16 MHz, **inferred**) |
| `0041` | 52 | SET > Function > RTTY Mark Frequency | 00–02 | 00=1275 Hz, 01=1615 Hz, 02=2125 Hz | 2 (0–2) |
| `0042` | 53 | SET > Function > RTTY Shift Width | 00–02 | 00=170 Hz, 01=200 Hz, 02=425 Hz | 0 (0–2) |
| `0043` | 54 | SET > Function > RTTY Keying Polarity | 00–01 | 00=Normal, 01=Reverse | 0 (0–1) |
| `0044` | 55 | SET > Function > PSK Tone Frequency | 00–02 | 00=1000 Hz, 01=1500 Hz, 02=2000 Hz | 1 (0–2) |
| `0045` | 56 | SET > Function > SPEECH > SPEECH Language | 00–01 | 00=English, 01=Japanese | 0 (0–1) |
| `0046` | 57 | SET > Function > SPEECH > SPEECH Speed | 00–01 | 00=Slow, 01=Fast | 1 (0–1) |
| `0047` | 58 | SET > Function > SPEECH > S-Level SPEECH | 00–01 | OFF/ON | 1 (0–1) |
| `0048` | 59 | SET > Function > SPEECH > MODE SPEECH | 00–01 | OFF/ON | 0 (0–1) |
| `0049` | 60 | SET > Function > SPEECH > SPEECH Level | 0000–0255 | 0000=0% to 0255=100% | 128 (0–255) |
| `0050` | 61 | SET > Function > [SPEECH/LOCK] Switch | 00–01 | 00=SPEECH/LOCK, 01=LOCK/SPEECH | 0 (0–1) |
| `0051` | 62 | SET > Function > Lock Function | 00–01 | 00=MAIN DIAL, 01=PANEL | 0 (0–1) |
| `0052` | 63 | SET > Function > Memo Pad Quantity | 00–01 | 00=5 ch, 01=10 ch | 0 (0–1) |
| `0053` | 64 | SET > Function > MAIN DIAL Auto TS | 00–02 | 00=OFF, 01=Low, 02=High | 2 (0–2) |
| `0054` | 65 | SET > Function > MAIN DIAL Select (USB DIAL–SUB Only) | 00–01 | 00=Main only, 01=Main/Sub | 1 (0–1) |
| `0055` | 66 | SET > Function > MAIN/SUB Tracking [MAIN/SUB] Switch | 00–01 | OFF/ON | 0 (0–1) |
| `0056` | 67 | SET > Function > MIC Up/Down Speed | 00–01 | 00=Slow, 01=Fast | 1 (0–1) |
| `0057` | 68 | SET > Function > Quick RIT/∂TX Clear | 00–01 | OFF/ON | 0 (0–1) |
| `0058` | 69 | SET > Function > [NOTCH] Switch (SSB) | 00–02 | 00=Auto, 01=Manual, 02=Auto/Manual | 2 (0–2) |
| `0059` | 70 | SET > Function > [NOTCH] Switch (AM) | 00–02 | 00=Auto, 01=Manual, 02=Auto/Manual | 2 (0–2) |
| `0060` | 71 | SET > Function > FILTER Screen MAIN/SUB Select | 00–01 | 00=Fix, 01=Auto (by FILTER, PBT operation) | 1 (0–1) |
| `0061` | 72 | SET > Function > SSB/CW Synchronous Tuning | 00–01 | OFF/ON | 0 (0–1) |
| `0062` | 73 | SET > Function > CW Normal Side | 00–01 | 00=LSB, 01=USB | 0 (0–1) |
| `0063` | 74 | SET > Function > Screen Keyboard Type | 00–01 | 00=Ten-key, 01=Full Keyboard | 1 (0–1) |
| `0064` | 75 | SET > Function > Screen Full Keyboard Layout | 00–02 | 00=English, 01=German, 02=French | 0 (0–2) |
| `0065` | 76 | SET > Function > Screen Capture [POWER] Switch | 00–01 | OFF/ON | 0 (0–1) |
| `0066` | 77 | SET > Function > Screen Capture Keyboard [Print Screen] | 00–01 | OFF/ON | 0 (0–1) |
| `0067` | 78 | SET > Function > Screen Capture Storage Media | 00–01 | 00=SD Card, 01=USB flash drive | 0 (0–1) |
| `0068` | 79 | SET > Function > Screen Capture File Type | 00–01 | 00=PNG, 01=BMP | 0 (0–1) |
| `0069` | 80 | SET > Function > Calibration Marker | values not given here | see the guide, p. 5 | values not given here |
| `0070` | 81 | SET > Function > REF Adjust | values not given here | see the guide, p. 5 | values not given here |

### `0071`–`0125`: Connectors

| Item | ID | Menu path | Data | Values | Firmware default (limits) |
|---|---|---|---|---|---|
| `0071` | 82 | SET > Connectors > Phones > Level | 00–30 | 00=−15 dB to 30=+15 dB | 15 (0–30) |
| `0072` | 83 | SET > Connectors > Phones > L/R Mix | 00–01 | OFF/ON | 0 (0–1) |
| `0073` | 84 | SET > Connectors > ACC AF/IF Output > AF/SQL Output Select | 00–01 | 00=MAIN, 01=SUB | 0 (0–1) |
| `0074` | 85 | SET > Connectors > ACC AF/IF Output > Output Select | 00–01 | 00=AF, 01=IF | 0 (0–1) |
| `0075` | 86 | SET > Connectors > ACC AF/IF Output > AF/IF XFC Output (SPLIT ON) | 00–01 | 00=MAIN, 01=SUB | 0 (0–1) |
| `0076` | 87 | SET > Connectors > ACC AF/IF Output > AF Output Level | 0000–0255 | 0000=0% to 0255=100% | 128 (0–255) |
| `0077` | 88 | SET > Connectors > ACC AF/IF Output > AF SQL | 00–01 | 00=OFF (Open), 01=ON | 0 (0–1) |
| `0078` | 89 | SET > Connectors > ACC AF/IF Output > AF Beep/Speech... Output | 00–01 | OFF/ON | 0 (0–1) |
| `0079` | 90 | SET > Connectors > ACC AF/IF Output > ACC IF Output Level | 0000–0255 | 0000=0% to 0255=100% | 128 (0–255) |
| `0080` | 91 | SET > Connectors > USB AF/IF Output > Output Select | 00–01 | 00=AF, 01=IF | 0 (0–1) |
| `0081` | 92 | SET > Connectors > USB AF/IF Output > AF/IF XFC Output (SPLIT ON) | 00–01 | 00=MAIN, 01=SUB | 1 (0–1) |
| `0082` | 93 | SET > Connectors > USB AF/IF Output > AF Output Level | 0000–0255 | 0000=0% to 0255=100% | 128 (0–255) |
| `0083` | 94 | SET > Connectors > USB AF/IF Output > AF SQL | 00–01 | 00=OFF (Open), 01=ON | 0 (0–1) |
| `0084` | 95 | SET > Connectors > USB AF/IF Output > AF Beep/Speech... Output | 00–01 | OFF/ON | 0 (0–1) |
| `0085` | 96 | SET > Connectors > USB AF/IF Output > IF Output Level | 0000–0255 | 0000=0% to 0255=100% | 128 (0–255) |
| `0086` | 97 | SET > Connectors > LAN AF/IF Output > Output Select | 00–01 | 00=AF, 01=IF | 0 (0–1) |
| `0087` | 98 | SET > Connectors > LAN AF/IF Output > AF SQL | 00–01 | 00=OFF (Open), 01=ON | 1 (0–1) |
| `0088` | 99 | SET > Connectors > MOD Input > ACC MOD Level | 0000–0255 | 0000=0% to 0255=100% | 128 (0–255) |
| `0089` | 100 | SET > Connectors > MOD Input > USB MOD Level | 0000–0255 | 0000=0% to 0255=100% | 128 (0–255) |
| `0090` | 101 | SET > Connectors > MOD Input > LAN MOD Level | 0000–0255 | 0000=0% to 0255=100% | 128 (0–255) |
| `0091` | 102 | SET > Connectors > MOD Input > DATA OFF MOD | 00–05 | 00=MIC, 01=ACC, 02=MIC,ACC, 03=USB, 04=MIC,USB, 05=LAN | 2 (0–5) |
| `0092` | 103 | SET > Connectors > MOD Input > DATA1 MOD | 00–05 | as 0091 | 1 (0–5) |
| `0093` | 104 | SET > Connectors > MOD Input > DATA2 MOD | 00–05 | as 0091 | 3 (0–5) |
| `0094` | 105 | SET > Connectors > MOD Input > DATA3 MOD | 00–05 | as 0091 | 4 (0–5) |
| `0095` | 106 | SET > Connectors > USB SEND/Keying > USB SEND | 00–04 | 00=OFF, 01=USB1(A) DTR, 02=USB1(A) RTS, 03=USB1(B) DTR, 04=USB1(B) RTS; may not equal 0096 or 0097 | 0 (0–4) |
| `0096` | 107 | SET > Connectors > USB SEND/Keying > USB Keying (CW) | 00–04 | as 0095; may not equal 0095 | 0 (0–4) |
| `0097` | 108 | SET > Connectors > USB SEND/Keying > USB Keying (RTTY) | 00–04 | as 0095; may not equal 0095 | 0 (0–4) |
| `0098` | 110 | SET > Connectors > External Keypad > VOICE | 00–01 | OFF/ON | 0 (0–1) |
| `0099` | 111 | SET > Connectors > External Keypad > KEYER | 00–01 | OFF/ON | 0 (0–1) |
| `0100` | 112 | SET > Connectors > External Keypad > RTTY | 00–01 | OFF/ON | 0 (0–1) |
| `0101` | 113 | SET > Connectors > External Keypad > PSK | 00–01 | OFF/ON | 0 (0–1) |
| `0102` | 114 | SET > Connectors > Keyboard/Mouse > Keyboard [F1]-[F8] (VOICE) | 00–01 | OFF/ON | 0 (0–1) |
| `0103` | 115 | SET > Connectors > Keyboard/Mouse > Keyboard [F1]-[F8] (KEYER) | 00–01 | OFF/ON | 0 (0–1) |
| `0104` | 116 | SET > Connectors > Keyboard/Mouse > Keyboard Type | 00–10 | 00=English, 01=Japanese, 02=United Kingdom, 03=French, 04=French (Canadian), 05=German, 06=Portuguese, 07=Portuguese (Brazilian), 08=Spanish, 09=Spanish (Latin American), 10=Italian | 0 (0–10) |
| `0105` | 117 | SET > Connectors > Keyboard/Mouse > Keyboard Repeat Delay | 0010–0100 | 0010=100 ms to 0100=1000 ms, 50 ms steps | 3 (0–18): an index, probably 100 ms + 50 ms × index, so 250 ms (**inferred**) |
| `0106` | 118 | SET > Connectors > Keyboard/Mouse > Keyboard Repeat Rate | 00–31 | 00=2.0 cps to 31=30.0 cps | 20 (0–31) |
| `0107` | 119 | SET > Connectors > Keyboard/Mouse > Mouse Pointer Speed | 00–02 | 00=Slow, 01=Mid, 02=Fast | 1 (0–2) |
| `0108` | 120 | SET > Connectors > Keyboard/Mouse > Mouse Pointer Acceleration | 00–01 | OFF/ON | 1 (0–1) |
| `0109` | 121 | SET > Connectors > USB DIAL > USB DIAL Select | 00–01 | 00=Sub only, 01=Main/Sub | 0 (0–1) |
| `0110` | 122 | SET > Connectors > USB DIAL > USB DIAL Auto TS | 00–02 | 00=OFF, 01=Low, 02=High | 2 (0–2) |
| `0111` | 123 | SET > Connectors > USB DIAL > USB DIAL [TRANSMIT] Switch | 00–01 | 00=Push to toggle, 01=Hold down to transmit | 0 (0–1) |
| `0112` | 126 | SET > Connectors > CI-V > CI-V Transceive | 00–01 | OFF/ON | 1 (0–1) |
| `0113` | 127 | SET > Connectors > CI-V > CI-V USB/LAN→REMOTE Transceive Address | 0000–0223 | 00h to DFh, sent as the decimal value in BCD (0223=DFh) | 0 (0–223) |
| `0114` | 128 | SET > Connectors > CI-V > CI-V Output (for ANT) | 00–01 | OFF/ON | 0 (0–1) |
| `0115` | 129 | SET > Connectors > CI-V > CI-V USB Port | 00–01 | 00=Link to [REMOTE], 01=Unlink from [REMOTE]; guide footnote \*5 (read only) | 1 (0–1) |
| `0116` | 131 | SET > Connectors > CI-V > CI-V USB Echo Back | 00–01 | OFF/ON | 0 (0–1) |
| `0117` | 132 | SET > Connectors > External Meter > External Meter Output (MAIN) | 00–07 | 00=Auto, 01=S (main), 02=Po, 03=SWR, 04=ALC, 05=COMP, 06=Vd, 07=Id | 0 (0–7) |
| `0118` | 133 | SET > Connectors > External Meter > External Meter Output (SUB) | 00–07 | as 0117, with 01=S (sub) | 0 (0–7) |
| `0119` | 134 | SET > Connectors > External Meter > External Meter Level (MAIN) | 0000–0255 | 0000=0% to 0255=100% | 128 (0–255) |
| `0120` | 135 | SET > Connectors > External Meter > External Meter Level (SUB) | 0000–0255 | 0000=0% to 0255=100% | 128 (0–255) |
| `0121` | 136 | SET > Connectors > Decode Baud Rate | 00–03 | 00=4800, 01=9600, 02=19200, 03=38400 bps | 1 (0–3) |
| `0122` | 137 | SET > Connectors > SEND Relay Type | 00–01 | 00=Reed, 01=MOS-FET | 1 (0–1) |
| `0123` | 138 | SET > Connectors > ACC BAND Voltage Output | 00–02 | 00=MAIN, 01=SUB, 02=TX | 2 (0–2) |
| `0124` | 139 | SET > Connectors > MIC Input DC Bias | 00–01 | OFF/ON | 1 (0–1) |
| `0125` | 140 | SET > Connectors > REF IN | 00–01 | 00=IN, 01=OFF | 1 (0–1) |

### `0126`–`0140`: Network

| Item | ID | Menu path | Data | Values | Firmware default (limits) |
|---|---|---|---|---|---|
| `0126` | 141 | SET > Network > DHCP (valid after restart) | 00–01 | OFF/ON | 1 (0–1) |
| `0127` | 142–145 | SET > Network > IP Address (valid after restart) | IP, 8 bytes | 0.0.0.1–255.255.255.254; used when DHCP is OFF | 192.168.0.10 (each 0–255) |
| `0128` | 142–145 (read) | SET > Network > DHCP (valid after restart): address assigned by the DHCP server | IP, 8 bytes | as 0127; with DHCP OFF the static address is returned; guide footnote \*5 (read only) | 192.168.0.10 (each 0–255) |
| `0129` | 146 | SET > Network > Subnet Mask (valid after restart) | 01–30 | prefix length: 01=128.0.0.0 to 30=255.255.255.252; used when DHCP is OFF | 24 (1–30) |
| `0130` | 147–150 | SET > Network > Default Gateway (valid after restart) | IP, 8 bytes, or FF | as 0127; FF=blank; used when DHCP is OFF | 0.0.0.0 (each 0–255) |
| `0131` | 151–154 | SET > Network > Primary DNS Server (valid after restart) | IP, 8 bytes, or FF | as 0130 | 0.0.0.0 (each 0–255) |
| `0132` | 155–158 | SET > Network > 2nd DNS Server (valid after restart) | IP, 8 bytes, or FF | as 0130 | 0.0.0.0 (each 0–255) |
| `0133` | 159 | SET > Network > Network Name | See p. 11 | text, up to 15 characters | text field (no scalar default) |
| `0134` | 160 | SET > Network > Network Control (valid after restart) | 00–01 | OFF/ON | 0 (0–1) |
| `0135` | 161 | SET > Network > Power OFF Setting (for Remote Control) | 00–01 | 00=Shutdown only, 01=Standby/Shutdown | 0 (0–1) |
| `0136` | 162 | SET > Network > Control Port (UDP) (valid after restart) | 000001–065535 | port 1–65535 | 50001 (1–65535) |
| `0137` | 163 | SET > Network > Serial Port (UDP) (valid after restart) | 000001–065535 | port 1–65535 | 50002 (1–65535) |
| `0138` | 164 | SET > Network > Audio Port (UDP) (valid after restart) | 000001–065535 | port 1–65535 | 50003 (1–65535) |
| `0139` | 165 | SET > Network > Internet Access Line (valid after restart) | 00–01 | 00=FTTH, 01=ADSL/CATV | 0 (0–1) |
| `0140` | 172 | SET > Network > Network Radio Name | See p. 11 | text, up to 16 characters | text field (no scalar default) |

### `0141`–`0157`: Display

| Item | ID | Menu path | Data | Values | Firmware default (limits) |
|---|---|---|---|---|---|
| `0141` | 173 | SET > Display > LCD Backlight | 0000–0255 | 0000=0% to 0255=100% | 128 (0–255) |
| `0142` | 174 | SET > Display > LED Bright | 0000–0255 | 0000=0% to 0255=100% | 204 (0–255) |
| `0143` | 175 | SET > Display > Display Type | 00–01 | 00=A, 01=B | 0 (0–1) |
| `0144` | 176 | SET > Display > Display Font | 00–01 | 00=Basic, 01=Round | 0 (0–1) |
| `0145` | 177 | SET > Display > Meter Response (Standard, Edgewise) | 00–02 | 00=Slow, 01=Mid, 02=Fast | 1 (0–2) |
| `0146` | 178 | SET > Display > Meter Type (Normal Screen) | 00–02 | 00=Standard, 01=Edgewise, 02=Bar | 0 (0–2) |
| `0147` | 179 | SET > Display > Meter Type (Expand Screen) | 00–01 | 00=Edgewise, 01=Bar | 1 (0–1) |
| `0148` | 180 | SET > Display > Meter Peak Hold (Bar) | 00–01 | OFF/ON | 1 (0–1) |
| `0149` | 181 | SET > Display > Memory Name | 00–01 | OFF/ON | 1 (0–1) |
| `0150` | 182 | SET > Display > APF-Width Popup (APF OFF→ON) | 00–01 | OFF/ON | 1 (0–1) |
| `0151` | 183 | SET > Display > Screen Saver | 00–03 | 00=OFF, 01=15 min, 02=30 min, 03=60 min | 3 (0–3) |
| `0152` | 184 | SET > Display > External Display | 00–01 | OFF/ON | 0 (0–1) |
| `0153` | 185 | SET > Display > External Display Resolution | 00–01 | 00=800×480, 01=800×600 | 0 (0–1) |
| `0154` | 186 | SET > Display > Opening Message | 00–01 | OFF/ON | 1 (0–1) |
| `0155` | 187 | SET > Display > My Call | See p. 11 | text, up to 10 characters | text field (no scalar default) |
| `0156` | 188 | SET > Display > Power ON Check | 00–01 | OFF/ON | 1 (0–1) |
| `0157` | 189 | SET > Display > Display Language | 00–01 | 00=English, 01=Japanese | 0 (0–1) |

### `0158`–`0165`: Time Set

| Item | ID | Menu path | Data | Values | Firmware default (limits) |
|---|---|---|---|---|---|
| `0158` | 190–192 | SET > Time Set > Date/Time > Date | 20000101–20991231 | yyyymmdd: 2000/01/01 to 2099/12/31 | date fields (no scalar limits) |
| `0159` | 193, 194 | SET > Time Set > Date/Time > Time | 0000–2359 | hhmm: 00:00 to 23:59 | time fields (no scalar limits) |
| `0160` | 195 | SET > Time Set > Date/Time > NTP Function | 00–01 | OFF/ON | 1 (0–1) |
| `0161` | 196 | SET > Time Set > Date/Time > NTP Server Address | See p. 11 | text | text field (no scalar default) |
| `0162` | 197 | SET > Time Set > UTC Offset | See p. 13 | offset and sign | 0 (−168 to +168, signed; ±14:00 in 5-minute steps, **inferred**) |
| `0163` | 198 | SET > Time Set > CLOCK2 Function | 00–01 | OFF/ON | 1 (0–1) |
| `0164` | 199 | SET > Time Set > CLOCK2 UTC Offset | See p. 13 | offset and sign | 0 (−168 to +168, signed; ±14:00 in 5-minute steps, **inferred**) |
| `0165` | 200 | SET > Time Set > CLOCK2 Name | See p. 11 | text, up to 3 characters | text field (no scalar default) |

### `0166`–`0217`: SCOPE

| Item | ID | Menu path | Data | Values | Firmware default (limits) |
|---|---|---|---|---|---|
| `0166` | 201 | SCOPE > Scope during Tx (CENTER TYPE) | 00–01 | OFF/ON | 1 (0–1) |
| `0167` | 202 | SCOPE > Max Hold | 00–02 | 00=OFF, 01=10 s Hold, 02=ON | 1 (0–2) |
| `0168` | 203 | SCOPE > CENTER Type Display | 00–02 | 00=Filter center, 01=Carrier point center, 02=Carrier point center (Abs. Freq.) | 0 (0–2) |
| `0169` | 204 | SCOPE > Marker Position (Fix Type/SCROLL Type) | 00–01 | 00=Filter center, 01=Carrier point | 1 (0–1) |
| `0170` | 205 | SCOPE > Averaging | 00–03 | 00=OFF, 01=2, 02=3, 03=4 | 0 (0–3) |
| `0171` | 206 | SCOPE > Waveform Type | 00–01 | 00=Fill, 01=Fill+Line | 0 (0–1) |
| `0172` | 207–209 | SCOPE > Waveform Color (Current) | See p. 12 | RGB colour | R, G, B = 217, 241, 247 (each 0–255) |
| `0173` | 210–212 | SCOPE > Waveform Color (Line) | See p. 12 | RGB colour | R, G, B = 70, 30, 0 (each 0–255) |
| `0174` | 213–215 | SCOPE > Waveform Color (Max Hold) | See p. 12 | RGB colour | R, G, B = 58, 110, 147 (each 0–255) |
| `0175` | 216 | SCOPE > Waterfall Display | 00–01 | OFF/ON | 1 (0–1) |
| `0176` | 217 | SCOPE > Waterfall Speed | 00–02 | 00=Slow, 01=Mid, 02=Fast | 1 (0–2) |
| `0177` | 218 | SCOPE > Waterfall Size (Expand Screen) | 00–02 | 00=Small, 01=Mid, 02=Large | 1 (0–2) |
| `0178` | 219 | SCOPE > Waterfall Peak Color Level | 00–09 | 00=Grid 1 to 09=Grid 10 | 9 (0–9) |
| `0179` | 220 | SCOPE > Waterfall Marker Auto-hide | 00–01 | OFF/ON | 1 (0–1) |
| `0180` | 221 | SCOPE > Dual Scope Type | 00–01 | 00=Over/Under, 01=Side by Side | 0 (0–1) |
| `0181` | 222 | SCOPE > Dual Scope Auto Select | 00–01 | OFF/ON | 1 (0–1) |
| `0182` | 223 | SCOPE > Fixed Edges > 0.03–1.60 No.1 | values not given here | see the guide, pp. 7, 12 | values not given here |
| `0183` | 225 | SCOPE > Fixed Edges > 0.03–1.60 No.2 | values not given here | see the guide, pp. 7, 12 | values not given here |
| `0184` | 227 | SCOPE > Fixed Edges > 0.03–1.60 No.3 | values not given here | see the guide, pp. 7, 12 | values not given here |
| `0185` | 231 | SCOPE > Fixed Edges > 1.60–2.00 No.1 | values not given here | see the guide, pp. 7, 12 | values not given here |
| `0186` | 233 | SCOPE > Fixed Edges > 1.60–2.00 No.2 | values not given here | see the guide, pp. 7, 12 | values not given here |
| `0187` | 235 | SCOPE > Fixed Edges > 1.60–2.00 No.3 | values not given here | see the guide, pp. 7, 12 | values not given here |
| `0188` | 239 | SCOPE > Fixed Edges > 2.00–6.00 No.1 | values not given here | see the guide, pp. 7, 12 | values not given here |
| `0189` | 241 | SCOPE > Fixed Edges > 2.00–6.00 No.2 | values not given here | see the guide, pp. 7, 12 | values not given here |
| `0190` | 243 | SCOPE > Fixed Edges > 2.00–6.00 No.3 | values not given here | see the guide, pp. 7, 12 | values not given here |
| `0191` | 247 | SCOPE > Fixed Edges > 6.00–8.00 No.1 | values not given here | see the guide, pp. 7, 12 | values not given here |
| `0192` | 249 | SCOPE > Fixed Edges > 6.00–8.00 No.2 | values not given here | see the guide, pp. 7, 12 | values not given here |
| `0193` | 251 | SCOPE > Fixed Edges > 6.00–8.00 No.3 | values not given here | see the guide, pp. 7, 12 | values not given here |
| `0194` | 255 | SCOPE > Fixed Edges > 8.00–11.00 No.1 | values not given here | see the guide, pp. 7, 12 | values not given here |
| `0195` | 257 | SCOPE > Fixed Edges > 8.00–11.00 No.2 | values not given here | see the guide, pp. 7, 12 | values not given here |
| `0196` | 259 | SCOPE > Fixed Edges > 8.00–11.00 No.3 | values not given here | see the guide, pp. 7, 12 | values not given here |
| `0197` | 263 | SCOPE > Fixed Edges > 11.00–15.00 No.1 | values not given here | see the guide, pp. 7, 12 | values not given here |
| `0198` | 265 | SCOPE > Fixed Edges > 11.00–15.00 No.2 | values not given here | see the guide, pp. 7, 12 | values not given here |
| `0199` | 267 | SCOPE > Fixed Edges > 11.00–15.00 No.3 | values not given here | see the guide, pp. 7, 12 | values not given here |
| `0200` | 271 | SCOPE > Fixed Edges > 15.00–20.00 No.1 | values not given here | see the guide, pp. 7, 12 | values not given here |
| `0201` | 273 | SCOPE > Fixed Edges > 15.00–20.00 No.2 | values not given here | see the guide, pp. 7, 12 | values not given here |
| `0202` | 275 | SCOPE > Fixed Edges > 15.00–20.00 No.3 | values not given here | see the guide, pp. 7, 12 | values not given here |
| `0203` | 279 | SCOPE > Fixed Edges > 20.00–22.00 No.1 | values not given here | see the guide, pp. 7, 12 | values not given here |
| `0204` | 281 | SCOPE > Fixed Edges > 20.00–22.00 No.2 | values not given here | see the guide, pp. 7, 12 | values not given here |
| `0205` | 283 | SCOPE > Fixed Edges > 20.00–22.00 No.3 | values not given here | see the guide, pp. 7, 12 | values not given here |
| `0206` | 287 | SCOPE > Fixed Edges > 22.00–26.00 No.1 | values not given here | see the guide, pp. 7, 12 | values not given here |
| `0207` | 289 | SCOPE > Fixed Edges > 22.00–26.00 No.2 | values not given here | see the guide, pp. 7, 12 | values not given here |
| `0208` | 291 | SCOPE > Fixed Edges > 22.00–26.00 No.3 | values not given here | see the guide, pp. 7, 12 | values not given here |
| `0209` | 295 | SCOPE > Fixed Edges > 26.00–30.00 No.1 | values not given here | see the guide, pp. 7, 12 | values not given here |
| `0210` | 297 | SCOPE > Fixed Edges > 26.00–30.00 No.2 | values not given here | see the guide, pp. 7, 12 | values not given here |
| `0211` | 299 | SCOPE > Fixed Edges > 26.00–30.00 No.3 | values not given here | see the guide, pp. 7, 12 | values not given here |
| `0212` | 303 | SCOPE > Fixed Edges > 30.00–45.00 No.1 | values not given here | see the guide, pp. 7, 12 | values not given here |
| `0213` | 305 | SCOPE > Fixed Edges > 30.00–45.00 No.2 | values not given here | see the guide, pp. 7, 12 | values not given here |
| `0214` | 307 | SCOPE > Fixed Edges > 30.00–45.00 No.3 | values not given here | see the guide, pp. 7, 12 | values not given here |
| `0215` | 311 | SCOPE > Fixed Edges > 45.00–60.00 No.1 | values not given here | see the guide, pp. 7, 12 | values not given here |
| `0216` | 313 | SCOPE > Fixed Edges > 45.00–60.00 No.2 | values not given here | see the guide, pp. 7, 12 | values not given here |
| `0217` | 315 | SCOPE > Fixed Edges > 45.00–60.00 No.3 | values not given here | see the guide, pp. 7, 12 | values not given here |

### `0218`–`0232`: AUDIO SCOPE SET, KEYER and CW-KEY SET

| Item | ID | Menu path | Data | Values | Firmware default (limits) |
|---|---|---|---|---|---|
| `0218` | 319 | AUDIO SCOPE SET > FFT Scope Waveform Type | 00–01 | 00=Line, 01=Fill | 1 (0–1) |
| `0219` | 320–322 | AUDIO SCOPE SET > FFT Scope Waveform Color | See p. 12 | RGB colour | R, G, B = 51, 153, 255 (each 0–255) |
| `0220` | 323 | AUDIO SCOPE SET > FFT Scope Waterfall Display | 00–01 | OFF/ON | 1 (0–1) |
| `0221` | 324–326 | AUDIO SCOPE SET > Oscilloscope Waveform Color | See p. 12 | RGB colour | R, G, B = 0, 255, 0 (each 0–255) |
| `0222` | 330 | KEYER 001 > Number Style | 00–04 | 00=Normal, 01=190→ANO, 02=190→ANT, 03=90→NO, 04=90→NT | 0 (0–4) |
| `0223` | 331 | KEYER 001 > Count Up Trigger | 01–08 | 01=M1 to 08=M8 | 2 (1–8) |
| `0224` | 332 | KEYER 001 > Present Number | 0001–9999 | serial number 1 to 9999 | 1 (1–9999) |
| `0225` | 333 | CW-KEY SET > Side Tone Level | 0000–0255 | 0000=0% to 0255=100% | 128 (0–255) |
| `0226` | 334 | CW-KEY SET > Side Tone Level Limit | 00–01 | OFF/ON | 1 (0–1) |
| `0227` | 335 | CW-KEY SET > Keyer Repeat time | 01–60 | 01=1 s to 60=60 s | 2 (1–60) |
| `0228` | 336 | CW-KEY SET > Dot/Dash Ratio | 28–45 | 28=1:1:2.8 to 45=1:1:4.5, 0.1 steps | 30 (28–45) |
| `0229` | 337 | CW-KEY SET > Rise Time | 00–03 | 00=2 ms, 01=4 ms, 02=6 ms, 03=8 ms | 1 (0–3) |
| `0230` | 338 | CW-KEY SET > Paddle Polarity | 00–01 | 00=Normal, 01=Reverse | 0 (0–1) |
| `0231` | 339 | CW-KEY SET > Key Type | 00–02 | 00=Straight, 01=Bug, 02=Paddle | 2 (0–2) |
| `0232` | 340 | CW-KEY SET > MIC Up/Down Keyer | 00–01 | OFF/ON | 0 (0–1) |

### `0233`–`0260`: RTTY and PSK decode

| Item | ID | Menu path | Data | Values | Firmware default (limits) |
|---|---|---|---|---|---|
| `0233` | 341 | RTTY DECODE SET > FFT Scope Averaging | 00–03 | 00=OFF, 01=2, 02=3, 03=4 | 0 (0–3) |
| `0234` | 342–344 | RTTY DECODE SET > FFT Scope Waveform Color | See p. 12 | RGB colour | R, G, B = 51, 153, 255 (each 0–255) |
| `0235` | 345 | RTTY DECODE SET > Decode USOS | 00–01 | OFF/ON | 1 (0–1) |
| `0236` | 346 | RTTY DECODE SET > Decode New Line Code | 00–01 | 00=CR, LF, CR+LF; 01=CR+LF | 0 (0–1) |
| `0237` | 347 | RTTY DECODE SET > Diddle | 00–02 | 00=OFF, 01=BLANK, 02=LTRS | 1 (0–2) |
| `0238` | 348 | RTTY DECODE SET > TX USOS | 00–01 | OFF/ON | 1 (0–1) |
| `0239` | 349 | RTTY DECODE SET > Auto CR+LF by TX | 00–01 | OFF/ON | 1 (0–1) |
| `0240` | 350 | RTTY DECODE SET > Time Stamp | 00–01 | OFF/ON | 1 (0–1) |
| `0241` | 351 | RTTY DECODE SET > Time Stamp (Time) | 00–01 | 00=Local, 01=the "CLOCK2 UTC Offset" setting | 0 (0–1) |
| `0242` | 352 | RTTY DECODE SET > Time Stamp (Frequency) | 00–01 | OFF/ON | 1 (0–1) |
| `0243` | 353–355 | RTTY DECODE SET > Font Color (Receive) | See p. 12 | RGB colour | R, G, B = 128, 255, 128 (each 0–255) |
| `0244` | 356–358 | RTTY DECODE SET > Font Color (Transmit) | See p. 12 | RGB colour | R, G, B = 255, 106, 106 (each 0–255) |
| `0245` | 359–361 | RTTY DECODE SET > Font Color (Time Stamp) | See p. 12 | RGB colour | R, G, B = 0, 155, 189 (each 0–255) |
| `0246` | 362–364 | RTTY DECODE SET > Font Color (TX Buffer) | See p. 12 | RGB colour | R, G, B = 255, 255, 255 (each 0–255) |
| `0247` | 365 | RTTY DECODE LOG > Decode Log | 00–01 | OFF/ON | 0 (0–1) |
| `0248` | 366 | RTTY DECODE LOG > Log Set > File Type | 00–01 | 00=Text, 01=HTML | 0 (0–1) |
| `0249` | 367 | PSK DECODE SET > FFT Scope Averaging | 00–03 | 00=OFF, 01=2, 02=3, 03=4 | 0 (0–3) |
| `0250` | 368–370 | PSK DECODE SET > FFT Scope Waveform Color | See p. 12 | RGB colour | R, G, B = 51, 153, 255 (each 0–255) |
| `0251` | 371 | PSK DECODE SET > AFC Range | 00–01 | 00=±8 Hz, 01=±15 Hz | 1 (0–1) |
| `0252` | 372 | PSK DECODE SET > Time Stamp | 00–01 | OFF/ON | 1 (0–1) |
| `0253` | 373 | PSK DECODE SET > Time Stamp (Time) | 00–01 | 00=Local, 01=the "CLOCK2 UTC Offset" setting | 0 (0–1) |
| `0254` | 374 | PSK DECODE SET > Time Stamp (Frequency) | 00–01 | OFF/ON | 1 (0–1) |
| `0255` | 375–377 | PSK DECODE SET > Font Color (Receive) | See p. 12 | RGB colour | R, G, B = 128, 255, 128 (each 0–255) |
| `0256` | 378–380 | PSK DECODE SET > Font Color (Transmit) | See p. 12 | RGB colour | R, G, B = 255, 106, 106 (each 0–255) |
| `0257` | 381–383 | PSK DECODE SET > Font Color (Time Stamp) | See p. 12 | RGB colour | R, G, B = 0, 155, 189 (each 0–255) |
| `0258` | 384–386 | PSK DECODE SET > Font Color (TX Buffer) | See p. 12 | RGB colour | R, G, B = 255, 255, 255 (each 0–255) |
| `0259` | 387 | PSK DECODE LOG > Decode Log | 00–01 | OFF/ON | 0 (0–1) |
| `0260` | 388 | PSK DECODE LOG > Log Set > File Type | 00–01 | 00=Text, 01=HTML | 0 (0–1) |

### `0261`–`0274`: SCAN, VOICE TX and the recorders

| Item | ID | Menu path | Data | Values | Firmware default (limits) |
|---|---|---|---|---|---|
| `0261` | 398 | SCAN SET > SCAN Speed | 00–01 | 00=Slow, 01=Fast | 1 (0–1) |
| `0262` | 399 | SCAN SET > SCAN Resume | 00–01 | OFF/ON | 1 (0–1) |
| `0263` | 327 | VOICE TX > TX LEVEL | 0000–0255 | 0000=0% to 0255=100% | 128 (0–255) |
| `0264` | 328 | VOICE TX SET > Auto Monitor | 00–01 | OFF/ON | 1 (0–1) |
| `0265` | 329 | VOICE TX SET > Repeat Time | 01–15 | 01=1 s to 15=15 s | 5 (1–15) |
| `0266` | 389 | Recorder Set > REC Mode | 00–01 | 00=TX&RX, 01=RX Only | 0 (0–1) |
| `0267` | 390 | Recorder Set > TX REC Audio | 00–01 | 00=Direct, 01=Monitor | 0 (0–1) |
| `0268` | 391 | Recorder Set > RX REC Condition | 00–01 | 00=Always, 01=Squelch Auto | 1 (0–1) |
| `0269` | 392 | Recorder Set > File Split | 00–01 | OFF/ON | 1 (0–1) |
| `0270` | 393 | Recorder Set > PTT Auto REC | 00–01 | OFF/ON | 0 (0–1) |
| `0271` | 394 | Recorder Set > PRE-REC for PTT Auto REC | 00–03 | 00=OFF, 01=5 s, 02=10 s, 03=15 s | 2 (0–3) |
| `0272` | 395 | Player Set > Skip Time | 00–03 | 00=3 s, 01=5 s, 02=10 s, 03=30 s | 2 (0–3) |
| `0273` | 396 | Instant Replay Set > REC Time | 05–30 | 05=5 s to 30=30 s | 15 (5–30) |
| `0274` | 397 | Instant Replay Set > Play Time | 03–10 | 03=3 s to 10=10 s | 5 (3–10) |

### `0275`–`0295`: Antenna, TEMP-M, NB, VOX and APF

| Item | ID | Menu path | Data | Values | Firmware default (limits) |
|---|---|---|---|---|---|
| `0275` | 418 | TYPE SET > RX-ANT Connectors | 00–01 | 00=Connect a receive antenna, 01=Connect an external device | 0 (0–1) |
| `0276` | 419 | ANTENNA MEMORY (0.03–1.60 MHz) | See p. 13 | antenna and RX-ANT pair | 0 (no limits stored) |
| `0277` | 420 | ANTENNA MEMORY (1.60–2.00 MHz) | See p. 13 | antenna and RX-ANT pair | 0 (no limits stored) |
| `0278` | 421 | ANTENNA MEMORY (2.00–6.00 MHz) | See p. 13 | antenna and RX-ANT pair | 0 (no limits stored) |
| `0279` | 422 | ANTENNA MEMORY (6.00–8.00 MHz) | See p. 13 | antenna and RX-ANT pair | 0 (no limits stored) |
| `0280` | 423 | ANTENNA MEMORY (8.00–11.00 MHz) | See p. 13 | antenna and RX-ANT pair | 0 (no limits stored) |
| `0281` | 424 | ANTENNA MEMORY (11.00–15.00 MHz) | See p. 13 | antenna and RX-ANT pair | 0 (no limits stored) |
| `0282` | 425 | ANTENNA MEMORY (15.00–20.00 MHz) | See p. 13 | antenna and RX-ANT pair | 0 (no limits stored) |
| `0283` | 426 | ANTENNA MEMORY (20.00–22.00 MHz) | See p. 13 | antenna and RX-ANT pair | 0 (no limits stored) |
| `0284` | 427 | ANTENNA MEMORY (22.00–26.00 MHz) | See p. 13 | antenna and RX-ANT pair | 0 (no limits stored) |
| `0285` | 428 | ANTENNA MEMORY (26.00–30.00 MHz) | See p. 13 | antenna and RX-ANT pair | 0 (no limits stored) |
| `0286` | 429 | ANTENNA MEMORY (30.00–45.00 MHz) | See p. 13 | antenna and RX-ANT pair | 0 (no limits stored) |
| `0287` | 430 | ANTENNA MEMORY (45.00–60.00 MHz) | See p. 13 | antenna and RX-ANT pair | 0 (no limits stored) |
| `0288` | 431 | Temporary memory (TEMP-M) function | 00–01 | OFF/ON | 0 (0–1) |
| `0289` | 432 | Antenna selection mode ([ANT] SW) | 00–02 | 00=OFF, 01=Manual, 02=Auto | 2 (0–2) |
| `0290` | — | NB depth | 00–09 | 00=1 to 09=10 | own code (kind 1); default 7, shown as 8 |
| `0291` | — | NB width | 0000–0255 | 0000=1 to 0255=100 | own code (kind 1); default 128 |
| `0292` | — | VOX delay | 00–20 | 00=0.0 s to 20=2.0 s, 0.1 s steps | own code (kind 1) |
| `0293` | — | VOX voice delay | 00–03 | 00=OFF, 01=Short, 02=Mid, 03=Long | own code (kind 1) |
| `0294` | — | APF > TYPE | 00–01 | 00=SHARP, 01=SOFT | own code (kind 1) |
| `0295` | — | APF > AF LEVEL | 00–06 | 00=0 dB to 06=6 dB | own code (kind 1) |

### `0296`–`0310`: Items appended after the first releases

| Item | ID | Menu path | Data | Values | Firmware default (limits) |
|---|---|---|---|---|---|
| `0296` | 26, 27 | SET > Tone Control/TBW > TX > SSB-D TX passband width | See p. 12 | TBW lower/higher edge pair | lower 2, higher 1 (each 0–3) |
| `0297` | 109 | SET > Connectors > USB SEND/Keying > Inhibit Timer at USB connection | 00–01 | OFF/ON | 1 (0–1) |
| `0298` | 229 | SCOPE > Fixed Edges > 0.03–1.60 No.4 | values not given here | see the guide, pp. 8, 12 | values not given here |
| `0299` | 237 | SCOPE > Fixed Edges > 1.60–2.00 No.4 | values not given here | see the guide, pp. 8, 12 | values not given here |
| `0300` | 245 | SCOPE > Fixed Edges > 2.00–6.00 No.4 | values not given here | see the guide, pp. 8, 12 | values not given here |
| `0301` | 253 | SCOPE > Fixed Edges > 6.00–8.00 No.4 | values not given here | see the guide, pp. 8, 12 | values not given here |
| `0302` | 261 | SCOPE > Fixed Edges > 8.00–11.00 No.4 | values not given here | see the guide, pp. 8, 12 | values not given here |
| `0303` | 269 | SCOPE > Fixed Edges > 11.00–15.00 No.4 | values not given here | see the guide, pp. 8, 12 | values not given here |
| `0304` | 277 | SCOPE > Fixed Edges > 15.00–20.00 No.4 | values not given here | see the guide, pp. 8, 12 | values not given here |
| `0305` | 285 | SCOPE > Fixed Edges > 20.00–22.00 No.4 | values not given here | see the guide, pp. 8, 12 | values not given here |
| `0306` | 293 | SCOPE > Fixed Edges > 22.00–26.00 No.4 | values not given here | see the guide, pp. 8, 12 | values not given here |
| `0307` | 301 | SCOPE > Fixed Edges > 26.00–30.00 No.4 | values not given here | see the guide, pp. 8, 12 | values not given here |
| `0308` | 309 | SCOPE > Fixed Edges > 30.00–45.00 No.4 | values not given here | see the guide, pp. 8, 12 | values not given here |
| `0309` | 317 | SCOPE > Fixed Edges > 45.00–60.00 No.4 | values not given here | see the guide, pp. 8, 12 | values not given here |
| `0310` | 51 | IC-PW2 Dual Connection Mode | 00–01 | OFF/ON | 0 (0–1) |
`0296` and `0297` arrived in 1.10, whose release notes list both (SSB-D TBW, USB inhibit timer);
the fourth fixed edge of each range (`0298`-`0309`) matches 1.30's "fourth fixed edge", and 1.30
accepts 309 items; `0310` is the one item 1.44 added over 1.30
([firmware.md](firmware.md#what-each-release-changed),
[civ-commands.md](civ-commands.md#the-1a-05-set-menu)). Releases between 1.10 and 1.30 have not
been scanned for the item table, so the release that first carried `0298`-`0309` is narrowed
only to 1.30 or earlier.

Footnotes the guide attaches to `1A 05` items: \*5 read only (`0115`, `0128`).

## Data formats referenced by "See p. N"

Digits below are BCD nibbles; a pair in brackets is one byte, high nibble first.

| Format | Items | Guide | Layout |
|---|---|---|---|
| Text | `0133`, `0140`, `0155`, `0161`, `0165` | p. 11 | ASCII, one byte per character, **not BCD**. Each item has its own character set: Network Name (15 characters) `A`-`Z`, `0`-`9`, `-` `_`; Network Radio Name (16) the full set below except `\`; My Call (10) `A`-`Z`, `0`-`9`, space, `/` `@` `-` `.`; NTP Server Address `A`-`Z`, `a`-`z`, `0`-`9`, `-` `.` (no length given); CLOCK2 Name (3) the full set. The full set is `A`-`Z`, `a`-`z`, `0`-`9`, space and ``! " # $ % & ' ( ) * + , - . / : ; < = > ? @ [ \ ] ^ _ ` { \| } ~`` |
| RX HPF/LPF | `0001`, `0004`, `0007`, `0010`-`0012` | p. 12 | two bytes: [HPF] `00`=Through, `01`-`20`=100-2000 Hz (100 Hz steps); [LPF] `05`-`24`=500-2400 Hz, `25`=Through. The HPF must be below the LPF |
| SSB TX passband | `0015`-`0017`, `0296` | p. 12 | one byte, two nibbles. As printed, the **high** nibble is the higher edge (`0`=2500, `1`=2700, `2`=2800, `3`=2900 Hz) and the **low** nibble the lower edge (`0`=100, `1`=200, `2`=300, `3`=500 Hz). The firmware keeps the pair as two descriptors, lower edge first |
| Offset frequency | `0035`, `0036`, `0040` | p. 12 | low digits first: [1 kHz, 100 Hz=0] [100 kHz, 10 kHz] [10 MHz, 1 MHz] [direction: `00`=+, `01`=−]. The 10 MHz digit is used only by the transverter offset (`0040`) and is 0 for the split offsets; the direction byte is not sent for the transverter offset. So the split offsets run 0 to ±9.999 MHz and the transverter offset 0 to 99.999 MHz, both in 1 kHz steps |
| Colour | `0172`-`0174`, `0219`, `0221`, `0234`, `0243`-`0246`, `0250`, `0255`-`0258` | p. 12 | six bytes: R, G, B, each `0000`-`0255` |
| UTC offset | `0162`, `0164` | p. 13 | three bytes: offset `0000`-`1400` (hhmm, two bytes), then `00`=+ or `01`=− |
| Antenna memory | `0276`-`0287` | p. 13 | two bytes: [`00`=ANT1, `01`=ANT2] [`00`=RX-ANT or RX-I/O OFF, `01`=ON]; the guide prints `00` for both states of the second byte (below) |
| Fixed scope edges | `0182`-`0217`, `0298`-`0309` | p. 12 | not given here; see the guide |

## Settings in the firmware that CI-V does not reach

Of the 434 descriptors, 303 are the first (or only) field of a `1A 05` item and 103 are the
further fields of a multi-field item: the LPF half of each filter pair, the higher edge of each
TBW pair, the G and B of each colour, the last three octets of each IP address, the parts of
the date and time, and the second field of each fixed scope edge. The remaining **28** are
settings with no `1A 05` item at all. Labels, defaults and limits are from the descriptors
(**confirmed (static)**); meanings beyond the label are as marked.

| ID | Label | Default (limits) | Notes |
|---|---|---|---|
| 124 | CI-V Baud Rate | 3 (0–3) | [REMOTE] baud: 0 = 4800, 1 = 9600, 2 = 19200, 3 = Auto ([firmware-implementation.md](firmware-implementation.md#9-ci-v-notes-adding-to-civmd)) |
| 125 | CI-V Address | 152 (2–223) | 152 = `98h`, the default address |
| 130 | CI-V USB Baud Rate | 6 (0–6) | 4800 to 115200, 6 = Auto |
| 166, 167 | *unlabelled* | text fields | User1's ID and password, at `S+0x12b` and `+0x13b`, 16 bytes each (**confirmed (emulator)**; [firmware-implementation.md](firmware-implementation.md#6-lan)) |
| 168 | Network User1 Administrator | 0 (0–1) | |
| 169, 170 | *unlabelled* | text fields | User2's ID and password (**confirmed (emulator)**) |
| 171 | Network User2 Administrator | 0 (0–1) | |
| 400-403 | HF SSB (600Hz - ), HF SSB-D (600Hz - ), HF CW ( - 500Hz), HF CW (600Hz - ) | 0 (0–1) each | a per-mode, per-filter-width switch on HF; what it switches is **unknown** |
| 404-407 | 50M SSB (600Hz - ), 50M SSB-D (600Hz - ), 50M CW ( - 500Hz), 50M CW (600Hz - ) | 1, 0, 0, 0 (0–1 each) | the same on 50 MHz; **unknown** |
| 408 | Sleep Timer | no scalar limits | the timer functions (Advanced Manual, edition 6a, pp. 82-83) |
| 409 | Timer Status | 0 (0–1) | |
| 410, 411 | Reservation Timer, *unlabelled* | no scalar limits | the reservation time; 411 is probably its second field (**inferred**) |
| 412, 413 | Power OFF Timer, *unlabelled* | no scalar limits | likewise |
| 414, 415 | Reservation Channel (MAIN), (SUB) | no scalar limits | |
| 416 | Day of the Week | no scalar limits | |
| 417 | Repeat Setting | 0 (0–1) | |
| 433 | Save Form | 0 (0–3) | the Save Setting file format (current or an older form), from 1.10 ([eeprom.md](eeprom.md)) |

That the three CI-V port settings (124, 125, 130) are missing is no accident of numbering: a
controller that changed them would cut its own link. That is the likely reason
(**inferred**); the guide says these settings are made in Set mode.

## Disagreements and open points

- **Signed fields.** The split offsets (IDs 45, 46) and UTC offsets (197, 199) hold signed
  16-bit values. Read as unsigned they show a lower limit above the upper (55537 to 9999,
  65368 to 168); read as signed they are −9999 to +9999 and −168 to +168, which fits the guide's
  ±9.999 MHz and ±14:00. The units (1 kHz, 5 minutes) are **inferred** from that fit; the
  conversion between them and the guide's BCD formats has not been traced.
- **Text and pointer fields.** For the text items and the date and time fields the descriptor's
  "default" is a pointer or zero, not a value; the table says "text field" or "no scalar limits"
  instead of printing it.
- **Keyboard repeat delay** (`0105`): the guide sends milliseconds (`0010`-`0100`, ×10 ms), the
  descriptor stores 0-18. That the store is an index in 50 ms steps from 100 ms is **inferred**
  from the two ranges.
- **`0115` and `0128` read only.** The guide marks both with footnote \*5. For `0128` that is
  natural (it reports the address in use). `0115` is the CI-V USB Port link switch, which the
  panel can change; perhaps a set is refused because changing it over USB would cut the link
  that sent it (**inferred**); not tried.
- **Antenna memory, second byte** (p. 13): printed as `00` for both RX-ANT OFF and ON. `01` for
  ON is **inferred**; the descriptors (IDs 419-430) store no limits to settle it.
- **`0039`** reads "00=Auto, 01=ON" in the guide, where OFF might be expected for `00`; it is
  given as printed.
- **`0125`** (REF IN) reads "00=IN, 01=OFF" in the guide; given as printed, with the firmware
  default 1.
- **Kind-1 items** (`0290`-`0295`) have no descriptor, so their defaults are not in the 434;
  NB depth and width are from the receive-chain study in
  [firmware-implementation.md](firmware-implementation.md#3-receive-chain-control-dual-receiver).
  The other four defaults are **unknown** here.
- **Release history.** Only 1.30, 1.44 and 1.45 have had their item tables read; the
  descriptor IDs are those of 1.45, and the IC-9700's tables show identifiers moving between
  releases, so do not carry these IDs to another version.
- **Not sent to a radio.** Nothing on this page was tried on hardware or in the emulator.

## Evidence

| Claim | Source | Confidence |
|---|---|---|
| `0001`-`0025` | Icom, *IC-7610 CI-V Reference Guide*, A7380-7EX-4 (September 2025), p. 4 | confirmed |
| `0026`-`0091` | A7380-7EX-4, p. 5 | confirmed |
| `0092`-`0136` | A7380-7EX-4, p. 6 | confirmed |
| `0137`-`0228` | A7380-7EX-4, p. 7 | confirmed |
| `0229`-`0310` | A7380-7EX-4, p. 8 | confirmed |
| Footnote \*5 | A7380-7EX-4, p. 9 | confirmed |
| Character codes and text lengths | A7380-7EX-4, p. 11 | confirmed |
| HPF/LPF, TX passband, offsets, colour | A7380-7EX-4, p. 12 | confirmed |
| UTC offset, antenna memory | A7380-7EX-4, p. 13 | confirmed |
| Default address `98h` | A7380-7EX-4, p. 2; descriptor 125 | confirmed |
| Item → descriptor mapping, wire kinds, owner 1 for `0290`-`0295` | the `1A 05` item table at `0x201159dc`, read with `tools/civ_tables.py` from the stock Main 1.45 image (this page, 25 Dec 2026) and joined to the descriptors | confirmed (static) |
| Descriptor labels, defaults and limits | an independent static analysis of Main 1.45, 25 Dec 2026 (descriptor table at `0x2011e248`, stride 40); it agrees with [firmware-implementation.md](firmware-implementation.md#8-settings-eeprom-sd-and-update) on the count (434) and on the 15 descriptors outside the saved RAM ranges | confirmed (static) |
| Refusals and the store-then-apply contract | [firmware-implementation.md](firmware-implementation.md#9-ci-v-notes-adding-to-civmd) (setter `0x20012d84`, lookup `0x20011c08`) | confirmed (static) |
| NB depth and width defaults | [firmware-implementation.md](firmware-implementation.md#3-receive-chain-control-dual-receiver) | confirmed (static) |
| `0296`/`0297` from 1.10; fourth fixed edge in 1.30; `0310` in 1.44 | [firmware.md](firmware.md#what-each-release-changed) (*Firmware Update Information*); [civ-commands.md](civ-commands.md#the-1a-05-set-menu) (item counts) | confirmed; confirmed (static) |
| Timers, Save Form | Icom, *IC-7610 Advanced Manual*, edition 6a, "Setting the Sleep Timer" and the timer settings, pp. 82-83; *Firmware Update Information*, V1.10 sheet, via [eeprom.md](eeprom.md) | confirmed |
| Signed units, keyboard-delay index, transverter offset in Hz | fit of the descriptor values to the guide's formats | inferred |
| Item numbers kept across releases | the IC-9700's two guide editions ([../ic9700/civ-set-items.md](../ic9700/civ-set-items.md)) | inferred |
