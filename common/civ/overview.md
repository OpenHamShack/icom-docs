# CI-V: framing, addressing, transceive and transports

CI-V is Icom's remote-control protocol: short binary frames that carry a command byte, an
optional sub-command and BCD-coded data. All four radios use it unchanged on the wire. A
program written for one radio talks to the others once you change the radio's address and
allow for the commands it lacks. What differs is how the frames reach the radio. The IC-7300
has a 3.5 mm [REMOTE] jack and one USB serial port. The IC-9700 and IC-7610 add a second USB
port and the LAN (RS-BA1). The IC-705 has no [REMOTE] jack at all: it takes CI-V over its
micro-USB port, over Bluetooth and over WLAN. Inside the firmware every transport feeds the
same command table. This page covers the wire format, addressing, transceive broadcasts, the
transports and their speeds. The command set is in
[command-reference.md](command-reference.md), the commands Icom does not publish are in
[undocumented.md](undocumented.md), the firmware's dispatcher is in
[civ-engine.md](civ-engine.md), and the LAN protocol (RS-BA1) is in [rs-ba1.md](rs-ba1.md).

See also: [../hardware/peripheral-map.md](../hardware/peripheral-map.md) (which UART carries
CI-V), [../hardware/debug-access.md](../hardware/debug-access.md) (why CI-V is the nearest
thing to a service port). The per-radio command lists read from the firmware are
[../../ic7300/civ-commands.md](../../ic7300/civ-commands.md),
[../../ic9700/civ-commands.md](../../ic9700/civ-commands.md),
[../../ic705/civ-commands.md](../../ic705/civ-commands.md) and
[../../ic7610/civ-commands.md](../../ic7610/civ-commands.md).

## The frame

Every message, in either direction, has the same shape:

| Byte(s) | Meaning | Notes |
|---|---|---|
| `FE FE` | preamble | Two bytes. A receiver resynchronises on them, so a garbled frame costs only itself. |
| *to* | destination address | The radio's own address, or `00` for a broadcast. |
| *from* | source address | The sender's address; controllers conventionally use `E0`. |
| *cmd* | command number | `00`–`2A` on these radios. |
| *sub* | sub-command | Present only for commands that have them; one byte, or two for a few (`20`, `24`). |
| *data* | data area | Usually BCD. Frequencies are five BCD bytes, least significant pair first (the 10 Hz and 1 Hz digits lead). |
| `FD` | end of message | There is no length field: `FD` ends the frame. |

The radio answers a command that changes something with a bare `FB` (OK) or `FA` (NG, refused)
between the addresses and the `FD`. It answers a read by repeating the command and sub-command
and appending the data. `FA` also comes back for a command the radio does not implement, for a
data length the table does not allow, and for a command refused in the radio's present state
(see [civ-engine.md](civ-engine.md), "Permission flags").

The bytes `FA`–`FF` are reserved framing values. Data never contains them as plain BCD, but
binary payloads can. The firmware has an encoder that sends such a byte as `FF` followed by its
low nibble. Icom documents this escape for the D-STAR data commands (`22`) of the IC-9700 and
IC-705. Whether any other command uses it has not been checked.

### Why the [REMOTE] jack echoes and collides

The [REMOTE] jack is a single wire shared by every device on the bus, transmit and receive
together. Each byte a device sends comes straight back to its own receiver. The IC-7300's
firmware uses that echo: it sends a byte, waits for it to return, and compares. A mismatch means
another device spoke at the same moment. It then jams the bus and retries, up to five times.
Two practical consequences follow:

- A controller on the jack sees its own frames echoed before the radio's answer and must
  discard them. The USB ports do not echo unless "CI-V USB Echo Back" is set (IC-7300, IC-9700,
  IC-7610, IC-705). The IC-9700's [DATA] jack has its own echo setting.
- A frame sent while the radio is answering, or while it is broadcasting a transceive update,
  collides. The IC-7300 emulator met this directly: without serialising frames per answer,
  about one read in four came back corrupt (14.1 MHz read as 141 kHz).

The IC-9700 does the same on its [REMOTE] UART (SCIF2): the driver jams the bus with `FC` on a
collision. Both radios also have a bus-busy input on the jack (CBSY: P7_11 on the IC-7300,
P3_0 on the IC-9700), and each radio's USB CI-V driver has its own (UDBSY: P7_12 with IRQ4 on
the IC-7300, P4_8 on the IC-9700's USB (A)). Both radios hold a reply for as long as the input
reads low, so a busy line stuck low silences the port
without any `FA` (icom-emu `machines/ic9700/notes/bring-up.md`, gate 26; for the IC-7300's USB
port, `notes/kernel-rtos.md:629-632`, commit `128e004`).

For anyone modelling the jack: the IC-9700's driver switches its receiver off and on while bytes
can still arrive, and relies on the chip's rule that a byte waiting when the receive interrupt is
re-enabled interrupts at once. An emulator that interrupts only on arrival loses that byte and
the port goes dead; icom-emu had exactly this fault until 23 Nov 2026 (detail on
[civ-engine.md](civ-engine.md), "Transport fan-in").

## Addresses

| | IC-7300 | IC-9700 | IC-705 | IC-7610 |
|---|---|---|---|---|
| Default address | `94` | `A2` | `A4` | `98` |
| Settable range | `02`–`DF` | not stated in the Basic Manual | not stated | `02`–`DF` (stated for the antenna output) |
| Model code (service strings) | SX-3765 | SX-3913 | SX-4075 | SX-3864 |

Common to all four:

- `00` is the broadcast address. Transceive updates are sent to it.
- `E0` is the conventional controller address. The radio does not insist on it; it answers to
  whatever address the frame came from.
- `01` is reserved by the IC-7300 and IC-7610 for the "CI-V Output (for ANT)" antenna-controller
  feed.
- `19 00` returns the radio's own address. Hamlib and wfview use it to tell an IC-9700 (`A2`)
  from an IC-705 (`A4`) on a shared bus.
- The address is a setting, so it survives in the settings file. The IC-9700 and IC-705 "Load
  Setting" dialogs offer the CI-V address as a separate loading option.

Each radio filters on the destination byte at frame position 1. The IC-7300 does it in the
receive state machine and abandons a frame not addressed to it or to `00`. On the IC-705
(J1.40), BI1BIF traced the same test against the address held at `0x203EAAD6`.

## Transceive

With "CI-V Transceive" ON (the default on all four), the radio broadcasts its own changes
unasked. Turn the dial and it sends command `00` (frequency) to address `00`; change mode and it
sends `01`. Other radios and amplifiers on the same [REMOTE] bus follow, and a program sees
front-panel changes without polling. Related settings:

| Setting | IC-7300 | IC-9700 | IC-705 | IC-7610 |
|---|---|---|---|---|
| CI-V Transceive | yes (ON) | yes (ON) | yes (ON) | yes (ON) |
| USB→REMOTE transceive address | "CI-V USB→REMOTE Transceive Address" (00h) | "CI-V USB/LAN→REMOTE Transceive Address" (00h); `1A 05 0128`, `0000`–`0223` = `00h`–`DFh` | — (no [REMOTE]) | "CI-V USB/LAN→REMOTE Transceive Address" (00) |
| Antenna-controller output | "CI-V Output (for ANT)" | — | — | "CI-V Output (for ANT)" |
| CI-V time-out timer | — | — | — | "Time-Out Timer (CI-V)" limits a transmission started by CI-V |

The USB→REMOTE transceive address exists because a program on the PC, RS-BA1 for example, may
control a second piece of equipment (Icom's example is an IC-PW1 amplifier) that listens only on
the [REMOTE] jack. The radio repeats the relevant state onto the jack under that address.

In the IC-9700 firmware the broadcasts come from the transceive engine (`civ_transceive_engine`,
E1.50 `0x20010b00`), which sends a frequency or mode change on the selected band to every port
except the one the change came from, and to USB only when it is unlinked (icom-emu
`machines/ic9700/notes/firmware/04-civ.md` §6; **confirmed (static)**). This page used to name
an "auto-output sequencer with two 24-state jump tables" at `0x2005dca4`, after the CIV-reference
work; the firmware study shows that address is the updater's sub-CPU programming routine, whose
bootloader state machine has 24 states. On the IC-7300 and the IC-9700 the transceive frames go
through the same collision-checked send path on [REMOTE] as answers, which is why they can
collide with a controller's frames.

## Transports

| Path | IC-7300 | IC-9700 | IC-705 | IC-7610 |
|---|---|---|---|---|
| [REMOTE] 3.5 mm jack | yes | yes | **none** | yes |
| USB serial (virtual COM) | one port, CP2102 bridge (IC641) | two ports, USB (A) and USB (B); two CP2102N (IC1551, IC1571) | two ports, "IC-705 Serial Port A (CI-V)" and "Serial Port B"; no bridge chip, the CPU's own USB function | two ports; two CP2102 (IC7051, IC7071) |
| Which USB port carries CI-V | the only one | USB (A) | USB (A) | USB (A) (inferred, as the IC-9700) |
| UART behind [REMOTE] / USB CI-V | SCIF0 / SCIF1, wired to the CP2102 (schematic); SCIF1 carries the USB CI-V when unlinked and is switched off when linked (confirmed, static 1.42 and emulator) | **SCIF2 / SCIF0** | — / none: on-chip USB0, CI-V on bulk EP1 OUT / EP2 IN, enumerating as `0C26:0036` | not traced |
| USB linked to [REMOTE] | selectable: "Link to [REMOTE]" or "Unlink"; default Link until 1.40, Unlink from 1.40 | selectable, default Unlink; `1A 05 0129` | n/a | selectable, default Unlink |
| [DATA] jack | — | CI-V selectable as the "DATA Function", own baud rate and echo | — | — |
| LAN ([RS-BA1](rs-ba1.md)) | — | Ethernet; UDP control 50001, serial 50002, audio 50003 | WLAN; same ports | Ethernet; same ports (defaults 50001/50002/50003); "Network Radio Name" default "IC-7610"; "Power OFF Setting (for Remote Control)" default "Shutdown only" |
| Bluetooth | — | — | SPP "Serialport Function": CI-V with echo off (default), CI-V with echo on, or DV data | — |

**Linked or unlinked.** When the USB port is linked to [REMOTE], the two are one bus: what the
PC sends appears on the jack, and the PC sees other devices' traffic. Unlinked, each port works
independently and full duplex, with its own baud rate and echo setting. Linking has a cost:
because the [REMOTE] bus tops out at 19200 bps, a linked USB port is limited to 19200 bps too,
and Icom's 2016 USB note "strongly recommends" Unlink unless the jack is actually in use. Icom
made Unlink the IC-7300's default at firmware 1.40. A radio reset to defaults on 1.40 or later
should therefore come up unlinked, while one that kept its settings from an older release keeps
whatever it had. On the IC-7300 the
schematic shows the wiring: the CP2102's data lines always go to SCIF1, and an analogue switch,
IC691, controlled by the CPU's `UCLKS` (P6_11), can join those same lines to the [REMOTE] jack
through a second transceiver (service manual, PDF page 65). The firmware decides which path is
live. A routine at `0x20011bb8`, run at power-on and from the menu, reads the "CI-V USB Port"
setting (config byte `+0x5d`, `1A 05 0074`: 0 Link, 1 Unlink). Unlink drives `UCLKS` low, so
IC691 is open, and enables SCIF1. Link drives `UCLKS` high, closing IC691 onto the [REMOTE]
line, and switches SCIF1 off. So a linked USB port is served through the [REMOTE] bus and
SCIF0, as one more station on the wire, even though its lines still reach SCIF1's pins; and an
unlinked one is a UART and a dispatcher channel of its own. The firmware never forwards frames
from one port to the other in either setting (icom-emu `notes/kernel-rtos.md:609-619`, commit
`128e004`; **confirmed (static, 1.42)**, and in the emulator, where Link reads back as `1A 05
0074 00` and leaves SCIF1's control register at 0, icom-emu commit `47bd9ff`: **confirmed
(emulator)**). zarthur traced
the same settings to SCIF1 first. The IC-9700 is traced: [REMOTE] is SCIF2
and USB (A) is SCIF0, each with its own driver and its own mailbox into the dispatcher, so
unlinked they are independent in the firmware as well as on the wire. Do not carry the IC-7300's
"SCIF0 is [REMOTE]" over to it.

**LAN.** The "Serial Port (UDP)" carries CI-V frames inside Icom's RS-BA1 network protocol, so
a LAN client needs that protocol, not a raw socket. The protocol, its packets, a session from
log-in to log-out and what is still open are on [rs-ba1.md](rs-ba1.md). Since 23 Nov 2026 the
IC-9700 emulator models the Ethernet controller and PHY, and the stock E1.50 server answers
network clients there: icom-emu's `icomlan.py` logs in and reads the frequency over the LAN's
CI-V stream, and an unmodified wfview connects ([../../ic9700/emulator.md](../../ic9700/emulator.md);
what that confirms is marked on [rs-ba1.md](rs-ba1.md)). No other radio's network runs in an
emulator. What follows was first found statically. In the IC-9700 E1.50 main image the RS-BA1 login passcode substitution table
(a permutation of the 95 printable ASCII characters, the one the open-source clients publish)
sits at `0x203c7434`, and the position-dependent scramble loop that reverses it at `0x20200b38`
(`0x20200b2c`, given here earlier, is a small getter beside it). That places the LAN server code
around `0x202008xx`–`0x20200cxx` (**confirmed**, static reading). Walking that server by hand then
confirmed the clients' 16-byte control header (LE32 length, LE16 type, LE16 sequence, LE32 sender
and receiver ids), parsed by the dispatcher at `0x2020355c` and rebuilt by its reply builder, with
types 0–7, two connection slots, and a 1,364-byte (`0x554`) cap on serial and audio payloads plus
an 8-byte header (**confirmed**, static reading; IC-9700 session test results, 22 Nov 2026,
follow-up on LAN framing, claims 2 and 7). The arm for type 3 answers with a type-4 `0x10` packet,
which matches the clients' are-you-there and I-am-here; the log-in itself is a type-0 payload
(**inferred** statically, and since seen in the emulator: a type 3 is answered with type 4, and
the log-in that follows is a type-0 payload, **confirmed (emulator, E1.50)**; an earlier reading
called type 3 the log-in, see "Disagreements"). The two slots do
not mean two clients: the IC-9700 gives its streams to one client at a time (**confirmed** on a
real radio; [rs-ba1.md](rs-ba1.md)). The same work found that what Hamlib calls "I/Q over LAN" on the
IC-9700 is the MAIN and SUB receive audio as a stereo pair, not I/Q baseband: the only stereo
stream feeding the LAN receive codec is the audio serial interface's two slots, and the firmware
has no I/Q sample path at all (**confirmed**, static reading).

The IC-705's E1.40 image confirms more of what the open-source clients describe, again statically
(IC-705 session test results, 22 Nov 2026, claim 4). A port table labels 50001, 50002 and 50003
as the control, serial (CI-V) and audio ports. The radio-capabilities record (`0x205d8544`) holds
the radio name, "ICOM_VAUDIO", and a **16-byte GUID** rather than a MAC: ten fixed bytes giving
the UUID prefix `00000000-0000-1000-8000-`, then the six bytes of the settings field shown as
"MAC Address", followed by a baud rate from a table of 4800, 9600, 19200 and 19200. The login
response's connection type is a 16-byte string, "ADSL/CATV" or "FTTH" by a setting. The RS-BA1
code uses packet lengths `0x10` (control), `0x15` (ping), `0x40` (token) and `0x80` (login) and
writes its big-endian fields byte by byte. The other packets' field maps, the login decode, and
whether the LAN can carry I/Q (Hamlib's IC-705 backend says stereo 16-bit LPCM, codec `0x20`)
were not found; the last is **untestable** until the emulator has WLAN networking (claim 5).

**USB keying through RTS and DTR (IC-7300).** Icom's 2016 note on the USB port explains the
IC-7300's arrangement. One USB-serial converter sits between the CPU and the USB hub, and its
RS-232 modem-control outputs, RTS and DTR, run *into* the CPU. The PC's program drives them; the
radio's Set-mode items "USB SEND", "USB Keying (CW)" and "USB Keying (RTTY)" each choose which
of the two lines (or OFF) the CPU watches for that function. The radio transmits when the USB
SEND line at the CPU goes **high**, the opposite sense to the SEND jack and the SEND line on
[ACC]. From 1.30 these three items sit on their own "USB SEND/Keying" screen beside an "Inhibit
Timer at USB Connection" (default ON). With an old USB driver on the PC, plugging in the cable,
opening the virtual port, booting the PC or plugging in another USB device can toggle the lines
briefly; the timer ignores SEND and keying during those moments. The two lines reach the CPU as
plain GPIO **inputs**, RTS on P6_4 (`USSENI`) and DTR on P6_5 (`USKI`), read without inversion, so
high means asserted. The firmware polls them from its meter scan rather than on an interrupt
(**confirmed** statically and in the emulator, IC-7300 session test results, 22 Nov 2026, claim
13; an earlier emulator handover listed them as outputs, which was wrong). See
[../hardware/peripheral-map.md](../hardware/peripheral-map.md).

**IC-705 USB keying.** USB SEND, USB Keying (CW) and USB Keying (RTTY) can each be put on the
DTR or RTS line of either virtual port (Advanced Manual PDF page 67). This is separate from CI-V:
the control lines key the radio, and CI-V `1C 00` is the alternative. On the IC-705 there are no
wires to carry them: DTR and RTS arrive as the CDC-ACM SET_CONTROL_LINE_STATE request on the
port's control endpoint, so the firmware's USB stack reads them, not GPIO pins. icom-emu's
stand-in host sends DTR on and RTS off for that reason; keying through them has not been tried.

**Advice for an IC-705 USB client.** Two rules follow from 705E140 (detail on
[../../ic705/civ.md](../../ic705/civ.md), "CI-V over USB port A"):

- **Send one CI-V frame, then wait for its answer** (or a time-out) before sending the next. The
  firmware's CI-V output (the call at `0x2002aa0c`) hands each reply to the USB write, which
  refuses a new reply while the previous one is still going out; the refused reply is neither
  retried nor reported, so a client that sends two frames back to back can lose an answer
  (**confirmed (static)** and **(emulator)**, IC-705 static reading, 705E140, 24 Nov 2026,
  relayed by the 705 Emulator session). Other releases are not checked.
- **Assert DTR only, never RTS**, when opening the port. On a radio where USB SEND or USB Keying
  has been put on a control line, raising that line keys the transmitter; check those settings
  (`1A 05 0125`–`0127`) if DTR is in use too.

**IC-705 USB in the emulator.** Since 22 Nov 2026 the `icom-ic705` machine has CI-V on Serial
Port A through the firmware's own USB stack (icom-emu `hw/rza1/usb.c`, commit `f1a357b`), and
E1.40 passes `civ_check.py`'s 21 checks over it. The USB frames go through a per-port frame
assembler to the dispatcher, not through the Bluetooth path's queue; the detail is on
[civ-engine.md](civ-engine.md) ("Transport fan-in") and
[../../ic705/civ.md](../../ic705/civ.md).

## Baud rates

| Port | IC-7300 | IC-9700 | IC-705 | IC-7610 |
|---|---|---|---|---|
| [REMOTE] | 4800, 9600, 19200, or Auto (default Auto) | "CI-V Baud Rate", default Auto; options not listed | — | "CI-V Baud Rate", default Auto; options not listed |
| USB | 4800 to 115200, or Auto (default Auto); applies only when unlinked, otherwise 19200 at most | "CI-V USB Baud Rate", default Auto; unlinked only; 4800, 9600, 19200, 38400, 57600, 115200 (implied by the guide's wake table) | no setting (a USB CDC port has no line speed of its own) | "CI-V USB Baud Rate", default Auto; unlinked only |
| [DATA] | — | "CI-V DATA Baud Rate", default OFF (port not used for CI-V) | — | — |

"Auto" means the radio measures the controller's bit rate and follows it. On the IC-9700 neither
CI-V driver has a fixed speed; they appear to time edges on the bus-busy interrupt with an MTU2
timer (**inferred**, gate 26), and the USB speed they settle on is kept as an index (E1.50
`0x2041753f`, 5 = 115200).

Two speed-dependent details matter in practice:

- **Waveform output needs 115200.** On the IC-7300, scope data output (`27 11`) can be set only
  when the USB port is unlinked and running at 115200 bps. The emulator confirms the radio
  answers `27 11 01` with NG on [REMOTE]. The IC-9700's handler checks the same things directly:
  `27 11` answers `FA` on USB unless the USB speed index is 115200, and is accepted only from
  the USB and LAN sources, never [REMOTE] (IC-9700 session test results, 22 Nov 2026, claim 15).
  An emulator that makes no line edges never sets the index, so it must be written by hand.
- **Waking a radio that is off.** The power-on command `18 01` must be preceded by a run of `FE`
  bytes long enough to wake the CPU. The IC-7300 manual gives the count per speed: roughly
  150 at 115200 bps, falling in proportion to about 7 at 4800 bps. At ten bits a byte, that
  is 13–15 ms of continuous `FE` at every speed, so the requirement is a time, not a count.
  The IC-7610 guide gives the same 150 at 115200. The IC-9700 guide asks for fewer:

  | Speed (bps) | 4800 | 9600 | 19200 | 38400 | 57600 | 115200 |
  |---|---|---|---|---|---|---|
  | `FE` bytes before `18 01` (IC-9700) | 5 | 9 | 20 | 40 | 59 | 119 |

  That is about 10 ms at every speed, so the IC-9700 wakes faster or Icom measured it
  differently. Sending the IC-7300's 150 to an IC-9700 does no harm.

  The IC-9700 shows why a preamble is needed. In standby its CI-V receivers are off and every
  IRQ is level-sensitive; activity on the port's IRQ (IRQ2 for [REMOTE], IRQ0 for USB) wakes the
  CPU, and bytes that arrive before the receiver is back are lost. Once awake it answers `FA` to
  everything but `18 01`, which it acks `FB`; the first normal reply follows about 5.7 s later
  (emulated time), on either port (gate 26; IC-9700 session test results, 22 Nov 2026, claim 11).
  That the lost bytes are why the preamble exists is **inferred**: the emulator woke with no
  preamble at all.
- **Scope data never goes over [REMOTE].** The IC-9700 guide says so outright: `27 00` waveform
  output works over USB (unlinked, 115200 bps) or LAN, and "you cannot use the [REMOTE]
  terminal, regardless of those settings". See
  [command-reference.md](command-reference.md) for the per-port framing.

## IC-7300MK2

Icom's IC-7300MK2 (2025) is a different radio for this documentation's purposes and is not
covered elsewhere. Three facts from its official documents bear on anyone moving software from
the original: its default CI-V address is **`B6`**, not `94`; its `1A 05` menu indices are
renumbered (CI-V Transceive is `1A 05 0089`, where the original uses `0071`; Beep, LCD
Backlight, Screen Saver, Time, VOX Delay, Key Type, USB SEND and PTT Port Function all move too,
and USB SEND now chooses among two virtual ports; table on [../../ic7300/civ.md](../../ic7300/civ.md)),
so settings code written for the original sends the wrong items; and Icom America lists its 1.02 firmware with
four components (Main 1.02, DSP Program 1.01, DSP Data 1.00, FPGA 1.01), the same four-part
shape as the original's.

## Disagreements and open points

- **What carries the IC-7300's USB port (resolved, 23 Nov 2026).** jeskko's notes called SCIF1
  a "service/calibration link", and the peripheral map followed that name, while this page
  inferred from the Link/Unlink setting, the separate USB baud and echo settings and the
  dispatcher's two channels that SCIF1 was the unlinked USB CI-V port. zarthur then traced the
  CI-V USB settings to SCIF1 (`research/civ-diagnostic-transport.md`, commit `2a29126`), and the
  7300 Emulator session confirmed it in 1.42 and on the emulator, including the part zarthur's
  trace did not reach: the setting drives `UCLKS` through `0x20011bb8` (Transports, above). Both
  names are right in part. SCIF1 is the USB port's CI-V UART; the factory service mode also
  talks over it, which is what the older reading saw (icom-emu `notes/kernel-rtos.md:609-615`,
  commit `128e004`). An earlier version of this page also said that, linked, IC691 "adds the
  jack" to the CP2102's SCIF1 path, as if the PC then reached both. The wiring does allow that,
  but the firmware turns SCIF1 off when linked, so the linked port is the [REMOTE] bus alone.
- **Which SCIF the IC-9700 and IC-7610 USB bridges use.** Resolved for the IC-9700: USB (A) is
  SCIF0 and [REMOTE] is SCIF2 (gate 26); USB (B) is SCIF1 and the [DATA] jack SCIF5, which fills
  CI-V mailbox 2 whenever DATA Function is CI-V (the firmware study, 04 §1, §4; **confirmed
  (static)**). This page had the last two only by elimination. On the IC-7610, [REMOTE] is SCIF3 and USB CI-V
  SCIF6 (**confirmed (static)**, [../../ic7610/civ.md](../../ic7610/civ.md)); earlier versions of
  this page said it was not traced.
- **The IC-705's WLAN fan-in.** The CI-V frames from the on-chip USB function, the Bluetooth
  module (Hosiden HRM1016, SCIF4) and the CC3120 all end in the same table. The USB path is traced
  and runs in the emulator; the Bluetooth path is traced statically; the WLAN path is not traced
  (see [civ-engine.md](civ-engine.md)).
- **IC-705 DTR/RTS keying over USB.** That the CDC control-line request is what the USB SEND and
  USB Keying settings watch follows from there being no bridge chip, but the handler has not been
  traced (**inferred**).
- **Settable address range on the IC-9700 and IC-705.** The Basic Manuals do not state it.
  `02`–`DF` is assumed by analogy.
- **Baud-rate options on the IC-9700 and IC-7610.** Not listed in the Basic Manuals. The IC-9700
  CI-V Reference Guide (A7508-3EX-4) gives no menu list either, but its wake table names six
  speeds from 4800 to 115200, which is taken here as the option list (**inferred**). The
  IC-7610 guide (A7380-7EX-4) has not been read for this point.
- **The escape `FF n`.** The firmware's encoder (IC-9700 E1.50 `0x2005ca04`) escapes bytes above
  `F9`. The community notes say scope data is escaped too. Scope data is BCD and should not
  need it, so this is **unverified**.
- **The LAN protocol.** The CIV-reference notes say the LAN remote stack's Telnet handling
  produces `FF FB`–`FE` byte patterns that confuse a search for CI-V code. That is an
  observation about searching, not a description of RS-BA1. The protocol is described on
  [rs-ba1.md](rs-ba1.md), mostly from the open-source clients and GM4BRI's measurements on his
  IC-9700; its own "Disagreements and open points" lists what is unsettled.
- **What type 3 is.** This page said "3 is the log-in", following the IC-9700 session's notes,
  because the type-3 arm calls the scramble wrapper and stores a value labelled "token". The arm
  answers with the type-4 `0x10` packet that every client waits for after its are-you-there
  (type 3), and the clients' log-in is a type-0 `0x80` payload, so it is now read as
  are-you-there, minting the radio's own id for the port (**inferred**). The emulated E1.50 has
  since settled the behaviour: it answers a type 3 with type 4 and takes the log-in as a type-0
  payload (**confirmed (emulator, E1.50)**, icom-emu `machines/ic9700/notes/bring-up.md` gate 27).
  How it makes its id is still inferred.
- **Where the scramble is.** This page gave `0x20200b2c`. The IC-9700 session's function map
  shows that address to be a three-instruction getter, and the scramble loop at `0x20200b38`.
- **Two slots, one client.** The IC-9700 firmware has two connection slots, once read as
  RS-BA1's two-client limit; the radio gives its streams to one client at a time. In the
  emulator each slot is taken by an are-you-there from a new id, so two half-open clients shut
  out a third ([rs-ba1.md](rs-ba1.md), "Limits"). What the second slot is for is open.
- **"The IC-705 identifies itself by a GUID, not its MAC."** Right in form: the GUID is 16 bytes in
  UUID layout. Its last six bytes, though, are the radio's "MAC Address" setting, so it is
  derived from the MAC rather than independent of it (IC-705 session test results, 22 Nov 2026,
  claim 4). Kappanhang's `0x4B00` (19200) is one entry of the baud table.

## Evidence

| Claim | Source | Confidence |
|---|---|---|
| Frame layout, OK/NG codes, default address 94h, controller E0h | IC-7300 Full Manual (English), 2021 edition, §19 (PDF page 160) | confirmed |
| IC-7300 CI-V settings: baud options, address range, transceive, USB→REMOTE address, ANT output, Link/Unlink, USB baud and echo | IC-7300 Full Manual, 2021 edition, pp. 12-10, 12-11 (PDF pages 126-127) | confirmed |
| `FE` wake counts per speed; `27 11` needs Unlink and 115200 | IC-7300 Full Manual, 2021 edition, p. 19-8 (PDF page 166) | confirmed |
| IC-9700 CI-V settings, default A2h, DATA baud and echo, USB (A)/(B), DATA Function | IC-9700 Instruction Manual (Basic) (PDF pages 68-69) | confirmed |
| IC-9700 LAN ports 50001/2/3 | IC-9700 Instruction Manual (Basic) (PDF page 70) | confirmed |
| IC-9700 RS-BA1 passcode table at `0x203c7434`, scramble loop at `0x20200b38` (getter at `0x20200b2c`), LAN server near `0x202008xx`–`0x20200cxx` (E1.50) | IC-9700 session test results, 22 Nov 2026, claim 1; IC-9700 session's RS-BA1 function map, 22 Nov 2026 | confirmed (static) |
| IC-9700 RS-BA1 16-byte control header, types 0–7, two slots, 1,364-byte payload cap (E1.50) | IC-9700 session test results, 22 Nov 2026, follow-up on LAN framing, claims 2 and 7 | confirmed (static) |
| Type 3 is are-you-there (its arm answers with a type-4 `0x10` packet), not the log-in | the function map, reply builder `0x20203764`; [rs-ba1.md](rs-ba1.md); behaviour seen in icom-emu `machines/ic9700/notes/bring-up.md` gate 27 | confirmed (emulator, E1.50) for the behaviour; the id-mint mechanism (a per-call `rand()` draw, not scramble-based) confirmed (static) |
| The IC-9700 E1.50 LAN server answers clients in the emulator (log-in, CI-V over the LAN) | icom-emu `machines/ic9700/notes/bring-up.md` gate 27 (`dfcda2b`); `machines/ic9700/tools/icomlan.py`, `wfview_check.sh` | confirmed (emulator, E1.50) |
| One RS-BA1 client at a time on the IC-9700 | [rs-ba1.md](rs-ba1.md) ("Limits, busy radios and errors") | confirmed (radio) |
| IC-9700 Hamlib "I/Q over LAN" is MAIN/SUB audio | IC-9700 session test results, 22 Nov 2026, claim 6 | confirmed (static) |
| IC-9700 [REMOTE] = SCIF2 (`FC` jam, CBSY P3_0), USB (A) = SCIF0 (UDBSY P4_8); replies held while busy is low; USB speed index; standby wake on IRQ2/IRQ0 | icom-emu `machines/ic9700/notes/bring-up.md`, gate 26 | confirmed (static + emulator) |
| IC-9700 auto-baud by edge timing | the same gate | inferred |
| IC-9700 SCIF1 = USB (B), SCIF5 = [DATA] = mailbox 2; transceive engine `0x20010b00` and its rules; `0x2005dca4` is the sub-CPU updater | icom-emu `machines/ic9700/notes/firmware/04-civ.md` §1, §4, §6; `11-storage-update.md` §6 (commit `97d124a`) | confirmed (static) |
| IC-705: one frame at a time over USB; a reply is dropped while the previous one is still being sent | IC-705 static reading, 705E140, 24 Nov 2026 (relayed by the 705 Emulator session); [../../ic705/civ.md](../../ic705/civ.md) | confirmed (static) and (emulator) |
| IC-9700 `FB` to `18 01` in standby, `FA` otherwise, 5.7 s to the first reply | IC-9700 session test results, 22 Nov 2026, claim 11 | confirmed (emulated time) |
| IC-9700 `27 11` refused on USB below 115200 and on [REMOTE] | the same, claim 15 | confirmed (emulator) |
| IC-705 RS-BA1 ports table, capabilities record with a 16-byte GUID, connection type, packet lengths (E1.40) | IC-705 session test results, 22 Nov 2026, claim 4 | confirmed (static); field maps not |
| IC-705 I/Q over the LAN | IC-705 session test results, 22 Nov 2026, claim 5 | untestable (no networking in the emulator) |
| IC-9700 [REMOTE] and [DATA] connectors | IC-9700 Instruction Manual (Basic) (PDF pages 11, 91-92) | confirmed |
| IC-705 address A4, transceive, USB echo, two virtual ports | IC-705 Basic Manual, p. 8-16 (PDF page 69); IC-705 Advanced Manual (PDF page 67) | confirmed |
| IC-705 Bluetooth Serialport Function options | IC-705 Basic Manual (PDF page 75) | confirmed |
| IC-705 WLAN remote ports | IC-705 Basic Manual (PDF page 77) | confirmed |
| IC-705 RS-MS1A over Bluetooth uses the CI-V address | IC-705 Advanced Manual (PDF page 184) | confirmed |
| IC-7610 CI-V settings, default 98h, Link/Unlink, ANT output | IC-7610 Basic Manual (PDF page 59) | confirmed |
| IC-7610 CI-V time-out timer | IC-7610 Basic Manual (PDF page 55) | confirmed |
| IC-7610 LAN ports, Network Radio Name, Power OFF Setting defaults | IC-7610 Basic Manual A7380D-1EX, p. 8-8 (PDF page 60); the control-port default 50001 and its label `Control Port (UDP) (Valid after Restart)` are also in the firmware (control-port record `0x2011fb98`, an independent static analysis, 24 Nov 2026) | confirmed (manual; the UDP control-port default corroborated static) |
| USB RTS/DTR from the converter into the CPU; per-item line choice; TX when USB SEND is high | Icom, *Tips for the USB port settings*, reference manual RMX-USB_PORT_SETTING-ENG-V1.0 (March 2016), §1, Fig. 1-6, pp. 4-5 | confirmed |
| IC-7300 RTS on P6_4, DTR on P6_5, inputs, active high, polled | IC-7300 session test results, 22 Nov 2026, claim 13 | confirmed (static + emulator) |
| Link limits the USB port to 19200 bps; Icom recommends Unlink | the same document, §2, p. 6 | confirmed |
| IC-7300 CI-V USB Port default changed to Unlink at 1.40 | Icom, *IC-7300 Firmware Update Information*, V1.40/1.41 sheet (A7292-10EX-2), p. 6 | confirmed |
| IC-7300 USB SEND/Keying screen and inhibit timer from 1.30 | the same document, V1.30 sheet (A7292-9EX-1), p. 12 of the combined file | confirmed |
| IC-9700 `FE` counts per speed; scope not over [REMOTE] | Icom, *IC-9700 CI-V Reference Guide* A7508-3EX-4 (Mar 2023), printed p. 12, notes *4 and *8 | confirmed |
| IC-9700 `1A 05 0128` range `00h`–`DFh`; `0129` Link/Unlink | A7508-3EX-4, printed p. 7 | confirmed |
| IC-7610 `FE` count 150 at 115200 | Icom, *IC-7610 CI-V Reference Guide* A7380-7EX-4 (Sep 2025), printed p. 9, note *4 | confirmed |
| IC-7300MK2 address `B6` | Icom, *IC-7300MK2 CI-V Reference Guide* A7841-8EX (Oct 2025), p. 2 | confirmed |
| IC-7300MK2 Transceive at `1A 05 0089` | A7841-8EX, command table | confirmed |
| IC-7300MK2 renumbering of the other `1A 05` items | A7841-8EX, PDF pages 7–14; IC-7300 session test results, 22 Nov 2026, claim 11 | confirmed |
| IC-7300MK2 1.02 component versions | Icom America IC-7300MK2 firmware page (4519), 13 Nov 2025 | confirmed (official web page; copy not held) |
| USB bridge parts (IC-9700, IC-7610) | IC-9700 Service Manual, parts list (PDF page 22); IC-7610 Service Manual, parts list (PDF page 19) | confirmed |
| IC-7300 CI-V USB settings program SCIF1 (`0xe8007800`), which feeds the CI-V dispatcher; [REMOTE] on SCIF0 (`0xe8007000`) | zarthur `research/civ-diagnostic-transport.md` (commit `2a29126`) | reported (zarthur), static; now confirmed, next row |
| IC-7300 `0x20011bb8` reads CI-V USB Port (`+0x5d`): Unlink = `UCLKS` low and SCIF1 on; Link = `UCLKS` high (IC691 closed) and SCIF1 off; no forwarding between ports; USB replies held on `UDBSY` (P7_12/IRQ4) | icom-emu `notes/kernel-rtos.md:609-634` (commit `128e004`) | confirmed (static, 1.42); confirmed (emulator) |
| IC-7300 CP2102 IC641, analogue switch IC691 on `UCLKS`, SCIF0 pins, SCIF1 pins to the CP2102 | IC-7300 Service Manual (S-15218XZ-C1), PDF pages 64–65; first read by jeskko (icom-emu `notes/ic7300-signal-chain.md:444`, `:479-485`) | confirmed |
| IC-7300 echo-checked send, jam and five retries | icom-emu `notes/kernel-rtos.md:397-400`; `sdk/api/serial-civ.md` | confirmed (code) |
| IC-7300 two CI-V channels in the dispatcher | icom-emu `notes/kernel-rtos.md:383-385` | confirmed (code); roles (SCIF0 [REMOTE], SCIF1 unlinked USB) confirmed by the Link/Unlink row above |
| Collisions in the emulator, 1 read in 4 corrupt | IC-7300 session handover, 22 Nov 2026, §2 | confirmed (emulator) |
| `27 11 01` answers NG on REMOTE | IC-7300 session handover, 22 Nov 2026, §2 | confirmed (emulator) |
| IC-705 has no USB bridge; USB0 function | icom-emu `hw/rza1/usb.c` header (lines 1-67, commit `f1a357b`); peripheral map | confirmed (emulator) |
| IC-705 CI-V on USB Serial Port A (EP1/EP2), `0C26:0036`, 21/21 checks on E1.40 | icom-emu `machines/ic705/notes/bring-up.md` ("CI-V over USB"), commits `e3b8028` and `0f011a8`; `machines/ic705/tools/civ_check.py` | confirmed (emulator) |
| IC-705 destination check at `0x203EAAD6` (J1.40) | BI1BIF `docs/IC705_VFO_SPLIT.md:24-30`, via IC-705 session handover, 22 Nov 2026, §4 | confirmed (BI1BIF replay) |
| IC-9700 sequencer and escape encoder addresses | internal reverse-engineering notes | confirmed (static) |
| Model codes SX-3765, SX-3913, SX-4075, SX-3864 | service strings in each decoded main image (see [undocumented.md](undocumented.md)) | confirmed |

Credits: the IC-7300 transport and send-path analysis is jeskko's (icom-emu notes and SDK
documents, MIT). The IC-9700, IC-705 and IC-7610 firmware addresses come from GM4BRI's
CIV-reference work and BI1BIF's IC-705 trace. Settings, defaults and port numbers are from
Icom's manuals, cited by page. The IC-7300 USB transport map is zarthur's (`ic-7300_firmware`,
MIT); its confirmation, and the Link/Unlink routine, are the 7300 Emulator session's. The LAN protocol's credits (kappanhang, wfview, Hamlib, GM4BRI's
measurements) are on [rs-ba1.md](rs-ba1.md).
