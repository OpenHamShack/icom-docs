# IC-9700 CI-V `1A 05`: every SET-menu item

`1A 05` reads and writes the IC-9700's menu settings one item at a time. Its frame is

```
FE FE A2 E0 1A 05 <item hi> <item lo> [data] FD
```

where the item number, `0001` to `0351`, is sent as two BCD bytes: item 128 is `01 28`, item 27
is `00 27`. With no data the frame is a read, and the radio answers with the same command, the
same two item bytes and the current value. With data it is a set, and the radio answers `FB`
(OK) or `FA` (NG). The firmware answers NG for an item number of 0 or above its highest, and
for an item kind it does not know (**confirmed (static)**, civ-commands.md); what it does with an
out-of-range value has not been tried. Two items are read only in the guide (`0129`, `0139`,
footnote \*1). This page
lists every item: Icom's 2023 guide gives `0001`-`0350`, and the firmware has one more, `0351`,
from 1.40 on. How the firmware dispatches the items, and how the table grew from release to
release, is in [civ-commands.md](civ-commands.md#the-1a-05-set-menu); framing and addressing are
in [../common/civ/overview.md](../common/civ/overview.md).

Two examples (controller at `E0`):

```
FE FE A2 E0 1A 05 00 27 FD             read Beep Level
FE FE E0 A2 1A 05 00 27 01 28 FD       reply: 0128, about half
FE FE A2 E0 1A 05 01 45 01 FD          set Network Control ON
FE FE E0 A2 FB FD                      OK
```

The menu paths, ranges and values below are Icom's, from *IC-9700 CI-V Reference Guide*,
A7508-3EX-4 (March 2023): **confirmed** as documentation, not tried on a radio. The "Added"
column is the first release whose `1A 05` table is long enough to hold the item, from the counts
in [civ-commands.md](civ-commands.md#the-1a-05-set-menu) (**confirmed (static)**). Items are
never renumbered: new ones are appended, so the release an item arrived in is fixed by its
number.

## How values are encoded

- **BCD throughout.** Every number is packed BCD, two decimal digits per byte. Plain values are
  sent most significant byte first, so they read left to right as the guide writes them. The
  frequency-like formats (`0044`, the scope's fixed edges) are the exception: like the frequency
  data of commands `00`, `03` and `05`, they put the low digits first (below).
- **Width follows the range.** The guide writes each range with as many digits as are sent:
  `00–01` is one byte, `0000–0255` is two (`02 55`), `000001–065535` is three (`06 55 35`). Send
  the full width, leading zeros included. Two ranges are printed with an odd number of digits,
  `000–360` (course) and `00–1850` (speed, `0285`/`0286`, `0299`/`0300`); since `1850` needs two
  bytes, both are probably sent as two bytes, `00 00`-`03 60` and `00 00`-`18 50` (**inferred**).
- **Levels.** `0000–0255` maps linearly onto the control's range: 0–100% for most levels, 1–100
  for the NB width and TX power limits.
- **ON/OFF.** `00`=OFF, `01`=ON, one byte. The table writes these as "OFF/ON".
- **List indices.** Any other choice is an index into the menu's list, from `00`, in the order
  the radio shows it. A few ranges in the guide run one past the values it lists (`0261`,
  `0318`); the table notes them.
- **IP addresses** (`0138`, `0139`, `0141`-`0143`) are eight bytes, each octet written as four
  BCD digits: 192.168.1.20 is `01 92 01 68 00 01 00 20`. The guide's range is `0.0.0.1` to
  `255.255.255.254`. Gateway and DNS also take a single `FF` for blank. They apply only while
  DHCP is OFF; `0139` reads back the address the DHCP server assigned (or, with DHCP OFF, the
  static one).
- **Subnet mask** (`0140`) is the prefix length, `01` (128.0.0.0) to `30` (255.255.255.252).
- **UDP ports** (`0147`-`0149`) are three bytes, `00 00 01` to `06 55 35`: 50001 is `05 00 01`.
- **Date** (`0179`) is `yyyymmdd` in four bytes, `20 00 01 01` to `20 99 12 31`; **time**
  (`0180`) is `hhmm` in two, `00 00` to `23 59`. The **UTC offset** (`0184`) is `hhmm` plus a sign
  byte (below).
- **Text** items (names, comments, messages) are ASCII, one byte per character, up to the length
  the table gives (below).
- **Settings marked "valid after restart"** (most of SET > Network) take effect only after the
  radio is restarted, as the guide says.

## Items 0001–0351

"Data" is the range as the guide gives it, or the guide's page for a multi-field format
described in [the next section](#data-formats-referenced-by-see-p-n). Page numbers are the
guide's own (its printed page numbers, one less than the PDF's page index). Most rows are in
SET; the rest live under the menus their path names (SCOPE, GPS, KEYER, and so on). Items marked
**kind 1** (`0321`-`0337`) have no menu path in the guide and are handled by code of their own in
the firmware rather than the generic settings routine: each holds a value per band, or the VOX
timing, rather than a single stored setting (see
[civ-commands.md](civ-commands.md#the-1a-05-set-menu)).

| Item | Menu path | Data | Values | Added |
|---|---|---|---|---|
| `0001` | SET > Tone Control/TBW > RX > SSB RX HPF/LPF | See p. 16 | HPF/LPF pair | J1.02 |
| `0002` | SET > Tone Control/TBW > RX > SSB RX Tone (Bass) | 00–10 | 00=−5 to 10=+5 | J1.02 |
| `0003` | SET > Tone Control/TBW > RX > SSB RX Tone (Treble) | 00–10 | 00=−5 to 10=+5 | J1.02 |
| `0004` | SET > Tone Control/TBW > RX > AM RX HPF/LPF | See p. 16 | HPF/LPF pair | J1.02 |
| `0005` | SET > Tone Control/TBW > RX > AM RX Tone (Bass) | 00–10 | 00=−5 to 10=+5 | J1.02 |
| `0006` | SET > Tone Control/TBW > RX > AM RX Tone (Treble) | 00–10 | 00=−5 to 10=+5 | J1.02 |
| `0007` | SET > Tone Control/TBW > RX > FM RX HPF/LPF | See p. 16 | HPF/LPF pair | J1.02 |
| `0008` | SET > Tone Control/TBW > RX > FM RX Tone (Bass) | 00–10 | 00=−5 to 10=+5 | J1.02 |
| `0009` | SET > Tone Control/TBW > RX > FM RX Tone (Treble) | 00–10 | 00=−5 to 10=+5 | J1.02 |
| `0010` | SET > Tone Control/TBW > RX > DV RX HPF/LPF | See p. 16 | HPF/LPF pair | J1.02 |
| `0011` | SET > Tone Control/TBW > RX > DV RX Tone (Bass) | 00–10 | 00=−5 to 10=+5 | J1.02 |
| `0012` | SET > Tone Control/TBW > RX > Auto DV RX Tone (Treble) | 00–10 | 00=−5 to 10=+5 (the guide words it "Auto DV RX Tone (Treble)") | J1.02 |
| `0013` | SET > Tone Control/TBW > RX > CW RX HPF/LPF | See p. 16 | HPF/LPF pair | J1.02 |
| `0014` | SET > Tone Control/TBW > RX > RTTY RX HPF/LPF | See p. 16 | HPF/LPF pair | J1.02 |
| `0015` | SET > Tone Control/TBW > TX > SSB TX Tone (Bass) | 00–10 | 00=−5 to 10=+5 | J1.02 |
| `0016` | SET > Tone Control/TBW > TX > SSB TX Tone (Treble) | 00–10 | 00=−5 to 10=+5 | J1.02 |
| `0017` | SET > Tone Control/TBW > TX > SSB TX bandwidth, WIDE | See p. 16 | TBW low/high edge pair | J1.02 |
| `0018` | SET > Tone Control/TBW > TX > SSB TX bandwidth, MID | See p. 16 | TBW low/high edge pair | J1.02 |
| `0019` | SET > Tone Control/TBW > TX > SSB TX bandwidth, NAR | See p. 16 | TBW low/high edge pair | J1.02 |
| `0020` | SET > Tone Control/TBW > TX > SSB-D TX passband width | See p. 16 | TBW low/high edge pair | J1.02 |
| `0021` | SET > Tone Control/TBW > TX > AM TX Tone (Bass) | 00–10 | 00=−5 to 10=+5 | J1.02 |
| `0022` | SET > Tone Control/TBW > TX > AM TX Tone (Treble) | 00–10 | 00=−5 to 10=+5 | J1.02 |
| `0023` | SET > Tone Control/TBW > TX > FM TX Tone (Bass) | 00–10 | 00=−5 to 10=+5 | J1.02 |
| `0024` | SET > Tone Control/TBW > TX > FM TX Tone (Treble) | 00–10 | 00=−5 to 10=+5 | J1.02 |
| `0025` | SET > Tone Control/TBW > TX > DV TX Tone (Bass) | 00–10 | 00=−5 to 10=+5 | J1.02 |
| `0026` | SET > Tone Control/TBW > TX > DV TX Tone (Treble) | 00–10 | 00=−5 to 10=+5 | J1.02 |
| `0027` | SET > Function > Beep Level | 0000–0255 | 0000=minimum to 0255=maximum | J1.02 |
| `0028` | SET > Function > Beep Level Limit | 00–01 | OFF/ON | J1.02 |
| `0029` | SET > Function > Beep (Confirmation) | 00–01 | OFF/ON | J1.02 |
| `0030` | SET > Function > Band Edge Beep | 00–03 | 00=OFF, 01=ON (default amateur band edges), 02=ON (User), 03=ON (User) & TX Limit | J1.02 |
| `0031` | SET > Function > Beep Sound (MAIN) | 0050–0200 | 0050=500 Hz to 0200=2000 Hz | J1.02 |
| `0032` | SET > Function > Beep Sound (SUB) | 0050–0200 | 0050=500 Hz to 0200=2000 Hz | J1.02 |
| `0033` | SET > Function > Sub Band Mute (TX) > Speaker/Phones | 00–01 | OFF/ON | J1.02 |
| `0034` | SET > Function > Sub Band Mute (TX) > USB | 00–01 | OFF/ON | J1.02 |
| `0035` | SET > Function > Sub Band Mute (TX) > LAN | 00–01 | OFF/ON | J1.02 |
| `0036` | SET > Function > RF/SQL Control | 00–02 | 00=Auto, 01=SQL, 02=RF+SQL | J1.02 |
| `0037` | SET > Function > FM/DV Center Error function | 00–01 | OFF/ON | J1.02 |
| `0038` | SET > Function > TX Delay > 144M | 00–05 | 00=OFF, 01=10 ms, 02=15 ms, 03=20 ms, 04=25 ms, 05=30 ms | J1.02 |
| `0039` | SET > Function > TX Delay > 430M | 00–05 | 00=OFF, 01=10 ms, 02=15 ms, 03=20 ms, 04=25 ms, 05=30 ms | J1.02 |
| `0040` | SET > Function > TX Delay > 1200M | 00–05 | 00=OFF, 01=10 ms, 02=15 ms, 03=20 ms, 04=25 ms, 05=30 ms | J1.02 |
| `0041` | SET > Function > Time-Out Timer | 00–05 | 00=OFF, 01=3 min, 02=5 min, 03=10 min, 04=20 min, 05=30 min | J1.02 |
| `0042` | SET > Function > PTT Lock | 00–01 | OFF/ON | J1.02 |
| `0043` | SET > Function > SPLIT > Quick SPLIT | 00–01 | OFF/ON (holding [SPLIT] for 1 s) | J1.02 |
| `0044` | SET > Function > SPLIT > FM SPLIT Offset | See p. 16 | offset frequency | J1.02 |
| `0045` | SET > Function > SPLIT > SPLIT LOCK | 00–01 | OFF/ON | J1.02 |
| `0046` | SET > Function > Auto Repeater | 00–01 | 00=OFF, 01=ON (DUP, TONE); USA version | J1.02 |
| `0047` | SET > Function > RTTY Mark Frequency | 00–02 | 00=1275 Hz, 01=1615 Hz, 02=2125 Hz | J1.02 |
| `0048` | SET > Function > RTTY Shift Width | 00–02 | 00=170 Hz, 01=200 Hz, 02=425 Hz | J1.02 |
| `0049` | SET > Function > RTTY Keying Polarity | 00–01 | 00=Normal, 01=Reverse | J1.02 |
| `0050` | SET > Function > SPEECH > SPEECH Language | 00–01 | 00=English, 01=Japanese | J1.02 |
| `0051` | SET > Function > SPEECH > Alphabet | 00–01 | 00=Normal, 01=Phonetic Code | J1.02 |
| `0052` | SET > Function > SPEECH > SPEECH Speed | 00–01 | 00=Slow, 01=Fast | J1.02 |
| `0053` | SET > Function > SPEECH > RX Call Sign SPEECH | 00–02 | 00=OFF, 01=ON (Kerchunk), 02=ON (All) | J1.02 |
| `0054` | SET > Function > SPEECH > RX>CS SPEECH | 00–01 | OFF/ON | J1.02 |
| `0055` | SET > Function > SPEECH > S-Level SPEECH | 00–01 | OFF/ON | J1.02 |
| `0056` | SET > Function > SPEECH > MODE SPEECH | 00–01 | OFF/ON | J1.02 |
| `0057` | SET > Function > SPEECH > SPEECH Level | 0000–0255 | 0000=0% to 0255=100% | J1.02 |
| `0058` | SET > Function > [SPEECH/LOCK] Switch | 00–01 | 00=SPEECH/LOCK, 01=LOCK/SPEECH | J1.02 |
| `0059` | SET > Function > Lock Function | 00–01 | 00=MAIN DIAL, 01=PANEL | J1.02 |
| `0060` | SET > Function > Memo Pad Quantity | 00–01 | 00=5 ch, 01=10 ch | J1.02 |
| `0061` | SET > Function > MAIN DIAL Auto TS | 00–02 | 00=OFF, 01=Low, 02=High | J1.02 |
| `0062` | SET > Function > MIC Up/Down Speed | 00–01 | 00=Slow, 01=Fast | J1.02 |
| `0063` | SET > Function > AFC Limit | 00–01 | OFF/ON | J1.02 |
| `0064` | SET > Function > [NOTCH] Switch (SSB) | 00–02 | 00=Auto, 01=Manual, 02=Auto/Manual | J1.02 |
| `0065` | SET > Function > [NOTCH] Switch (AM) | 00–02 | 00=Auto, 01=Manual, 02=Auto/Manual | J1.02 |
| `0066` | SET > Function > SSB/CW Synchronous Tuning | 00–01 | OFF/ON | J1.02 |
| `0067` | SET > Function > CW Normal Side | 00–01 | 00=LSB, 01=USB | J1.02 |
| `0068` | SET > Function > Screen Keyboard Type | 00–01 | 00=Ten-key, 01=Full Keyboard | J1.02 |
| `0069` | SET > Function > Screen Full Keyboard Layout | 00–02 | 00=English, 01=German, 02=French | J1.02 |
| `0070` | SET > Function > Screen Capture [POWER] Switch | 00–01 | OFF/ON | J1.02 |
| `0071` | SET > Function > Screen Capture File Type | 00–01 | 00=PNG, 01=BMP | J1.02 |
| `0072` | SET > Function > REF Adjust | 0000–0255 | 0000=0% to 0255=100% | J1.02 |
| `0073` | SET > Function > REF Adjust (FINE) | 0000–0255 | 0000=0% to 0255=100% | J1.02 |
| `0074` | SET > DV/DD Set > Standby Beep | 00–03 | 00=OFF, 01=ON, 02=ON (to me: High Tone), 03=ON (to me: Alarm/High Tone) | J1.02 |
| `0075` | SET > DV/DD Set > Auto Reply | 00–02 | 00=OFF, 01=ON, 02=Voice | J1.02 |
| `0076` | SET > DV/DD Set > DV Data TX | 00–01 | 00=PTT, 01=Auto | J1.02 |
| `0077` | SET > DV/DD Set > DV Fast Data > Fast Data | 00–01 | OFF/ON | J1.02 |
| `0078` | SET > DV/DD Set > DV Fast Data > GPS Data Speed | 00–01 | 00=Slow, 01=Fast | J1.02 |
| `0079` | SET > DV/DD Set > DV Fast Data > TX Delay (PTT) | 00–10 | 00=OFF, 01=1 s to 10=10 s | J1.02 |
| `0080` | SET > DV/DD Set > Digital Monitor | 00–02 | 00=Auto, 01=Digital, 02=Analog | J1.02 |
| `0081` | SET > DV/DD Set > Digital Repeater Set | 00–01 | OFF/ON | J1.02 |
| `0082` | SET > DV/DD Set > DV Auto Detect | 00–01 | OFF/ON | J1.02 |
| `0083` | SET > DV/DD Set > RX Record (RPT) | 00–01 | 00=ALL, 01=Latest Only | J1.02 |
| `0084` | SET > DV/DD Set > BK | 00–01 | OFF/ON | J1.02 |
| `0085` | SET > DV/DD Set > EMR | 00–01 | OFF/ON | J1.02 |
| `0086` | SET > DV/DD Set > EMR AF Level | 0000–0255 | 0000=0% to 0255=100% | J1.02 |
| `0087` | SET > DV/DD Set > DD TX Inhibit (Power ON) | 00–01 | OFF/ON | J1.02 |
| `0088` | SET > DV/DD Set > DD Packet Output | 00–01 | 00=Normal, 01=All | J1.02 |
| `0089` | SET > QSO/RX Log > QSO Log | 00–01 | OFF/ON | J1.02 |
| `0090` | SET > QSO/RX Log > RX History Log | 00–01 | OFF/ON | J1.02 |
| `0091` | SET > QSO/RX Log > CSV Format > Separator/Decimal | 00–02 | 00=separator "," decimal "."; 01=separator ";" decimal "."; 02=separator ";" decimal "," | J1.02 |
| `0092` | SET > QSO/RX Log > CSV Format > Date | 00–02 | 00=yyyy/mm/dd, 01=mm/dd/yyyy, 02=dd/mm/yyyy | J1.02 |
| `0093` | SET > Connectors > External P.AMP > 144M | 00–01 | OFF/ON | J1.02 |
| `0094` | SET > Connectors > External P.AMP > 430M | 00–01 | OFF/ON | J1.02 |
| `0095` | SET > Connectors > External P.AMP > 1200M | 00–01 | OFF/ON | J1.02 |
| `0096` | SET > Connectors > External Speaker Separate | 00–01 | 00=Separate, 01=Mix | J1.02 |
| `0097` | SET > Connectors > Phones > Level | 00–30 | 00=−15 dB to 30=+15 dB | J1.02 |
| `0098` | SET > Connectors > Phones > L/R Mix | 00–02 | 00=Separate, 01=Mix, 02=Auto | J1.02 |
| `0099` | SET > Connectors > ACC AF/IF Output > AF/SQL Output Select | 00–01 | 00=MAIN, 01=SUB | J1.02 |
| `0100` | SET > Connectors > ACC AF/IF Output > Output Select | 00–01 | 00=AF, 01=IF | J1.02 |
| `0101` | SET > Connectors > ACC AF/IF Output > AF Output Level | 0000–0255 | 0000=0% to 0255=100% | J1.02 |
| `0102` | SET > Connectors > ACC AF/IF Output > AF SQL | 00–01 | 00=OFF (Open), 01=ON | J1.02 |
| `0103` | SET > Connectors > ACC AF/IF Output > AF Beep/Speech... Output | 00–01 | OFF/ON | J1.02 |
| `0104` | SET > Connectors > ACC AF/IF Output > ACC IF Output Level | 0000–0255 | 0000=0% to 0255=100% | J1.02 |
| `0105` | SET > Connectors > USB AF/IF Output > Output Select | 00–01 | 00=AF, 01=IF | J1.02 |
| `0106` | SET > Connectors > USB AF/IF Output > AF Output Level | 0000–0255 | 0000=0% to 0255=100% | J1.02 |
| `0107` | SET > Connectors > USB AF/IF Output > AF SQL | 00–01 | 00=OFF (Open), 01=ON | J1.02 |
| `0108` | SET > Connectors > USB AF/IF Output > AF Beep/Speech... Output | 00–01 | OFF/ON | J1.02 |
| `0109` | SET > Connectors > USB AF/IF Output > IF Output Level | 0000–0255 | 0000=0% to 0255=100% | J1.02 |
| `0110` | SET > Connectors > LAN AF/IF Output > Output Select | 00–01 | 00=AF, 01=IF | J1.02 |
| `0111` | SET > Connectors > LAN AF/IF Output > AF SQL | 00–01 | 00=OFF (Open), 01=ON | J1.02 |
| `0112` | SET > Connectors > MOD Input > ACC MOD Level | 0000–0255 | 0000=0% to 0255=100% | J1.02 |
| `0113` | SET > Connectors > MOD Input > USB MOD Level | 0000–0255 | 0000=0% to 0255=100% | J1.02 |
| `0114` | SET > Connectors > MOD Input > LAN MOD Level | 0000–0255 | 0000=0% to 0255=100% | J1.02 |
| `0115` | SET > Connectors > MOD Input > DATA OFF MOD | 00–05 | 00=MIC, 01=ACC, 02=MIC,ACC, 03=USB, 04=MIC,USB, 05=LAN | J1.02 |
| `0116` | SET > Connectors > MOD Input > DATA MOD | 00–05 | 00=MIC, 01=ACC, 02=MIC,ACC, 03=USB, 04=MIC,USB, 05=LAN | J1.02 |
| `0117` | SET > Connectors > ACC SEND Output > 144M | 00–01 | OFF/ON | J1.02 |
| `0118` | SET > Connectors > ACC SEND Output > 430M | 00–01 | OFF/ON | J1.02 |
| `0119` | SET > Connectors > ACC SEND Output > 1200M | 00–01 | OFF/ON | J1.02 |
| `0120` | SET > Connectors > USB SEND/Keying > USB SEND | 00–04 | 00=OFF, 01=USB(A) DTR, 02=USB(A) RTS, 03=USB(B) DTR, 04=USB(B) RTS; may not equal 0121 or 0122 | J1.02 |
| `0121` | SET > Connectors > USB SEND/Keying > USB Keying (CW) | 00–04 | as 0120; may not equal 0120 | J1.02 |
| `0122` | SET > Connectors > USB SEND/Keying > USB Keying (RTTY) | 00–04 | as 0120; may not equal 0120 | J1.02 |
| `0123` | SET > Connectors > USB SEND/Keying > Inhibit Timer at USB connection | 00–01 | OFF/ON | J1.02 |
| `0124` | SET > Connectors > External Keypad > VOICE | 00–01 | OFF/ON | J1.02 |
| `0125` | SET > Connectors > External Keypad > KEYER | 00–01 | OFF/ON | J1.02 |
| `0126` | SET > Connectors > External Keypad > RTTY | 00–01 | OFF/ON | J1.02 |
| `0127` | SET > Connectors > CI-V > CI-V Transceive | 00–01 | OFF/ON | J1.02 |
| `0128` | SET > Connectors > CI-V > CI-V USB/LAN→REMOTE Transceive Address | 0000–0223 | 00h to DFh, sent as the decimal value in BCD (0223=DFh) | J1.02 |
| `0129` | SET > Connectors > CI-V > CI-V USB Port | 00–01 | 00=Link to [REMOTE], 01=Unlink from [REMOTE]; guide footnote \*1 | J1.02 |
| `0130` | SET > Connectors > CI-V > CI-V USB Echo Back | 00–01 | OFF/ON | J1.02 |
| `0131` | SET > Connectors > CI-V > CI-V DATA Echo Back | 00–01 | OFF/ON | J1.02 |
| `0132` | SET > Connectors > CI-V > USB (B)/DATA Function > USB (B) Function | 00–02 | 00=OFF, 01=RTTY Decode, 02=DV Data | J1.02 |
| `0133` | SET > Connectors > CI-V > USB (B)/DATA Function > DATA Function | 00–04 | 00=OFF, 01=RTTY Decode, 02=DV Data, 03=GPS/Weather, 04=CI-V | J1.02 |
| `0134` | SET > Connectors > CI-V > USB (B)/DATA Function > GPS Out | 00–01 | 00=OFF, 01=DATA→USB (B) | J1.02 |
| `0135` | SET > Connectors > CI-V > USB (B)/DATA Function > DV Data/GPS Out Baud Rate | 00–01 | 00=4800 bps, 01=9600 bps | J1.02 |
| `0136` | SET > Connectors > CI-V > USB (B)/DATA Function > RTTY Decode Baud Rate | 00–03 | 00=4800, 01=9600, 02=19200, 03=38400 bps | J1.02 |
| `0137` | SET > Network > DHCP (valid after restart) | 00–01 | OFF/ON | J1.02 |
| `0138` | SET > Network > IP Address (valid after restart) | IP, 8 bytes | 0000000000000001–0255025502550254 = 0.0.0.1–255.255.255.254; used when DHCP is OFF | J1.02 |
| `0139` | SET > Network > DHCP (valid after restart): address assigned by the DHCP server (read only) | IP, 8 bytes | as 0138; with DHCP OFF the manually set (static) address is returned; guide footnote \*1 | J1.02 |
| `0140` | SET > Network > Subnet Mask (valid after restart) | 01–30 | prefix length: 01=128.0.0.0 (1 bit) to 30=255.255.255.252 (30 bit); used when DHCP is OFF | J1.02 |
| `0141` | SET > Network > Default Gateway (valid after restart) | IP, 8 bytes, or FF | as 0138; FF=blank; used when DHCP is OFF | J1.02 |
| `0142` | SET > Network > Primary DNS Server (valid after restart) | IP, 8 bytes, or FF | as 0138; FF=blank; used when DHCP is OFF | J1.02 |
| `0143` | SET > Network > 2nd DNS Server (valid after restart) | IP, 8 bytes, or FF | as 0138; FF=blank; used when DHCP is OFF | J1.02 |
| `0144` | SET > Network > Network Name | See p. 15 | text, up to 15 characters | J1.02 |
| `0145` | SET > Network > Network Control (valid after restart) | 00–01 | OFF/ON | J1.02 |
| `0146` | SET > Network > Power OFF Setting (for Remote Control) | 00–01 | 00=Shutdown only, 01=Standby/Shutdown | J1.02 |
| `0147` | SET > Network > Control Port (UDP) (valid after restart) | 000001–065535 | port 1–65535 | J1.02 |
| `0148` | SET > Network > Serial Port (UDP) (valid after restart) | 000001–065535 | port 1–65535 | J1.02 |
| `0149` | SET > Network > Audio Port (UDP) (valid after restart) | 000001–065535 | port 1–65535 | J1.02 |
| `0150` | SET > Network > Internet Access Line (valid after restart) | 00–01 | 00=FTTH, 01=ADSL/CATV | J1.02 |
| `0151` | SET > Network > Network Radio Name | See p. 15 | text, up to 16 characters | J1.02 |
| `0152` | SET > Display > LCD Backlight | 0000–0255 | 0000=0% to 0255=100% | J1.02 |
| `0153` | SET > Display > Display Type | 00–01 | 00=A, 01=B | J1.02 |
| `0154` | SET > Display > Display Font | 00–01 | 00=Basic, 01=Round | J1.02 |
| `0155` | SET > Display > Meter Peak Hold (Bar) | 00–01 | OFF/ON | J1.02 |
| `0156` | SET > Display > Memory Name | 00–01 | OFF/ON | J1.02 |
| `0157` | SET > Display > MN-Q Popup (MN OFF→ON) | 00–01 | OFF/ON | J1.02 |
| `0158` | SET > Display > BW Popup (PBT) | 00–01 | OFF/ON | J1.02 |
| `0159` | SET > Display > BW Popup (FIL) | 00–01 | OFF/ON | J1.02 |
| `0160` | SET > Display > RX Call Sign Display | 00–03 | 00=OFF, 01=Normal, 02=RX Hold, 03=Hold | J1.02 |
| `0161` | SET > Display > RX Position Indicator | 00–01 | OFF/ON | J1.02 |
| `0162` | SET > Display > RX Position Display | 00–02 | 00=OFF, 01=ON (Main/Sub), 02=ON (Main only) | J1.02 |
| `0163` | SET > Display > RX Position Display Timer | 00–04 | 00=5 s, 01=10 s, 02=15 s, 03=30 s, 04=Hold | J1.02 |
| `0164` | SET > Display > Reply Position Display | 00–01 | OFF/ON | J1.02 |
| `0165` | SET > Display > TX Call Sign Display | 00–02 | 00=OFF, 01=Your Call Sign, 02=My Call Sign | J1.02 |
| `0166` | SET > Display > Scroll Speed | 00–01 | 00=Slow, 01=Fast | J1.02 |
| `0167` | SET > Display > Screen Saver | 00–03 | 00=OFF, 01=15 min, 02=30 min, 03=60 min | J1.02 |
| `0168` | SET > Display > Opening Message | 00–01 | OFF/ON | J1.02 |
| `0169` | SET > Display > Power ON Check | 00–01 | OFF/ON | J1.02 |
| `0170` | SET > Display > Display Unit > Latitude/Longitude | 00–02 | 00=ddd°mm.mm', 01=ddd°mm'ss", 02=ddd.dddd° | J1.02 |
| `0171` | SET > Display > Display Unit > Altitude/Distance | 00–01 | 00=m, 01=ft/mi | J1.02 |
| `0172` | SET > Display > Display Unit > Speed | 00–02 | 00=km/h, 01=mph, 02=knots | J1.02 |
| `0173` | SET > Display > Display Unit > Temperature | 00–01 | 00=°C, 01=°F | J1.02 |
| `0174` | SET > Display > Display Unit > Barometric | 00–03 | 00=hPa, 01=mb, 02=mmHg, 03=inHg | J1.02 |
| `0175` | SET > Display > Display Unit > Rainfall | 00–01 | 00=mm, 01=inch | J1.02 |
| `0176` | SET > Display > Display Unit > Wind Speed | 00–03 | 00=m/s, 01=km/h, 02=mph, 03=knots | J1.02 |
| `0177` | SET > Display > Display Language | 00–01 | 00=English, 01=Japanese | J1.02 |
| `0178` | SET > Display > System Language | 00–01 | 00=English, 01=Japanese | J1.02 |
| `0179` | SET > Time Set > Date/Time > Date | 20000101–20991231 | yyyymmdd: 2000/01/01 to 2099/12/31 | J1.02 |
| `0180` | SET > Time Set > Date/Time > Time | 0000–2359 | hhmm: 00:00 to 23:59 | J1.02 |
| `0181` | SET > Time Set > Date/Time > NTP Function | 00–01 | OFF/ON | J1.02 |
| `0182` | SET > Time Set > Date/Time > NTP Server Address | See p. 15 | text | J1.02 |
| `0183` | SET > Time Set > Date/Time > GPS Time Correct | 00–01 | 00=OFF, 01=Auto | J1.02 |
| `0184` | SET > Time Set > UTC Offset | See p. 16 | offset and sign | J1.02 |
| `0185` | SET > SD Card > Import/Export > CSV Format > Separator/Decimal | 00–02 | as 0091 | J1.02 |
| `0186` | SET > SD Card > Import/Export > CSV Format > Date | 00–02 | 00=yyyy/mm/dd, 01=mm/dd/yyyy, 02=dd/mm/yyyy | J1.02 |
| `0187` | SCOPE > Scope during Tx (CENTER TYPE) | 00–01 | OFF/ON | J1.02 |
| `0188` | SCOPE > Max Hold | 00–02 | 00=OFF, 01=10 s Hold, 02=ON | J1.02 |
| `0189` | SCOPE > CENTER Type Display | 00–02 | 00=Filter center, 01=Carrier point center, 02=Carrier point center (Abs. Freq.) | J1.02 |
| `0190` | SCOPE > Marker Position (Fix Type/SCROLL Type) | 00–01 | 00=Filter center, 01=Carrier point | J1.02 |
| `0191` | SCOPE > VBW | See p. 16 | two bytes: 00=MAIN/01=SUB, then 00=Narrow/01=Wide | J1.02 |
| `0192` | SCOPE > Averaging | 00–03 | 00=OFF, 01=2, 02=3, 03=4 | J1.02 |
| `0193` | SCOPE > Waveform Type | 00–01 | 00=Fill, 01=Fill+Line | J1.02 |
| `0194` | SCOPE > Waveform Color (Current) | See p. 16 | RGB colour | J1.02 |
| `0195` | SCOPE > Waveform Color (Line) | See p. 16 | RGB colour | J1.02 |
| `0196` | SCOPE > Waveform Color (Max Hold) | See p. 16 | RGB colour | J1.02 |
| `0197` | SCOPE > Waterfall Display | 00–01 | OFF/ON | J1.02 |
| `0198` | SCOPE > Waterfall Speed | 00–02 | 00=Slow, 01=Mid, 02=Fast | J1.02 |
| `0199` | SCOPE > Waterfall Size (Expand Screen) | 00–02 | 00=Small, 01=Mid, 02=Large | J1.02 |
| `0200` | SCOPE > Waterfall Peak Color Level | 00–07 | 00=Grid 1 to 07=Grid 8 | J1.02 |
| `0201` | SCOPE > Waterfall Marker Auto-hide | 00–01 | OFF/ON | J1.02 |
| `0202` | SCOPE > Fixed Edges > 144M > No.1 | See p. 17 | lower and upper edge frequencies | J1.02 |
| `0203` | SCOPE > Fixed Edges > 144M > No.2 | See p. 17 | lower and upper edge frequencies | J1.02 |
| `0204` | SCOPE > Fixed Edges > 144M > No.3 | See p. 17 | lower and upper edge frequencies | J1.02 |
| `0205` | SCOPE > Fixed Edges > 430M > No.1 | See p. 17 | lower and upper edge frequencies | J1.02 |
| `0206` | SCOPE > Fixed Edges > 430M > No.2 | See p. 17 | lower and upper edge frequencies | J1.02 |
| `0207` | SCOPE > Fixed Edges > 430M > No.3 | See p. 17 | lower and upper edge frequencies | J1.02 |
| `0208` | SCOPE > Fixed Edges > 1200M > No.1 | See p. 17 | lower and upper edge frequencies | J1.02 |
| `0209` | SCOPE > Fixed Edges > 1200M > No.2 | See p. 17 | lower and upper edge frequencies | J1.02 |
| `0210` | SCOPE > Fixed Edges > 1200M > No.3 | See p. 17 | lower and upper edge frequencies | J1.02 |
| `0211` | AUDIO SCOPE SET > FFT Scope Waveform Type | 00–01 | 00=Line, 01=Fill | J1.02 |
| `0212` | AUDIO SCOPE SET > FFT Scope Waveform Color | See p. 16 | RGB colour | J1.02 |
| `0213` | AUDIO SCOPE SET > FFT Scope Waterfall Display | 00–01 | OFF/ON | J1.02 |
| `0214` | AUDIO SCOPE SET > Oscilloscope Waveform Color | See p. 16 | RGB colour | J1.02 |
| `0215` | VOICE TX > TX LEVEL | 0000–0255 | 0000=0% to 0255=100% | J1.02 |
| `0216` | VOICE TX SET > Auto Monitor | 00–01 | OFF/ON | J1.02 |
| `0217` | VOICE TX SET > Repeat Time | 01–15 | 01=1 s to 15=15 s | J1.02 |
| `0218` | KEYER 001 > Number Style | 00–04 | 00=Normal, 01=190→ANO, 02=190→ANT, 03=90→NO, 04=90→NT | J1.02 |
| `0219` | KEYER 001 > Count Up Trigger | 01–08 | 01=M1 to 08=M8 | J1.02 |
| `0220` | KEYER 001 > Present Number | 0001–9999 | serial number 1 to 9999 | J1.02 |
| `0221` | CW-KEY SET > Side Tone Level | 0000–0255 | 0000=0% to 0255=100% | J1.02 |
| `0222` | CW-KEY SET > Side Tone Level Limit | 00–01 | OFF/ON | J1.02 |
| `0223` | CW-KEY SET > Keyer Repeat time | 01–60 | 01=1 s to 60=60 s | J1.02 |
| `0224` | CW-KEY SET > Dot/Dash Ratio | 28–45 | 28=1:1:2.8 to 45=1:1:4.5, 0.1 steps | J1.02 |
| `0225` | CW-KEY SET > Rise Time | 00–03 | 00=2 ms, 01=4 ms, 02=6 ms, 03=8 ms | J1.02 |
| `0226` | CW-KEY SET > Paddle Polarity | 00–01 | 00=Normal, 01=Reverse | J1.02 |
| `0227` | CW-KEY SET > Key Type | 00–02 | 00=Straight, 01=Bug, 02=Paddle | J1.02 |
| `0228` | CW-KEY SET > MIC Up/Down Keyer | 00–01 | OFF/ON | J1.02 |
| `0229` | RTTY DECODE SET > FFT Scope Averaging | 00–03 | 00=OFF, 01=2, 02=3, 03=4 | J1.02 |
| `0230` | RTTY DECODE SET > FFT Scope Waveform Color | See p. 16 | RGB colour | J1.02 |
| `0231` | RTTY DECODE SET > Decode USOS | 00–01 | OFF/ON | J1.02 |
| `0232` | RTTY DECODE SET > Decode New Line Code | 00–01 | 00=CR, LF, CR+LF; 01=CR+LF | J1.02 |
| `0233` | RTTY DECODE SET > TX USOS | 00–01 | OFF/ON | J1.02 |
| `0234` | RTTY DECODE SET > Displayed Characters during Tx (Satellite) | 00–01 | 00=characters during RX, 01=characters during TX | J1.02 |
| `0235` | RTTY DECODE SET > Font Color (Receive) | See p. 16 | RGB colour | J1.02 |
| `0236` | RTTY DECODE SET > Font Color (Transmit) | See p. 16 | RGB colour | J1.02 |
| `0237` | RTTY DECODE LOG > Decode Log | 00–01 | OFF/ON | J1.02 |
| `0238` | RTTY DECODE LOG > Log Set > File Type | 00–01 | 00=Text, 01=HTML | J1.02 |
| `0239` | RTTY DECODE SET > Log Set > Time Stamp | 00–01 | OFF/ON | J1.02 |
| `0240` | RTTY DECODE SET > Log Set > Time Stamp (Time) | 00–01 | 00=Local, 01=UTC | J1.02 |
| `0241` | RTTY DECODE SET > Log Set > Time Stamp (Frequency) | 00–01 | OFF/ON | J1.02 |
| `0242` | QSO RECORDER > Recorder Set > TX REC Audio | 00–01 | 00=Direct, 01=Monitor | J1.02 |
| `0243` | QSO RECORDER > Recorder Set > RX REC Condition | 00–01 | 00=Always, 01=Squelch Auto | J1.02 |
| `0244` | QSO RECORDER > Recorder Set > File Split | 00–01 | OFF/ON | J1.02 |
| `0245` | QSO RECORDER > Recorder Set > REC Operation | 00–01 | 00=MAIN/SUB Separate, 01=MAIN/SUB Link | J1.02 |
| `0246` | QSO RECORDER > Recorder Set > PTT Auto REC | 00–01 | OFF/ON | J1.02 |
| `0247` | QSO RECORDER > Recorder Set > PRE-REC for PTT Auto REC | 00–03 | 00=OFF, 01=5 s, 02=10 s, 03=15 s | J1.02 |
| `0248` | QSO RECORDER > Player Set > Skip Time | 00–03 | 00=3 s, 01=5 s, 02=10 s, 03=30 s | J1.02 |
| `0249` | SCAN SET > SCAN Speed | 00–01 | 00=Slow, 01=Fast | J1.02 |
| `0250` | SCAN SET > SCAN Resume | 00–01 | OFF/ON | J1.02 |
| `0251` | SCAN SET > Pause Timer | 00–10 | 00=2 s to 09=20 s in 2 s steps, 10=HOLD | J1.02 |
| `0252` | SCAN SET > Resume Timer | 00–06 | 00=0 s to 05=5 s, 06=HOLD | J1.02 |
| `0253` | SCAN SET > Temporary Skip Timer | 00–04 | 00=5 min, 01=10 min, 02=15 min, 03=while scanning, 04=while powered on | J1.02 |
| `0254` | SCAN SET > MAIN DIAL Operation (SCAN) | 00–01 | 00=OFF, 01=Up/Down | J1.02 |
| `0255` | GPS > GPS Set > GPS Select | 00–02 | 00=OFF, 01=External GPS, 02=Manual | J1.02 |
| `0256` | GPS > GPS Set > GPS Receiver Baud Rate | 00–01 | 00=4800 bps, 01=9600 bps | J1.02 |
| `0257` | GPS > GPS Set > Manual Position | See p. 17 | latitude, longitude, altitude | J1.02 |
| `0258` | GPS > GPS TX Mode | 00–02 | 00=OFF, 01=D-PRS, 02=NMEA | J1.02 |
| `0259` | GPS > GPS TX Mode > D-PRS > Unproto Address | See p. 17 | text, up to 56 characters | J1.02 |
| `0260` | GPS > GPS TX Mode > D-PRS > TX Format | 00–03 | 00=Position, 01=Object, 02=Item, 03=Weather | J1.02 |
| `0261` | GPS > GPS TX Mode > D-PRS > TX Format > Position > Symbol | 00–04 | 00=No.1, 01=No.2, 02=No.3, 03=No.4 (the guide gives the range as 00 to 04 but lists only four values) | J1.02 |
| `0262` | GPS > GPS TX Mode > D-PRS > TX Format > Position > GPS-A Symbol No.1 | See p. 17 | 2 characters | J1.02 |
| `0263` | GPS > GPS TX Mode > D-PRS > TX Format > Position > GPS-A Symbol No.2 | See p. 17 | 2 characters | J1.02 |
| `0264` | GPS > GPS TX Mode > D-PRS > TX Format > Position > GPS-A Symbol No.3 | See p. 17 | 2 characters | J1.02 |
| `0265` | GPS > GPS TX Mode > D-PRS > TX Format > Position > GPS-A Symbol No.4 | See p. 17 | 2 characters | J1.02 |
| `0266` | GPS > GPS TX Mode > D-PRS > TX Format > Position > SSID | 00–42 | SSID list (below) | J1.02 |
| `0267` | GPS > GPS TX Mode > D-PRS > TX Format > Position > Comment | 00–03 | 00=1 to 03=4 | J1.02 |
| `0268` | GPS > GPS TX Mode > D-PRS > TX Format > Position > Comment 1 | See p. 17 | text, up to 43 characters | J1.02 |
| `0269` | GPS > GPS TX Mode > D-PRS > TX Format > Position > Comment 2 | See p. 17 | text, up to 43 characters | J1.02 |
| `0270` | GPS > GPS TX Mode > D-PRS > TX Format > Position > Comment 3 | See p. 17 | text, up to 43 characters | J1.02 |
| `0271` | GPS > GPS TX Mode > D-PRS > TX Format > Position > Comment 4 | See p. 17 | text, up to 43 characters | J1.02 |
| `0272` | GPS > GPS TX Mode > D-PRS > TX Format > Position > Time Stamp | 00–02 | 00=OFF, 01=DHM, 02=HMS | J1.02 |
| `0273` | GPS > GPS TX Mode > D-PRS > TX Format > Position > Altitude | 00–01 | OFF/ON | J1.02 |
| `0274` | GPS > GPS TX Mode > D-PRS > TX Format > Position > Data Extension | 00–02 | 00=OFF, 01=Course/Speed, 02=Power/Height/Gain/Directivity | J1.02 |
| `0275` | GPS > GPS TX Mode > D-PRS > TX Format > Position > Power | 00–09 | power list (below) | J1.02 |
| `0276` | GPS > GPS TX Mode > D-PRS > TX Format > Position > Height | 00–09 | height list (below) | J1.02 |
| `0277` | GPS > GPS TX Mode > D-PRS > TX Format > Position > Gain | 00–09 | 00=0 dB to 09=9 dB | J1.02 |
| `0278` | GPS > GPS TX Mode > D-PRS > TX Format > Position > Directivity | 00–08 | directivity list (below) | J1.02 |
| `0279` | GPS > GPS TX Mode > D-PRS > TX Format > Object > Object Name | See p. 17 | text, up to 9 characters | J1.02 |
| `0280` | GPS > GPS TX Mode > D-PRS > TX Format > Object > Data Type | 00–01 | 00=Live Object, 01=Kill Object | J1.02 |
| `0281` | GPS > GPS TX Mode > D-PRS > TX Format > Object > Symbol | See p. 17 | 2 characters | J1.02 |
| `0282` | GPS > GPS TX Mode > D-PRS > TX Format > Object > Comment | See p. 17 | text, up to 43 characters | J1.02 |
| `0283` | GPS > GPS TX Mode > D-PRS > TX Format > Object > Position | See p. 17 | latitude, longitude, altitude | J1.02 |
| `0284` | GPS > GPS TX Mode > D-PRS > TX Format > Object > Data Extension | 00–02 | 00=OFF, 01=Course/Speed, 02=Power/Height/Gain/Directivity | J1.02 |
| `0285` | GPS > GPS TX Mode > D-PRS > TX Format > Object > Course | 000–360 | 0° to 360°, 1° steps (guide writes "000 to 360") | J1.02 |
| `0286` | GPS > GPS TX Mode > D-PRS > TX Format > Object > Speed | 00–1850 | 0 to 1850 km/h (guide writes "00 to 1850") | J1.02 |
| `0287` | GPS > GPS TX Mode > D-PRS > TX Format > Object > Power | 00–09 | power list (below) | J1.02 |
| `0288` | GPS > GPS TX Mode > D-PRS > TX Format > Object > Height | 00–09 | height list (below) | J1.02 |
| `0289` | GPS > GPS TX Mode > D-PRS > TX Format > Object > Gain | 00–09 | 00=0 dB to 09=9 dB | J1.02 |
| `0290` | GPS > GPS TX Mode > D-PRS > TX Format > Object > Directivity | 00–08 | directivity list (below) | J1.02 |
| `0291` | GPS > GPS TX Mode > D-PRS > TX Format > Object > SSID | 00–42 | SSID list (below) | J1.02 |
| `0292` | GPS > GPS TX Mode > D-PRS > TX Format > Object > Time Stamp | 00–01 | 00=DHM, 01=HMS | J1.02 |
| `0293` | GPS > GPS TX Mode > D-PRS > TX Format > Item > Item Name | See p. 17 | text, up to 9 characters | J1.02 |
| `0294` | GPS > GPS TX Mode > D-PRS > TX Format > Item > Data Type | 00–01 | 00=Live Item, 01=Killed Item | J1.02 |
| `0295` | GPS > GPS TX Mode > D-PRS > TX Format > Item > Symbol | See p. 17 | 2 characters | J1.02 |
| `0296` | GPS > GPS TX Mode > D-PRS > TX Format > Item > Comment | See p. 17 | text, up to 43 characters | J1.02 |
| `0297` | GPS > GPS TX Mode > D-PRS > TX Format > Item > Position | See p. 17 | latitude, longitude, altitude | J1.02 |
| `0298` | GPS > GPS TX Mode > D-PRS > TX Format > Item > Data Extension | 00–02 | 00=OFF, 01=Course/Speed, 02=Power/Height/Gain/Directivity | J1.02 |
| `0299` | GPS > GPS TX Mode > D-PRS > TX Format > Item > Course | 000–360 | 0° to 360°, 1° steps (guide writes "000 to 360") | J1.02 |
| `0300` | GPS > GPS TX Mode > D-PRS > TX Format > Item > Speed | 00–1850 | 0 to 1850 km/h (guide writes "00 to 1850") | J1.02 |
| `0301` | GPS > GPS TX Mode > D-PRS > TX Format > Item > Power | 00–09 | power list (below) | J1.02 |
| `0302` | GPS > GPS TX Mode > D-PRS > TX Format > Item > Height | 00–09 | height list (below) | J1.02 |
| `0303` | GPS > GPS TX Mode > D-PRS > TX Format > Item > Gain | 00–09 | 00=0 dB to 09=9 dB | J1.02 |
| `0304` | GPS > GPS TX Mode > D-PRS > TX Format > Item > Directivity | 00–08 | directivity list (below) | J1.02 |
| `0305` | GPS > GPS TX Mode > D-PRS > TX Format > Item > SSID | 00–42 | SSID list (below) | J1.02 |
| `0306` | GPS > GPS TX Mode > D-PRS > TX Format > Weather > Symbol | See p. 17 | 2 characters | J1.02 |
| `0307` | GPS > GPS TX Mode > D-PRS > TX Format > Weather > SSID | 00–42 | SSID list (below) | J1.02 |
| `0308` | GPS > GPS TX Mode > D-PRS > TX Format > Weather > Comment | See p. 17 | text, up to 43 characters | J1.02 |
| `0309` | GPS > GPS TX Mode > D-PRS > TX Format > Weather > Time Stamp | 00–02 | 00=OFF, 01=DHM, 02=HMS | J1.02 |
| `0310` | GPS > GPS TX Mode > NMEA > GPS Sentence (RMC) | 00–01 | OFF/ON; guide footnote \*6 | J1.02 |
| `0311` | GPS > GPS TX Mode > NMEA > GPS Sentence (GGA) | 00–01 | OFF/ON; guide footnote \*6 (the guide prints "CGA") | J1.02 |
| `0312` | GPS > GPS TX Mode > NMEA > GPS Sentence (GLL) | 00–01 | OFF/ON; guide footnote \*6 | J1.02 |
| `0313` | GPS > GPS TX Mode > NMEA > GPS Sentence (GSA) | 00–01 | OFF/ON; guide footnote \*6 | J1.02 |
| `0314` | GPS > GPS TX Mode > NMEA > GPS Sentence (VTG) | 00–01 | OFF/ON; guide footnote \*6 | J1.02 |
| `0315` | GPS > GPS TX Mode > NMEA > GPS Sentence (GSV) | 00–01 | OFF/ON; guide footnote \*6 | J1.02 |
| `0316` | GPS > GPS TX Mode > NMEA > GPS Message | See p. 17 | text, up to 20 characters | J1.02 |
| `0317` | GPS > GPS Alarm > Alarm Area (Group) | See p. 17 | alarm area | J1.02 |
| `0318` | GPS > GPS Alarm > Alarm Area (RX/Memory) | 00–03 | 00=Limited, 01=Extended, 02=Both (the guide gives the range as 00 to 03 but lists only three values) | J1.02 |
| `0319` | GPS > GPS Auto TX | 00–08 | 00=OFF, 01=5 s, 02=10 s, 03=30 s, 04=1 min, 05=3 min, 06=5 min, 07=10 min, 08=30 min; 01 cannot be chosen when four NMEA sentences are on | J1.02 |
| `0320` | DTMF SET > DTMF Speed | 00–03 | 00=100 ms, 01=200 ms, 02=300 ms, 03=500 ms | J1.02 |
| `0321` | *none in the guide* (NB level, 144 MHz); **kind 1**, held per band | 0000–0255 | 0000=0% to 0255=100% | J1.02 |
| `0322` | *none in the guide* (NB depth, 144 MHz); **kind 1**, held per band | 00–09 | 00=1 to 09=10 | J1.02 |
| `0323` | *none in the guide* (NB width, 144 MHz); **kind 1**, held per band | 0000–0255 | 0000=1 to 0255=100 | J1.02 |
| `0324` | *none in the guide* (NB level, 430 MHz); **kind 1**, held per band | 0000–0255 | 0000=0% to 0255=100% | J1.02 |
| `0325` | *none in the guide* (NB depth, 430 MHz); **kind 1**, held per band | 00–09 | 00=1 to 09=10 | J1.02 |
| `0326` | *none in the guide* (NB width, 430 MHz); **kind 1**, held per band | 0000–0255 | 0000=1 to 0255=100 | J1.02 |
| `0327` | *none in the guide* (NB level, 1200 MHz); **kind 1**, held per band | 0000–0255 | 0000=0% to 0255=100% | J1.02 |
| `0328` | *none in the guide* (NB depth, 1200 MHz); **kind 1**, held per band | 00–09 | 00=1 to 09=10 | J1.02 |
| `0329` | *none in the guide* (NB width, 1200 MHz); **kind 1**, held per band | 0000–0255 | 0000=1 to 0255=100 | J1.02 |
| `0330` | *none in the guide* (VOX delay); **kind 1**, own handler | 00–20 | 00=0.0 s to 20=2.0 s, 0.1 s steps | J1.02 |
| `0331` | *none in the guide* (VOX voice delay); **kind 1**, own handler | 00–03 | 00=OFF, 01=Short, 02=Mid, 03=Long | J1.02 |
| `0332` | *none in the guide* (TX PWR LIMIT function, 144M); **kind 1**, held per band | 00–01 | OFF/ON | J1.02 |
| `0333` | *none in the guide* (TX PWR LIMIT, 144M); **kind 1**, held per band | 0000–0255 | 0000=1 to 0255=100 | J1.02 |
| `0334` | *none in the guide* (TX PWR LIMIT function, 430M); **kind 1**, held per band | 00–01 | OFF/ON | J1.02 |
| `0335` | *none in the guide* (TX PWR LIMIT, 430M); **kind 1**, held per band | 0000–0255 | 0000=1 to 0255=100 | J1.02 |
| `0336` | *none in the guide* (TX PWR LIMIT function, 1200M); **kind 1**, held per band | 00–01 | OFF/ON | J1.02 |
| `0337` | *none in the guide* (TX PWR LIMIT, 1200M); **kind 1**, held per band | 0000–0255 | 0000=1 to 0255=100 | J1.02 |
| `0338` | *none in the guide* (Received call sign display ("Name" or "Call Sign")) | 00–01 | 00=Call Sign, 01=Name | J1.02 |
| `0339` | *none in the guide* (Compass direction) | 00–02 | 00=Heading Up, 01=North Up, 02=South Up | J1.02 |
| `0340` | SET > Function > Home CH Beep | 00–01 | OFF/ON | 1.10 |
| `0341` | SET > Connectors > PTT Port Function | 00–01 | 00=PTT Input, 01=PTT Input + SEND Output | 1.20 |
| `0342` | SET > Display > RX Picture Indicator | 00–01 | OFF/ON | 1.20 |
| `0343` | SET > Function > Front Key Customize > [VOX/BK-IN] | See p. 17 | key function code | 1.30 |
| `0344` | SET > Function > Front Key Customize > [AUTOTUNE/AFC] | See p. 18 | key function code | 1.30 |
| `0345` | SET > Function > Front Key Customize > [TONE/RX>CS] | See p. 18 | key function code | 1.30 |
| `0346` | SET > Function > MIC Key Customize > [UP] | See p. 18 | key function code | 1.30 |
| `0347` | SET > Function > MIC Key Customize > [DN] | See p. 18 | key function code | 1.30 |
| `0348` | SCOPE > Fixed Edges > 144M > No.4 | See p. 17 | lower and upper edge frequencies | 1.30 |
| `0349` | SCOPE > Fixed Edges > 430M > No.4 | See p. 17 | lower and upper edge frequencies | 1.30 |
| `0350` | SCOPE > Fixed Edges > 1200M > No.4 | See p. 17 | lower and upper edge frequencies | 1.30 |
| `0351` | *not in the guide*; probably a DV Repeater Monitor setting (**inferred**) | unknown | unknown (**unknown**); a kind-0 stored setting | 1.40 |

The D-PRS rows share four lists:

- **SSID** (`0266`, `0291`, `0305`, `0307`): `00`=none ("---"), `01`=-0, `02`=-1 to `16`=-15,
  `17`=-A to `42`=-Z.
- **Power** (`0275`, `0287`, `0301`): `00`=0 W, `01`=1 W, `02`=4 W, `03`=9 W, `04`=16 W,
  `05`=25 W, `06`=36 W, `07`=49 W, `08`=64 W, `09`=81 W.
- **Height** (`0276`, `0288`, `0302`): `00`=3 m (10 ft), `01`=6 m (20 ft), `02`=12 m (40 ft),
  `03`=24 m (80 ft), `04`=49 m (160 ft), `05`=98 m (320 ft), `06`=195 m (640 ft),
  `07`=390 m (1280 ft), `08`=780 m (2560 ft), `09`=1561 m (5120 ft).
- **Directivity** (`0278`, `0290`, `0304`): `00`=Omni, `01`=45° NE, `02`=90° E, `03`=135° SE,
  `04`=180° S, `05`=225° SW, `06`=270° W, `07`=315° NW, `08`=360° N.

Footnotes the guide attaches to `1A 05` items: \*1 read only (`0129`, `0139`); \*6 at least one
NMEA sentence must stay ON, and at most four may be ON at once (`0310`-`0315`).

## Data formats referenced by "See p. N"

Digits below are BCD nibbles; a pair in brackets is one byte, high nibble first.

| Format | Items | Guide | Layout |
|---|---|---|---|
| Text | `0144`, `0151`, `0182`, `0259`, `0268`-`0271`, `0279`, `0282`, `0293`, `0296`, `0308`, `0316` | pp. 15, 17 | ASCII, one byte per character, **not BCD**: `A`-`Z` `41`-`5A`, `a`-`z` `61`-`7A`, `0`-`9` `30`-`39`, and the symbols ``! # $ % & \ ? " ' ` ^ + - * / . , : ; = < > ( ) [ ] { } \| _ ~ @``. Lengths: Network Name 15, Network Radio Name 16, Unproto Address 56, Object/Item name 9, D-PRS comment 43, GPS message 20; the NTP server address has no length in the guide |
| D-PRS symbol | `0262`-`0265`, `0281`, `0295`, `0306` | p. 17 | two ASCII bytes. First character `/`, `\`, `0`-`9` or `A`-`Z`; second, any character from the text table |
| RX HPF/LPF | `0001`, `0004`, `0007`, `0010`, `0013`, `0014` | p. 16 | two bytes: [HPF] `00`=Through, `01`-`20`=100-2000 Hz (100 Hz steps); [LPF] `05`-`24`=500-2400 Hz, `25`=Through. The HPF must be below the LPF |
| SSB TX passband | `0017`-`0020` | p. 16 | one byte, two nibbles. As printed, the **high** nibble is the higher edge (`0`=2500, `1`=2700, `2`=2800, `3`=2900 Hz) and the **low** nibble the lower edge (`0`=100, `1`=200, `2`=300, `3`=500 Hz) |
| Split offset | `0044` | p. 16 | four bytes, low digits first: [1 kHz, 0] [100 kHz, 10 kHz] [0, 1 MHz] [direction: `00`=+, `01`=−]. 0 to 9.999 MHz in 1 kHz steps |
| UTC offset | `0184` | p. 16 | three bytes: offset `0000`-`1400` (hhmm, two bytes), then `00`=+ or `01`=− |
| Scope VBW | `0191` (and `27 1D`) | p. 16 | two bytes: `00`=MAIN or `01`=SUB, then `00`=Narrow or `01`=Wide |
| Colour | `0194`-`0196`, `0212`, `0214`, `0230`, `0235`, `0236` | p. 16 | six bytes: R, G, B, each `0000`-`0255` |
| Scope fixed edges | `0202`-`0210`, `0348`-`0350` | p. 17 | eight bytes, lower edge then higher edge, each four bytes low digits first: [1 kHz, 100 Hz=0] [100 kHz, 10 kHz] [10 MHz, 1 MHz] [1 GHz 0-1, 100 MHz 0-4] |
| Position | `0257`, `0283`, `0297` (and `23 02`) | p. 17 | fifteen bytes. Latitude, five bytes, ddmm.mmm: [10°, 1°] [10′, 1′] [0.1′, 0.01′] [0.001′, 0] [0, `0`=South/`1`=North]. Longitude, six bytes, dddmm.mmm: [0, 100°] [10°, 1°] [10′, 1′] [0.1′, 0.01′] [0.001′, 0] [0, `0`=West/`1`=East]. Altitude, four bytes, 0.1 m steps: [10000 m 0-1, 1000 m] [100 m, 10 m] [1 m, 0.1 m] [0, `0`=+/`1`=−]. With no altitude the four altitude bytes are `FF`, in both directions |
| Alarm area (group) | `0317` | p. 17 | three bytes, minutes of arc: [10′ 0-5, 1′] [0.1′, 0.01′] [0.001′, 0] |
| [VOX/BK-IN] key | `0343` | p. 17 | `00` VOX/BK-IN, `01` CD, `02` PRESET, `03` Home CH, `04` Temporary Skip, `05`-`08` Voice/Keyer/RTTY Memory 1-4 |
| [AUTOTUNE/AFC] key | `0344` | p. 18 | `00` AUTOTUNE/AFC, `01` AUTOTUNE/AFC/RX>CS, `02` TONE/RX>CS, `03` CD, `04` CD/RX>CS, `05` PRESET, `06` PRESET/RX>CS, `07` Home CH, `08` Home CH/RX>CS, `09` Temporary Skip, `10` Temporary Skip/RX>CS, `11`-`14` Voice/Keyer/RTTY Memory 1-4 |
| [TONE/RX>CS] key | `0345` | p. 18 | `00` AUTOTUNE/AFC, `01` TONE/RX>CS, `02` CD/RX>CS, `03` PRESET/RX>CS, `04` Home CH/RX>CS, `05` Temporary Skip/RX>CS |
| MIC [UP]/[DN] keys | `0346`, `0347` | p. 18 | `00` No function, `01` UP, `02` DOWN, `03` UP (VFO: kHz), `04` DOWN (VFO: kHz), `05` XFC, `06` CALL, `07` VFO/MEMO, `08` DR, `09` FROM/TO (DR), `10` Home CH, `11` BAND UP, `12` BAND DOWN, `13` SCAN, `14` Temporary Skip, `15` SPEECH, `16` MAIN/DUAL, `17` MODE, `18`-`21` Voice/Keyer/RTTY Memory 1-4, `22` T-CALL, `23` RX>CS, `24` TS, `25` MPAD, `26` SPLIT, `27` A/B |

The main table points the text items `0259`, `0268`-`0271`, `0279`, `0282`, `0293`, `0296`,
`0308` and `0316` at p. 17, where each entry in turn sends the reader to the character table on
p. 15; `0144`, `0151` and `0182` point at p. 15 directly.

## Disagreements and open points

- **Ranges longer than their lists.** `0261` (Position Symbol) is given as `00 to 04` with four
  values, `0318` (Alarm Area, RX/Memory) as `00 to 03` with three. Whether the radio accepts the
  last index has not been tried.
- **`0129` read only?** The guide marks the CI-V USB Port switch with footnote \*1 (read only),
  although the menu item can be changed from the panel. Perhaps it refuses a set because changing
  it over USB would cut the link that sent it (**inferred**); not tried.
- **TX passband nibble order** (`0017`-`0020`): the figure on p. 16 puts the higher edge in the
  high nibble. That is the reverse of the order the table beside it lists the edges in; it should
  be checked on a radio before a controller relies on it.
- **`0311`** is printed "GPS Sentence (CGA)"; the NMEA sentence is GGA.
- **`0012`** is printed "Auto DV RX Tone (Treble)", alone among the tone rows; probably a
  typographical slip for "DV RX Tone (Treble)" (**inferred**).
- **`0285`/`0286`, `0299`/`0300`** byte widths, as above (**inferred**).
- **`0351`**: in the firmware from 1.40, absent from the guide. A kind-0 stored setting; its
  timing matches the DV Repeater Monitor added in 1.40, so it is probably one of that function's
  settings (**inferred**), meaning **unknown**.
- **Not sent to a radio.** Nothing on this page was tried on hardware or in the emulator.

## Evidence

All item rows are from Icom, *IC-9700 CI-V Reference Guide*, A7508-3EX-4 (March 2023). Page
numbers are the guide's printed ones.

| Items | Source | Confidence |
|---|---|---|
| `0001`-`0026` | A7508-3EX-4, p. 5 | confirmed |
| `0027`-`0089` | A7508-3EX-4, p. 6 | confirmed |
| `0090`-`0138` | A7508-3EX-4, p. 7 | confirmed |
| `0139`-`0196` | A7508-3EX-4, p. 8 | confirmed |
| `0197`-`0266` | A7508-3EX-4, p. 9 | confirmed |
| `0267`-`0315` | A7508-3EX-4, p. 10 | confirmed |
| `0316`-`0350` | A7508-3EX-4, p. 11 | confirmed |
| Footnotes \*1 and \*6 | A7508-3EX-4, p. 12 | confirmed |
| Character codes; text lengths for `0144`, `0151`, `0182` | A7508-3EX-4, p. 15 | confirmed |
| HPF/LPF, TX passband, split offset, UTC offset, VBW, colour | A7508-3EX-4, p. 16 | confirmed |
| Fixed edges, position, D-PRS symbol and texts, alarm area, [VOX/BK-IN] | A7508-3EX-4, p. 17 | confirmed |
| [AUTOTUNE/AFC], [TONE/RX>CS], MIC key codes | A7508-3EX-4, p. 18 | confirmed |
| "Added" column; highest item per release; `0351` from 1.40 | [civ-commands.md](civ-commands.md#the-1a-05-set-menu), `tools/civ_tables.py` over 31 releases | confirmed (static) |
| `0321`-`0337` handled by their own code (kind 1) | [civ-commands.md](civ-commands.md#the-1a-05-set-menu), table entry kinds (E1.50) | confirmed (static) |
| `0351` belongs to the DV Repeater Monitor | timing only: IC-9700 Firmware Update Information (A7508-17EX), version 1.40 page | inferred |
