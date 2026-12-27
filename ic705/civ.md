# IC-705 CI-V: transports, address and quirks

The IC-705 speaks standard Icom CI-V at default address **`A4`**, but it has none of the wired
CI-V ports of the larger radios: no [REMOTE] jack and no USB-UART bridge. CI-V reaches it three
ways: the first of the two virtual COM ports on its own USB function, Bluetooth, and the WLAN
(inside Icom's RS-BA1 network protocol; see [../common/civ/rs-ba1.md](../common/civ/rs-ba1.md)). All three end in one dispatcher and one command table, which the firmware has carried almost unchanged through
24 releases: 185 command entries at launch, 190 from 1.30, nothing ever removed.

Every entry the firmware accepts, with Icom's page reference, the release it arrived in and its
data lengths, is on [civ-commands.md](civ-commands.md). Framing, addressing, transceive and the
family comparison are on [../common/civ/overview.md](../common/civ/overview.md); the engine on
[../common/civ/civ-engine.md](../common/civ/civ-engine.md); undocumented commands on
[../common/civ/undocumented.md](../common/civ/undocumented.md). The authoritative command
documentation is Icom's *IC-705 CI-V Reference Guide*, A7560-8EX-6 (January 2023).

## Transports

| Path | How | Settings and notes | Source |
|---|---|---|---|
| USB, virtual COM port A | the RZ/A1H's own USB function behind the TUSB2046 hub; "IC-705 Serial Port A (CI-V)" | CI-V and programming on port A; port B is off by default and can carry decoded RTTY, DV low-speed data, weather data or GPS position output. No baud-rate setting (USB CDC). USB SEND and USB Keying (CW, RTTY) can be put on DTR or RTS of either port | CI-V Guide p. 2; AM p. 9-1; BM p. 8-16 |
| Bluetooth | Hosiden HRM1016 on SCIF4; Serial Port Profile | "Serialport Function": CI-V with echo off (default), CI-V with echo on, or DV data. Bluetooth 4.2, Class 2; profiles HFP, HSP, SPP and "GATT (Serial) over LE" | BM pp. 8-22, 11-3 |
| WLAN | CC3120 on RSPI1; RS-BA1 protocol over UDP | Control Port 50001, Serial Port 50002 (CI-V), Audio Port 50003 (defaults; valid after restart). A client must speak the RS-BA1 protocol ([../common/civ/rs-ba1.md](../common/civ/rs-ba1.md)), not raw CI-V | BM p. 8-24 |
| RS-MS1A (Android) over Bluetooth | uses the CI-V address | | AM p. 14-38 |

The frames from the three transports reach the same table. The USB path to the dispatcher is now
traced and runs in the emulator (below); the Bluetooth path is traced and now also runs in the
emulator (`hw/btmodule.c`, 24 Nov 2026; see "CI-V over Bluetooth"); the WLAN path runs end to end in the emulator (a full RS-BA1 session, [emulator.md](emulator.md)) and its route from the UDP socket into the dispatcher and back is now traced (see "CI-V over WLAN"). BI1BIF traced the byte handler on J1.40, which checks the
destination address against `0x203eaad6` before queueing the frame; the transmit path adds the
`FE FE` preamble; a CI-V transmit request sets bit `0x8000` of the PTT request word (the
microphone uses bit `0x0400`).

## CI-V over USB port A

> **For anyone writing a CI-V client: wait for each answer before sending the next frame.** This
> is prudent, but the mechanism is narrower than first reported, and an independent static
> analysis corrected it. 705E140's normal CI-V output path (`0x2002acf8`) carries **backpressure**:
> while the USB CDC write of one reply is still in flight it holds the next reply pending and sends
> it on completion, so two commands back to back do **not** on their own lose an answer. There *is*
> a path that drops a reply without retrying or reporting it: the low-level sender (`0x2010f340`,
> called from `0x2002a3a4` at `0x2002aa0c`) returns zero without queuing if its in-flight flag
> (`R+9`) is already set or the USB driver refuses the submission, and that caller does not check
> the return. So a reply is lost only when the busy state is inconsistent or a driver submission
> fails, not from back-to-back traffic as such. Either way, waiting for each reply avoids the
> failure path. **Refuted as originally stated; the conditional discard is confirmed (static).**
> Sources: an independent static analysis of 705E140, 24 Nov 2026, agreeing in part with
> the earlier reading relayed by the 705 Emulator session. Whether other releases differ is not
> checked.

The IC-705's "COM port" is not a UART. The RZ/A1H's own USB0 runs in function mode behind the
TUSB2046 hub, and the firmware's USB device stack presents two CDC-ACM functions; CI-V is the
first. Since 22 Nov 2026 the emulator runs that stack: icom-emu's `hw/rza1/usb.c` models the
function controller and a built-in host enumerates it as a PC would, so CI-V bytes reach the
radio through Icom's own USB driver rather than around it (see [emulator.md](emulator.md)). What
follows was read from E1.40 (`705E140`) in that run.

**The hardware.** There is no USB-UART bridge: the port is the RZ/A1H's **USB0** module (base
`0xE8010000`) in function mode, behind the TUSB2046 hub, which runs at USB 1.1 full speed. Its
interrupt is USBI0, GIC ID 73. The firmware moves every byte through the FIFO ports by programmed
I/O; no DMA channel is involved. USB1 (`0xE8207000`) is not used for CI-V. The PCM2901E sound
card is a separate device on the same hub, not part of USB0. Two signals mean "cable in": the
USB stack waits on USB0's own VBUS status bit (read in `0x2024617c`, polled very often during
boot), while P3_9, a GPIO pulled low by VBUS through Q1251, belongs to the power management
(charging, and the deep-standby wake decision at power-off). CI-V needs only the first (IC-705
static reading, 705E140, 24 Nov 2026; Renesas R01UH0403EJ0700 Rev. 7.00, chapter 29, Table 7.3).
Open705 explains why that VBUS bit comes late: USB0's `VBUS0` pin is fed from the hub's
downstream-port power switch, so it rises only after the host has configured the hub, and the
hub and codec supply itself (`UPWS`, P7_13) is switched on by stock only while P3_9 shows a cable
([SM], [FW]; Open705's claim; not independently checked). Open705 reads the hub's ports as 2 for
USB0 and 4 for the codec, where [hardware-reference.md](hardware-reference.md#5-interface-hardware)
has 4 and 1; see there. Its own USB0 driver, run against Windows 11 on a real radio, needed the
same FIFO byte-lane rule this project traced in stock and a driver-set DATA1 toggle after SETUP
(details on [firmware-implementation.md](firmware-implementation.md#6-usb-audio-wlan-and-serial-interfaces);
**confirmed (radio)**, measured on a radio by the Open705 project; source: Open705 (MIT), va3bpf,
`docs/card.md`, `src/drivers/usb.c`, commit 4fc97be).

**What the radio presents.** The firmware raises D+ about 6.2 s into the emulated boot (VBUS is
present from power-up) and is configured by 6.35 s.

| Item | Value |
|---|---|
| Device | USB 2.0, full speed, class `EF/02/01` (interface association), VID `0C26` (Icom), PID `0036`, EP0 64 bytes |
| Descriptors in the image | placeholders with VID `0F68` at `0x20369b68`; `0x2010f1c0` sets the real VID and PID through a setter (`0x2010efd4`) before enumeration, so the IDs cannot be read from the image |
| Configuration 1 | 141 bytes, four interfaces, self-powered in the template: two CDC-ACM functions of 66 bytes each, each an IAD (class `02/02/01`), a communications interface (call management, ACM with line coding and serial state) with a 16-byte interrupt notification endpoint (`83`, `86`, interval 16) and a data interface (class `0A`) |
| Strings | device iManufacturer 1, iProduct 4, iSerialNumber 3; every iFunction and iInterface 0, so "IC-705 Serial Port A (CI-V)" comes from Icom's Windows driver, not the descriptors. A 30-character string is copied into a UTF-16 buffer at run time, probably the serial number (inferred) |
| Function 0, "IC-705 Serial Port A (CI-V)" | bulk OUT EP1, bulk IN EP2 |
| Function 1, "Serial Port B" | bulk OUT EP4, bulk IN EP5; RTTY decode, DV data or GPS output, by the USB (B) Function setting (`1A 05 0133`) |
| High-speed variants | present in the templates (512-byte bulk endpoints), unused at full speed |
| Pipes the driver chooses | EP1 OUT on PIPE1 (bulk, continuous mode, SHTNAK, two 1 KiB planes); EP2 IN on PIPE2 (512-byte planes); notifications on PIPE6 and PIPE7 (interrupt); function 1 on PIPE3 and PIPE4 |

**Enumeration, as the firmware answers it** (705E140, emulator). After the host's bus reset:
GET_DESCRIPTOR for the device (64 bytes, then 18 once addressed); SET_ADDRESS, which the USB0
hardware handles by itself, so the firmware never sees it; the configuration descriptor, 9
bytes and then all 141; SET_CONFIGURATION 1; then two CDC class requests to the CI-V function's
communications interface, SET_LINE_CODING (any rate is accepted; it means nothing on USB) and
SET_CONTROL_LINE_STATE. No string descriptor was requested and nothing failed; whether the
firmware answers one is not established. The firmware finishes each control transfer's status
stage itself.

> **Assert DTR only, not RTS.** USB SEND and USB Keying (`1A 05 0125`–`0127`) can map either
> line to PTT or CW keying. They are off by default, but on a radio where they are set, a host
> that raises RTS (or DTR) on opening the port keys the transmitter.

**From the USB packet to the dispatcher** (E1.40):

1. The driver arms PIPE1 for one transaction (PIPE1TRN = 1, TRENB), reads the packet from the
   D0FIFO port 32 bits at a time by programmed I/O (no DMA), then reads PIPE1TRN back; 0 means
   the transfer has ended.
2. The CDC layer keeps one packet per function at `0x20403424 + 0x50 × n` (data from `+12`, count
   at `+0x4c`); `0x2010f6c8` hands it over and clears it.
3. `0x2002a050` copies the packet into a 256-byte ring at `0x203899ec` and feeds each byte to
   `0x20029ea0`, a per-port frame assembler (state at `0x20389660 + 0x38c × port`).
4. A port arbiter (`0x2001b894`) picks the ready port and calls the shared dispatcher, whose entry
   is `0x2001b648` (the earlier reading `0x2001b688` is an instruction inside it), reading the
   opcode tables at `0x202daa00`/`0x202dab48`.

Several frames in one packet, and a frame split across packets, both work: the assembler works on
a byte stream.

**From the dispatcher back to the PC** (705E140; static, with the multi-packet case seen in the
emulator). The CI-V output code finds a reply's length by scanning from its `FE FE` to `FD`,
giving up after `0x80` bytes, and calls the CDC write, `0x2010f340(buffer, length, function)`.
That write returns 0, doing nothing, if the device is not configured **or the function's previous
write is still in progress** (the busy flag at `+9` of the packet record above); otherwise it
starts the transfer in the USB stack and sets the busy flag. `0x2010f3cc` reports whether a write
is still busy. The firmware fills PIPE2 a 64-byte packet at a time, and a 122-byte `1A 00` reply
arrived intact as two packets. A host should also keep reading the other IN endpoints (the
notification endpoints and port B's bulk IN), or the firmware may wait on a full buffer there.
Not established: which FIFO port PIPE2 uses, and whether a reply that is an exact multiple of 64
bytes is followed by a zero-length packet. That low-level "returns 0 while busy" is not by itself
the lost-reply case: the ordinary output caller (`0x2002acf8`) holds a reply pending while the
previous write is in flight and sends it once the write completes. A reply is lost only on the
failure path described in the warning above (an inconsistent busy flag, or the driver refusing the
submission), where the caller does not retain the reply.

Bluetooth frames take a different route: the SCIF4 receiver posts whole frames, via
`0x20014934`, to `0x20388b62`, so USB bytes are assembled into frames by the main firmware and
Bluetooth frames arrive already framed.

## CI-V over Bluetooth (SCIF4)

The Bluetooth module, a Hosiden HRM1016 (CSR8670), runs the whole Bluetooth stack itself; the
main CPU talks to it over **SCIF4**, TxD4 on P7_1 and RxD4 on P7_2, at 76,923 baud 8N1 (BRR 25 at P1φ 64 MHz; earlier editions said 38400) without
flow control (705E140; static, with an emulator log, not end to end):

- **Start-up.** Initialised at `0x2001454c`; interrupt IDs 237–240 (handlers: transmit
  `0x200143e4`, receive `0x20014460`, error `0x20014338`). Only if Bluetooth is on in the
  settings: BTRST (P4_11) low, BTPWS (P4_10) high, BTRST high, and the first frame about 2 s
  later. With no answer the radio powers the module down again after a few seconds, and boots
  normally either way.
- **The host-to-module protocol** uses a vendor framing addressed to `F1`, the module's control
  address: `FE F1 <command> [arguments] FD`, with no checksum and no CI-V address pair. It is
  neither HCI nor BCSP. The command set is now modelled in the emulator (`hw/btmodule.c`; an
  independent static analysis, 24 Nov 2026, icom-emu,
  confirmed in the emulator):

  | Command | What the main CPU asks | Reply / effect |
  |---|---|---|
  | `00` | idle / status poll | `00` when not busy; `0x2000f4cc` waits for this before shutdown |
  | `01` | enable Bluetooth | `00`; the module records the requested enable value |
  | `0C` | read paired devices | empty is `00 00`; a record carries index, total, kind, address, class and a 16-byte name |
  | `0E` | read a remembered peer (slot `00`/`01`) | `01 <slot>` means none; the success form is `00 <slot> <address[6]>` |
  | `0F` | read local name | the 16-byte name, default `ICOM BT(IC-705)` |
  | `12` | read local identity | address, class and the 16-byte name |
  | `13` | set local name | `00 00`; the firmware first sends `ICOM BT(IC-705)` |
  | `18` | four profile-configuration bytes | no arguments (`FE F1 18 FD`) |

  The module reports asynchronous **events** on the same link: `15` reset-complete (about 50 ms
  after BTRST is released), `16` an incoming connection (carrying the peer address), `1F`
  serial-open and `20` close.
- **The send-ready gate.** `P5_8` must read high before the main CPU sends CI-V to the module;
  it is the module's send-ready / CTS line (its net name is not confirmed, only the behaviour).
- **Receive routing.** `0x20015a74` starts a new frame at every `FE`, and `0x20015a1c` routes
  it by address: `F1` to the module-control handlers (`0x200158a0`); `EE` is re-sent on port 2;
  **any other address**, which is a CI-V frame from a phone or PC app, has its radio address
  stripped and is posted whole to the mailbox `0x20388b62` via `0x20014934`, from where it
  reaches the same command table and its reply is placed at `mailbox+0x82`. For replies to be
  queued the data-peer address at `0x20387434` must have been set by a `16` connect event;
  until then `0x200107b8(1)` blocks them.

USB is the simpler route for PC software: it needs no module handshake and is what Hamlib, flrig
and WSJT-X expect. The source for this section is the IC-705 static reading of 705E140,
24 Nov 2026 (relayed by the 705 Emulator session), which agrees with the earlier claim 1 result
(below).

**What was checked.** icom-emu `machines/ic705/tools/civ_check.py` boots E1.40 with the port on a
socket, acting as controller `E0`, and passed 21 of 21 checks on a faster host (22 Nov 2026):

- every byte from the radio parsed as a CI-V frame, `FE FE <to> <from> … FD`;
- `19 00` returns `A4`;
- `03` and `04` read the main screen's 14.100.000 MHz USB;
- `05` to 7.074 MHz answers `FB`, `03` reads it back, the new value appears in RAM where the old
  one was, and the frequency readout on the screen changes;
- `1A 00` on a call channel returns a frame longer than one 64-byte USB packet, so
  replies span packets correctly;
- the undocumented reads `1A D5`, `D6`, `D8` and `E4` (those with a read handler and no set
  handler) give well-formed answers; the set-only `D3` and `D7` were not sent;
- community claim 6 (`26` cannot set WFM): see below.

The host stand-in sends SET_CONTROL_LINE_STATE with DTR on and RTS off, because USB SEND and USB
Keying can be mapped to either line; nothing was keyed. While the port is connected the main
screen shows a "USB COM" icon above the battery. Serial Port B is not bridged (one function per
controller), and the USB audio codec, a separate device on the hub, is not modelled. Hamlib's
route (`rigctl -m 3085` on a pty, via `-chardev pty` or socat) is documented in the notes but no
Hamlib run is recorded.

## CI-V over WLAN (RS-BA1, Serial port 50002)

The WLAN path runs end to end in the emulator (a full RS-BA1 session, [emulator.md](emulator.md)),
and the route from the UDP socket to the shared dispatcher and back is now traced (the 705 Emulator
session's reading of 705E140, 27 Dec 2026, static with the session run in the emulator). CI-V on the
WLAN travels inside RS-BA1's own serial stream on the Serial port (50002, default); the RS-BA1
wrapper itself is on [../common/civ/rs-ba1.md](../common/civ/rs-ba1.md).

**From the socket to the dispatcher.** A SimpleLink `RECVFROM` (op `0x100b`) completion in the
driver's receive engine (`0x20253498`/`0x2025392c`, SimpleLink task `0x20251f2c`) wakes Icom's UDP
task (`0x201f950c`, priority 198), which reads the datagram with `sl_RecvFrom` (`0x2025702c`) into
the buffer `0x205d86f0`, hands it to `0x201fa2d4` and the common RS-BA1 UDP parser `0x201fb148`
working on the serial session context `0x2052df48`. A type-0 data packet goes through the reorder
queue (`0x201f6aa8`/`0x201f68cc`; ring `0x2056af20`, 128 slots of 16 bytes), so out-of-order
datagrams are re-sequenced.

The serial receive task (`0x201fa334`, priority 183) unwraps each RS-BA1 serial record at
`0x201fa3f0`: a little-endian length, a 256-byte cap, and a type whose bit 0 marks data. The
outgoing-envelope marker `0xC1` is *written* on the transmit side, not tested here (a `0xC0` record
takes no dispatch path). From `0x201fa45c` it assembles `FE … FD` CI-V frames out of the record's
bytes.

**The echo is sent before the address is checked, and unconditionally** (`0x201fa588`–`0x201fa5e4`):
every assembled frame is echoed back to the LAN client whatever the CI-V USB Echo Back setting is —
that setting governs only the USB port. Only then (`0x201fa60c`–`0x201fa634`) is the destination
address checked, and a frame addressed to the radio copied into the **LAN mailbox** `0x20388881`
(ready flag at `+0`, input at `+1`, length at `+0x81`).

**One dispatcher, three sources.** The selector `0x2001b910` writes the source code **2** (LAN) to
`0x203800c9`, copies the LAN mailbox's input into the shared input buffer `0x203892d8`, and calls the
dispatcher. All three transports meet at the port arbiter `0x2001b894` and the dispatcher entry
`0x2001b648` (range-checked at `0x2001b688`, the instruction given earlier as the entry), reading the
opcode tables `0x202daa00`/`0x202dab48`:

| Source | Code | Mailbox | Fed by |
|---|---|---|---|
| USB port A | 1 | `0x20388673` | `0x2002a050` → frame assembler `0x20029ea0` |
| WLAN | 2 | `0x20388881` | the serial receive task above |
| Bluetooth | 4 | `0x20388b62` | `0x20014934` |

So **only Bluetooth posts to `0x20388b62`**: the "shared CI-V input queue" of the earlier claim 1
reading is the Bluetooth mailbox alone, and USB and WLAN each have their own (resolving the "shared"
doubt below).

**The answer goes back by the source code, never by the CI-V address.** For source 2 the reply
builder `0x2001ba14` places the answer at `0x20388903` (pending flag and length at `0x20388983`); the
serial transmit task `0x201fa6c8` takes it at `0x201fa774`, wraps it at `0x201fa7d8`, and sends it
with `sl_SendTo` (`0x20256f50`, op `0x940d`) to the UDP peer held in the session context (IPv4 at
`+4`, ports at `+8`/`+0x0a`). The CI-V controller address in the frame plays no part in choosing the
transport.

**Transceive over the WLAN.** The serial transmit path (`0x201fac84`) sends an unsolicited
transceive frame to the LAN client when CI-V Transceive is on (`0x203eaad7`) and a LAN session is
active (`0x20530094 == 1`); in the emulator a dial change starts and stops the frames (confirmed
(static), with the behaviour seen in the emulator).

**Scope output over the WLAN.** With the band scope running (`27 10 01` / `27 11 01`), the WLAN
sends each sweep as a **single** `27 00` frame — one division, 497 bytes carrying 475 one-byte
levels — in a 518-byte UDP datagram, about **30 sweeps a second**. Over USB the same sweep is split
into 11 division frames (22 + 9 × 60 + 35 bytes) at about **4.1 sweeps a second**; the WLAN rate is
not throttled to the USB rate. The producer copies the waveform into `0x20388986` at `0x2001ca90`,
flagged at `0x20388985`, and the LAN waveform is sent independently of CI-V Transceive. (The band
scope's data stream from the FPGA is on [signal-chain.md](signal-chain.md#the-digital-audio-and-data-paths).)

## Address and identity

- Default **`A4`**; settable, range not stated in the manuals (`02`–`DF` assumed by analogy).
- `19 00` returns the address, which is how Hamlib and wfview tell an IC-705 from an IC-9700
  (`A2`) on a shared bus.
- The address is a settings item, and Load Setting offers it as a separate option, so a settings
  file from another radio can change it.
- The model code in the service passwords is **SX-4075**.

## Radio-specific notes

- **Two-byte sub-commands** for `20` and `24`, as on the IC-9700: the table's sub-command length
  byte is 2 for those, and the lookup compares both bytes.
- **`F0` and above** are dropped without a reply.
- **`08 A0`** (memory group) and the `0E` ΔF span codes (`A1`–`A7`, through the fallback row) are
  IC-705 additions to the family set.
- **`1C 01`** (tuner) is present, for the AH-705.
- **Scope output** (`27 00`) goes over USB or WLAN; the CI-V Guide describes both.
- **Growth:** `1A D3`, `1A D7`, `1A D8` at 1.20; `27 20` at 1.24 (with the RS-BA1 scope); `1A 0C`
  (DV Repeater Monitor) at 1.30, in both E and J, although the export notes announce the feature
  only at 1.32. The `1A 05` SET menu grew to 386 items, one more (`0386`, from 1.30) than the guide
  lists.
- **The service block** `1A D0`–`D3`, `D5`–`D8`, `E0`–`E7` is the largest in the family (16 codes).
  `1A D0` resets the settings **without a password**, and SQ6EMM wiped his own radio by probing
  the block; `1A E0` with `SX-4075 Adjust` opens the alignment menu. See
  [eeprom.md](eeprom.md) and [../common/civ/undocumented.md](../common/civ/undocumented.md)
  before sending anything in that range.
- **The 1.30 change to `1F 01`** (DV transmit call signs: from 1.30 the UR call sign can be set
  alone, without the others) is one of the few
  handler changes Icom's notes mention; the code comparison finds 8 handler changes at 1.30 and up
  to 20 at 1.20, mostly scope (`27 14`–`1E`).
- **Emulated over USB and Bluetooth.** The `icom-ic705` machine has CI-V on USB Serial Port A
  (above) and, since 24 Nov 2026, over Bluetooth: `hw/btmodule.c` models the module behind SCIF4,
  the `FE F1` control set and one already-paired data peer whose CI-V frames reach the dispatcher.
  WLAN CI-V now runs too, when the CC3120 model is bridged to the host: a full RS-BA1 session
  with a CI-V round trip completes (see [emulator.md](emulator.md) and
  [../common/civ/rs-ba1.md](../common/civ/rs-ba1.md)). Earlier versions of this page said WLAN
  CI-V was not emulated.

### What the community claims came to

Five community claims about CI-V on the IC-705 were tested against E1.40, statically and in the
emulator (IC-705 session test results, 22 Nov 2026, claims 1, 2, 4–6; the table is in
[open-questions.md](open-questions.md)):

- **Bluetooth is a module talking to the radio, not a stack in the radio.** The main CPU drives
  the HRM1016 over SCIF4 (76,923 baud 8N1) with vendor control frames in CI-V framing, addressed to
  `F1`. Received frames to any address other than `F1` or `EE` join the same CI-V input queue the
  other transports feed, which is how Bluetooth CI-V reaches the dispatcher.
- **BLE pairing frames to `F1`** (`61`–`64`, from K7MDL2's example) are not handled by the radio's
  firmware: its `F1` handler takes the next byte as a module command, and nothing compares
  `61`–`64`. If a phone sends those frames, the module deals with them itself. The BLE service
  UUID is in no update image. **Partly** right.
- **RS-BA1.** Ports 50001–50003, "ICOM_VAUDIO", the connection type, a 16-byte UUID-form GUID
  whose last six bytes are the "MAC Address" setting, and the packet lengths are in the code;
  see [../common/civ/overview.md](../common/civ/overview.md). The full session is now
  **confirmed (emulator)** end to end (27 Dec 2026): a from-scratch client logged in, took the
  token and the capability record, opened the stream, and read then set the frequency
  (14.100 → 14.285 MHz) on the LCD, with 48 kHz mono 16-bit audio carried in paired fragments
  and the CI-V address `A4` at offset 148 of the wrapper; the field-level layouts are on
  [../common/civ/rs-ba1.md](../common/civ/rs-ba1.md). **No I/Q path appears in the capability
  record or the stream setup** (negative result): the ARM LAN server has no I/Q negotiation,
  endpoint or producer — **confirmed (static)** — so what the "WLAN AF/IF Output" menu offers is the
  12 kHz IF audio stream, not I/Q (see [signal-chain.md](signal-chain.md#what-the-wlan-stream-carries-no-iq-on-the-arm-side)). The SHARC side is not yet examined, so gap C4 in
  [open-questions.md](open-questions.md) stays open for that.
- **`26` and WFM.** `06` and `26` end in the same mode setter, and no `26`-specific refusal of
  WFM was found before it. Over USB in the emulator, `26 00`, `26 01` (the unselected VFO) and
  `06` all set WFM on E1.40, at 98 MHz and at 14.1 MHz alike, so the claim does not hold for
  E1.40 (**refuted**, emulator; icom-emu commit `0f011a8`). Note that WFM was accepted at
  14.1 MHz, outside the 74.8–108 MHz WFM range. See
  [../common/civ/command-reference.md](../common/civ/command-reference.md).

## Transverter mode under SQ6EMM's firmware

SQ6EMM's builds add transverters TRV1–TRV8 and promise "CI-V frequency read/write in RF terms"
([../common/modding/sq6emm.md](../common/modding/sq6emm.md)). Tested on his v14 E in the
emulator over USB port A, with TRV1 set from its menu (RF 2400 MHz, IF 432 MHz) and active, only
the read half holds, and not in the IC-705's format (IC-705 session test results (forum claims),
22 Nov 2026, claims 4–7 and 17; icom-emu `machines/ic705/notes/forum-claims.md`, "Transverter mode
over CI-V and on the screen", commit `d7ab8c8` on main):

| What | Stock IC-705 | v14 with a transverter active |
|---|---|---|
| `03` (read frequency) | 5 BCD bytes, 1 Hz | **RF terms, always 6 bytes** (the IC-905 form), even at 1296 MHz; **100 Hz resolution**: the lowest byte is always `00`, so 2400.040.97 MHz reads as 2400.040.900. Correct otherwise, to all 12 digits at 122250 MHz |
| `05` (set frequency) | 5 bytes | **IF terms only.** RF terms are refused with FA, in 5- and 6-byte form alike (`05 00 70 56 00 24 00`, PA5DJ's IC-905-style frame, gets FA, not silence); IF terms are accepted and the screen shows the matching RF |
| `00` (transceive frequency frame, sent to the radio) | — | `00 00 70 56 00 24` (RF terms): no reply, as for any `00`, and the frequency did not change |
| Unsolicited broadcasts (transceive, to `00`) | 5 bytes | **IF terms, 5 bytes**, as stock: after each dial step the radio sent 432.040.710, .720 … |

So a program using an IC-705 profile gets a 6-byte reply it does not expect, and the broadcasts
it follows report the IF. SQ6EMM's own set-up, Hamlib's IC-905 model with the address changed
(mikrofale.cafe thread 1296, #41), parses the 6-byte reply but still gets 100 Hz steps, and
IF frequencies from the broadcasts if transceive is on. Users found HRD and WSJT-X confused in
transverter mode (#39, #40), and a logger can record the wrong frequency. For a sked or a spot,
take the RF frequency from `03`, not from the screen: the screen's RF readout can leave stale
digits after a step across a kHz boundary and loses its first digit from 100 GHz up, while
`03` stays right (see [../common/modding/risks.md](../common/modding/risks.md)).

Apps on the radio have no CI-V call in the public ICAP API (`icap.h`, icap-sdk `3e3af4c`).
Podly27's SAT.app shows CI-V states, by a route that was not identified (claim 17).

## Disagreements and open points

- **The fan-in path** from WLAN to the dispatcher is now traced, like the USB and Bluetooth paths
  (see "CI-V over WLAN"). The WLAN serial stream's handler `0x201fa2d4` works on the RS-BA1 serial
  packet's `FE`/`FD` frame; `0xC1` is *written* there as the outgoing serial-envelope marker rather
  than tested on input (corrected from the earlier "checks the `0xC1` byte"). The assembled frame
  goes through the LAN mailbox `0x20388881` and the source-2 selector `0x2001b910` to the shared
  dispatcher `0x2001b648`.
- **Two frames back to back (corrected 24 Nov 2026).** The receive side handles several frames per
  USB packet (the assembler is a byte stream), and two frames in one write get two replies in
  order. An earlier reading held that the second reply was lost while the first was still being
  sent; an independent static analysis showed the ordinary output caller (`0x2002acf8`)
  instead holds the second reply pending and sends it on completion. The lost-reply case is the
  narrower failure path in the warning at the top of this page. This page follows the corrected
  reading and still advises waiting for each reply.
- **"The shared CI-V input queue" at `0x20388b62`** (**resolved**). The claim 1 result named it the
  queue all transports feed. In fact each transport has its own mailbox — USB `0x20388673`, WLAN
  `0x20388881`, Bluetooth `0x20388b62` — and only Bluetooth posts to `0x20388b62`. All three meet
  instead at the dispatcher `0x2001b648` through the per-source selector, so "shared" was wrong for
  the mailbox and right only for the dispatcher (see "CI-V over WLAN").
- **Which ports use the frame assembler.** Its state is indexed by port, so more than one
  transport goes through it; which besides USB port A (port B is the likely other) is **unknown**.
- **No SCIF carries USB CI-V** (**confirmed**, emulator): USB data reaches the dispatcher from
  the USB FIFO, as above. SCIF0, SCIF1 and SCIF5 are now identified and none of them carries CI-V:
  SCIF0 is unused, SCIF1 is the external AH-705 tuner link and SCIF5 is a DV-check diagnostic output
  (see [hardware.md](hardware.md#buses-at-a-glance)).
- **Behaviour against a real PC.** The emulator's host enumerates as a PC driver would but does
  not read string descriptors and sends one packet per pipe per 1 ms frame; a real host's timing
  and requests have not been compared.
- **`1A 05 0386`** and **`EX-4255`** are unexplained (see [civ-commands.md](civ-commands.md)).
- **SQ6EMM's "CI-V frequency read/write in RF terms"** (his release notes) against the emulator
  on v14 E: the read works, in 6 bytes at 100 Hz; the write is refused (claims 5 and 6). Only
  v14 E was tried; other releases and the J build were not.

## Evidence

| Claim | Source | Confidence |
|---|---|---|
| Default address `A4`; transceive; USB echo; two virtual ports and USB (B) functions | IC-705 Basic Manual A7560D-1EX-6, p. 8-16; IC-705 CI-V Reference Guide A7560-8EX-6, p. 2 | confirmed |
| `1F 01` change at 1.30 | Icom Japan E1.30 release page (firmware_driver/3652) | confirmed |
| USB keying on DTR/RTS | IC-705 Advanced Manual A7560-7EX, p. 9-1 | confirmed |
| Bluetooth Serialport Function options | Basic Manual p. 8-22 | confirmed |
| Bluetooth 4.2, profiles | Basic Manual p. 11-3 | confirmed |
| WLAN UDP ports 50001–50003 | Basic Manual p. 8-24 | confirmed |
| RS-MS1A uses the CI-V address | Advanced Manual p. 14-38 | confirmed |
| No bridge; USB0 function | [../common/hardware/peripheral-map.md](../common/hardware/peripheral-map.md); icom-emu `hw/rza1/usb.c` (commit `f1a357b`) | confirmed (emulator) |
| `VBUS0` from the hub's port power, `UPWS` on P7_13, hub port numbers, byte lanes and DATA1 on a radio | Open705 (MIT), va3bpf, `docs/card.md`, `docs/ic705/IO_MAP.md`, `src/drivers/usb.c`, commit 4fc97be | driver behaviour confirmed (radio), measured on a radio by the Open705 project; wiring Open705's claim; not independently checked |
| Bluetooth module on SCIF4 | IC-705 Service Manual Addendum S-15707XZ-C1, PDF page 45; [../common/hardware/peripheral-map.md](../common/hardware/peripheral-map.md) | confirmed |
| SCIF4 vendor protocol to `F1`; other addresses to the CI-V queue; no `61`–`64` handling | IC-705 session test results, 22 Nov 2026, claims 1 and 2 | confirmed (static and emulator) |
| RS-BA1 ports, capabilities record, GUID, packet lengths | IC-705 session test results, 22 Nov 2026, claim 4 | confirmed (static); layouts not mapped |
| I/Q over the LAN: the ARM LAN server has no I/Q negotiation, endpoint or producer (control `0x201f8344` handles only requests `0100`–`0105`; stream handler `0x201f78c4` has no stream-type selector) | IC-705 session test results, 22 Nov 2026, claim 5; the 705 Emulator session's reading of 705E140, 27 Dec 2026 | no I/Q on the ARM side confirmed (static); SHARC side open (gap C4) |
| `26 00`, `26 01` and `06` all set WFM, at 98 and 14.1 MHz (E1.40) | icom-emu commit `0f011a8`; `machines/ic705/tools/civ_check.py` (21/21) | confirmed (emulator) |
| CI-V over USB port A in the emulator; checks passed | icom-emu `machines/ic705/notes/bring-up.md` ("CI-V over USB", commits `e3b8028`, `0f011a8`); `machines/ic705/tools/civ_check.py` (docstring) | confirmed (emulator, a batch runner) |
| Enumeration: VID `0C26` PID `0036`, two CDC-ACM functions, endpoints, pipes; placeholder descriptors | icom-emu `machines/ic705/notes/bring-up.md` ("CI-V over USB"), commit `e3b8028` | confirmed (emulator) |
| USB0 base, GIC 73, programmed I/O, VBUS status and P3_9; run-time VID/PID setter; configuration 141 bytes, four interfaces; enumeration order; status stage | IC-705 static reading, 705E140, 24 Nov 2026 (relayed by the 705 Emulator session); Renesas R01UH0403EJ0700 Rev. 7.00, chapter 29 and Table 7.3 | confirmed (static); enumeration confirmed (emulator) |
| Reply path: length scan, CDC write `0x2010f340` refusing when busy, busy query `0x2010f3cc`; 122-byte reply in two packets | the same | confirmed (static); multi-packet reply confirmed (emulator) |
| Output caller `0x2002acf8` defers a reply while the previous write is in flight (back-to-back does not drop); a reply is lost only on the `0x2010f340` busy/failure path, uncaught by `0x2002a3a4` | an independent static analysis of 705E140, 24 Nov 2026; in part the 705 Emulator session's relay | back-to-back loss refuted; the conditional discard confirmed (static) |
| DTR/RTS keying risk; USB (B) Function item | the same; IC-705 Advanced Manual A7560-7EX, p. 9-1 | confirmed |
| Bluetooth on SCIF4: init, interrupts, power-up order, `F1` protocol, routing by address | the same; IC-705 session test results, 22 Nov 2026, claim 1 | confirmed (static), with an emulator log of the start-up |
| WLAN serial handler `0x201fa2d4`: works on `FE`/`FD`; `0xC1` is written as the outgoing envelope marker, not tested on input | an independent static analysis of 705E140, 24 Nov 2026; corrects the relayed reading | confirmed (static) |
| WLAN fan-in: `sl_RecvFrom` `0x2025702c` → parser `0x201fb148` → reorder queue `0x2056af20` → serial RX task `0x201fa334` (unwrap `0x201fa3f0`, assemble `0x201fa45c`); echo `0x201fa588`–`0x201fa5e4` before the address check `0x201fa60c`; LAN mailbox `0x20388881`; selector `0x2001b910` (source 2) → dispatcher `0x2001b648` | the 705 Emulator session's reading of 705E140, 27 Dec 2026 | confirmed (static), with the session run in the emulator |
| Three mailboxes, one dispatcher: USB=1 `0x20388673`, WLAN=2 `0x20388881`, BT=4 `0x20388b62`; only Bluetooth posts to `0x20388b62` | the same | confirmed (static) |
| WLAN answer by source code: builder `0x2001ba14` → `0x20388903` → serial TX `0x201fa6c8` → `sl_SendTo` `0x20256f50` (op `0x940d`) to the session's UDP peer; the CI-V address never chooses the transport | the same | confirmed (static) |
| Transceive over the WLAN: `0x201fac84` sends when CI-V Transceive (`0x203eaad7`) is on and a LAN session is active (`0x20530094 == 1`) | the same | confirmed (static); start/stop on a dial change seen in the emulator |
| USB receive path: PIPE1TRN, D0FIFO, `0x20403424`, `0x2010f6c8`, ring `0x203899ec`, assembler `0x20029ea0`, port arbiter `0x2001b894`, dispatcher entry `0x2001b648` (not `0x2001b688`, which is inside it) | the same; dispatcher entry from an independent static analysis of 705E140, 24 Nov 2026 | confirmed (emulator and trace, E1.40) |
| Bluetooth frames posted whole to `0x20388b62` via `0x20014934` | the same; IC-705 session test results, 22 Nov 2026, claim 1 | confirmed (static) |
| The full `FE F1` control set (`00`/`01`/`0C`/`0E`/`0F`/`12`/`13`/`18` and events `15`/`16`/`1F`/`20`), the `P5_8` send-ready gate, the data-peer address `0x20387434`, and the module now modelled (`hw/btmodule.c`) | an independent static analysis, 24 Nov 2026 (icom-emu) | confirmed (emulator) |
| The controller model and its host stand-in | icom-emu `hw/rza1/usb.c` (header comment, lines 1-71; commit `f1a357b`) | confirmed (code) |
| Destination check, transmit path, PTT bit `0x8000` (J1.40) | BI1BIF `docs/IC705_VFO_SPLIT.md` | confirmed by BI1BIF (replay) |
| Microphone PTT bit `0x0400` | icom-emu `machines/ic705/notes/bring-up.md` ("Transmit") | confirmed (emulator) |
| Table structure, growth, handler changes | [civ-commands.md](civ-commands.md); icom-emu `machines/ic705/notes/firmware-versions-diff.md` §5 | confirmed (static) |
| Service block | [../common/civ/undocumented.md](../common/civ/undocumented.md); SQ6EMM `UNDOCUMENTED_CIV.md` | as there |
| Transverter mode on v14 E: `03` 6-byte RF at 100 Hz, `05` RF refused (FA), broadcasts in IF terms | IC-705 session test results (forum claims), 22 Nov 2026, claims 5 and 6; icom-emu `machines/ic705/notes/forum-claims.md`, commit `d7ab8c8`; `machines/ic705/tools/app_scripts/trv_civ.txt`, `trv_civ2.txt` (commit `8eab99c`) | confirmed (emulator) |
| Screen faults against a correct `03` | the same, claims 4 and 7 | confirmed (emulator) |
| No CI-V call in `icap.h`; SAT.app's route unknown | the same, claim 17; SQ6EMM `icap-sdk` `3e3af4c` | confirmed (header); SAT.app route unknown |
| HRD, WSJT-X and Hamlib reports | mikrofale.cafe thread 1296, #39, #40, #41, #85 | reported; the CI-V behaviour behind them confirmed (emulator) |

## Credits

The CI-V engine's design was first worked out by jeskko on the IC-7300 (icom-emu, MIT). BI1BIF
(no licence; facts used with credit) traced the IC-705's receive and transmit paths. SQ6EMM (MIT)
published the service codes. The USB, Bluetooth and dropped-reply findings for 705E140 were
relayed by the 705 Emulator session. Transport and settings facts are Icom's, from the manuals
cited.
