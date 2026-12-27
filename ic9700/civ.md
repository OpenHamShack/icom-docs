# IC-9700 CI-V: transports, address and quirks

The IC-9700 answers CI-V at address `A2h` on four paths: the [REMOTE] jack, the first of its two
USB virtual COM ports, the [DATA] jack when set to CI-V, and the LAN inside Icom's RS-BA1
protocol. Its command set (192 table entries and 351 SET-menu items in 1.50) is read out of the
firmware, release by release, in [civ-commands.md](civ-commands.md). This page covers only what
is particular to the IC-9700: which port does what, the settings that govern them, and the
behaviours a controller has to allow for. Framing, transceive and the family comparison are in
[../common/civ/overview.md](../common/civ/overview.md); the dispatcher in
[../common/civ/civ-engine.md](../common/civ/civ-engine.md); the service block in
[../common/civ/undocumented.md](../common/civ/undocumented.md).

## Ports and settings

| Path | Hardware | Settings (MENU > SET > Connectors) | Notes |
|---|---|---|---|
| [REMOTE] | 3.5 mm mono, single-wire bus; **SCIF2** | "CI-V Baud Rate" (default Auto), "CI-V Address" (A2h), "CI-V Transceive" (ON) | echoes every byte, like every Icom [REMOTE] jack. Scope data never goes out here |
| USB (A) | CP2102N bridge, one of IC1551/IC1571, behind the hub IC1601; **SCIF0** | "CI-V USB Port" (default **Unlink from [REMOTE]**), "CI-V USB Baud Rate" (Auto), "CI-V USB Echo Back" (OFF) | baud and echo apply only when unlinked; linked, it shares the [REMOTE] bus and its 19200 bps ceiling |
| USB (B) | the other CP2102N | "USB (B) Function": OFF (default), RTTY Decode, DV Data | not a CI-V port; GPS data can be copied to it ("GPS Out") |
| [DATA] | 2.5 mm, RS-232C levels through IC2901 MAX3221 | "DATA Function": OFF, RTTY Decode, DV Data, GPS/Weather (default), **CI-V**; "CI-V DATA Baud Rate" (default OFF), "CI-V DATA Echo Back" (OFF) | a true RS-232 CI-V port, unlike [REMOTE]; useful for a controller with a real serial port |
| LAN | LAN8710AI, RJ-45, on the CPU's ETHER | MENU > SET > Network: DHCP (ON), **Network Control (OFF)**, Control/Serial/Audio Port (UDP) 50001/50002/50003, Network User1 (empty); all valid after restart | CI-V frames inside [RS-BA1](../common/civ/rs-ba1.md) packets, not a raw socket; nothing answers until Network Control is on, and a log-in needs a network user (defaults as the emulated E1.50 shows them) |

Settings are from Icom, *IC-9700 Basic Manual* A7508H-1EX-7 (January 2026), pp. 8-16–8-17; ports
from the earlier edition's pp. 68–70 as cited in [../common/civ/overview.md](../common/civ/overview.md).
"USB/LAN→REMOTE Transceive Address" (`1A 05 0128`, 00h–DFh) repeats state onto [REMOTE] for
equipment that listens only there; `1A 05 0129` is the Link/Unlink switch.

**An external GPS on [DATA]** (**confirmed (static)**, read in the code; no receiver has been
connected yet). With DATA Function at GPS/Weather the port is SCIF5, at the GPS Receiver Baud
Rate (4800 or 9600). A 200-byte ring is drained by `0x20211a3c`; `0x2021fae8` assembles sentences
from `$` to CR LF, up to 85 bytes, and `0x2021f1b4` dispatches on the sentence type after checking
the checksum (`0x20222a70`). It accepts **GLL, GGA, RMC, GSA, VTG, ZDA and GSV**. The RMC, GGA and GLL
parsers store into a fix record at `0x20665e48` (time, position, altitude, speed) and a position
record at `0x20668088`, with an unconditional copy at `0x206680b4`; the main position record is
written only while a DV-related state (`0x2020bba0`) reads 0, and RMC updates the fix on every
third accepted sentence (**confirmed (static)**; both records seen initialised in the emulator).
The field offsets inside them are **unknown**. SET `0183`, GPS Time Correct, is the byte
`0x204815f4`.

All four paths are traced in the firmware. [REMOTE] and USB (A) were found first, in the
firmware and in the emulator (icom-emu `machines/ic9700/notes/bring-up.md`, gate 26); the 9700
Emulator session's firmware study of E1.50 then mapped all four, and found the one gate 26 had
missed (icom-emu `machines/ic9700/notes/firmware/04-civ.md` §1, §4, commit `97d124a`):

| Source | Path | UART | Receive path (E1.50) | Mailbox |
|---|---|---|---|---|
| 0 | [REMOTE] | SCIF2 | `civ_remote_rx_byte` `0x2001ec80` | `0x204170b0` |
| 1 | LAN (the serial stream, UDP 50002) | none: the Ethernet controller | the task `lan_civ_rx_task` `0x20202738` | `0x20417788` (larger, for the LAN scope queues) |
| 2 | [DATA], only while "DATA Function" is CI-V | SCIF5 | `civ_data_rx_byte` `0x2001dcf8` | `0x20417540` |
| 3 | USB (A) | SCIF0 | `civ_usb_rx_byte` `0x20020544` | `0x204172f8` |

- **[REMOTE] is SCIF2** (driver E1.50 `0x2001ef00`–`0x2001ff40`). The jack is one wire, so every
  byte the radio sends comes back to its own receiver. The driver sends one byte at a time and
  sends the next only when the echo of the last has come back; an echo that differs is a
  collision, which it answers with an `FC` jam and up to five retries before dropping the frame.
  Before starting a frame it waits for the bus-busy input **P3_0 (CBSY)**, which also raises IRQ2,
  to be idle, and for a back-off of 5, or a pseudo-random 9–20, counts taken from an MTU2 counter
  (**confirmed (static)**, 04 §4).
- **USB (A) is SCIF0** (driver `0x2001ff60`–`0x20022100`). It does not echo unless "CI-V USB
  Echo Back" (`1A 05 0130`) is on. The echo is then made in software: each received byte also goes
  into an 80-byte ring that the transmitter sends back, on SCIF0 only. Its busy input is **P4_8
  (UDBSY)**, with IRQ0. This is now **confirmed on a real IC-9700 (E1.50), 2 Dec 2026**: the
  CP2102N "A" interface (the USB serial device "IC-9700 *serial* A") is the CI-V USB port, and
  `FE FE A2 E0 03 FD` was answered on "A" only — "B" did not answer CI-V, as expected for a
  data-only port (**confirmed (radio)**).
- **The CI-V USB baud registers, read out on the radio.** With "CI-V USB Baud Rate" at **Auto**
  and no PC traffic, SCIF0 sits at SCSMR `0x00` and SCBRR `0xCF` — about 9615 baud at P1φ =
  64 MHz. Set to 115200, it reads SCBRR `0x10` with SCSCR `0x78` (E1.50 firmware with a
  register readout on a real IC-9700 (E1.50), 2 Dec 2026; **confirmed (radio)**). The settled
  speed is also kept as the index at `0x2041753f` (5 = 115200, below).
- **[DATA] is SCIF5, source 2** (**confirmed (static)**, raised from inferred by the study's
  verifier). The SCIF5 driver fills mailbox 2, but the port takes part only while DATA Function
  is CI-V (value 4); with a DV gateway mode active on either band the firmware reports another
  function, so [DATA] CI-V stops in gateway mode. Gate 26 saw SCIF5 feed no mailbox because the
  emulated DATA Function was not CI-V. This page used to say source 2 was "not identified" and
  put [DATA] on SCIF5 only by elimination (see "Disagreements").
- **USB (B) is SCIF1**, carrying data (RTTY decode, DV data), not CI-V (the study's hardware
  table, README §2.1; **confirmed (static)**).

The interpreter serves one frame per main-loop pass, in the order [REMOTE], USB (A), LAN,
[DATA] (**confirmed (static)**, 04 §3).

Neither CI-V port has a fixed speed in the driver: both start at the same divisor, and the
drivers appear to time edges on the busy IRQ with MTU2 to find the controller's rate (**inferred**).
The USB speed they settle on is kept as an index at E1.50 `0x2041753f`, where 5 means 115200.
How the mailboxes reach the dispatcher is in
[../common/civ/civ-engine.md](../common/civ/civ-engine.md), "Transport fan-in"; the pins are in
[hardware.md](hardware.md).

**The settings in the firmware.** The SET-menu descriptors give each CI-V setting's default and
range (04 §5, **confirmed (static)**): [REMOTE] baud 4800, 9600, 19200 or Auto (default Auto);
address `02h`–`DFh` (default `A2h`); USB baud 4800 to 115200 or Auto (default Auto); [DATA] baud
4800, 9600 or 19200. Four of these have **no `1A 05` item**: the [REMOTE] baud rate, the address,
the USB baud rate and the [DATA] baud rate cannot be set over CI-V at all, and `1A 05 0129` (Link
or Unlink) can be read but not set. **`19 00` returns `A2` whatever the address is set to**: it
reads the address descriptor's factory default, not the setting. A controller that has changed
the address must not use `19 00` to discover it.

## Things a controller has to allow for

- **Waking it.** Before `18 01` (power on) the controller must send a run of `FE` long enough for
  the radio to wake: 5, 9, 20, 40, 59 or 119 bytes at 4800, 9600, 19200, 38400, 57600 or 115200
  bps (CI-V Reference Guide A7508-3EX-4, p. 12, note *4). That is about 10 ms at every speed, less
  than the IC-7300's 150 bytes at 115200. In standby both CI-V receivers are off and every IRQ
  is level-triggered, so the first byte's edge on IRQ2 ([REMOTE]) or IRQ0 (USB) wakes the CPU;
  from then on it answers `FA` to everything except `18 01`, which it acks `FB` before powering
  up, and `18 00`, which it acks `FB` and ignores (the standby gate passes only those two; read
  from the code in study 04, **confirmed (static)**; the emulator run tried only `18 01`).
  The first normal reply came 5.7 s (emulated time) after the ack on either port, close to
  Hamlib's 5.5 s (claim 11, **confirmed** in the emulator). The emulator woke with no preamble
  at all, so it cannot say how many `FE` a real radio needs; give it Icom's count.
- **The scope.** `27 00` carries the FPGA's 475-point sweep, amplitude 0–160, in 11 divisions over
  USB and in one over LAN; over USB it needs the port **unlinked** and the CI-V USB baud rate at
  **115200**; over [REMOTE] it is not available at all (guide p. 12, note *8; p. 25). The firmware
  enforces both: `27 11` answers `FA` on USB unless the port's speed index is 5 (115200), and
  is accepted only from the LAN and USB sources. Over USB a sweep is division 1, a 12-byte
  header (centre or fixed, frequency, span), then nine divisions of 50 points and a last of 25
  (claim 15, **confirmed** in the emulator). The sweep comes from the FPGA's scope units almost
  unchanged ([signal-chain.md](signal-chain.md)).
- **`25` and `26` act on MAIN only.** The SUB band's frequency and mode cannot be set this way, and
  in satellite mode the radio answers `FA` (guide p. 12 and p. 24). In the emulator every `25`
  and `26` read and set gave `FA` after `16 5A 01`, as did `07 01` (claim 9, **confirmed**).
  Icom's 1.10 note "CI-V commands 25 and 26 work correctly" fixed a shared callee, not the
  handlers. The firmware study lists the rest of satellite mode's refusals: `07 00` selects VFO
  mode but `07 01` answers `FA`, `0C` answers `FA`, `0F` reads `00`, and `16 5A` (satellite mode
  itself) is refused while transmitting (04 §7, **confirmed (static)**). One consequence for
  Hamlib is under "USB and ham software" below.
- **`07 D1` (select SUB) answers `FA` while the SUB receiver is off** (switched off by holding
  the lower-left dial), and `FB` when SUB is on. The firmware gates it on the Dualwatch flag
  (bit 2 of `0x2047f032`), and the emulator runs the same check: an earlier note that the emulator
  "accepts it, unlike the radio" was a SUB-state mismatch, not a logic difference — GM4BRI's radio
  had SUB off (so it refused), the emulator boots a blank EEPROM with SUB on (so it accepted). With
  SUB driven off, the emulator refuses it too. So both behave identically; a controller should
  still check `07 D1`'s answer rather than assume SUB is selected. **Confirmed (radio, SUB off**,
  GM4BRI's IC-9700, 23 Nov 2026) **and (emulator**, `regress_suboff` on E1.50 and v14, both ports,
  icom-emu `6fcb3c9`).
- **MAIN/SUB, not A/B, at the top.** `07 D0`–`D2` select and swap MAIN and SUB; each band has its
  own VFO A/B beneath. Only `07 D2` can be read (`00` MAIN, `01` SUB); `07 00` and `07 01`
  select VFO A and B but cannot be read back, and `25 00`/`01` give the two VFOs' frequencies
  without saying which is A, so a controller cannot learn the A/B selection (claim 14,
  **confirmed** in the emulator).
- **One band per receiver.** Setting SUB to a frequency in MAIN's band, or the reverse, answers
  `FA`; the radio does not swap the receivers (claim 10, **confirmed** in the emulator).
- **`06` without a filter byte selects FIL2**, whatever the filter was (claim 13, **confirmed**
  in the emulator). Send the filter byte to keep the current one.
- **Band stacks and memories follow the guide.** The `1A 01` reply is the documented format
  (guide p. 15): band code, register, then the memory-content fields, 47 bytes in all; band codes
  `00` and `04` answer `FA` (claim 12, **refuted**: Hamlib called the format undocumented).
  `1A 00` takes groups `01`–`03` and channels 0001–0107, of which 0100–0105 are the program-scan
  edges and 0106–0107 the call channels; `1A 07` takes satellite memories 0001–0099. A blank
  channel answers with `FF` as its select byte (claim 16, **confirmed** in the emulator).
- **No antenna tuner, no ΔTX.** `1C 01` and `21 02` are absent from the table; `1C 02` (XFC) and
  `1C 03` (read TX frequency) are present and documented.
- **Two-byte sub-commands.** `20` and `24` compare two sub-command bytes, as on the IC-705.
- **Escapes.** A data byte of `FA` or above is sent as `FF` and its low nibble. Icom documents
  this for the D-STAR data commands (`22`); in the firmware the D-STAR fast-data copier
  (`civ_put_fastdata`, E1.50 `0x20010320`) and the service window `1A E6` escape, and
  `0x20063590` undoes the escape on the way in (04, **confirmed (static)**). The addresses this
  page used to give, `0x2005c9c4` for a "frame builder" and `0x2005dca4` for an "auto-output
  sequencer", are not CI-V code: the study places them in the unit updater, where `0x2005dca4` is
  `sub_cpu_update` and `0x2005c9c4` scrambles a command frame for the units' bootloader (11 §6,
  12 §2.7; see "Disagreements").
- **Framing as the firmware reads it.** One `FE` is enough to synchronise; the receiver does not
  count them. A frame is at most `0x80` bytes, and anything shorter than four bytes at `FD` is
  dropped. Commands `F0` and above are ignored with no reply; commands above `28`, and `12` and
  `1D`, which have no table entry, answer `FA`. Commands `00` and `01` never get a reply, `FB` or
  `FA`. While a band's DV gateway is in Access Point mode every command answers `FA`, and in DV
  terminal mode `02`, `03`, `14 0A`/`0D`/`12`, NB, ANF, AFC and the `27 1x` scope commands are
  among those refused (04 §3, §7; **confirmed (static)**).
- **Transceive.** A frequency or mode change on the *selected* band, from any source, is
  broadcast as `00`/`01` by the transceive engine (`civ_transceive_engine`, E1.50 `0x20010b00`).
  The port that made the change does not receive the broadcast of it. USB (A) gets broadcasts only
  when it is unlinked from [REMOTE]. The copy to [REMOTE] goes to the "USB/LAN→REMOTE Transceive
  Address" only when the change came from USB, LAN or [DATA], and to `00` otherwise. A port's
  `xx 00 01` "output on" commands switch output on for the port they arrived on, address it to the
  sender, and are not saved (04 §6, **confirmed (static)**). On [REMOTE] a broadcast goes out
  through the same echo-checked path as a reply, so a controller there can collide with it; see
  the overview's note on echo and collisions.
- **Undocumented entries.** `27 13` has set and read handlers in every release since J1.02 and is
  not in the guide; on the IC-9700 it is an empty placeholder that accepts only `00` and always
  reads `00` (04 §7, **confirmed (static)**), though "single/dual scope" is its meaning on the
  IC-705 and IC-7610. `1A 05 0351` arrived at 1.40 and is not in the guide. `1A D0`–`E7` is the
  service block, including `1A D0` (All Reset, **no password**) and `1A D7` (from 1.50: arm a
  write of the Ethernet MAC address; refused when sent over the LAN). Which of these are safe is
  set out in [../common/civ/undocumented.md](../common/civ/undocumented.md), "The IC-9700's
  service block: what is safe"; in short, only `1A D5` and `1A D6` are key-free reads. Do not
  probe the rest on a radio you care about. The `1A E6` row of [civ-commands.md](civ-commands.md),
  "no handler: always NG", understates it: that page is generated from the command tables, where
  the slot's handlers are null, but in adjust mode the dispatcher intercepts `1A E6` before the
  table lookup and uses it as a read and write window on the 206-byte calibration record, a write
  being saved to EEPROM `0x3fd00` (**confirmed (static, E1.50)**; icom-emu
  `machines/ic9700/notes/eeprom-backup.md` at `4b5377b`).

## USB and ham software

A real IC-9700's USB socket is a hub with a CP2102N (two serial ports: USB (A) for CI-V, USB (B)
for data) and a PCM2901 sound card, IC1531 (Service Manual parts list). WSJT-X, fldigi, Hamlib
and satellite programs are set up against that pair. The 9700 Emulator session built the same
pair on the host and ran Hamlib and WSJT-X's decoder against stock E1.50 (icom-emu
`machines/ic9700/notes/usb.md`, bring-up gate 28, commits `adbe41a` and `f85fa21`). What it
established about the radio:

- **Hamlib's model is 3081** (`rigctl -m 3081`). CAT on MAIN and SUB, split on and off,
  satellite mode on and off, and PTT by CAT (`1C 00`) all worked against stock firmware
  (**confirmed (emulator)**, `usb_check.py`, 23 Nov 2026).
- **USB audio is stereo: MAIN on the left channel, SUB on the right.** The sound card's
  receive side carries both receivers at once, so a program picks one by channel (WSJT-X:
  Settings > Audio > Input, Left for MAIN, Right for SUB). Its transmit side is the modulation
  input, mono. The manuals held do not say this, but they give USB no MAIN/SUB choice where the
  ACC socket has one, which a stereo codec carrying both explains, and the service manual's names
  for the codec's inputs (UAFA, UAFB) fit; satellite and WSJT-X operators use the channels this
  way (**inferred**, strongly). In the emulator an FT8 signal fed into MAIN decoded from the left
  channel only and one fed into SUB from the right only, but that shows the emulator's wiring,
  which was built to this reading.
- **MOD Input decides whether USB audio is transmitted.** SET > Connectors > MOD Input has two
  items: DATA OFF MOD (`1A 05 0115`, used in the plain modes) and DATA MOD (`1A 05 0116`, used in
  USB-D, FM-D and the other data modes). Their values are 0 MIC, 1 ACC, 2 MIC,ACC, **3 USB**,
  4 MIC,USB and 5 LAN; 6 is refused. The defaults are MIC,ACC and ACC, so USB audio is **not**
  transmitted until DATA MOD is set to USB once: on the radio, or with `1A 05 0116 03`. Items
  `0112`–`0114` are the three MOD levels, default 50 % (found by reading the `1A 05` items;
  **confirmed (emulator)**). With DATA MOD = ACC under PTT, and with DATA MOD = USB while
  receiving, nothing reached the transmitter.
- **Hamlib cannot read a frequency in satellite mode.** Hamlib 4.6.2 reads the frequency with
  `25 00`, which the firmware answers with `FA` while satellite mode is on (above), so `rigctl f`
  reports "Command rejected". Selecting the band and reading with `03` works, and setting MAIN and
  SUB works. The `FA` is the stock firmware's, as Icom's guide says it should be (A7508-3EX-4,
  p. 12); the fix belongs in Hamlib (**confirmed (emulator)**).
- **Keying** was by CAT (`1C 00`) in the emulator, which has no DTR or RTS lines. A real radio
  can also take SEND, CW keying and RTTY keying from a USB serial port's control lines, under
  SET > Connectors > USB SEND/Keying (each OFF by default; Basic Manual A7508H-1EX-7, Connectors
  menu); that path is not tested here.
- **What the USB sound card carries** is set under SET > Connectors > USB AF/IF Output: AF (the
  default) or a 12 kHz IF (Basic Manual, the same menu). Everything above assumes AF. The LAN's
  separate "LAN Output Select" IF has been measured as a genuine ~12 kHz IF (off-air C4FM decoded
  byte-exact from it); see [signal-chain.md](signal-chain.md). The USB AF/IF switch itself sits in
  the FPGA/codec chain (the PCM2901 is fed by the FPGA, not the CPU) and is not traced.

## The LAN side

The protocol itself (ports, packets, log-in, streams, a full session and what is open) is on
[../common/civ/rs-ba1.md](../common/civ/rs-ba1.md); most of its measurements were made on an
IC-9700. This section keeps to what the firmware shows, statically and, since 23 Nov 2026, running
in the emulator.

**In the emulator** (icom-emu `machines/ic9700/notes/bring-up.md` gate 27; **confirmed (emulator,
E1.50)**). With the RZ/A1H's Ethernet controller and the LAN8710A modelled, E1.50 brings its LAN
up after power-on, polls the PHY's link every 20 ms, and with a link sends DHCP, ARP, DNS and NTP
whatever the settings; it took 10.0.2.15 from QEMU's user-mode network, and the Network menu
shows "DHCP ON (10.0.2.15)". The server on the control port answers only with **Network
Control** on, which is off by default, and logs in a user set under "Network User1" (ID,
password, Administrator). Every item on the Network pages is "Valid after Restart". Once on:

- are-you-there is answered with I-am-here and are-you-ready with I-am-ready, and a breakpoint on
  the dispatcher (`0x2020355c`) sees the client's packet as sent (`lan_probe.py`);
- icom-emu's `icomlan.py` logs in (connection type "FTTH"), receives the capabilities ("IC-9700",
  CI-V `A2`), is granted streams on 50002 and 50003, opens the CI-V stream and reads the
  frequency (145.000.000 MHz) with `03`;
- the unmodified wfview 2.03 logs in, is granted both streams (48 kHz, 16-bit mono each way) and
  gets its `19 00` answered with `A2`, all within about a second of wall time (`wfview_check.sh`,
  run for this page on 23 Nov 2026 against icom-emu `1b724c9`);
- the conninfo comes unprompted, busy 0 and then busy 1, with the holder's name empty and address
  `0.0.0.0` for a network user who is not an administrator;
- a second client, while one holds the streams, logs in and is told busy = 1, and its stream
  request is refused with status error `FF FF FF FD` and ports 0; the holder's two 60 s token
  renewals are accepted (runs for this page).

So CI-V over the LAN reaches the command dispatcher and is answered like the other ports; it
enters as mailbox source 1 through the task `lan_civ_rx_task` (`0x20202738`), which **echoes every
frame back to the client before the address check**, which is why LAN clients see their own
commands; `lan_civ_tx_task` (`0x20202ab4`) sends the replies, the LAN scope queues and the LAN
copies of transceive broadcasts (04 §4, **confirmed (static)**, the echo also checked by the
study's verifier). How to run it is on [emulator.md](emulator.md).

**On the real radio** (IC-9700 session, real-radio LAN run, 23 Nov 2026, not yet in an icom-emu
note). GM4BRI's MIT-licensed clean-room LAN client logged in to his own IC-9700 and saw exactly
what it sees from the emulated E1.50, including the capabilities' CI-V address `A2`. Read-only
commands, and set-then-restore of settings, were checked over the LAN's CI-V stream; nothing was
transmitted. Everything the client did on the radio matched the emulated E1.50; the one apparent
difference, `07 D1` refused with SUB off, turned out to be a SUB-state mismatch between the two
(the radio had SUB off, the emulator SUB on), not a behaviour difference — see above.

**The server in the firmware** (E1.50; icom-emu `machines/ic9700/notes/firmware/10-network.md`
§4, commit `97d124a`, all **confirmed (static)** except where marked). `rsba1_server_start`
(`0x20201890`) reads the three port numbers from the network settings (`0x20662684`), opens three
UDP sockets and starts three tasks named `CtrlUSv`, `AudioUSv` and `SerialUSv`; it starts only
with "Network Control" on (the flag it tests is bit `0x40` of `0x204112bc`; that this is the
menu item is shown by the emulator, not the code). The log-in passcode is scrambled with the same
95-character substitution table and position-dependent rule that the open-source clients
(kappanhang, wfview) use; the table is at `0x203c7434`, and the loop that reverses the scramble is
at `0x20200b38`, with a small getter beside it at `0x20200b2c` that this page once called the
routine. The loop's only callers are in the credential check `rsba1_user_auth` (`0x201ff6c0`),
which compares against the two network users' stored IDs and passwords. The routine at
`0x20200bc0`, earlier called the scramble's wrapper, is not (the study's verifier found it never
touches that table): it mints the 32-bit "radio id" the type-3 arm (`0x202036e8`, off the 8-way
jump table `0x202035f0`) returns. It reseeds the firmware's own LCG (`srand`/`rand` at
`0x202d9b18`/`0x202d9b04`, Thumb) from a RAM word (`0x20410834`) and takes four `rand()` draws,
packing one byte per call big-endian into the result. The id is therefore a per-call pseudo-random
draw, **not** a fixed per-unit value, a table or an EEPROM read (**confirmed (static)** for the
mechanism). What the RAM word holds — a constant or a free-running value — has no writer in the main
image and is still open; an emulator step across two type-3 requests would show whether the id
changes per session. The are-you-there arm stores the minted id as the radio's id for the client.
The full RS-BA1 function map is on [../common/civ/rs-ba1.md](../common/civ/rs-ba1.md) (whose entry
still records the earlier, less precise "seeded with the packet id" reading).

The clients' packet header is the firmware's too (claim 2, **confirmed** statically). The
control-stream dispatcher (`0x2020355c`) reads a 16-byte header of LE32 length, LE16 type, LE16
sequence, LE32 sender id and LE32 receiver id, and the ack builder writes the same layout back
with the length `0x10`. Types 0–7 are an 8-way switch. The type-3 arm calls the scramble wrapper
and answers with a type-4 `0x10` packet carrying both ids, which is the clients' are-you-there
and I-am-here; the log-in proper is a type-0 `0x80` payload, and a type 4 from a client is
dropped (the reading was **inferred** statically, and the behaviour is now **confirmed** in the
emulator; see "Disagreements"). The server has two connection slots (`rsba1_conn_demux`
`0x201fef64`, slots from `0x205b1fb8` at a stride of `0x2048` bytes; the stride `0x2050` given
earlier was one word out, corrected by the study's verifier), but the radio gives its
streams to one client at a time (confirmed on a real IC-9700;
[../common/civ/rs-ba1.md](../common/civ/rs-ba1.md)). In the emulator each slot is taken by the
first are-you-there from a new client id, two such clients that never finish shut out a third
(it gets no answer), and a half-open slot was freed about 70 s of emulated time later. Serial and
audio payloads are capped at 1,364 bytes (`0x554`)
plus an 8-byte header, and the cap is halved for some sample modes (claim 7, **confirmed**
statically for the limit; the 20 ms frame period was not read). The capability record and the
audio rate bitmap are assembled field by field at connect time, so no constant for them exists
to be found (claims 3 and 4); the study has since located the builders, `rsba1_capinfo_build`
(`0x20201400`) and `rsba1_conninfo_build` (`0x2020154c`), without stepping them. On the wire, from a real radio and now from the emulated E1.50, the
record carries "IC-9700", CI-V `A2`, *commoncap* `0x8010` with the MAC, baud 19200 and the rate
bitmaps `01 8B` (48/24/16/12/8 kHz) ([../common/civ/rs-ba1.md](../common/civ/rs-ba1.md)). What
the LAN calls "I/Q" on this radio is MAIN and SUB audio (claim 6).

1.44 fixed an RS-BA1 network delay at standby and power-on by gating a LAN-side call in the power
sequence on a status flag; fast standby cycling with the LAN up is worth testing in any client.

## Disagreements and open points

- **Baud-rate options (resolved).** No manual lists them, and this page took the wake table's six
  speeds as the list. The firmware's descriptors give them per port: up to 19200 on [REMOTE] and
  [DATA], up to 115200 on USB (A), with Auto on [REMOTE] and USB (study 04 §5).
- **The settable address range (resolved).** Not stated by Icom; `02`–`DF` by analogy, now read
  from the address descriptor (04 §5).
- **"CI-V DATA Baud Rate" default.** The Basic Manual (A7508H-1EX-7, Connectors menu) gives
  "Default: OFF"; the study reads the menu descriptor's default as 9600 (index 1) with the options
  4800, 9600 and 19200. Whether index 0 is shown as OFF, or one of the two is wrong, is not
  settled; the page follows the manual for the default.
- **`27 13` dual scope (resolved for the IC-9700).** This page called it unknown, with the IC-705
  and IC-7610 meaning "inferred". The study reads it as a stub that accepts only `00`.
- **CI-V source 2 and the [DATA] path (corrected).** This page said source 2 was "not
  identified" and that SCIF1 and SCIF5 fed no mailbox, and suggested a second RS-BA1 client as
  source 2. The study shows the SCIF5 driver filling mailbox 2 whenever DATA Function is CI-V; gate
  26 ran with DATA Function at its default, GPS/Weather.
- **The "frame builder" and "auto-output sequencer" addresses (corrected).** `0x2005c9c4` and
  `0x2005dca4` came to this page from the CIV-reference analysis. The firmware study places both in
  the updater's unit-programming code (`0x2005dca4` is `sub_cpu_update`, verified as driving SCIF3),
  and names the transceive engine `0x20010b00`. The CIV-reference readings are superseded.
- **`07 D1` with SUB off (resolved 24 Nov 2026).** This page briefly read the radio refusing
  `07 D1` (SUB off) while the emulator accepted it as a divergence. It was not: the two were in
  different SUB states (the radio off, the emulator's blank-EEPROM default on). Driven to the same
  state, both refuse with `FA` (SUB off) and accept with `FB` (SUB on), on the same Dualwatch check
  (`0x2047f032` bit 2), verified by `regress_suboff` on E1.50 and v14. No fix needed.
- **The emulator has CI-V on [REMOTE], USB (A) and the LAN, but no [DATA] path** (gates 26 and
  27; the firmware's [DATA] path is now known statically, above). The claims run on it are marked
  above; the rest, numbered, are in
  [open-questions.md](open-questions.md). Its LAN is QEMU's user-mode network, so anything that
  depends on the real network (ICMP, a second host on the segment, packet loss) is not tested.
- **Two slots and the emulated network.** In the emulator a client retrying from power-on filled
  both slots, because QEMU's network held its packets until DHCP and then delivered them at once;
  a real network would have dropped them for want of an ARP reply. The slot rule is the
  firmware's, the burst the emulator's (gate 27, icom-emu `1b724c9`).
- **How "Auto" baud works** is inferred (edge timing on the busy IRQ); the emulator makes no line
  edges, so its USB speed index stays 0 and has to be set to 5 by hand before `27 11` works.
- **USB (B) and [DATA] (resolved).** They were SCIF1 and SCIF5 only by elimination; the study
  confirms both statically and traces [DATA] to mailbox 2. Neither is yet exercised in the
  emulator.
- **USB audio channels.** MAIN left, SUB right is inferred (strongly) from the hardware and from
  how operators use it; no Icom document held states it, and the emulator was built to it. A
  recording from a real radio with different signals on MAIN and SUB would settle it.
- **What type 3 is.** This page said "type 3 is the log-in, which mints the session token through
  the scramble", after the 9700 session's notes. The arm's reply is the clients' I-am-here, and the
  log-in is a type-0 payload, so it is now read as are-you-there, minting the radio's id for the
  port ([../common/civ/rs-ba1.md](../common/civ/rs-ba1.md), "Inside the firmware"). The firmware
  study settles the minting: a random id from `rand()`, not the scramble (10 §4.4). Its own
  labels call the arm "login/token", which is the earlier reading under another name.
- **Where the scramble is.** This page gave `0x20200b2c`; the 9700 session's function map shows a
  three-instruction getter there and the loop at `0x20200b38`.
- **Two slots against one client.** This page called the two connection slots "RS-BA1's two-client
  limit". The radio gives its streams to one client at a time, as wfview and Hamlib also say;
  what the second slot is for is open; the likeliest reading is a client being told the radio is
  busy. CI-V source 2 is now known to be [DATA], so it is not the second slot's.

## Evidence

| Claim | Source | Confidence |
|---|---|---|
| Settings, defaults, USB (A)/(B), DATA Function | Icom, *IC-9700 Basic Manual* A7508H-1EX-7 (January 2026), pp. 8-16, 8-17 | confirmed |
| LAN ports 50001–50003; [REMOTE] and [DATA] connectors | IC-9700 Instruction Manual (Basic), PDF pages 11, 70, 91–92, as cited in [../common/civ/overview.md](../common/civ/overview.md) | confirmed |
| [DATA] through MAX3221 | IC-9700 Service Manual S-15513XZ-C1, parts list (PDF pages 22, 32), block diagram (PDF page 71) | confirmed |
| `FE` wake counts; scope rules; `25`/`26` MAIN only and `FA` in satellite mode | Icom, *IC-9700 CI-V Reference Guide* A7508-3EX-4 (March 2023), p. 12 notes *4, *8; pp. 24–25 | confirmed |
| `1A 05 0128`, `0129` | A7508-3EX-4, p. 7 | confirmed |
| Table entries, absences, two-byte sub-commands, undocumented entries | [civ-commands.md](civ-commands.md) (all 31 releases read) | confirmed (static) |
| `1A E6` intercepted by the dispatcher in adjust mode, a calibration read and write window | icom-emu `machines/ic9700/notes/eeprom-backup.md` (commit `4b5377b`); `firmware/04-civ.md` §8 (commit `97d124a`) | confirmed (static, E1.50) |
| "Frame builder" `0x2005c9c4` and "sequencer" `0x2005dca4` | internal reverse-engineering notes, via [../common/civ/overview.md](../common/civ/overview.md) | superseded: unit-updater code per icom-emu `machines/ic9700/notes/firmware/11-storage-update.md` §6 and `12-front-usb-io.md` §2.7 |
| Four mailboxes and their receive paths; [DATA] = SCIF5 = source 2 when DATA Function is CI-V; service order; [REMOTE] echo, retries, back-off; USB software echo; LAN echoes each frame; framing limits; dispatch gates; standby passes `18 00`/`18 01`; satellite and DV-terminal refusals; transceive rules and engine `0x20010b00`; escapes; `27 13` stub | icom-emu `machines/ic9700/notes/firmware/04-civ.md` §1–§8 and its verifier table (commit `97d124a`) | confirmed (static) |
| USB (B) on SCIF1 | the same study, `firmware/README.md` §2.1 | confirmed (static) |
| CI-V settings' defaults and ranges; four settings without a `1A 05` item; `0129` read-only; `19 00` returns the descriptor's default `A2` | `04-civ.md` §5 | confirmed (static) |
| CI-V DATA Baud Rate "Default: OFF" | Icom, *IC-9700 Basic Manual* A7508H-1EX-7, SET > Connectors | confirmed (manual); disagrees with the descriptor, see above |
| Hamlib model 3081; CAT, split, satellite mode and CAT PTT; MOD Input items `0115`/`0116`, values, defaults; nothing transmitted with DATA MOD = ACC or while receiving | icom-emu `machines/ic9700/notes/usb.md` and `bring-up.md` gate 28 (commits `adbe41a`, `f85fa21`) | confirmed (emulator) |
| USB audio MAIN left, SUB right | the same note, "How it is built" | inferred (strong) |
| Hamlib cannot read frequency in satellite mode: `25 00` answers `FA` | the same; A7508-3EX-4, p. 12 | confirmed (emulator, guide) |
| USB SEND/Keying and USB AF/IF Output items | Icom, *IC-9700 Basic Manual* A7508H-1EX-7, SET > Connectors | confirmed |
| `07 D1` gated on Dualwatch (`0x2047f032` bit 2): `FA` with SUB off, `FB` with SUB on, radio and emulator alike (no divergence; 23 Nov's apparent one was a SUB-state mismatch); LAN log-in and capabilities (`A2`) on the real radio match the emulator; read-only and set/restore CI-V over the LAN, no transmission | IC-9700 session real-radio LAN run (SUB off), 23 Nov 2026; `machines/ic9700/tools/regress_suboff.py` on E1.50 and v14 (icom-emu `6fcb3c9`) | confirmed (radio, SUB off) and (emulator, both states) |
| RS-BA1 server start, three sockets and tasks, Network Control gate; credential check `0x201ff6c0`; random session id `0x20200bc0`; demultiplexer `0x201fef64`, slot stride `0x2048`; capability and conninfo builders | icom-emu `machines/ic9700/notes/firmware/10-network.md` §4 and its verifier section (commit `97d124a`) | confirmed (static); the gate's identity confirmed (emulator) |
| 1.10 `25`/`26` fix in a shared callee; 1.44 LAN gate | icom-emu `machines/ic9700/notes/firmware-versions-diff.md` §3, §7 | confirmed (diff); meaning inferred |
| Passcode table, scramble loop `0x20200b38` and getter `0x20200b2c`, server region | IC-9700 session test results, 22 Nov 2026, claim 1; the 9700 session's RS-BA1 function map, 22 Nov 2026 | confirmed (static) |
| [REMOTE] = SCIF2, USB (A) = SCIF0; drivers, mailbox sources, `FC` jam, busy inputs P3_0/P4_8 with IRQ2/IRQ0, USB echo setting, standby wake, speed index `0x2041753f` | icom-emu `machines/ic9700/notes/bring-up.md`, gate 26 | confirmed (static + emulator) |
| USB (A) (CP2102N "A") = SCIF0 = the CI-V USB port: `FE FE A2 E0 03 FD` answered on "A" only, not "B" | a real IC-9700 (E1.50), 2 Dec 2026 | confirmed (radio) |
| CI-V USB baud registers: Auto = SCSMR `0x00`/SCBRR `0xCF` (≈9615 baud at P1φ 64 MHz); 115200 = SCBRR `0x10`/SCSCR `0x78` | E1.50 firmware with a register readout on a real IC-9700 (E1.50), 2 Dec 2026 | confirmed (radio) |
| Auto-baud by edge timing | the same gate | inferred |
| SCIF1/SCIF5 = USB (B)/[DATA] by elimination | the same gate | superseded: confirmed (static) by the firmware study, above |
| `25`/`26` and `07 01` `FA` in satellite mode | IC-9700 session test results, 22 Nov 2026, claim 9 | confirmed (emulator) |
| Same-band `05` refused, no swap | the same, claim 10 | confirmed (emulator) |
| Power-on: `FB` to `18 01`, 5.7 s to the first reply, `FA` meanwhile | the same, claim 11 | confirmed (emulated time) |
| `1A 01` format per guide p. 15; 47 bytes; band codes 00 and 04 refused | the same, claim 12; Icom, A7508-3EX-4, printed p. 15 | confirmed (emulator, guide) |
| `06` without filter → FIL2 | the same, claim 13 | confirmed (emulator) |
| Only `07 D2` readable; no A/B read | the same, claim 14 | confirmed (emulator) |
| USB sweep 12-byte header + 9 × 50 + 25; `27 11` speed and source checks | the same, claim 15 | confirmed (emulator) |
| `1A 00` and `1A 07` channel ranges, 67-byte record | the same, claim 16; A7508-3EX-4, printed p. 14 | confirmed (emulator) |
| RS-BA1 16-byte control header, types 0–7, two connection slots | IC-9700 session test results, 22 Nov 2026, follow-up on LAN framing, claim 2 | confirmed (static) |
| Type-3 arm answers with a type-4 reply: are-you-there, not the log-in | the function map, reply builder `0x20203764`; icom-emu `machines/ic9700/notes/bring-up.md` gate 27 | confirmed (emulator, E1.50) for the behaviour; id minting inferred |
| Network menu items and defaults; server only with Network Control on; DHCP, ARP, DNS, NTP regardless; log-in, capabilities, streams, CI-V `03` over the LAN; wfview connects | icom-emu `machines/ic9700/notes/bring-up.md` gate 27 (commits `dfcda2b`, `1b724c9`, `3d89f9d`); `machines/ic9700/tools/icomlan.py` (`e88d1f3`), `lan_probe.py` (`7afd3d0`), `wfview_check.sh` (`d5e1a11`) | confirmed (emulator, E1.50) |
| Slots taken at are-you-there; third client unanswered; about 70 s to free a half-open slot | the same gate (`1b724c9`) | confirmed (emulator, E1.50) |
| wfview 2.03 connects; capability fields; conninfo unprompted with the name empty | runs for this page, 23 Nov 2026: icom-emu at `1b724c9`, `icomlan.py freq`, `wfview_check.sh` (Debian wfview 2.03-2) | confirmed (emulator, E1.50) |
| One RS-BA1 client at a time | [../common/civ/rs-ba1.md](../common/civ/rs-ba1.md) | confirmed (radio) |
| 1,364-byte payload cap, 8-byte header, halved for some sample modes | IC-9700 session test results, 22 Nov 2026, follow-up on LAN framing, claim 7 | confirmed (static); 20 ms period not read |
| LAN "I/Q" = MAIN/SUB audio | IC-9700 session test results, 22 Nov 2026, claim 6 | confirmed (static) |

Credits: the firmware tables are the 9700 Emulator session's and this tree's (`tools/civ_tables.py`);
the fourteen-part firmware study of E1.50 (CI-V, network, storage), the USB work with Hamlib and
WSJT-X, and the real-radio LAN run of 23 Nov 2026 are the 9700 Emulator session's, the last on
GM4BRI's own radio;
the table design is jeskko's IC-7300 work (icom-emu, MIT). The service-block numbering is SQ6EMM's
(MIT). The LAN scramble's first description is nonoo's kappanhang (MIT) and wfview's; the frame
builder and sequencer addresses are GM4BRI's CIV-reference analysis.
