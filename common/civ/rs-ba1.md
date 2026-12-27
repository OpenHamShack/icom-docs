# RS-BA1: Icom's network remote-control protocol

RS-BA1 is the name of Icom's PC remote-control program. Here, as in the amateur community, the
same name is used for the protocol the radios speak to it. Icom has never published the protocol.
It matters because it is the only way to reach the IC-9700 and IC-7610 over Ethernet, or the
IC-705 over WLAN: the "Serial Port (UDP)" carries CI-V, but inside this protocol, so a program
that opens a plain socket to the radio gets nothing back.

The radios speak it on three UDP ports: control, serial (CI-V) and audio. Every datagram starts
with the same 16-byte header, and each port is a separate conversation with its own handshake,
sequence numbers, keepalive and retransmission. On the control port a client logs in with a
username and password that are scrambled, not encrypted, receives a token, and asks the radio to
open the CI-V and audio streams. On the serial port CI-V frames travel unchanged inside a 21-byte
wrapper; on the audio port PCM or µ-law samples travel inside a 24-byte wrapper. Nothing is
encrypted. This page gives the packet formats, the order of a session, what the IC-9700 and IC-705
firmware shows of the server, a checklist for implementing a server, and what is still open.
Appendix A is a packet reference and Appendix B an annotated session.

See also: [overview.md](overview.md) (CI-V framing and the transports table),
[../../ic9700/civ.md](../../ic9700/civ.md) ("The LAN side"),
[../../ic705/civ.md](../../ic705/civ.md), [../../ic7610/civ.md](../../ic7610/civ.md),
[civ-engine.md](civ-engine.md) (where LAN frames enter the dispatcher).

## How this page grades its evidence

Almost everything known about this protocol was first worked out by the authors of the
open-source clients. Their work is careful and their clients work against real radios, but this
project has not re-checked most of it, so it is not graded as confirmed here. The marks are the
set-wide ones (see [../../README.md](../../README.md)) with two additions:

| Mark | Meaning here |
|---|---|
| **confirmed (radio)** | Measured at GM4BRI's own IC-9700 with his clients, and recorded in a dated commit or a code comment that says what the radio did. The repository and commit are named. One run, of 23 Nov 2026, is recorded so far only in the 9700 Emulator session's report and is cited by date. |
| **confirmed (static)** | Read in the IC-9700 E1.50 or IC-705 E1.40 firmware by the emulator sessions; nothing was run. |
| **confirmed (emulator)** | Seen when stock firmware runs in icom-emu. |
| **confirmed (emulator, E1.50)** | Seen on the wire from the IC-9700's stock E1.50 firmware, unmodified, running in icom-emu with its Ethernet controller and PHY modelled (since 23 Nov 2026), and reached over QEMU's user-mode network by icom-emu's `lan_probe.py` or `icomlan.py`, or by the unmodified wfview 2.03. The firmware is Icom's; the network, the timing and the host are not, so timers are in emulated time and a fault of the emulated network is not the radio's. |
| **confirmed** | Stated in an Icom document, cited by page. |
| **reported (*source*)** | Taken from wfview, kappanhang, Hamlib, icom-lan or a public write-up, or from what GM4BRI's client *does* where no radio measurement is recorded. Packet bytes that kappanhang's source prints as captures from an IC-705 are "reported (kappanhang capture)". |
| **inferred** | Reasoned here from the above. |

The radio measurements are almost all on the IC-9700. One observation comes from GM0OTB's IC-705
through GM4BRI's client; as it is not GM4BRI's radio it is graded reported. The newest, on
23 Nov 2026, is cited as "IC-9700 session, real-radio LAN run, 23 Nov 2026". It is not yet
written up in an icom-emu note; the client it used is GM4BRI's `icom-lan` (the `iclan` tool,
MIT, clean-room from kappanhang, his own reverse engineering and packets on the wire, never
wfview source) at commit `1d0925a`, which is not yet public (below).

**The real-radio run of 23 Nov 2026.** GM4BRI's MIT-licensed clean-room LAN client (`icom-lan`'s
`iclan` at `1d0925a`; reversible snapshot and restore from `084c7e3`), run by the
9700 Emulator session, logged in to his own IC-9700 and saw exactly what the same client sees
from the emulated E1.50, including the capabilities' CI-V address `A2`. Over the LAN's CI-V
stream it sent read-only commands and set-then-restore pairs; it did not transmit. Everything
matched the emulated E1.50; one apparent difference, `07 D1` (select SUB) refused while the SUB
receiver was off, proved to be a SUB-state mismatch, not a behaviour difference — the radio had
SUB off and the emulator SUB on, and both run the same check
([../../ic9700/civ.md](../../ic9700/civ.md)).
Two things make it worth more than the older radio measurements: the client was written without
the open-source clients' code, so agreement is independent evidence, and the same client ran
against the emulator first, so the emulated E1.50 is now checked against the radio for log-in and
capabilities. It is graded **confirmed (radio)** below only for what it clearly covered: the
log-in with scrambled credentials, the capabilities with CI-V `A2`, and CI-V reads and sets over
the serial stream. Audio, token renewal, timers and busy behaviour were not part of it.

**What the emulated IC-9700 adds.** wfview connecting, unmodified, to unmodified Icom firmware is
strong evidence for every step its connection takes, because neither side was written to suit the
other: the handshake on all three ports, its log-in with the scrambled credentials, the token
confirm, its reading of the capabilities, its stream request, the status packet's port numbers,
the CI-V open with magic `0x04`, and CI-V both ways (a `19 00` answered). It says nothing about
what wfview's check does not reach: audio content (wfview ran with no audio device), transmit,
token renewal at 60 s, retransmission, the timers, and anything only kappanhang or RS-BA1 sends.
`icomlan.py`, written from wfview's and kappanhang's sources, adds the frequency read, a packet
dump of a whole session, two 60 s token renewals, receive-audio framing and a second client
refused while another holds the radio. Where an item below says "confirmed (emulator, E1.50)" it names which of these
showed it.

## Which radios

| Radio | LAN | Notes | Evidence |
|---|---|---|---|
| IC-9700 | Ethernet, LAN8710AI PHY | The radio the measurements here were made on, and the one whose firmware runs on the emulated LAN (E1.50). Release notes: "UDP hole punch" at 1.10; 1.44 fixed an "RS-BA1 network delay at standby/power-on" ([../../ic9700/firmware.md](../../ic9700/firmware.md)) | confirmed (radio) and confirmed (emulator, E1.50) for the protocol; release notes as cited there |
| IC-705 | WLAN, CC3120MOD module | "RS-BA1 v2" at J1.09, "RS-BA1 scope" at 1.24; receive audio leaves the main CPU on SSIF5 (`DCX_LAN`) | static for the firmware facts; reported for the wire |
| IC-7610 | Ethernet, LAN8710AI | "RS-BA1 V2" at 1.10 (20 Jul 2018); Network Radio Name default "IC-7610". Main 1.45 now read, and the firmware seen running in the emulator; the IC-7610's wire contract is on [../../ic7610/civ.md](../../ic7610/civ.md) | confirmed (Icom manual and release notes); confirmed (static) and confirmed (emulator) for the wire, per the IC-7610 page |
| IC-7850, IC-7851 | Ethernet | on Icom America's RS-BA1 V2 compatibility list; kappanhang names "IC-785x" | reported |
| IC-905, IC-7760, IC-7300MK2 | Ethernet / WLAN | in Hamlib's network-model table, marked untested over the network | reported |
| IC-R8600 | Ethernet | an RS-BA1 receiver in Icom's literature; not in Hamlib's network table | reported, not checked |
| **IC-7300** | **none** | No network interface. Icom's chart lists it for RS-BA1 because RS-BA1 reaches it through a PC running Icom's Remote Utility (or wfview's server) attached by USB; the radio itself never speaks this protocol | confirmed (hardware: [../../ic7300/hardware.md](../../ic7300/hardware.md)); chart reported |

## Ports and roles

| Port (default) | Name in the radio's menus | Carries | Who chooses it |
|---|---|---|---|
| UDP 50001 | Control Port (UDP) | handshake, log-in, token, capabilities, stream negotiation | set in the radio's Network menu; the client must know it |
| UDP 50002 | Serial Port (UDP) | CI-V frames | the radio tells the client in the status packet (`0x42`); clients may assume the default |
| UDP 50003 | Audio Port (UDP) | receive and transmit audio, both directions on one socket | the radio tells the client in the status packet (`0x46`) |

- The defaults are in each radio's Basic Manual (**confirmed**; see Evidence). The IC-705 E1.40
  image has a table of 60-byte records at `0x202F1B14` that labels the three ports control,
  serial (CI-V) and audio (**confirmed (static)**).
- The IC-9700 answered the stream request with 50002 and 50003, its defaults (**confirmed
  (radio)**, 19 Sep 2026; and **confirmed (emulator, E1.50)**, `icomlan.py probe` and wfview).
  kappanhang ignores the status packet's ports and uses the defaults (**reported (kappanhang)**).
- **The server must be switched on.** On the IC-9700 the menu is MENU > SET > Network: DHCP
  (default ON), "Network Control" (default **OFF**), the three ports (page 3/4) and "Network
  User1" ID, password and Administrator (empty by default); every item is "Valid after Restart".
  With Network Control off the radio still brings up its LAN and sends DHCP, ARP, DNS and NTP, but
  nothing answers on 50001; with it on and a user set, the server answers (**confirmed (emulator,
  E1.50)**, icom-emu `machines/ic9700/notes/bring-up.md` gate 27).
- The radio replies to the **source address and port** of each datagram. A relay that gave each
  client port a different upstream port still worked: log-in in 0.6 s, frequency and PTT read,
  7.98 s of receive audio in 8 s (**confirmed (radio)**, 18 Oct 2026). So NAT and port
  forwarding work, provided the external port numbers are the radio's own.
- wfview's manual warns against mapping the ports to other numbers because "the port numbers are
  a part of the communication protocol" (**reported (wfview)**). This page gave as the likely
  reason that the client's session id is built from its port number (**inferred**). The emulator
  shows a plainer one: the radio states its own serial and audio port numbers in the status
  packet, so a client that reaches the control port through a forward on another number is then
  sent to 50002 and 50003, not to the forwarded ones. Forwarding host 55001–55003 to the radio's
  50001–50003 worked for `icomlan.py` only because it was told all three ports (**confirmed
  (emulator, E1.50)**, gate 27; the panel.py commit `7afd3d0`). The relay above worked because it
  remapped client ports, not the radio's.
- No other port belongs to RS-BA1. The IC-705's UDP 40000 is D-STAR terminal/access-point mode, a
  different protocol (**reported**). The CIV-reference notes mention Telnet handling in the
  IC-9700's LAN stack; nothing ties it to RS-BA1.

## The common header

Every datagram on every port begins with 16 bytes:

| Offset | Size | Field | Byte order | Meaning |
|---|---|---|---|---|
| `0x00` | 4 | length | LE | length of the whole datagram, header included |
| `0x04` | 2 | type | LE | `0x00`–`0x07`; see the next table |
| `0x06` | 2 | seq | LE | sequence number; see "Sequence numbers" |
| `0x08` | 4 | sent id | see below | the sender's session id on this port |
| `0x0C` | 4 | received id | see below | the receiver's session id on this port once known; 0 before that |

The IC-9700 E1.50 control dispatcher (`0x2020355c`) parses exactly this layout and its reply
builder writes it back (**confirmed (static)**). GM4BRI's clients use it against the IC-9700
(**confirmed (radio)**). In the emulator a one-shot breakpoint on that dispatcher stopped with
`r1` pointing at `lan_probe.py`'s are-you-there as sent, `10 00 00 00 03 00 00 00 <client id>
00 00 00 00`, so the bytes on the wire are the bytes the dispatcher parses (**confirmed (emulator,
E1.50)**, gate 27).

**Classify by datagram length, not the length field.** kappanhang's capture comments show the
IC-705's pings, and its replies to the client's pings, carrying `0x00` in the length field rather
than `0x15`, and kappanhang ignores that byte for pings (**reported (kappanhang capture)**). The
emulated IC-9700 E1.50 does the same: its own pings and its answers to the client's carry 0 in the
length field (**confirmed (emulator, E1.50)**, packet dump for this page). Every client therefore
tells packets apart by the length of the datagram it received.

### Packet types

| Type | Name (wfview's) | Length | Sent by | Meaning |
|---|---|---|---|---|
| `0x00` | data / idle | `0x10` idle; anything longer is a payload | both | A bare `0x10` packet is an *idle* and carries the sequence number forward. Every payload (log-in, token, CI-V, audio) is also type 0 |
| `0x01` | retransmit request | `0x10` single; `0x10 + 4n` list | both | "Send me sequence number(s) …" |
| `0x02` | — | — | — | Has its own arm in the IC-9700 dispatcher (`0x202036a8`); no known client sends it. Meaning unknown |
| `0x03` | are you there | `0x10` | client | starts a conversation on a port |
| `0x04` | I am here | `0x10` | radio | answer to `0x03`; its sent id is the radio's id for this port |
| `0x05` | disconnect | `0x10` | both | ends this port's conversation |
| `0x06` | are you ready / I am ready | `0x10` | both | the client asks; the radio answers with the same type |
| `0x07` | ping | `0x15` | both | keepalive and round-trip measurement |

The names and meanings are the clients' (**reported (wfview, kappanhang)**); GM4BRI's client
sends 3, 6, 7, 0 and 1 and gets 4 and 6 back from the IC-9700 (**confirmed (radio)**). The
emulated E1.50 answers type 3 with type 4 carrying its own id, and type 6 with type 6
(`lan_probe.py`), and takes the log-in, token and stream request as type-0 payloads (`icomlan.py`,
wfview) (**confirmed (emulator, E1.50)**). In the firmware, types 0–7 go through an 8-way jump
table (`0x202035f0`); anything else is dropped, and so is a type 4 arriving from a client
(**confirmed (static)**). The type-3 arm is therefore are-you-there in behaviour (**confirmed
(emulator, E1.50)**); that it mints the radio's id through the scramble routine is still
**inferred**; see "Inside the firmware".

### Session ids

Each side picks a 32-bit id per port and puts it in "sent id"; the other side copies it into
"received id". The radio learns the client's id from the `0x03`, the client the radio's from the
`0x04`.

- **Clients** build their id from the last two octets of their IPv4 address and their local UDP
  port, as `(octet3 << 24) | (octet4 << 16) | port`. For 192.0.2.20, port 50123, that is
  `0x0214C3CB` (**reported (wfview, kappanhang)**; GM4BRI's client does the same).
- **Byte order.** wfview and GM4BRI's client write it little-endian (`CB C3 14 02`); kappanhang
  writes it big-endian (`02 14 C3 CB`). The IC-9700 accepts little-endian (**confirmed (radio)**;
also **confirmed (emulator, E1.50)** with `icomlan.py` and wfview, both of which build it this way);
  kappanhang's big-endian ids work against the IC-705 by its authors' account (**reported
  (kappanhang)**). The radio therefore seems to treat the id as four opaque bytes that it stores
  and echoes (**inferred**). The IC-9700 firmware assembles the field little-endian before
  comparing it (**confirmed (static)**).
- **The radio's id** differs on each of its three ports. How the IC-9700 makes it is not settled;
  see "Inside the firmware".

### Sequence numbers

There are three counters, all 16-bit and wrapping:

1. **The outer seq (`0x06`)**, one per port and direction. Every *tracked* packet (payloads and
   idles) takes the next number. Untracked packets carry other values: are-you-there 0,
   are-you-ready 1, disconnect 0, a single retransmit request the wanted number, a ping the ping
   counter. In kappanhang's captures the radio's I-am-here carries 0, its I-am-ready 1, and its
   log-in reply 1, the first tracked packet on the control port (**reported (kappanhang
   capture, wfview)**).
2. **The ping counter**, separate from the outer seq, moved on when a ping is answered
   (**reported (wfview)**). GM4BRI's client once borrowed the outer seq for pings; that was
   corrected to match wfview and the earlier app (ohs-libs `9f18ee6`).
3. **Inner sequences** inside payloads, big-endian: the control port's at `0x16`, the serial
   port's at `0x13`, the audio port's at `0x12`. They count payloads of that kind only.

A sender keeps what it has sent so that it can be asked for again: wfview keeps 500 packets for up
to 10 s; GM4BRI's client keeps 10 s. When the sequence wraps to 0 the buffer is cleared, so that a
stale packet is never sent under a current number (**reported (wfview)**).

## Handshake, keepalive and retransmission

Each of the three ports runs this exchange independently. The serial and audio ports run it
after the control port has handed out their port numbers.

```
client -> radio   0x03 are you there   (sent id = client id, received id = 0), every 500 ms until answered
radio  -> client  0x04 I am here       (sent id = radio id, received id = client id, seq 0)
client -> radio   0x06 are you ready   (seq 1)
radio  -> client  0x06 I am ready      (seq 1)
```

The emulated E1.50 answered an are-you-ready sent with seq **0** (by `lan_probe.py`) with an
I-am-ready of seq 0, so the radio seems to copy the client's seq rather than always send 1
(**confirmed (emulator, E1.50)** for the one case; the rule is **inferred**).

On the IC-9700's serial port, eight seconds of traffic held one `0x04` and one `0x06`
(**confirmed (radio)**). kappanhang sends each are-you-there twice and waits 1 s for each answer
(**reported (kappanhang)**).

**An are-you-there takes a session slot.** In the emulated E1.50 every `0x03` from a new client id
takes one of the server's two slots, and keeps it while that client never sends are-you-ready or
disconnect. Thirty are-you-theres from new ids in one burst got two I-am-heres and then no answer
to anyone, until the slots timed out about 70 s of emulated time later (**confirmed (emulator,
E1.50)**, gate 27, commit `1b724c9`). The burst was the emulated network's doing (it held the
packets until the radio had an address), but the slot rule is the firmware's. A client should
therefore keep one id while it retries, and finish or disconnect what it starts (**inferred**);
`lan_probe.py` and
`icomlan.py` disconnect when done, and repeated runs of them are answered (**confirmed (emulator,
E1.50)**). The handshake itself, as above, works on all three ports for wfview, and on the
control and serial ports for `icomlan.py` (**confirmed (emulator, E1.50)**).

**Ping (`0x07`, `0x15` bytes).** Byte `0x10` is 0 for a request and 1 for a reply; bytes
`0x11`–`0x14` are an opaque value that the answerer copies back. wfview puts milliseconds since
midnight there, kappanhang a counter. Both sides ping, and each side must answer the other's, or
the radio decides the client has gone (**reported (wfview, kappanhang)**). On the IC-9700's serial
port the radio sent 95 pings and 258 idles in 8 s while nothing else flowed (**confirmed
(radio)**).

| Timer | wfview | kappanhang | GM4BRI's client |
|---|---|---|---|
| are-you-there retry | 500 ms | sent twice, 1 s timeout | 500 ms |
| ping interval | 500 ms | 3 s | 500 ms |
| idle | after 100 ms with nothing tracked sent | 100 ms; after 1 s quiet, 1 s | after 100 ms with nothing tracked sent |
| retransmit check | 100 ms | per packet | 100 ms |
| token renewal | 60 s | 60 s | 60 s |
| client drops a silent stream | 15 s | 1 s for handshake replies; 5 s with no audio | 10 s with nothing on control or CI-V |
| sent-packet buffer | 500 packets, purged after 10 s | — | 10 s |
| largest gap before resynchronising | 50 | 10 per range request | 50 |

The table is what each client does (**reported**). Both a 500 ms and a 3 s ping work against
real radios by their authors' accounts, so the radio's tolerance is at least 3 s (**inferred**).

**Idles and transmit audio.** An idle is tracked and takes a sequence number. On the audio port,
an idle sent between two packets of transmit audio leaves a place in the sequence with no audio in
it. GM4BRI's IC-9700 transmitted 15–20 ms of nothing about every 100 ms, and nothing decoded the
FT8 and packet frames (**confirmed (radio)**, 18 Oct 2026). The cause was the client's idle every
100 ms whatever else was flowing; sending one only after 100 ms with nothing tracked removed the
holes in the fake-radio model (ohs-libs `bc0417d`). That this is what the radio does with a gap is
**inferred** from the fixed one-packet length of the holes. wfview never idles on the audio port
(**reported (wfview)**).

**Retransmit requests (`0x01`).**

- *Single*: a bare `0x10` packet with the wanted number in `0x06`.
- *List*: `0x10 + 4n` bytes, then *n* pairs of LE16 numbers. kappanhang reads each pair as an
  inclusive range and caps a range at 10 packets; wfview writes each missing number twice, a
  range of one; GM4BRI's client treats the list as single numbers and de-duplicates them. All
  three agree on what wfview sends (**reported**). Whether the radio ever asks for a longer range
  is open.
- *A number no longer held* is answered with an untracked idle carrying that number, so that the
  asker stops waiting (**reported (wfview)**).
- kappanhang sends every retransmit, and every request, twice.

GM4BRI's client ignored the list form until 18 Oct 2026, so transmit audio lost on the network
stayed lost while the radio waited for it (ohs-libs `9f18ee6`; **reported**, as the loss was not
separately captured).

**Disconnect (`0x05`).** Either side may send it; kappanhang sends it twice. A clean client sends,
in order, a token release on the control port, a CI-V close on the serial port, and `0x05` on
each port. The radio sends `0x05` when it drops a client (**reported (wfview, kappanhang)**).

## The control port: log-in, token, capabilities, streams

Every control payload is a type-0 packet with a second, inner header after the common one
(**reported (wfview, kappanhang)**; the fields GM4BRI's client reads are **confirmed (radio)**,
and the log-in, token, capability and status exchange as `icomlan.py` and wfview build and parse
it is **confirmed (emulator, E1.50)**):

| Offset | Size | Field | Byte order | Meaning |
|---|---|---|---|---|
| `0x10` | 4 | payload size | **BE** | datagram length − `0x10` |
| `0x14` | 1 | request/reply | — | 1 request (client), 2 reply (radio); **3** in the radio's unsolicited conninfo, with 0 at `0x15` (the emulated IC-9700 E1.50 and kappanhang's IC-705 capture; this page said 0 until 23 Nov 2026, see Disagreements) |
| `0x15` | 1 | request type | — | 0 log-in, 1 release token, 2 confirm token / capabilities, 3 stream request / status, 4 close streams, 5 renew token |
| `0x16` | 2 | inner seq | **BE** | the client counts its own payloads; the emulated IC-9700 E1.50 **echoes the request's** in its reply (log-in reply, capabilities, status, token reply) and sends 0 in an unsolicited conninfo |
| `0x18` | 2 | — | | 0 |
| `0x1A` | 2 | token request | LE | chosen by the client at log-in; the radio echoes it |
| `0x1C` | 4 | token | LE | 0 in the log-in; assigned in the log-in reply; sent back in every later payload |
| `0x20` | 16 | radio GUID | — | in the status, stream-request and conninfo packets |
| `0x30` | 4 | error / response | LE | 0 OK; `0xFEFFFFFF` bad username or password; `0xFFFFFFFF` refused |

The IC-705 E1.40 RS-BA1 code uses the lengths `0x10`, `0x15`, `0x40` and `0x80` as literals and
writes its big-endian fields byte by byte, which fits this layout (**confirmed (static)**).

### Log-in (`0x80`, client → radio)

| Offset | Field |
|---|---|
| `0x10`–`0x1F` | inner header: size `0x70`, request 1, type 0, inner seq, token request, token 0 |
| `0x40` | username, scrambled, 16 bytes, zero-padded |
| `0x50` | password, scrambled, 16 bytes, zero-padded |
| `0x60` | client ("computer") name, plain ASCII, 16 bytes; kappanhang sends "icom-pc" |

The radio shows the computer name to a second client as the name of whoever holds it; GM4BRI's
client uses it to recognise its own stale session (**confirmed (radio)**, ohs-libs `9333433`).

**The scramble.** Each character *c* at position *i* (from 0) of the first 16 is replaced by
`T[c + i]`, where T maps the printable range `0x20`–`0x7E` and an index past `0x7E` wraps back to
`0x20`. T is a fixed permutation of the 95 printable characters, beginning
`47 5D 4C 42 66 20 23 46 …` (**reported (kappanhang `passcode.go`, wfview)**). The IC-9700 E1.50
holds the same table at `0x203c7434`. The routine that reverses it is the loop at `0x20200b38`:
it range-checks the byte, finds its index in T, subtracts the position, reduces modulo 95 and adds
`0x20` (**confirmed (static)**). That is exactly the inverse of the clients' encoding: "beerbeer"
encodes to `2B 3F 55 5C 3F 25 77 58` with GM4BRI's client, and the firmware's algorithm, run by
hand, decodes it back (**confirmed (static)**). The emulated E1.50 accepted the clients'
scramble of a real user and password, `icomlan.py`'s and wfview's alike (**confirmed (emulator,
E1.50)**), and `icomlan.py --selftest` compares its table with the firmware's copy byte for byte.
The real IC-9700 accepted a clean-room client's scrambled user and password (**confirmed
(radio)**, IC-9700 session, real-radio LAN run, 23 Nov 2026). In the firmware the scramble's only
callers are in the credential check (`rsba1_user_auth`, E1.50 `0x201ff6c0`), which loops over the
two network users, User1 and User2 (**confirmed (static)**, icom-emu
`machines/ic9700/notes/firmware/10-network.md` §4.4).
The firmware passes bytes outside
`0x20`–`0x7E` through, so usernames and passwords are printable ASCII of at most 16 characters
(**inferred**).

The table is public, the transformation has no key, and it is the same on every radio. Anyone who
sees one log-in packet has the password (see "Security").

### Log-in reply (`0x60`, radio → client)

| Offset | Field |
|---|---|
| `0x10`–`0x1F` | size `0x50`, reply 2, type 0, inner seq, the client's token request, **the new token** |
| `0x30` | error: 0 on success, `0xFEFFFFFF` on a bad username or password |
| `0x40` | connection type, 16-byte string: "FTTH" or "ADSL/CATV" from the "Internet Access Line" setting; wfview's server sends "WFVIEW" |
| `0x50` | 1 in kappanhang's IC-705 capture; 0 from the emulated IC-9700 E1.50; meaning unknown |

- The IC-9700 sent "FTTH" (**confirmed (radio)**, 19 Sep 2026; also **confirmed (emulator,
  E1.50)**, with the settings at their defaults apart from the network user).
- The IC-705 E1.40 image builds the string from a setting: "ADSL/CATV" if it is non-zero,
  otherwise "FTTH" (**confirmed (static)**). What the setting changes in the radio's behaviour is
  not known.
- GM0OTB's IC-705 refused a wrong password once per attempt, which GM4BRI's client reports as a
  rejected username and password, the `0xFEFFFFFF` case; the client now stops after such a
  refusal rather than retrying (**reported**, ohs-libs `ab868b6`, 19 Oct 2026).
- A client must check that the token request in the reply is its own; wfview does, and so does
  GM4BRI's client (**reported**).

### Token (`0x40`, both directions)

The client sends the radio's token back with a request type:

| Request type | Meaning | When |
|---|---|---|
| `0x02` | confirm | once, right after a successful log-in |
| `0x05` | renew | every 60 s; kappanhang and the earlier app also send one straight after the confirm |
| `0x01` | release ("deauth") | when leaving, before the disconnects; kappanhang then waits 500 ms for retransmit requests |
| `0x04` | close the CI-V and audio streams (wfview's server) | — |

wfview puts BE16 `0x0798` at byte `0x24` ("resetcap"); kappanhang sends zero there, so it seems
not to be required (**inferred**). The radio answers a renew with a `0x40` packet, reply 2, type 5,
`0x30` = 0 when the token is accepted and `0xFFFFFFFF` when it is refused. On a refusal wfview and
GM4BRI's client take the token and token request from that reply and ask for the streams again
(**reported (wfview)**). The IC-9700 accepted the confirm-and-renew sequence (**confirmed
(radio)**). In the emulator a client renewed twice at 60 s intervals during a 150 s
session, and both renews were accepted (**confirmed (emulator, E1.50)**). The emulated E1.50
answers the confirm with byte `0x14` = 2, which `icomlan.py`
requires, and wfview logs "Received matching token response to our request"; wfview's token
carries its `0x0798` "resetcap", so that value is at least harmless to the radio; E1.50 copies
those two bytes back at `0x24` of the capabilities and of its token replies (**confirmed
(emulator, E1.50)**).

**Releasing the token matters.** A client that leaves without it holds the radio until the
radio's own timer runs out. After two SIGKILLs the IC-9700 held the stale session for 35 s and
81 s (**confirmed (radio)**, ohs-libs `9333433`, 10 Oct 2026). Hamlib reports the same and
suggests waiting about 20 s (**reported (Hamlib)**).

### Capabilities (`0x42 + 0x66 × n`, radio → client)

Sent after the token confirm: `0xA8` bytes for a radio with one transceiver.

| Offset | Field |
|---|---|
| `0x10`–`0x1F` | size, reply 2, type 2, inner seq, token request, token |
| `0x40` | number of radio entries, BE16 (1 on every radio seen) |
| `0x42` | first `0x66`-byte radio entry |

The radio entry (**reported (wfview `radio_cap_packet`, Hamlib `ICOM.md` §5, kappanhang
capture)**, except where marked):

| Entry offset | Size | Field | Notes |
|---|---|---|---|
| `0x00` | 16 | GUID | read by wfview as `0x07` LE16 *commoncap* and `0x0A` six-byte MAC |
| `0x10` | 32 | radio name | the "Network Radio Name" setting: "IC-9700" (**confirmed (radio)**), "IC-705" |
| `0x30` | 32 | audio device name | "ICOM_VAUDIO" (also a string in the IC-705 image, **confirmed (static)**) |
| `0x50` | 2 | connection type | `0x073F` Ethernet, `0x0707` WLAN per wfview and Hamlib; `3F 3F` in kappanhang's IC-705 capture |
| `0x52` | 1 | **CI-V address** | the radio's own: `A2` from the IC-9700 (**confirmed (radio)**), `A4` in the IC-705 capture |
| `0x53` | 2 | receive sample-rate bitmap | LE16; see "The audio port" |
| `0x55` | 2 | transmit sample-rate bitmap | LE16 |
| `0x57`–`0x59` | 3 | three flags | "enable a/b/c" in wfview, meaning unknown to its authors; `01 01 01` in the IC-705 capture |
| `0x5A` | 4 | CI-V baud rate | BE; 19200 (`0x4B00`) in the IC-705 capture, and in E1.40's table (**confirmed (static)**); 19200 from the emulated IC-9700 E1.50 (**confirmed (emulator, E1.50)**) |
| `0x5E` | 2 | unknown | wfview's server `0x5001`; the IC-705 capture `01 50`; the emulated IC-9700 E1.50 sends what wfview reads as `5001`, its own server's value (**confirmed (emulator, E1.50)**) |
| `0x61` | 2 | unknown | wfview's server `0x0190` (400); the IC-705 capture `B8 0B` (3000) |

The IC-9700 sent its name "IC-9700", CI-V address `A2`, a MAC address (Icom's OUI `00:90:C7`
followed by the unit's own three bytes) and *commoncap* `0x8010` (**confirmed (radio)**, the Icom
app, commit `6ad6c40`, 19 Sep 2026); a clean-room client read the same capabilities, CI-V `A2`
included, from the real radio and from the emulated E1.50 alike (**confirmed (radio)**, IC-9700
session, real-radio LAN run, 23 Nov 2026). The emulated E1.50 sends the name "IC-9700" and CI-V `A2`
(**confirmed (emulator, E1.50)**, `icomlan.py probe`), and as parsed by `icomlan.py` and wfview
(runs for this page, 23 Nov 2026, icom-emu `1b724c9`, wfview 2.03 from Debian) also: audio name
"ICOM_VAUDIO"; *commoncap* `0x8010` with a MAC at entry `0x0A` (Icom's OUI, `00:90:C7:xx:xx:xx`;
the value is whatever the settings EEPROM holds); CI-V baud 19200; both rate bitmaps the bytes
`01 8B`, which is `0x8B01` read little-endian, 48/24/16/12/8 kHz exactly as Hamlib reports; and
entry `0x5E` read by wfview as `5001`, the value wfview's own server sends (**confirmed
(emulator, E1.50)**). The connection type at `0x50` and the flags were not printed by either
client. GM4BRI's client trusts the CI-V address reported here over
the configured one, because it is the radio's own statement; the model is otherwise only in the
name string, which the owner can change.

**The GUID and "MAC mode".** wfview and GM4BRI's client read LE16 at entry `0x07`. If it is
`0x8010` they treat the radio as identified by its MAC (entry `0x0A`), and in the stream request
rebuild the 16 bytes as zeros with `0x8010` at `0x07` and the MAC at `0x0A`; otherwise they echo
the 16 bytes as a GUID (**reported (wfview)**). The IC-705 E1.40 builds its identity as the UUID
`00000000-0000-1000-8000-<MAC>`: ten fixed bytes, then the six bytes of its "MAC Address"
setting (**confirmed (static)**). In memory those ten bytes are `00 00 00 00 00 00 00 10 80 00`,
so entry `0x07`–`0x08` read little-endian is `0x8010`, and the rebuilt "MAC-mode" bytes are
exactly the radio's GUID. The emulated IC-9700 E1.50 sends the same form in its capabilities,
status and conninfo: seven zero bytes, `10 80 00`, then `00 90 C7` and the three bytes of its
MAC (**confirmed (emulator, E1.50)**, packet dump). kappanhang's IC-705 status and conninfo
captures carry that form,
`00 00 00 00 00 00 00 10 80 00 00 90 C7 xx xx xx` (MAC bytes replaced here) (**reported
(kappanhang capture)**). So "MAC mode" is not a second identification scheme but the UUID's
version and variant bytes (**inferred**), and a client that simply echoes the 16 bytes it was
given is right either way. GM4BRI's client notes that wrong bytes get the stream request ignored
rather than refused (**reported**).

### Conninfo and stream request (`0x90`)

The `0x90` packet travels both ways with different meanings.

**Radio → client: who holds the radio.** Sent after the capabilities, and again when the holder
changes:

| Offset | Field |
|---|---|
| `0x14`/`0x15` | 3 / 0 when unsolicited (the emulated IC-9700 E1.50, both times; this row said 0 / 0 before); reply, type 3 in kappanhang's capture of the answer to its own stream request |
| `0x20` | the radio's GUID |
| `0x40` | radio name, 32 bytes |
| `0x60` | busy, LE32: 0 free, 1 in use; wfview's server also uses 2 for "radio unavailable" |
| `0x64` | the holder's computer name, 16 bytes |
| `0x84` | the holder's IPv4 address, network byte order |

Once a stream request has succeeded, the radio sends a conninfo with busy = 1 and the client's
*own* computer name; kappanhang takes that as its signal that the streams are open (**reported
(kappanhang)**). The emulated E1.50 sends the conninfo unprompted after the token confirm (busy 0)
and again after the status (busy 1), but with the computer name **empty** and the address
`0.0.0.0` both times, to `icomlan.py` and to wfview; the network user in those runs was not an
administrator, and wfview logged "Is the user an admin? false" (**confirmed (emulator, E1.50)**;
see Disagreements). GM4BRI's client reads busy = 1 with *another* name as "in use by <name>", and
busy = 1 with its *own* name, before it has asked, as its own stale session from an earlier
process, which the IC-9700 then releases on its own timer (**confirmed (radio)**, ohs-libs
`9333433`). wfview's server blanks the computer name for non-administrator users (**reported
(wfview)**).

**Client → radio: the stream request**, sent once the client holds a confirmed token and has the
capabilities:

| Offset | Field | Byte order |
|---|---|---|
| `0x10`–`0x1F` | size `0x80`, request 1, type `0x03`, inner seq, token request, token | |
| `0x20` | the radio's GUID, echoed (above) | |
| `0x40` | radio name, 32 bytes, echoed | |
| `0x60` | username, scrambled, 16 bytes | |
| `0x70` / `0x71` | rx enable / tx enable (1 or 0) | |
| `0x72` / `0x73` | rx codec / tx codec | |
| `0x74` | rx sample rate, plain Hz | BE32 |
| `0x78` | tx sample rate, plain Hz | BE32 |
| `0x7C` | the client's local CI-V port | BE32 |
| `0x80` | the client's local audio port | BE32 |
| `0x84` | tx buffer, ms (the radio's jitter buffer for transmit audio) | BE32 |
| `0x88` | "convert", 1 | |

- The rates here are plain values such as 12000, not the capability bitmap; the IC-9700 delivered
  12 kHz audio for a request of 12000 (**confirmed (radio)**, Icom app `6ad6c40`).
- Asking for no audio (rx enable 0, rates 0) is allowed, and the radio then sends none. It is
  GM4BRI's client's default (ohs-libs `lan.py`), but no dated measurement of a session without
  audio is recorded (**reported**).
- Asking for transmit audio makes the radio wait for it, so a client that will not transmit should
  not ask (**inferred** from wfview's and GM4BRI's practice). wfview offers transmit only when the
  capability's transmit bitmap is above 1 (**reported (wfview)**).

### Status (`0x50`, radio → client)

| Offset | Field | Byte order |
|---|---|---|
| `0x10`–`0x1F` | size `0x40`, reply 2, type 3, inner seq, token request, token | |
| `0x20` | the radio's GUID | |
| `0x30` | error: 0, or `0xFFFFFFFF` = refused | LE |
| `0x40` | disconnected: 1 when the radio has closed this client's streams | |
| `0x42` | **CI-V port** | **BE16** |
| `0x46` | **audio port** | **BE16** |

Read little-endian, the ports give a plausible wrong number rather than an obvious error; read
big-endian, the IC-9700's are 50002 and 50003 (**confirmed (radio)**, Icom app `6ad6c40`,
`114f79a`; **confirmed (emulator, E1.50)**: `icomlan.py` read them so, and wfview, which reads
them the same way, found its streams there). The radio returns an audio port even when no audio
was asked for. Error `0xFFFFFFFF`
before any stream was open is "auth failed, try rebooting the radio" in kappanhang; error 0 with
disconnected = 1 is "radio disconnected us" (**reported (kappanhang, wfview)**; neither was
provoked here).

**On the IC-7610.** Main 1.45 and the emulated IC-7610 read this packet with every field
big-endian: the result code as a 4-byte field at `0x30`, and the CI-V and audio ports as 4-byte
fields at `0x40` and `0x44` (defaults 50002 and 50003). Because a port below 65536 leaves the two
high bytes of the 4-byte field zero, those fields carry the same wire bytes as the BE16 ports at
`0x42`/`0x46` above, so a client reading either way gets the same number (**confirmed (emulator)**;
reconciled with the IC-9700 reading). A client should recognise the grant strictly by the total
length `0x50`. The IC-7610 adds one code to those listed: `0xFFFFFFFC` (wire `FF FF FF FC`), the
codec or sample rate was refused; its `0xFFFFFFFD` (wire `FF FF FF FD`) "radio in use" is the same
bytes as the IC-9700's held-by-another code, and a rejection still carries its code at `0x30`
(**confirmed (emulator)**). The `0x90` packet the radio sends straight after the Status is the
conninfo, not a second grant: its `0x40` is the 32-byte radio name, so ports must never be read
from it (**confirmed (static/emulator)**). The field detail is on
[../../ic7610/civ.md](../../ic7610/civ.md).

## The serial (CI-V) port

After its own handshake on the port named in the status packet, the client starts the CI-V stream
with an **open/close** packet:

| Offset | Size | Field |
|---|---|---|
| `0x00`–`0x0F` | 16 | header, length `0x16`, type 0, tracked |
| `0x10` | 2 | `C0 01` (LE16 `0x01C0`) |
| `0x12` | 1 | 0 |
| `0x13` | 2 | serial inner seq, BE |
| `0x15` | 1 | **magic**: open or close |

Close is `0x00` everywhere. For open, wfview and GM4BRI's client send `0x04` and kappanhang sends
`0x05`. `0x04` opens the stream on the IC-9700 (**confirmed (radio)**; **confirmed (emulator,
E1.50)** with `icomlan.py` and wfview, both of which send `0x04`); `0x05` opens it on the IC-705
by kappanhang's account (**reported (kappanhang)**). `0x05` has not been sent to the emulated
IC-9700 (`icomlan.py --open-magic 5` would do it), so whether each works on every radio is
open.

**CI-V data packets** have a 21-byte header followed by the frame:

| Offset | Size | Field | Byte order |
|---|---|---|---|
| `0x00` | 16 | header, length `0x15 + n`, type 0, tracked | LE |
| `0x10` | 1 | `0xC1` | |
| `0x11` | 2 | *n*, the CI-V byte count | **LE** |
| `0x13` | 2 | serial inner seq | **BE** |
| `0x15` | *n* | CI-V bytes, `FE FE … FD` | |

Both layouts were checked byte for byte against wfview and work against the IC-9700
(**confirmed (radio)**, Icom app `859e103` and ohs-libs `lan.py`). In the emulator, `icomlan.py
freq` sent `03` over the LAN's CI-V stream and read 145.000.000 MHz back, and wfview's `19 00`
was answered with the radio's address `A2` (**confirmed (emulator, E1.50)**). On the real
IC-9700 a clean-room client's read-only commands and set-then-restore pairs over this stream were
answered exactly as the emulator answers them — including `07 D1`, which both refuse with `FA`
when SUB is off and accept with `FB` when it is on (**confirmed (radio, SUB off)**, IC-9700
session real-radio LAN run, 23 Nov 2026; **and (emulator, both states)**, `regress_suboff` on
E1.50 and v14, icom-emu `6fcb3c9`). The
firmware echoes each CI-V frame back to the client, as a new `0xC1` packet, before its address
check, which is why LAN clients see their own commands (**confirmed (static)**, icom-emu
`machines/ic9700/notes/firmware/04-civ.md` §4). The frame inside
is ordinary
CI-V ([overview.md](overview.md), "The frame"), addressed to the radio's address from the
capability record. A packet from the radio may hold several frames or part of one, so a receiver
reassembles on `FE FE … FD`. A packet received twice is acted on once, because a repeated
transceive frame is not harmless (**reported (wfview)**).

Three faults found at the IC-9700 with GM4BRI's clients show what the radio does when something
is wrong (**confirmed (radio)**):

- **A malformed header is ignored in silence.** A client built the 21-byte header at the full
  datagram length and appended the frame after it, so the length field and *n* were right but the
  *n* bytes at `0x15` were zeros. The radio answered none of 109 frames and sent no error (Icom app
  `859e103`, 19 Sep 2026; diagnosis in ohs-libs `lan.py`, `send_civ`).
- **The open watchdog must watch data.** wfview re-sends the open every 2 s until CI-V data
  arrives, because, by its authors' account, the radio ignores an open that arrives too early in
  its own start-up. The watchdog must watch the time of the last *data*: pings and idles never
  stop, so a watchdog keyed on any packet never fires (Icom app `859e103`).
- **A wedged stream.** After an unclean exit, a new session can be granted its ports and receive
  audio while the CI-V stream delivers nothing at all, through hundreds of open requests. Only a
  clean log-out and a fresh log-in cured it, twice on 10 Oct 2026 (ohs-libs `9333433`). A radio in
  standby is not wedged: it answers every frame with `FA`.

The firmware caps a payload at 1,364 bytes (see "Inside the firmware"). kappanhang limits a frame
to 80 bytes, after Hamlib (**reported**). A CI-V frame is normally far smaller than either.

**CI-V source.** Inside the IC-9700 the LAN is CI-V source 1; scope output `27 11` is accepted
from the LAN and from USB but not from [REMOTE] (**confirmed (emulator)**, IC-9700 session test
results, claim 15). The "CI-V USB/LAN→REMOTE Transceive Address" (`1A 05 0128` on the IC-9700)
repeats LAN-originated state onto [REMOTE] (**confirmed**, CI-V guide).

## The audio port

The audio port has no open request. Audio starts once the stream request has said where to send
it and the port's own handshake is done; both directions share one socket and one outer sequence
(**confirmed (radio)**, Icom app `6ad6c40`).

**Audio packets** have a 24-byte header followed by the samples:

| Offset | Size | Field | Byte order |
|---|---|---|---|
| `0x00` | 16 | header, length `0x18 + n`, type 0, tracked | LE |
| `0x10` | 2 | ident | LE |
| `0x12` | 2 | audio inner seq | **BE** |
| `0x14` | 2 | 0 | |
| `0x16` | 2 | *n*, byte count | **BE** (unlike the CI-V packet's) |
| `0x18` | *n* | samples | |

Transmit audio from the client carries ident `0x0080`; receive audio carries values such as
`0x9781` in wfview's model, which uses it only for 160-byte fragments and gives it no meaning
(**reported (wfview)**). A receiver can ignore the ident and the byte count: the payload is
everything from `0x18`, which is how GM4BRI's client reads the IC-9700's audio (**confirmed
(radio)**).

**Codecs** (the byte in the stream request; wfview's table, **reported (wfview)** unless marked):

| Code | Format | On Icom radios |
|---|---|---|
| `0x01` | µ-law, 1 channel, 8-bit | yes |
| `0x02` | linear PCM, 1 channel, 8-bit | yes |
| `0x04` | linear PCM, 1 channel, 16-bit LE | yes: the IC-9700 delivers it (**confirmed (radio)**) |
| `0x08` | linear PCM, 2 channels, 8-bit | reported |
| `0x10` | linear PCM, 2 channels, 16-bit | reported; on the IC-9700 the two channels are MAIN and SUB audio (below) |
| `0x20` | µ-law, 2 channels, 8-bit | reported; Hamlib's IC-705 backend calls stereo LPCM16 "I/Q" via this code (see Disagreements) |
| `0x40` | Opus, 1 channel | **wfview to wfview only**; no Icom radio has Opus |
| `0x41` / `0x80` | Opus 2 channels / ADPCM | in current wfview; an older wfview table gave `0x80` as Opus stereo |

**Sample rates.** The capability record carries two LE16 bitmaps. In the high byte, from bit 7
down: 12k, 44.1k, 22.05k, 11.025k, 48k, 32k, 16k, 8k; in the low byte, bit 0 is 24k. `0x8B01` is
therefore 48, 24, 16, 12 and 8 kHz, which Hamlib reports for the IC-9700 and IC-7610 and wfview's
server advertises (**reported (Hamlib `ICOM.md` §5)**). The emulated IC-9700 E1.50 sends `01 8B`, that
is `0x8B01`, for both directions (**confirmed (emulator, E1.50)**), and granted wfview's request for
48 kHz 16-bit mono (codec `0x04`) both ways. kappanhang's IC-705 capture has `0xFF01`,
every rate in the high byte plus 24 kHz (**reported (kappanhang capture)**). GM4BRI's client asks
for 12 kHz because that is what WSJT-X's decoders read, and got 7.98 s of audio in 8 s
(**confirmed (radio)**, ohs-libs `32b9542`).

**Packet size and timing.** Audio goes in 20 ms blocks, and a block larger than 1,364 bytes is
split: 20 ms of 48 kHz 16-bit mono (1,920 bytes) goes as 1,364 + 556 (**reported (Hamlib,
kappanhang, wfview)**). The emulated IC-9700 E1.50, asked for 48 kHz 16-bit mono, sent 606
packets of exactly 960 bytes of samples, 10 ms each, and none of 1,364 or 556 (**confirmed
(emulator, E1.50)**, runs for this page; see Disagreements). The samples were all zero because
no receive audio was injected, so this shows packet framing only. The IC-9700 firmware clamps serial and audio payloads to `0x554` = 1,364
bytes plus an 8-byte header, and halves the cap for sample modes other than `0x80` and `0x10`
(**confirmed (static)**). The 8 bytes are presumably `0x10`–`0x17` of the audio header, and 1,364
bytes plus all headers fits a 1,500-byte Ethernet frame without fragmenting (**inferred**). At
12 kHz 16-bit mono a 20 ms block is 480 bytes, one packet.

**A dead combination.** Hamlib reports that the radio accepts a stream, assigns a port and sends
nothing when rate × channels × bytes per sample is exactly 48,000 bytes/s: 24 kHz 16-bit mono,
48 kHz 8-bit mono, 12 kHz 16-bit stereo. It was measured on the IC-7610 and IC-9700 by Hamlib's
authors (**reported (Hamlib `ICOM.md` §3)**). The IC-9700 firmware has not shown why.

**Transmit audio** is the same packet with ident `0x0080`, tracked, sent no faster than real
time. The radio holds the stream request's "tx buffer" milliseconds before it plays; wfview's
default is 100 ms, and so is GM4BRI's client's.

- Anything later than the buffer covers goes out as a hole on the air, and so does an idle in the
  sequence (above).
- The radio's modulation input must be set to LAN, for example "DATA OFF MOD" = LAN (WLAN on the
  IC-705).
- To end a transmission cleanly, send about 100 ms of silence after the last sample and hold PTT
  about 250 ms more while the buffer drains. The earlier IC-9700 app did this against GM4BRI's
  radio and its transmissions were decoded by other stations (**confirmed (radio)**, as recorded
  in ohs-libs `lan.py`, `TX_TAIL_MS`; no date given).
- Inside the IC-9700, LAN transmit audio is fetched into the 48 kHz modulation stream, 36 samples
  per 0.75 ms tick, by the call at `0x200e76d0` (E1.50) to `0x201fde48` (**confirmed (static)**,
  icom-emu `machines/ic9700/notes/audio-path.md`). That this is where the jitter buffer lives is
  **inferred**.

**Receive audio.** On the IC-9700 the stereo stream feeding the LAN receive send (`0x201fde0c`) is
SSIF0's two slots, which carry MAIN and SUB audio. There is no I/Q path, so what Hamlib labels "I/Q
over LAN" on the IC-9700 is the MAIN/SUB pair (**confirmed (static)**). A retransmitted audio
packet usually arrives too late to be worth replaying, so kappanhang and GM4BRI's client count gaps
rather than ask; wfview asks (**reported**).

## Scope data

The scope has no port or packet type of its own. It travels as CI-V `27 00` wave-data frames on
the serial port once the client has switched the scope on (`27 10`) and its CI-V output on
(`27 11`). On the LAN a sweep is **one** frame (division 01 of 01), where USB sends 11 (IC-9700)
or 15 (IC-7610) divisions: 475 points of amplitude 0–160 on the IC-9700, 689 points of 0–200 and
frame length 704 on the IC-7610 (**confirmed**, Icom's CI-V guide and release information; see
Evidence). The "RS-BA1 scope" feature added to the IC-705 at 1.24 is presumably this path
(**inferred**).

## Limits, busy radios and errors

- **One client at a time.** The IC-9700 gives the streams to one client and refuses another
  (**confirmed (radio)**, as recorded in the Icom app's design notes, `icom/docs/MULTI-RADIO.md`
  and `STANDALONE-PI.md`, commit `e1c190f`; no capture of the second client). wfview's
  documentation and Hamlib say the same (**reported**). According to the clients, a second client
  still logs in and gets the capabilities; its conninfo says busy = 1 with the holder's name and
  address, and no status with ports follows (**reported (GM4BRI's client, kappanhang)**). The
  emulated E1.50, with one `icomlan.py` holding the streams, did let a second log in and gave it
  the capabilities and a busy = 1 conninfo (name empty, address `0.0.0.0`), but **did** answer its
  stream request with a status: error `FF FF FF FD` at `0x30` (`0xFDFFFFFF` read little-endian, a
  code no client documents) and both ports 0 (**confirmed (emulator, E1.50)**, runs for this
  page). A client should treat a non-zero error or a zero port as a refusal; `icomlan.py` at
  `1b724c9` reported it as "streams granted ... port 0", a fault in the tool, not the radio;
  icom-emu `3d89f9d` fixed it to report a refusal, and records this behaviour in gate 27. The holder's streams were not disturbed.
- **Two slots in the firmware.** The IC-9700's connection demultiplexer has **two** slots (stride
  `0x2048`, keyed on the remote id), so a third simultaneous client would find no slot
  (**confirmed (static)**). The IC-705's server also has two, of the same size (below). The emulated E1.50 behaves so: a slot is taken by the first
  are-you-there from a new id, and once two are held a third id gets no I-am-here at all, not a
  refusal (**confirmed (emulator, E1.50)**, gate 27). Earlier pages read the two slots as
  "RS-BA1's two-client limit"; that does not match the one client measured. The likeliest reading
  is one slot for the holder and one for a client being told it is busy (**inferred**; see
  Disagreements).
- **Stale sessions.** An unclean exit holds the IC-9700 for 35–81 s (**confirmed (radio)**); Hamlib
  says about 20 s (**reported**). A clean exit releases it at once (**confirmed (radio)**; and in
  the emulator, repeated `icomlan.py` runs, each ending with a disconnect, are answered at once,
  **confirmed (emulator, E1.50)**). See also the wedged CI-V stream.
- **The radio's client timeout** was not measured on a radio. kappanhang's 3 s ping works, so it
  is longer than 3 s (**inferred**). In the emulator a half-open slot (an are-you-there and
  nothing after) was freed about 70 s of emulated time after it was taken (**confirmed (emulator,
  E1.50)**, one observation, gate 27). That fits the 35–81 s measured after a logged-in client was
  killed, but it is a different case and a single figure.
- **Error replies:** `0xFEFFFFFF` in the log-in reply, bad username or password; `0xFFFFFFFF` in a
  token reply, token refused, ask again; `0xFFFFFFFF` in a status, connection refused; status
  disconnected = 1, streams closed by the radio (**reported (wfview, kappanhang)**; the first also
  seen on GM0OTB's IC-705). Add `0xFDFFFFFF` (bytes `FF FF FF FD`) in a status with ports 0:
  the radio is held by another client (**confirmed (emulator, E1.50)**).
- **Repeated wrong passwords.** Whether a radio locks an account after several failures is not
  known; GM4BRI's client stops retrying so as not to find out.
- **Standby.** A radio in standby still runs the LAN server and answers CI-V with `FA`
  (**confirmed (radio)**, ohs-libs `9333433`). IC-9700 1.44 added a flag check before a LAN-side
  call in the power sequence, which its notes describe as fixing an "RS-BA1 network delay at
  standby/power-on" (**confirmed (static)**, release diff; meaning **inferred**).

## Inside the firmware

Only the IC-9700 E1.50 and IC-705 E1.40 have been read. The IC-9700's server was re-read whole in
the 9700 Emulator session's firmware study (icom-emu
`machines/ic9700/notes/firmware/10-network.md` §4, commit `97d124a`), whose sceptic pass
corrected two readings this page had taken from the earlier function map. Since 23 Nov 2026 icom-emu models the
IC-9700's Ethernet controller (the RZ/A1H's ETHER) and its LAN8710A PHY, so the E1.50 server now
runs; what that showed is marked **confirmed (emulator, E1.50)** below and above. The IC-7610's
Ethernet has since also been modelled and its Main 1.45 LAN server seen running, so the IC-7610
wire facts marked **confirmed (emulator)** here and on [../../ic7610/civ.md](../../ic7610/civ.md)
are on the emulated radio; nothing yet models the networking behind the IC-705's WLAN module, so
the IC-705's entries have not run.

**The LAN under the server (E1.50, emulator).** The driver brings ETHER up after power-on (init
`0x201fb5a4`, descriptors `0x201fb408`, receive `0x201fb69c`), polls the PHY's link every 20 ms
by bit-banging MDIO (`0x201fc0f4`, `0x201fc124`), and once the link is up asks for an address by
DHCP and sends ARP, DNS and NTP. The server on the control port listens only when "Network
Control" is on (**confirmed (emulator, E1.50)**, icom-emu `machines/ic9700/notes/bring-up.md`
gate 27; the board side is on [../../ic9700/hardware.md](../../ic9700/hardware.md)).

**How the IC-9700's server starts** (study 10 §4.1, **confirmed (static)**). `rsba1_server_start`
(`0x20201890`) reads the three port numbers from the network settings (`0x20662684`), opens three
UDP sockets and starts three tasks named `CtrlUSv`, `AudioUSv` and `SerialUSv`. It runs only with
"Network Control" on: it tests bit `0x40` of `0x204112bc`, and that this bit is the menu item is
shown by the emulator rather than the code. Which task serves which socket is inferred from the
order, not resolved.

**IC-9700 E1.50** (main image, base `0x20005000`). From the IC-9700 session's RS-BA1 function
map, 22 Nov 2026, its test results (claims 1, 2 and 7) and the firmware study; all **confirmed
(static)**:

| Address | What |
|---|---|
| `0x203c7434` | 95-byte passcode table |
| `0x20200b2c` | a three-instruction getter next to the scramble, with 15 unrelated callers; earlier pages called this the scramble |
| `0x20200b38` | the scramble loop: range check, table scan, subtract position, mod 95, + `0x20` |
| `0x20200bc0` | `rsba1_sid_mint`: a **random** 32-bit id — `srand` reseeded from a RAM word (`0x20410834`), then four `rand()` draws packed one byte each; one caller, `0x20203720`, in the type-3 arm. The function map called it the scramble's wrapper; the study's verifier found it never touches the table. The RAM word has no writer in the main image, so whether the id varies per session is open (an emulator step across two type-3 requests would settle it) |
| `0x201ff6c0` | `rsba1_user_auth`: the credential check, the scramble loop's only caller (twice), over the two network users |
| `0x20201400` / `0x2020154c` | builders of the capabilities and the conninfo; both write every field one at a time at connect time, so no constant for `0x8010` or the rate bitmap exists in the image |
| `0x201fef64` (loop at `0x201ff09c`–`0x201ff0f0`) | `rsba1_conn_demux`: two slots from `0x205b1fb8`, stride **`0x2048`** (the function map's `0x2050` was one word out; the serial and audio stream contexts sit at the base plus two and three strides), keyed on the remote id at slot + `0x0C` and the local id at + `0x10`, ready flag at + `0x29`. In the emulator two new ids fill it and a third is not answered (**confirmed (emulator, E1.50)**) |
| `0x2020355c` | control-port dispatcher; 8-way jump table at `0x202035f0`. A breakpoint here caught a client's are-you-there in `r1` (**confirmed (emulator, E1.50)**) |
| `0x20203618` / `0x20203660` / `0x202036a8` / `0x202036e8` | arms for types 0, 1, 2 and 3 |
| `0x2020395c` | type 4: drop |
| `0x202037e0` / `0x2020381c` / `0x20203920` | arms for types 5, 6 and 7; type 5 clears ready flags, type 6 calls into the serial and audio stream set-up |
| `0x20203764`–`0x202037d0` | builds a `0x10` reply of type 4 with both ids, sent through `0x20203400` |
| `0x201fe29c`, `0x201fe2a8`, `0x201fe830`, `0x201fe83c` | `0x554` payload clamps; + 8 header at `0x201fe848`; halving branch at `0x201fe2ac` |
| `0x201fde0c` / `0x201fde48` | LAN receive-audio send / LAN transmit-audio source |
| session structure | + `0x0A` seq, + `0x0C` remote id, + `0x10` local id, + `0x28`/`0x29` ready flags |

**The type-3 arm reads as "are you there", not the log-in.** The session's notes, and from them
the earlier wording of [../../ic9700/civ.md](../../ic9700/civ.md) and [overview.md](overview.md),
called it the log-in, because it calls what was then taken for the scramble wrapper and stores a
value labelled "token".
But the arm answers with a `0x10` packet of type 4 carrying both ids, which is exactly the
I-am-here every client waits for after sending type 3, and the clients' log-in is a type-0 `0x80`
payload, which this dispatcher would hand to the type-0 arm. The emulator has since shown the
behaviour: a type 3 to E1.50 is answered with a type-4 I-am-here carrying the radio's id, and a
type-0 `0x80` log-in then succeeds (**confirmed (emulator, E1.50)**). The arm checks the
client's identity against the slot, then mints the radio's own id for the port with
`rsba1_sid_mint`, a random number from `rand()`, not from the scramble, and stores it at session
+ `0x10` (**confirmed (static)**, study 10 §4.4; this page had inferred a scramble-based id). The
IC-705 does the same at are-you-there (below). The study's own table labels the arm
"login/token", the earlier reading under another name.

**The same call site across releases.** The "LAN TX fetch" call that feeds LAN transmit audio to
the modulator has been located in all 31 IC-9700 releases, for example J1.02 `0x200c5f48`, E1.20
`0x200d554c` and E1.50 `0x200e76d0` (**confirmed (static)**; full table in icom-emu
`machines/ic9700/notes/firmware-versions-diff.md` §6). The server routines themselves are mapped
only in E1.50.

**IC-705 E1.40** (IC-705 session test results, 22 Nov 2026, claim 4; all **confirmed (static)**):
RS-BA1 code at `0x201F6000`–`0x201FB800`; ping builder `0x201FB0DC`; token `0x201F712C`; log-in
`0x201F6F64`, `0x201F7B90` and `0x201F7D94`; capability record built by `0x201F908C` into
`0x205D8544`; connection-type string filled by `0x201F91D4` into `0x205D852C`; port table
`0x202F1B14`; strings "ICOM_VAUDIO" `0x201F9300`, "ADSL/CATV" `0x201F9328` and "FTTH"
`0x201F933C`. The record holds the name at + 1, the audio name at + 33, the GUID at + 65, `0x50` at
+ 92, 400 at + 96 and the baud rate at + 104. The values `0x50` and 400 look like the wire's
unknowns at entry `0x5E` (`01 50`) and `0x61` (wfview's `0x0190`) (**inferred**).

**The IC-705's server (705E140).** Read statically from the 705E140 image (IC-705 static
reading, 705E140, 24 Nov 2026, relayed by the 705 Emulator session; all **confirmed (static)**
unless marked). A separate independent static analysis of the same image, 24 Nov 2026,
reproduced the server's shape — the three UDP sockets bound from settings, the Network-Control and
IP-acquired gate, the default ports 50001/50002/50003, the two client slots and the PRNG session
id — and corrected two details noted below (the `0xC1` direction and the TCP listener's identity).
Since then the emulated IC-705 has exercised the server end to end: with the CC3120 model bridged to
the host (`-global ic705-cc3120.hostnet=on`), it completes a full Icom network remote-control
session — log-in, a CI-V round trip and audio on 50001–50003, the radio side of an SDR-Control
session — so the log-in, the CI-V stream and the audio stream are now **confirmed (emulator,
E1.40)** (icom-emu `0a455ad`); AP→Station switching and 64-hex WLAN keys are traced. The client used
was written from CardSat's and RigPlane's public documentation and then compared against wfview to
confirm nothing was copied.

- **The network chip.** The WLAN is a TI CC3120 network processor on the CPU's RSPI channel 1,
  driven by TI's SimpleLink host driver (`sl_Start`, `sl_Socket`, `sl_Bind`, `sl_RecvFrom`,
  `sl_SendTo` and the rest, at `0x2024e000`–`0x2025a000`, with Icom's glue). The radio's own
  firmware never sees Ethernet frames: it asks the CC3120 for sockets, and TCP/IP runs inside the
  module. Everything the server sends goes out as a SimpleLink command over SPI.
- **One UDP task for all three ports.** A server-manager task starts **one** UDP server task
  (entry `0x201f950c`), which opens three UDP sockets and binds the Control, Serial and Audio
  ports from the settings (the control port from config + 2, serial + 4, audio + 6), then waits
  on readiness from a shared `select` service task. Received datagrams go to three handlers:
  control `0x201f6b60`; audio `0x201f5b84` (its constants `0x80`, 960 and 1364); and serial
  `0x201fa2d4`, which frames on `FE`/`FD` (an independent static analysis found `0xC1` *written*
  there as the outgoing serial-envelope marker, not tested on input). The socket handles are
  named `CtrlUSv`, `AudioUSv` and `SerialUSv`.
- **When it starts.** Only after the WLAN has acquired an IP address (the IPv4-acquired event
  sets a status bit, which starts the IP services) **and** with Network Control on: the manager
  copies the settings and, if Network Control is 0, parks in a wait loop. The network users'
  IDs and passwords are needed only at log-in, not for the server to start.
- **Two client slots**, each about 8,264 bytes (`0x2048`), matched by source IP and the two 32-bit
  ids at bytes 8–15 of the packet; flags at slot + 40 (in use) and + 41 (ready).
- **A per-session 32-bit id.** An are-you-there (type 3) takes a free slot (or the one already
  matching the client), records the client's id, IP and port, and makes a fresh radio id from four
  bytes of a software PRNG seeded from a timer tick (`0x201f87f8`), which it returns in the 16-byte
  I-am-here (type 4) with the client's id. An independent static analysis confirmed the two slots
  and the PRNG id, and notes it is a per-session handshake value, not a persistent radio identity
  or a hardware random source. The ids are opaque to the radio, copied byte for byte.
- **Other network services** on the same chip: NTP on UDP 123 (a client, sending 48-byte requests),
  a UDP responder on 137 that validates NetBIOS name queries against the configured name (the
  "Network Radio Name"), and a **TCP listener on port 60000**, internal name `PicTSv`, whose
  receive path reaches a picture/file-writing worker — most likely picture transfer (**inferred**).
  An independent static analysis of 705E140 identified the port and name. The D-STAR gateway uses
  its own UDP and TCP sockets.
- **Unknown here:** whether the server also starts in Access Point mode (it depends on the module
  reporting an address for its own AP), the radio's default port values as read from its default
  table (50001–50003 are the clients' convention), and the per-type behaviour of control types
  0, 1, 2 and 7.

**The two servers compared.** The IC-9700 and IC-705 servers share their shape: **both have two
client slots, of the same `0x2048`-byte size**, both mint a random 32-bit id for the radio at
are-you-there with `rand()`, both keep two network users (User1, User2), and both name the
streams `CtrlUSv`, `AudioUSv` and `SerialUSv`. They differ below that: the IC-9700 runs its own
TCP/IP stack on its Ethernet controller and, by the study's reading, starts three tasks named
after the streams, where the IC-705 delegates TCP/IP to the CC3120 and runs one UDP task with
three sockets; and the IC-705's server waits for the WLAN to have an address as well as for
Network Control. Whether the IC-9700's three names are tasks, as its study reads, or socket
names, as on the IC-705, is worth one more look (**inferred** that the designs are one code base,
from the shared names and sizes).

**IC-7610 (Main 1.45).** Now read statically and seen running in the emulator for the LAN wire
contract: the three-stream handshake; the connection request's field layout; the `0x50` status
grant (result code at `0x30`, CI-V and audio ports as 4-byte big-endian fields at `0x40`/`0x44`)
and the `0x90` conninfo that follows it; the 100 ms ping and idle discipline on control and CI-V
(none on audio); the type-1 retransmit form (single, and *n* (first, last) pairs); and CI-V frames
echoed before being answered with the addresses reversed. The IC-7610's page has the detail
([../../ic7610/civ.md](../../ic7610/civ.md)). The server's own addresses in the 1.45 image are not
mapped here.

## wfview's server mode

wfview can be the *radio* end of this protocol for a radio attached to the computer by USB or
serial, which is how an IC-7300 or IC-7100 becomes reachable over the network. Its stated aim is
compatibility with Icom's RS-BA1 and with wfview clients. All of the following is **reported
(wfview manual and source, GPL-3.0)**, summarised in this page's own words:

- It serves Icom radios only, on the same three ports, and warns against remapping them.
- Each user has a username, a password and a type (full, full without transmit, monitor only),
  but the manual says privileges are not enforced; in the Icom server code the type only decides
  whether the holder's computer name is shown in conninfo.
- It answers are-you-there and are-you-ready as a radio does. It accepts the username and password
  scrambled or in plain text, answers a bad log-in with `0xFEFFFFFF`, and sends "WFVIEW" as the
  connection string.
- A token confirm gets the capabilities and one conninfo per radio; a release ends the session; a
  `0x04` closes the streams and re-sends the conninfo.
- Its capability record carries "ICOM_VAUDIO", `0x073F` or `0x0707`, `0x8B01` when every rate is
  offered, fixed `0x5001` and `0x0190` in the two unknown fields, and the radio's CI-V address
  and baud rate.
- Unlike a real radio, it allows several control sessions at once. It pairs each client's serial
  and audio sockets with its control session by IP address, routes CI-V replies by the
  requester's controller address, and takes transmit audio from whichever client last asked for
  a stream.
- It drops a client after 15 s of silence and purges its retransmit buffer after 10 s.
- A wfview client offers Opus only when the log-in reply says "WFVIEW"; otherwise it uses 16-bit
  PCM. A real radio's "FTTH" sets wfview's high-bandwidth flag.

## Implementing a server

The minimum a server needs to satisfy RS-BA1, wfview, kappanhang and GM4BRI's client. It is drawn
from GM4BRI's fake radio, which his client accepts, and from wfview's server, which RS-BA1 accepts
according to wfview; as a whole it is **inferred**, and no server built from it has yet been tried
with Icom's RS-BA1. The emulated IC-9700 is now a reference to test against: a server that wfview
and `icomlan.py` treat as they treat E1.50 in icom-emu passes steps 2, 5–9 as far as those
clients go. Add to step 1 that a slot is taken at the first are-you-there from a new id, and that
the real firmware has two.

1. **Three UDP sockets**, by default 50001–50003. Reply to each datagram's source address and
   port, and key per-client state on (address, port).
2. **On every port**, answer `0x03` with a `0x10` type-4 I-am-here (seq **0**, your id for this
   port, theirs in received id), and `0x06` with a type-6 I-am-ready (seq **1**; the emulated
   IC-9700 copies the client's seq, which every client sends as 1). kappanhang
   matches the first eight bytes, seq included: `10 00 00 00 04 00 00 00` and
   `10 00 00 00 06 00 01 00`.
3. **Pings.** Answer with byte `0x10` = 1 and the same four bytes; send your own every 500 ms;
   drop a client after about 15 s with no traffic.
4. **Sequence numbers per port.** Number every tracked packet, keep at least 500 (or 10 s), and
   answer retransmit requests in both forms, reading each list pair as a range. Answer a number no
   longer held with an idle carrying it. Send an idle only after 100 ms with nothing tracked sent,
   and never in the middle of audio.
5. **Log-in (`0x80`).** Reverse the scramble on `0x40` and `0x50` and compare. Reply with `0x60`:
   the token request echoed at `0x1A`, a fresh token at `0x1C`, 0 or `0xFEFFFFFF` at `0x30`,
   "FTTH" at `0x40`. Make it the first tracked packet on the port, **seq 1** (kappanhang matches
   `60 00 00 00 00 00 01 00`). Send "WFVIEW" only if you implement Opus.
6. **Token (`0x40`).** On `0x02`, send the capabilities, then a conninfo with busy 0. On `0x05`,
   reply 2, type 5, response 0 (kappanhang waits for this before asking for streams). On `0x01`,
   free the session.
7. **Capabilities.** `0x42` bytes of header, one radio (BE16 at `0x40`), then one `0x66` entry:
   - a GUID of the form `00…00 10 80 00` plus six MAC-like bytes, which reads as "MAC mode"
     `0x8010` to wfview-derived clients and echoes correctly either way;
   - the model name at `0x10`, "ICOM_VAUDIO" at `0x30`, `0x073F` at `0x50`;
   - **the radio's real CI-V address at `0x52`**, since clients address frames to it and trust it
     over their own configuration;
   - receive and transmit bitmaps at `0x53`/`0x55`, for example `0x8B01`; the transmit one must be
     above 1 or wfview and GM4BRI's client will not offer transmit;
   - three `0x01` bytes, then the baud rate (BE32) at `0x5A`.
8. **Stream request (`0x90`, type 3).** Record the codecs, rates and client ports; reply with a
   `0x50` status (GUID at `0x20`, error 0, **CI-V and audio ports big-endian at `0x42` and
   `0x46`**); then send a conninfo with busy = 1 and the client's own computer name, kappanhang's
   "go" signal. To a second client, send busy = 1 with the holder's name and grant nothing.
9. **Serial port.** Treat a `0x16` packet with magic `0x04` or `0x05` as open and `0x00` as close.
   Unwrap `0xC1` packets (LE count at `0x11`, frame at `0x15`), and wrap the radio's frames the same
   way with your own BE inner seq.
10. **Audio port.** Send receive audio in 20 ms blocks of at most 1,364 bytes per packet with the
    24-byte header (BE seq at `0x12`, BE count at `0x16`), at the codec and rate asked for;
    support at least `0x04` and `0x01`. Accept transmit audio with ident `0x0080` into a jitter
    buffer of the requested length. Either refuse the 48,000 bytes/s combinations or support them.
11. **Leaving.** On a token release, a disconnect or a timeout, close the streams and free the slot.
    A real radio holds the slot for up to a minute and a half after an unclean exit; a server need
    not copy that.

A server should not need real encryption (there is none to match), Opus (no Icom radio has it),
or the type-2 and `0x14`-byte "watchdog" packets (wfview defines the watchdog structure, but no
client sends it).

## Security

- **The scramble is obfuscation, not cryptography.** The table is fixed, public and the same on
  every radio and client; there is no key, salt or challenge. One captured log-in, or a stream
  request (which repeats the scrambled username), gives the credentials. A client has to store the
  password in a form it can reverse; GM4BRI's app makes it write-only through its API for that
  reason.
- **No TLS, no DTLS, no integrity check.** Every port is plain UDP, and the token is a 32-bit value
  sent in clear in every control payload. Someone on the path can read the CI-V and audio, inject
  CI-V into an open stream by forging the ids and sequence, or replay a log-in (**inferred** from
  the format; no attack was tried).
- **Port forwarding** the three ports to the Internet exposes all of this. Icom's guidance for
  Internet use asks for a static address or dynamic DNS for the server PC, and the 1.10 "UDP hole
  punch" addresses NAT, not security (**reported (Icom America)**). A VPN or an overlay network is
  the safe way to reach a radio remotely, and needs no change to the protocol: GM4BRI's relay onto
  an overlay network carries a full session (**confirmed (radio)**, ohs-libs `32b9542`).
- **Interoperability.** The same client works with the IC-9700 and, by kappanhang's and GM0OTB's
  experience, the IC-705, apart from the radio's name and CI-V address, which it reads from the
  capability record. wfview's server speaks to RS-BA1 by wfview's account (**reported**).

## Disagreements and open points

### Disagreements

- **What type 3 is.** Earlier wording in [../../ic9700/civ.md](../../ic9700/civ.md),
  [overview.md](overview.md) and [../../ic9700/open-questions.md](../../ic9700/open-questions.md),
  following the IC-9700 session's notes, said "type 3 is the log-in, which mints the session token
  through the scramble". Every client sends type 3 as are-you-there and gets back the type-4 `0x10`
  packet this arm builds, and the log-in is a type-0 `0x80` payload. This page and those pages now
  read the arm as are-you-there, minting the radio's id. **Resolved for the behaviour** by the
  emulated E1.50, which answers a type 3 with a type 4 and accepts the log-in as a type-0 payload
  (**confirmed (emulator, E1.50)**). The id-minting part, inferred here as scramble-based, is
  settled by the firmware study: a random id from `rand()` (**confirmed (static)**). The same notes,
  and the study's table, label arms 0, 1 and 2 in ways that do not match the clients' types
  ("disconnect/are-you-there", "ready/idle"); those labels are guesses. The IC-705's reading,
  where type 0 is tracked data, 3 are-you-there, 5 disconnect and 6 are-you-ready, fits the
  clients.
- **Where the scramble is.** Earlier pages gave `0x20200b2c` as the scramble routine. The IC-9700
  session's function map says that is a three-instruction getter and the loop is at `0x20200b38`.
  The pages now follow the function map, and so does icom-emu's client-side note
  (`machines/ic9700/notes/lan-protocol.md`: table at `0x203c7434`, inverted at `0x20200b38`). No
  disagreement remains; the emulator log-ins show the clients' scramble is the one the firmware
  reverses. The routine at `0x20200bc0`, which this page and the function map called the
  scramble's wrapper, is the random id generator; the scramble's callers are in the credential
  check `0x201ff6c0`.
- **Slot stride: `0x2050` or `0x2048`.** The function map gave `0x2050`; the firmware study's
  verifier recomputed the index arithmetic as `0x2048` and found the stream contexts at the base
  plus two and three times that. `0x2048` is followed, and is also the IC-705's slot size.
- **Two slots against one client.** The firmware has two connection slots; the IC-9700 gives the
  streams to one client. Earlier pages called the slots "RS-BA1's two-client limit", and
  [civ-engine.md](civ-engine.md) suggests CI-V source 2 may belong to a second client. The radio
  measurements, wfview's documentation and Hamlib all say one client. Both facts stand; what the
  second slot is for is open (below).
- **CI-V open magic:** `0x04` (wfview; GM4BRI's client on the IC-9700; also the emulated E1.50
  with `icomlan.py` and wfview) against `0x05` (kappanhang; IC-705). Both work for their authors.
  icom-emu's `lan-protocol.md` lists this among its uncertain points; for the IC-9700 E1.50 and
  `0x04` it is settled.
- **Byte order of the ids:** little-endian (wfview) against big-endian (kappanhang). The radio
  does not seem to care (**inferred**).
- **Ping interval:** 500 ms (wfview) against 3 s (kappanhang). Both work.
- **Retransmit lists:** pairs read as ranges (kappanhang), written as (*n*, *n*) (wfview), or read as
  single numbers (GM4BRI's client).
- **Codec `0x80`:** Opus stereo in an older wfview table (copied into a comment in GM4BRI's
  client); ADPCM, Kenwood only, in current wfview, where Opus stereo is `0x41`. morozsm's icom-lan
  calls port 50003 "Opus audio streaming", which is wrong for Icom radios: wfview's manual says no
  Icom radio supports Opus.
- **The sample-rate bitmap.** A comment in wfview's server source lists per-rate bits that do not
  match the constants it uses. Hamlib's reading fits `0x8B01` = 48/24/16/12/8 kHz exactly and is
  followed here. GM4BRI's client calls these fields "counts of rates"; they are bitmaps, though its
  "< 2" test still works.
- **Connection type at entry `0x50`:** `0x073F` Ethernet and `0x0707` WLAN per Hamlib and wfview;
  `3F 3F` in kappanhang's IC-705 capture.
- **The IC-705's GUID.** E1.40 builds `00000000-0000-1000-8000-<MAC>`, and kappanhang's status
  and conninfo captures carry that form, but its *capability* capture carries a random-looking GUID
  (`93 8A 01 24 …`). Either that capture predates RS-BA1 v2 (J1.09) or it comes from another
  session.
- **I/Q over LAN.** Hamlib's IC-705 backend marks it I/Q-capable (stereo LPCM16, codec `0x20`).
  But `0x20` is µ-law stereo in wfview's table, and on the IC-9700 the stereo LAN stream is
  MAIN/SUB audio (**confirmed (static)**). The IC-7610's "LAN AF/IF output" is probably the 12 kHz
  IF used for DRM rather than I/Q (IC-7610 session findings, 22 Nov 2026, claim 20; **inferred**).
  Unresolved for the IC-705 and IC-7610.
- **Stale-session hold:** 35–81 s measured on the IC-9700; about 20 s per Hamlib; about 70 s
  (emulated time) for a half-open slot in the emulated E1.50. The three are not the same case
  (a killed logged-in client, Hamlib's unstated one, an are-you-there with nothing after), so
  they need not agree; they are listed together because each is a timer of the radio's.
- **The request/reply byte at `0x14`.** This page had 1 for a client's request, 2 for the radio's
  reply and 0 in the radio's unsolicited conninfo. icom-emu's `lan-protocol.md` notes 3 in the
  IC-705 capture's conninfo and 1 from wfview's server. **Resolved for E1.50:** a packet dump of
  an `icomlan.py` session shows 2 in the log-in reply, capabilities, status and token replies, and
  **3** (with `0x15` = 0) in both unsolicited conninfo packets (**confirmed (emulator, E1.50)**,
  runs for this page). The table now says 3. wfview's server's 1 is its own; clients that ignore
  the byte, as wfview and `icomlan.py` do outside token replies, are unaffected.
- **The radio's inner sequence.** This page said each side's inner seq "counts this side's control
  payloads". In the same dump E1.50's replies carry the inner seq of the request they answer, and
  its unsolicited conninfo carries 0 (**confirmed (emulator, E1.50)**). Clients do not check it,
  so nothing breaks either way; a server should echo it.
- **What the second slot is for, and the one-client limit.** The emulator confirms two slots and
  that they are taken at are-you-there, before any log-in, so a client that is about to be told
  "busy" already holds one. In the emulator a second client did log in in the second slot and was
  refused streams with error `0xFDFFFFFF` (above), which fits the reading "one slot for the holder
  and one for a client being told it is busy" and settles the one-client limit for E1.50.
  Against the clients' account, the refused client *does* get a status, not silence. Whether the
  second slot also fills CI-V source 2 is open.
- **A conninfo with busy = 0 to the holder.** While the first client still held the streams, the
  radio sent it a conninfo with busy = 0, between its first and second token renewals and after
  the second client had come and gone (**confirmed (emulator, E1.50)**, one run). Its streams
  kept running. Whether the second client's departure or the renew caused it is not known;
  a client should not take busy = 0 as losing the radio.
- **When the radio sends conninfo.** The order here (capabilities, then conninfo with busy 0,
  then the client's stream request) is wfview's; kappanhang sends its stream request after a
  token renew instead. icom-emu's `lan-protocol.md` leaves open whether the IC-9700 sends the
  conninfo unprompted. **Resolved for E1.50:** it does, straight after the capabilities, and
  again with busy 1 after the status (**confirmed (emulator, E1.50)**, runs for this page).
  kappanhang's order presumably works too, since the radio need not wait for anything.
- **The holder's name in conninfo.** kappanhang waits for a busy conninfo carrying its *own*
  computer name, and GM4BRI's client reads its own name there as a stale session of its own.
  The emulated E1.50 sent the name empty and the address `0.0.0.0` to a non-administrator user.
  wfview's server blanks the name for non-administrators in the same way, so the likeliest
  reading is that the radio's "Administrator" flag on the network user decides it (**inferred**;
  not tried with an administrator). GM4BRI's IC-9700 did send a name, so the two observations do
  not conflict if his user is an administrator, which is not recorded. A client that needs its
  own name back should not rely on it.
- **Receive audio packet size.** Hamlib, kappanhang and wfview describe 48 kHz 16-bit mono as
  20 ms blocks sent as 1,364 + 556 bytes. The emulated IC-9700 E1.50 sent 960-byte packets, 10 ms
  each (**confirmed (emulator, E1.50)**). Either the IC-9700 differs from the radios those clients
  were written against (the IC-705 in kappanhang's case), or the firmware chooses its block length
  from something the emulator does differently (its audio tick runs slower than real time). Only
  a capture from a radio settles it (open point 8). Receivers that take the payload as everything
  from `0x18`, as recommended above, are unaffected.
- **The retransmit list's length.** This page writes `0x10 + 4n` with *n* pairs; icom-emu's
  `lan-protocol.md` writes `0x10 + 2n` with *n* 16-bit numbers. The same packet, counted
  differently. The IC-7610 Main 1.45 reads the list as *n* (first, last) pairs, 16 + 4*n* bytes,
  the second of each pair inclusive (**confirmed (static)**; and **confirmed (emulator)**), which
  is the `0x10 + 4n` form here.
- **"FTTH" and "ADSL/CATV":** what the Internet Access Line setting changes is unknown; wfview
  treats "FTTH" as high bandwidth.

### Open points: on the wire (a radio and a packet capture)

A capture here means `tcpdump` on UDP 50001–50003 with every other client (wfview, RS-BA1, the
Icom app) closed, since the radios take one client at a time.

1. **What Icom's RS-BA1 itself sends.** Every layout here comes from the open-source clients. A
   capture of RS-BA1 V2.41 logging in to the IC-9700 would settle the open magic, `0x0798`
   "resetcap", the ping payload, whether type 2 or the `0x14` watchdog is ever sent, the codecs and
   rates it asks for, its computer name, and its order of release, close and disconnect. This is
   the single most valuable capture.
2. **Open magic.** Send `0x04` and `0x05` to each radio and see whether CI-V follows; try
   `0x01`–`0x03` and `0x06` to see whether the byte is read as flags.
3. **The second and third client.** With one client holding the IC-9700, does a second get
   I-am-here on all ports, the log-in reply, the capabilities and a busy conninfo? Does its stream
   request get error `0xFFFFFFFF`, or nothing? Does a third get no I-am-here at all, as two slots
   would predict? *Answered for E1.50 in the emulator* (**confirmed (emulator, E1.50)**, runs for
   this page): a second client gets I-am-here, the log-in reply ("FTTH"), the capabilities and a
   conninfo with busy = 1; its stream request is answered with a status whose error is
   `FF FF FF FD` and whose ports are 0; and with two slots held a third id gets nothing. Still
   wanted: the same on a radio, and whether RS-BA1 itself words the refusal.
4. **The stale-session timer.** Kill a client without logging out and time when a new session gets
   its ports, ten times over. Does the hold depend on the last token renewal or the ping history?
5. **The radio's client timeout.** Stop answering pings while idling, then stop idling while
   pinging; how long until the radio disconnects or frees the slot? Find the longest ping interval
   it tolerates.
6. **Retransmit ranges.** Drop received packets and capture the radio's requests: does it ever
   send a pair with first ≠ last, how many does it ask for, and when does it give up?
7. **The 48,000 bytes/s trap.** Ask the IC-9700 for 24 kHz 16-bit mono, 48 kHz µ-law and 12 kHz
   16-bit stereo, and confirm no audio arrives.
8. **Receive packet sizes and idents.** Record datagram sizes and the ident at `0x10` for each
   codec and rate. Is a block ever split below 1,364 bytes, and does `0x9781` appear?
9. **Stereo audio.** Confirm that the IC-9700's codec `0x10` carries MAIN and SUB; ask the IC-705
   for `0x20` and `0x10` and see whether either carries I/Q.
10. **Wrong-password lock-out.** Does any radio lock an account, or slow its replies, after
    repeated `0xFEFFFFFF`? Use a test account.
11. **"FTTH" against "ADSL/CATV".** Change the IC-9700's Internet Access Line setting and compare
    the log-in string, ping rate, retransmit behaviour and audio packet size.
12. **The wedged CI-V stream.** Reproduce it (SIGKILL a client, log in at once) and capture
    whether the radio's serial-port id or seq differs from a healthy session, and whether a close
    and re-open without a new log-in revives it.
13. **Capability fields.** Read the IC-9700's and IC-7610's record byte by byte (connection type,
    bitmaps, flags, the two unknowns), then change the Network Radio Name and confirm the name
    follows.
14. **The IC-705's capability GUID** on E1.40: the MAC-derived form, or random as in kappanhang's
    capture? If random, from which release?
15. **Which firmware the IC-9700 measurements were made on** is not recorded in the commits cited.

### Open points: in the firmware (static now, emulator later)

16. **The type-2 arm** (`0x202036a8`): what packet does it expect, and does any client send it?
17. **The type-3 arm** (`0x202036e8`): that it is are-you-there is now **confirmed (emulator,
    E1.50)**, and the firmware study reads the id it mints as random (`0x20200bc0`, `srand` and
    `rand()`), not derived from the client's or from the scramble (**answered, static**). Stepping
    the arm would confirm it in the running firmware.
18. **Where the log-in is checked:** partly answered. The credential check is
    `rsba1_user_auth` (`0x201ff6c0`), which runs the scramble routine over the two network users'
    stored fields and compares (study 10 §4.4). Still open: the type-0 payload parser that
    recognises the `0x80` log-in and calls it, and the token generator. Also open: which of the
    three tasks named after the streams serves which socket (study 10, open question 2); on the
    IC-705 one task serves all three.
19. **The two slots:** is the second only a "busy" slot, or can it hold a second client with
    streams, and is it what fills CI-V source 2? Answered: when both are full the radio sends
    nothing, not even an I-am-here (**confirmed (emulator, E1.50)**); slots are taken at
    are-you-there, and a half-open one lasts about 70 s of emulated time.
20. **The halving branch** at `0x201fe2ac`: map the mode bytes `0x80` and `0x10` to the codec table.
    Is `0x80` an Icom-internal code, not wfview's ADPCM?
21. **The 48,000 bytes/s trap in code:** a compare against `0xBB80`, or an equivalent product, in
    the packetiser.
22. **The radio's timeouts:** the session-expiry constants in the server tick (around
    `0x2020109c`). One figure is now measured in the emulator, about 70 s for a half-open slot;
    the constant behind it is not read.
23. **IC-705 E1.40 field maps:** walk the `0x50`/`0x60`/`0x90`/capability builders in
    `0x201F6000`–`0x201FB800` and find the log-in decode.
24. **IC-7610:** *partly done.* Main 1.45 has been read for the LAN wire contract and seen running
    in the emulator — the three-stream handshake, the `0x50` grant with its all-big-endian ports,
    the result codes, the ping and idle discipline, the retransmit form, and CI-V echoed then
    answered ([../../ic7610/civ.md](../../ic7610/civ.md)). Still open: mapping the server's own code
    in the 1.45 image, and checking its payload cap.
25. **Across releases:** diff the IC-9700 dispatcher in J1.02 and E1.10, before and after "UDP hole
    punch". Did hole punching add a packet sent to the client before its are-you-there?
26. **The 1.44 gate:** which flag gates the LAN-side call at `0x2006a0c8`, and what race at standby
    and power-on did it close?

### Open points: in the emulator, now that the IC-9700 has a network

27. **Partly done.** The IC-9700 has its ETHER and LAN8710A models (23 Nov 2026), and
    `lan_probe.py`, icom-emu's `icomlan.py` and the unmodified wfview 2.03 run against E1.50.
    Still to do: run GM4BRI's client and kappanhang against it; single-step the log-in,
    capability and conninfo paths (answering 13–19 without a radio); try malformed packets
    safely (wrong lengths, unknown types, a type 4 from a client, an oversized CI-V frame); and
    exercise transmit audio, receive audio with a signal in it, retransmission and the 48,000
    bytes/s trap (7) over the emulated LAN (the token renew, receive-audio framing and a refused
    second client are done). Socket-backed networking behind the IC-705's CC3120
    model is still to build.
28. Run the same clients against a server built from "Implementing a server" and against the
    emulated radio, and compare the captures packet for packet. `icomlan.py --dump` now gives the
    emulated radio's side of such a capture.

### Open points: documents

29. Cite Icom's own RS-BA1 V2 instruction manual PDF (only a manualslib mirror was read) by page
    for the compatible radios, the codec and rate choices, the number of simultaneous
    connections, and the Internet Access Line setting.
30. Read Hamlib's `rigs/icom/icom_network.c` and `network_proto.c` for anything `ICOM.md` leaves
    out.
31. Confirm the release-note wording for IC-7610 1.10, IC-705 J1.09 and 1.24, and IC-9700 1.10
    from Icom's own PDFs.

## Evidence

Repositories are named with the commit read. "The Icom app" is an OpenHamShack IC-9700 control application; "ohs-libs" is GM4BRI's library repository, whose client is
`python/shack_rig/src/shack_rig/icom/lan.py` (last changed at `ab868b6`, 19 Oct 2026). Public
sources were read on 22 Nov 2026.

| Claim | Source | Confidence |
|---|---|---|
| Ports 50001/50002/50003 by default | *IC-9700 Instruction Manual (Basic)* PDF page 70; *IC-705 Basic Manual* PDF page 77; *IC-7610 Basic Manual* A7380D-1EX p. 8-8 | confirmed |
| IC-9700 log-in, token, capabilities and conninfo work; "FTTH"; name "IC-9700", CI-V `A2`, a MAC, `0x8010`; streams on 50002/50003; 12 kHz audio | the Icom app, commit `6ad6c40` (19 Sep 2026) | confirmed (radio) |
| Status ports big-endian at `0x42`/`0x46`; codec `0x04`; plain-Hz rate | the Icom app, commit `114f79a` (19 Sep 2026, written from wfview's source) and `6ad6c40` (the same, working against the radio) | confirmed (radio) |
| A stream request may ask for no audio | ohs-libs `lan.py` (the client's default) | reported |
| Serial port: one `0x04`, one `0x06`, 95 pings, 258 idles in 8 s; open/close and CI-V layouts identical to wfview's; open watchdog must watch data | the Icom app, commit `859e103` (19 Sep 2026) | confirmed (radio) |
| Malformed CI-V header ignored silently | the same; ohs-libs `lan.py` `send_civ` | confirmed (radio) |
| Radio answers the source port; relay works; log-in 0.6 s; 7.98 s of audio in 8 s | ohs-libs `32b9542` (18 Oct 2026) | confirmed (radio) |
| Idles in transmit audio: holes measured | ohs-libs `bc0417d` (18 Oct 2026) | confirmed (radio); cause inferred, cure shown on the fake radio |
| List retransmits unanswered; ping counter | ohs-libs `9f18ee6` (18 Oct 2026) | reported (client change; loss not captured) |
| Stale session held 35 s and 81 s; wedged CI-V stream; own name in busy conninfo; standby answers `FA` | ohs-libs `9333433` (10 Oct 2026); `lan.py` | confirmed (radio) |
| One client at a time on the IC-9700 | the Icom app, `icom/docs/MULTI-RADIO.md`, `STANDALONE-PI.md` (commit `e1c190f`) | confirmed (radio), not captured |
| Transmit tail 100 ms, hold 250 ms, decoded on air | ohs-libs `lan.py` `TX_TAIL_MS`, `TX_DRAIN_S` comments (the earlier app) | confirmed (radio), undated |
| IC-705 wrong password refused on each attempt | ohs-libs `ab868b6` (19 Oct 2026), GM0OTB's IC-705 | reported |
| 16-byte header, LE fields; dispatcher and reply builder; types 0–7; type 4 dropped; two slots | IC-9700 session test results, 22 Nov 2026, follow-up on LAN framing, claim 2; IC-9700 session's RS-BA1 function map, 22 Nov 2026 | confirmed (static); the map's slot stride corrected by the study, above |
| Type-3 arm builds a type-4 reply; read here as are-you-there | the function map, reply builder `0x20203764` | confirmed (static); the reading inferred |
| Passcode table at `0x203c7434`; getter `0x20200b2c`; loop `0x20200b38` | IC-9700 session test results, claim 1; the function map | confirmed (static); `0x20200bc0` as "wrapper" superseded by the study |
| "beerbeer" encodes to `2B 3F 55 5C 3F 25 77 58` and decodes back | computed with ohs-libs `shack_rig.icom.lan.passcode` and the firmware's algorithm | confirmed (static) |
| `0x554` clamp, 8-byte header, halving branch | IC-9700 session test results, claim 7; the function map | confirmed (static) |
| LAN receive send `0x201fde0c`, transmit source `0x201fde48`, fetch at `0x200e76d0`; stereo LAN audio is MAIN/SUB | icom-emu `machines/ic9700/notes/audio-path.md` (`cc5ae1e`); IC-9700 session test results, claim 6 | confirmed (static) |
| LAN TX fetch per release; 1.44 gate in the power sequence | icom-emu `machines/ic9700/notes/firmware-versions-diff.md` §6, §7 | confirmed (static); meaning of the gate inferred |
| `27 11` from LAN and USB only | IC-9700 session test results, claim 15 | confirmed (emulator) |
| E1.50 brings up its LAN, takes a DHCP address, answers are-you-there (type 4) and are-you-ready (type 6); dispatcher breakpoint shows the packet; server only with Network Control on; Network menu items and defaults | icom-emu `machines/ic9700/notes/bring-up.md` gate 27 (commit `dfcda2b`); `machines/ic9700/tools/lan_probe.py` (`7afd3d0`) | confirmed (emulator, E1.50) |
| E1.50 log-in with scrambled credentials, "FTTH", token reply `0x14` = 2, capabilities "IC-9700" and `A2`, status ports 50002/50003, CI-V open `0x04`, frequency read over the LAN's CI-V stream | the same gate; `machines/ic9700/tools/icomlan.py` (`e88d1f3`) | confirmed (emulator, E1.50) |
| Two slots taken at are-you-there; a third id unanswered; half-open slot freed after about 70 s emulated; clean disconnects free them | the same gate, last paragraph (commit `1b724c9`) | confirmed (emulator, E1.50) |
| Radio's serial and audio ports come from its status packet, so other forwards suit only clients told all three ports | the same gate; `machines/ic9700/tools/panel.py` (`7afd3d0`, commit message) | confirmed (emulator, E1.50) |
| Second client while one holds: log-in, capabilities, busy conninfo, then status error `FF FF FF FD` with ports 0; holder unaffected and sent a busy = 0 conninfo; two token renews accepted; 48 kHz receive audio in 960-byte (10 ms) packets | `icomlan.py rx-audio` 150 s as holder and `icomlan.py --dump probe` as the second client, against the emulated E1.50, run for this page, 23 Nov 2026 (icom-emu at `1b724c9`) | confirmed (emulator, E1.50) |
| Byte `0x14` = 3 and inner seq 0 in unsolicited conninfo; replies echo the request's inner seq; ping length field 0; `0x0798` echoed at `0x24`; GUID in MAC form in capabilities, status and conninfo; log-in reply `0x50` = 0 | `icomlan.py --dump probe` against the emulated E1.50, run for this page, 23 Nov 2026 (icom-emu at `1b724c9`) | confirmed (emulator, E1.50) |
| Unmodified wfview 2.03 logs in, is granted both streams (48 kHz, codec `0x04`) and gets `19 00` answered with `A2`; capability fields (ICOM_VAUDIO, `0x8010` and MAC, baud 19200, bitmaps `01 8B`, entry `0x5E`); conninfo sent unprompted, busy 0 then 1, name empty, address `0.0.0.0`; I-am-ready seq 0 for are-you-ready seq 0 | runs for this page, 23 Nov 2026: icom-emu at `1b724c9` with `panel.py serve --net-fwd 50001`, then `lan_probe.py`, `icomlan.py freq` and `wfview_check.sh` (Debian wfview 2.03-2) in turn | confirmed (emulator, E1.50) |
| Client-side protocol summary, uncertainties, `icomlan.py` self-test against kappanhang's captures and the firmware's table | icom-emu `machines/ic9700/notes/lan-protocol.md` (`9331b99`) | reported (wfview, kappanhang); table comparison confirmed (static). The note was written after reading wfview's source, so nothing here rests on it alone: every fact this page takes from it is either marked reported or confirmed independently by the emulator, the radio or the firmware |
| Real IC-9700: log-in with scrambled credentials, capabilities with CI-V `A2`, CI-V reads and set/restore over the serial stream, all matching the emulated E1.50; `07 D1` refused with SUB off (matching the emulator in the same state, not a divergence); no transmission | IC-9700 session real-radio LAN run, 23 Nov 2026, with GM4BRI's MIT clean-room LAN client (iclan); `07 D1` cross-checked by `regress_suboff` (icom-emu `6fcb3c9`) | confirmed (radio) |
| IC-9700 server start, three sockets and named tasks, Network Control bit; `rsba1_sid_mint` random id; `rsba1_user_auth` the scramble's only caller; demultiplexer `0x201fef64`, stride `0x2048`; capability and conninfo builders | icom-emu `machines/ic9700/notes/firmware/10-network.md` §4 and its verifier section (commit `97d124a`) | confirmed (static); the Network Control identity confirmed (emulator) |
| IC-9700 LAN CI-V echoed before the address check | `machines/ic9700/notes/firmware/04-civ.md` §4 and verifier item 12 | confirmed (static) |
| IC-705: CC3120 on RSPI1 through TI SimpleLink; one UDP server task binding the three ports from settings; started after an IP address is acquired and with Network Control on; two slots of about 8,264 bytes; random 32-bit radio id in I-am-here; handlers and their checks; NTP, probable NetBIOS, a TCP listener | IC-705 static reading, 705E140, 24 Nov 2026 (relayed by the 705 Emulator session) | confirmed (static); NetBIOS inferred |
| ETHER and PHY models the runs depend on | icom-emu `hw/rza1/ether.c` (`ca9542e`), `hw/parts/lan8710.c` (`4ee9299`), `machines/ic9700/hw/ic9700.c` (`9ea1ca0`) | confirmed (code) |
| IC-705 port table, capability record and GUID from the MAC, strings, packet lengths, code region | IC-705 session test results, 22 Nov 2026, claim 4 | confirmed (static) |
| IC-705 RS-BA1 v2 at J1.09, RS-BA1 scope at 1.24; `DCX_LAN` on SSIF5 | icom-emu `machines/ic705/notes/firmware-versions-diff.md`; `machines/ic705/notes/bring-up.md` | confirmed (static); "scope" link inferred |
| Scope over the LAN is one frame; point counts | *IC-9700 CI-V Reference Guide* A7508-3EX-4, printed p. 12, note *8; *IC-7610 Firmware Update Information*, V1.30 sheet, p. 8 | confirmed |
| `1A 05 0128` USB/LAN→REMOTE address | A7508-3EX-4, printed p. 7 | confirmed |
| Packet types and names; inner header; token, status, conninfo, stream-request and capability layouts; timers (ping 500 ms, idle 100 ms, token 60 s, buffer 500, purge 10 s, stale 15 s); codec table; retransmit list form; server behaviour; "WFVIEW" gate | wfview source at commit `e2235b2` (2 Nov 2026): `include/packettypes.h`, `include/audioconverter.h`, `src/radio/icomserver.cpp`, `icomudpbase.cpp`, `icomudphandler.cpp`, `icomudpcivdata.cpp`, `icomudpaudio.cpp` | reported (wfview) |
| Ports must not be remapped; privileges not enforced; user types; Opus only between wfview copies; server output RS-BA1-compatible | wfview user manual: "Remote Operation (server)", "Headless Server", "Settings"; wfview wiki, "raspi server functionality for 7300, 7100 etc." | reported (wfview) |
| Client ids from IP and port, big-endian; IC-705 captures (ping length 0, seq values, log-in reply, capabilities, conninfo); timers (ping 3 s, idle 1 s, reauth 60 s, audio 5 s); open magic `0x05`; range retransmits; scramble table | kappanhang (master): `controlstream.go`, `streamcommon.go`, `pkt0.go`, `pkt7.go`, `serialstream.go`, `audiostream.go`, `passcode.go` | reported (kappanhang) |
| Capability layout; rate bitmap `0x8B01`; 48,000 bytes/s trap on IC-7610 and IC-9700; 20 ms / 1,364-byte split; stale session about 20 s; network model table | Hamlib `rigs/icom/ICOM.md` §3–5; Hamlib PR #2178 | reported (Hamlib) |
| Port 50003 called "Opus" | icom-lan (morozsm), `docs/internals/protocol.md` | reported; wrong for Icom radios |
| Compatibility list; IC-7300 by PC; static IP or DDNS for Internet use; current version 2.41 | Icom America, RS-BA1 Version 2 product page and V2.41 download page | reported (official web pages; not held) |
| "Internet Access Line": FTTH or ADSL/CATV | RS-BA1 V2 instruction manual, "Network Setting", read in a manualslib mirror (p. 72) | reported (mirror of an Icom document) |
| IC-7610 "LAN AF/IF" is the 12 kHz IF | IC-7610 session findings, 22 Nov 2026, claim 20 (not tested) | inferred |
| IC-7610 Main 1.45 LAN: three-stream handshake; connection-request field layout and which fields the radio checks; `0x50` status grant (result code at `0x30`, CI-V/audio ports as 4-byte BE fields at `0x40`/`0x44`, defaults 50002/50003) and the `0x90`-conninfo trap; result code `0xFFFFFFFC` codec/rate refused; 100 ms pings and idle discipline (none on audio); type-1 retransmit single and (first,last)-pair forms; CI-V frames echoed then answered with addresses reversed; CI-V needs the control-port grant | IC-7610 LAN wire study: Main 1.45 read statically and the firmware seen running in the emulator; detail on [../../ic7610/civ.md](../../ic7610/civ.md) | confirmed (static) and confirmed (emulator) as marked |

Credits: the protocol was first reverse-engineered by Norbert Varga HA2NON (nonoo) and Akos
Marton ES1AKOS for kappanhang (MIT), and developed further by the wfview authors (Elliott Liggett
W6EL, Phil Taylor M0VSE and others; GPL-3.0). Hamlib's network backends and `ICOM.md`
(LGPL-2.1-or-later) added the rate bitmap and the 48,000 bytes/s trap. The radio measurements are
GM4BRI's, made with his own clients on his IC-9700; the IC-705 log-in refusal was seen on GM0OTB's
radio; the clean-room run on his IC-9700 of 23 Nov 2026 was made by the 9700 Emulator session.
The firmware readings are the IC-9700 and IC-705 Emulator sessions' (the IC-9700's server re-read
in the 9700 Emulator session's firmware study); the emulated LAN
(ETHER and LAN8710A models, `icomlan.py`, `wfview_check.sh`) is the 9700 Emulator session's
(icom-emu, MIT), and the emulator runs were repeated for this page on 23 Nov 2026. The page was
drafted for this project, 22 Nov 2026, and the emulator results folded in on 23 Nov 2026. It
describes protocol facts in its own words and copies no code from
any of these sources; the short byte strings marked as kappanhang captures are data quoted with
attribution.

## Appendix A: packet reference

All offsets are hex. "BE" marks big-endian fields; everything else is little-endian. Lengths are
datagram lengths, which is how every implementation tells packets apart. The common header
(length, type, seq, sent id, received id at `00`, `04`, `06`, `08`, `0C`) is not repeated.

### A.1 By length

| Length | Port | Direction | Name | Type | Tracked |
|---|---|---|---|---|---|
| `0x10` | any | both | idle | 0 | yes |
| `0x10` | any | both | retransmit request (single) | 1 | no |
| `0x10` | any | client | are you there | 3 | no |
| `0x10` | any | radio | I am here | 4 | no |
| `0x10` | any | both | disconnect | 5 | no |
| `0x10` | any | both | are you ready / I am ready | 6 | no |
| `0x10 + 4n` | any | both | retransmit request (list) | 1 | no |
| `0x14` | — | — | "watchdog" (defined in wfview, never seen used) | — | — |
| `0x15` | any | both | ping / ping reply | 7 | no |
| `0x15 + n` | serial | both | CI-V data | 0 | yes |
| `0x16` | serial | client | CI-V open/close | 0 | yes |
| `0x18 + n` | audio | both | audio | 0 | yes |
| `0x40` | control | both | token | 0 | yes |
| `0x50` | control | radio | status (stream ports) | 0 | yes |
| `0x60` | control | radio | log-in reply | 0 | yes |
| `0x80` | control | client | log-in | 0 | yes |
| `0x90` | control | both | stream request (client) / conninfo (radio) | 0 | yes |
| `0x42 + 0x66n` | control | radio | capabilities (`0xA8` for one radio) | 0 | yes |

### A.2 Ping (`0x15`)

| Off | Size | Field |
|---|---|---|
| 10 | 1 | 0 request, 1 reply |
| 11 | 4 | opaque, echoed in the reply |

### A.3 Control inner header (`0x40`, `0x50`, `0x60`, `0x80`, `0x90`, capabilities)

| Off | Size | Field |
|---|---|---|
| 10 | 4 | payload size = length − `0x10`, BE |
| 14 | 1 | 1 request, 2 reply, 3 in the radio's unsolicited conninfo |
| 15 | 1 | request type: 0 log-in, 1 release, 2 confirm/capabilities, 3 streams, 4 close streams, 5 renew |
| 16 | 2 | inner seq, BE (the radio echoes the request's) |
| 18 | 2 | 0 |
| 1A | 2 | token request |
| 1C | 4 | token |
| 20 | 16 | GUID (status, stream request, conninfo); in a token, wfview puts BE `0x0798` at 24 |
| 30 | 4 | error/response: 0 OK, `0xFEFFFFFF` bad credentials, `0xFFFFFFFF` refused |

### A.4 Log-in `0x80` / log-in reply `0x60`

| Off | Log-in (client) | Log-in reply (radio) |
|---|---|---|
| 40 | username, scrambled, 16 | connection type string, 16 ("FTTH", "ADSL/CATV", "WFVIEW") |
| 50 | password, scrambled, 16 | 1 (IC-705; unknown) |
| 60 | computer name, 16 | — |

### A.5 Stream request `0x90` (client) / conninfo `0x90` (radio)

| Off | Stream request (client) | Conninfo (radio) |
|---|---|---|
| 20 | GUID, 16 | GUID, 16 |
| 40 | radio name, 32 | radio name, 32 |
| 60 | username, scrambled, 16 | busy, 4 (0 free, 1 in use, 2 unavailable) |
| 64 | (username continues) | holder's computer name, 16 |
| 70 | rx enable, tx enable, rx codec, tx codec (1 each) | — |
| 74 | rx rate, BE32 | — |
| 78 | tx rate, BE32 | — |
| 7C | local CI-V port, BE32 | — |
| 80 | local audio port, BE32 | — |
| 84 | tx buffer ms, BE32 | holder's IPv4, network order |
| 88 | convert = 1 | — |

### A.6 Status `0x50`

| Off | Field |
|---|---|
| 20 | GUID |
| 30 | error |
| 40 | disconnected (1) |
| 42 | CI-V port, **BE16** |
| 46 | audio port, **BE16** |

### A.7 Capabilities

| Off | Field |
|---|---|
| 40 | number of radios, BE16 |
| 42 + `0x66`k | radio entry k |

| Entry off | Size | Field |
|---|---|---|
| 00 | 16 | GUID (07: commoncap LE16; 0A: MAC) |
| 10 | 32 | radio name |
| 30 | 32 | audio name "ICOM_VAUDIO" |
| 50 | 2 | connection type |
| 52 | 1 | CI-V address |
| 53 | 2 | rx rate bitmap |
| 55 | 2 | tx rate bitmap |
| 57 | 3 | flags a/b/c |
| 5A | 4 | CI-V baud, BE |
| 5E | 2 | unknown (`0x5001`) |
| 60 | 1 | — |
| 61 | 2 | unknown (`0x0190`) |
| 63 | 3 | — |

### A.8 Serial

| Off | Open/close (`0x16`) | CI-V data (`0x15 + n`) |
|---|---|---|
| 10 | `C0 01` | `C1` |
| 11 | (`01`), then 12: 0 | byte count *n*, LE16 |
| 13 | inner seq, BE16 | inner seq, BE16 |
| 15 | magic: `04`/`05` open, `00` close | CI-V frame |

### A.9 Audio (`0x18 + n`)

| Off | Size | Field |
|---|---|---|
| 10 | 2 | ident (`0x0080` transmit audio from the client) |
| 12 | 2 | inner seq, BE |
| 14 | 2 | 0 |
| 16 | 2 | byte count, BE |
| 18 | n | samples, ≤ 1,364 bytes |

### A.10 Codec and rate codes

- **Codec:** `01` µ-law mono 8-bit; `02` PCM mono 8-bit; `04` PCM mono 16-bit LE; `08` PCM stereo
  8-bit; `10` PCM stereo 16-bit; `20` µ-law stereo 8-bit; `40` Opus mono (wfview servers only);
  `41`/`80` see Disagreements.
- **Rate bitmap (LE16):** `0x8000` 12k; `0x4000` 44.1k; `0x2000` 22.05k; `0x1000` 11.025k;
  `0x0800` 48k; `0x0400` 32k; `0x0200` 16k; `0x0100` 8k; `0x0001` 24k.
- **Rate in a stream request:** plain Hz, BE32.

## Appendix B: an annotated session

A complete session from start to log-out. Bytes marked *capture* are packets captured from an
IC-705 and printed in kappanhang's source comments (MIT); they come from several sessions, so
their ids do not match one another, and the MAC and IP address bytes in them are replaced here by
placeholders (`xx`, and the documentation address 192.0.2.3). Bytes marked *built* were made with
GM4BRI's client code for an example client at 192.0.2.20 talking to an IC-9700 (CI-V `A2`); they
show the layout, not a capture. Steps marked † were measured at GM4BRI's IC-9700; steps marked ‡
were seen from the emulated IC-9700 E1.50 with `icomlan.py` and wfview (**confirmed (emulator,
E1.50)**).

**Control port (50001)**

1. ‡ Client → radio, are you there, *built*: client id `0x0214C3CB` (LE `CB C3 14 02`), radio id
   not yet known.
   ```
   10 00 00 00 03 00 00 00  CB C3 14 02 00 00 00 00
   ```
2. ‡ Radio → client, I am here, *capture*: length 16, type 4, seq 0, the radio's id, the client's
   id.
   ```
   10 00 00 00 04 00 00 00  8C 7D 45 7A 1D F6 E9 0B
   ```
3. ‡ Client → radio, are you ready (type 6, seq 1). The radio answers with the same type and seq 1,
   *capture*:
   ```
   10 00 00 00 06 00 01 00  E8 D0 44 50 A0 61 39 BE
   ```
4. Both sides now ping every 0.5–3 s and answer each other's pings. A client ping, *capture*:
   ```
   15 00 00 00 07 00 09 00  BE D9 F2 63 E4 35 DD 72  00 78 40 F6 02
   ```
   The radio's answer sets byte `0x10` to 1, keeps the four bytes, and has 0 in the length field:
   ```
   00 00 00 00 07 00 09 00  E4 35 DD 72 BE D9 F2 63  01 78 40 F6 02
   ```
5. ‡ Client → radio, log-in (`0x80`). Inner header `00 00 00 70 01 00 00 00` (size `0x70` BE,
   request, log-in, inner seq 0), then the token request at `0x1A`. With the example username
   "beer" and password "beerbeer": `0x40` = `2B 3F 55 5C` and twelve zero bytes; `0x50` =
   `2B 3F 55 5C 3F 25 77 58` and eight zero bytes; `0x60` = "icom-pc".
6. ‡ Radio → client, log-in reply, *capture*: `0x60` bytes, type 0, **seq 1**.
   ```
   60 00 00 00 00 00 01 00  E6 B2 7B 7B BB 41 3F 2B
   00 00 00 50 02 00 00 00  00 00 5D 37 12 82 3B DE
   ...zeros...
   46 54 54 48 00 ...                                 "FTTH" at 0x40
   01 00 ...                                          0x50
   ```
   `00 00 00 50` is the payload size, `02 00` reply and log-in, `5D 37` the token request echoed,
   `12 82 3B DE` the token. `0x30` is 0, success; a bad password gives `FF FF FF FE` there, read
   little-endian as `0xFEFFFFFF`.
7. ‡ Client → radio, token confirm (`0x40`): `… 00 00 00 30 01 02 00 01 00 00 5D 37 12 82 3B DE …`.
   kappanhang and the earlier app follow it at once with a renew (`… 01 05 …`), which the radio
   answers, *capture*:
   ```
   40 00 00 00 00 00 0E 00  E6 B2 7B 7B BB 41 3F 2B
   00 00 00 30 02 05 00 02  00 00 5D 37 12 82 3B DE  ...
   ```
   That is reply 2, type 5, response 0.
8. Radio → client, capabilities (`0xA8`), *capture*: one radio (`00 01` at `0x40`), then the entry
   at `0x42`: the GUID; "IC-705" at `0x52`; "ICOM_VAUDIO" at `0x72`; `3F 3F` at `0x92`; CI-V `A4`
   at `0x94`; rx and tx bitmaps `01 FF`; `01 01 01`; baud `00 00 4B 00` (19200) at `0x9C`; then
   `01 50` and `B8 0B`. † The IC-9700 reported "IC-9700", `A2`, its MAC and *commoncap* `0x8010`.
   ‡ So did the emulated E1.50, with bitmaps `01 8B` and baud 19200.
9. ‡ Radio → client, conninfo (`0x90`): busy 0. Had another client held the radio: busy 1, its
   computer name at `0x64` and its address at `0x84`.
10. ‡ Client → radio, stream request (`0x90`, type 3): the GUID echoed at `0x20`, the name at
    `0x40`, the scrambled username at `0x60`; then `01 00 04 00` (receive on, transmit off, 16-bit
    mono PCM); rates `00 00 2E E0` (12000) and `00 00 00 00`; the client's two local ports, BE32;
    tx buffer 0; convert 1.
11. ‡ Radio → client, status (`0x50`, reply type 3): error 0; † CI-V port `C3 52` (50002) at `0x42`;
    † audio port `C3 53` (50003) at `0x46`. Then a conninfo with busy 1 and the client's own
    computer name (‡ the emulated E1.50 left the name empty for a non-administrator user).
    kappanhang's capture of that conninfo shows the IC-705's GUID
    `00 00 00 00 00 00 00 10 80 00 00 90 C7 xx xx xx`, "IC-705", busy `01 00 00 00`, "icom-pc" and
    the address `C0 00 02 03` (placeholder 192.0.2.3).

**Serial port (50002)**

12. ‡ The handshake of steps 1–4 again, with a new client id built from the new local port.
13. ‡ Client → radio, open, *built*. For brevity the radio's id is taken from step 2 and the client
    id from step 1; a real client's would carry its serial socket's port. Received id is the radio's
    id echoed byte for byte; the outer seq (here 4) is illustrative.
    ```
    16 00 00 00 00 00 04 00  CB C3 14 02 8C 7D 45 7A  C0 01 00 00 00 04
    ```
    `C0 01`; inner seq `00 00` BE; magic `04` (kappanhang: `05`). If no CI-V arrives within 2 s,
    send it again.
14. ‡ Client → radio, CI-V "read frequency" `FE FE A2 E0 03 FD`, *built*:
    ```
    1B 00 00 00 00 00 05 00  CB C3 14 02 8C 7D 45 7A  C1 06 00 00 01  FE FE A2 E0 03 FD
    ```
    Length `0x1B`; `C1`; count `06 00` LE; inner seq `00 01` BE; then the frame. The radio answers
    in the same wrapper with `FE FE E0 A2 03 <5 BCD bytes> FD`. † On the IC-9700 this exchange,
    with the header built correctly, is what first showed a frequency. ‡ The emulated E1.50 answered
    145.000.000 MHz.

**Audio port (50003)**

15. The handshake again (‡ with wfview; the audio itself was not captured from the emulator).
    Audio then simply arrives: 24-byte header, BE seq at `0x12`, BE count at
    `0x16`, samples from `0x18`. At 12 kHz 16-bit mono a 20 ms block is 480 bytes, so each datagram
    is 504 bytes (inferred). † 7.98 s of audio in 8 s.

**Running**

16. Every 60 s, a token renew on the control port.
17. Throughout, pings answered on all three ports; an idle on any port that has sent nothing
    tracked for 100 ms (never in the middle of transmit audio); retransmit requests answered from
    the buffer.

**Leaving (the order matters)**

18. Control: token release (`… 01 01 …`); wait about 0.5 s for any retransmit request.
19. Serial: close (magic `00`).
20. All three ports: disconnect, `10 00 00 00 05 00 00 00 <id> <id>` (kappanhang sends it twice).
    † Done this way, the IC-9700 accepts the next session at once. Skipped, it refuses for 35–81 s,
    and the next CI-V stream may wedge.
