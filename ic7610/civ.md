# IC-7610 CI-V

The IC-7610 speaks CI-V at default address `98h` on four paths: the [REMOTE] jack, two USB
serial ports through CP2102 bridges, Ethernet (RS-BA1, UDP 50002 for serial), and a restricted
fifth path on the USB 3 [USB 2] port that only exists for the I/Q output. All five end in the
main CPU's one CI-V engine; there is no internal CI-V path (corrected 8 Dec 2026: earlier
versions described a sixth, internal path on SCIF3 carrying operate-screen data; SCIF3 is the
[REMOTE] jack's port, below). Its firmware accepts 165
(command, sub-command) entries in 1.44 and 1.45, of which 148 are in Icom's guide. This page is
short on purpose: the framing, addressing, transceive and per-radio transport tables are in
[../common/civ/overview.md](../common/civ/overview.md), and every command the firmware dispatches
is listed, with its permission bits and handler, on [civ-commands.md](civ-commands.md). What
follows is only what is the IC-7610's own.

See also: [civ-commands.md](civ-commands.md), [../common/civ/overview.md](../common/civ/overview.md),
[../common/civ/civ-engine.md](../common/civ/civ-engine.md),
[../common/civ/command-reference.md](../common/civ/command-reference.md),
[../common/civ/undocumented.md](../common/civ/undocumented.md).

## Transports at a glance

| Path | Hardware | Notes |
|---|---|---|
| [REMOTE] | single-wire bus, CTXD and CRXD/CBSY; CRXD/CBSY on the main CPU's P4_11; **SCIF3** (`0xe8008800`), owned by the main CPU | echoes its own transmissions (family behaviour); a shorted plug here at power-on, with [MENU]+[M.SCOPE], enters the adjust mode. Baud 4800/9600/19200/Auto (**confirmed (static)**, init `0x20016cc4`) |
| USB (A), USB (B) | hub IC7101, bridges IC7051 and IC7071 (CP2102); bridge 1 on UDTXD1 (P5_6) and UDRXD1/UDBSY (P1_7); USB CI-V on **SCIF6** (`0xe800a000`) | the first bridge's data lines reach the main CPU's SCIF6 (**confirmed (static)**, init `0x20018594`); its modem lines and all of the second bridge's lines go to the SUB CPU (**confirmed (manual)**, service manual sheets 10-10/10-11). Link/Unlink (`UCLKS`, P8_10) joins the USB and [REMOTE] routes |
| LAN | IC7401 LAN8710AI, EtherC | the same three UDP ports as the IC-9700, speaking [RS-BA1](../common/civ/rs-ba1.md) |
| [USB 2] | FT601Q, IC9401, from the FPGA side | CI-V wrapped for a 32-bit FIFO; Icom's short list only (below) |

The bridges' receive lines are named `UDRXD1/UDBSY` and `CRXD/CBSY`: each carries data and a
"busy" sense on one wire. Icom's guide asks for a run of `FE` before `18 01` (power on) to wake
the radio; a CPU in software standby can only be woken by an external interrupt, so these
receive-and-busy lines are very likely what the preamble pulls. That is **inferred** from the
names and the standby mechanism the emulator found. The firmware arms the [REMOTE] busy/receive
wake on IRQ3 and the USB wake on P1_7/IRQ7 (**confirmed (static)**, firmware study of Main
1.45). The [REMOTE] wake is very likely IRQ3 on P4_11, the `CRXD/CBSY` ball that shares a net
with SCIF3's receive pin P8_9. IRQ3 is one of P4_11's alternate functions in the Renesas pin
table, which makes this **inferred**. Earlier versions named the wake pin P0_7, which this
324-ball package does not have; it has P0_0–P0_5 only (corrected 25 Dec 2026). The circuit
between the jack and these pins is in
[hardware-reference.md](hardware-reference.md#5-interface-hardware).

## [USB 2]: the I/Q port's own CI-V

Icom's *I/Q Output Reference Guide* defines it:

- Frames are ordinary CI-V (`FE FE 98 E0 … FD`) padded with `FF` to a multiple of four bytes;
  replies are padded the same way (`FE FE E0 98 FB FD FF FF`). One command at a time; wait for the
  reply.
- Bulk endpoints: `0x02` OUT for commands, `0x82` IN for replies, `0x84` IN for I/Q data. The PC
  side uses FTDI's D3XX driver; the device describes itself as "IC-7610 SuperSpeed-FIFO Bridge".
- Only these are accepted: `07 C2`, `07 D2`, `0F`, `11`, `12`, `14 02`, `16 02`, `16 4E`, `16 65`,
  `1A 0A`, `1A 0B`, `1C 00`, `1C 02`, `25`, `26`, `29`. That is sixteen items in Icom's list; in the
  firmware table they are seventeen entries carrying the [USB 2] bit, because `0F` has three rows
  (`0F`, `0F 00`, `0F 01`) and `29` is a prefix handled before the table.
- `1A 0B` turns I/Q output off (`00`), on for Main (`01`) or on for Sub (`02`). It is in the I/Q
  guide, not the CI-V guide, and in the firmware table it is the only entry without the ordinary
  permission bit 3: it is accepted **only** on [USB 2].
- Needs firmware 1.20 or later.

In the firmware, bit 4 of an entry's flags word is the [USB 2] permission, and the lookup tests
which channel a frame came from (see [civ-commands.md](civ-commands.md), "flags"). How the
FT601Q's command stream reaches the main CPU's CI-V engine (through IC5001 and the RF-FPGA, or
the display CPU) is not traced; see [open-questions.md](open-questions.md), claims 3 and 4.

What `1A 0B` does inside is now read (**confirmed (static)**): the main CPU stores the state and
receiver and sends one word through its CS1 mailbox (`+0x0a`, only on a change), and does nothing
to the FT601Q itself. The CS1 window is IC5001's, and the display CPU never touches it, so
FPGA logic receives the word; which FPGA starts the I/Q stream is open
([firmware-implementation.md](firmware-implementation.md#5-scope-and-iq)).

## The LAN side (RS-BA1 over UDP)

The IC-7610 speaks Icom's network remote-control protocol on three UDP ports, the same shape as
the IC-9700's. The common 16-byte header, the login and token exchange, the capability record and
the audio wrapper are all on [../common/civ/rs-ba1.md](../common/civ/rs-ba1.md); what follows is
only what the IC-7610 itself does on the wire, read from Main 1.45 and seen running in the
emulator. It is the contract an OHS client needs to interoperate — radio-side facts only.

**Three independent streams.** Control, CI-V and audio are three separate UDP flows, each on its
own socket and with its own 16-bit sequence counter that starts at 1; CI-V and audio are not
carried on the control connection. Each stream opens with the same handshake: are-you-there
(type 3, seq 0), which the radio answers with I-am-here (type 4, seq 0) carrying that stream's
session id in bytes 8-11 (the header's "sent id"), then are-you-ready (type 6, seq 1) both ways;
the are-you-there is sent twice in the exchange seen (**confirmed (emulator)**). The CI-V and audio
handshakes run only after the control port has granted their port numbers.

**The grant (status, total length `0x50`).** After the control-port connection request the radio
replies with a Status packet whose total length is `0x50`, read big-endian throughout: a result
code at offset `0x30` (48, 4 bytes), the CI-V port at offset `0x40` (64, 4 bytes) and the audio
port at offset `0x44` (68, 4 bytes); the defaults are CI-V 50002 and audio 50003
(**confirmed (static)**, layout; **confirmed (emulator)**, the ports seen). A client should
recognise the grant strictly by the total length `0x50`. These are the same wire bytes the common
page reads as BE16 ports at `0x42`/`0x46`: a port below 65536 leaves the two high bytes of the
4-byte field zero, so reading either way yields the same number (reconciled with
[../common/civ/rs-ba1.md](../common/civ/rs-ba1.md)).

- **Do not read ports from the `0x90` notice.** Immediately after the Status the radio also sends a
  longer packet of `0x90` bytes — a session notice (the connection-info packet of rs-ba1.md). In
  that packet offset `0x40` is **not** a port: it is the start of a 32-byte ASCII radio-name field,
  so reading offsets 64/68 there returns bytes of the model-name text rather than ports. Read the
  ports only from the `0x50` Status (**confirmed (static/emulator)**; a documented trap).
- **What the `0x90` notice is for.** It is the radio telling every logged-in client whether it is
  in use, and, for an administrator-level client only, who holds it. The firmware builds it after
  the capability reply and broadcasts it again after every grant, release, disconnect and session
  expiry (the builder is traced in firmware-implementation.md section 6). Its body carries a flags
  word marking the radio in use, the radio name, the rig id, and — only when the receiving client's
  user is at an administrator level — the holder's computer name (a 32-byte field) and IPv4. A
  non-admin client sees the in-use flag but an empty holder name and address. The format and send
  order are **confirmed (emulator)**, the flags and the admin gate **confirmed (static)**, and the
  "administrator" meaning of the level is **inferred**. It carries no credential content.
- **Result codes** (at offset `0x30` of the Status, big-endian; a rejection still returns a Status
  with the code there): `0xFFFFFFFF` a bad or unregistered token; `0xFFFFFFFD` the radio is already
  in use; `0xFFFFFFFC` the codec or sample rate was refused (**confirmed (emulator)**). On the wire
  `0xFFFFFFFD` is `FF FF FF FD`, the same bytes the common page records as "held by another".

**The connection request (`0x90`, inner request type `0x03`)** has the field layout rs-ba1.md
gives for the stream request, and the IC-7610 reads it so (**confirmed (static)**): offsets
`0x10`-`0x1F` the inner header, with the session token from the login reply occupying bytes
`0x18`-`0x1F`; offset `0x20` (16 bytes) the radio id copied from the capability record; offset
`0x40` (32 bytes) the radio name; offset `0x60` (16 bytes) the scrambled user name; offsets
`0x70`/`0x71`/`0x72`/`0x73` the RX-audio enable, TX-audio enable, RX codec and TX codec, one byte
each; offsets `0x74` and `0x78` (BE32) the RX and TX sample rates; offsets `0x7C` and `0x80` (BE32)
the client's own CI-V and audio ports; offset `0x84` (BE32) the TX buffer length in ms; offset
`0x88` one further byte. Of these the radio does **not** check the radio name, does **not** use the
client's CI-V/audio ports to choose where to send (it replies to each datagram's source address and
port), and does **not** check the byte at `0x88`.

**Release and disconnect on the wire (control selectors 1 and 4)** (**confirmed (static)**, a
static reading of Main 1.45, 26 Dec 2026). The control dispatcher reads the selector straight from
the raw UDP datagram: offset 20 the class byte (the constant `0x01` for a client request) and
offset 21 the selector (0..5), combined as `(class << 8 | selector) − 0x100`, and it hands the
handler `r0` = datagram + 16, past the 16-byte outer envelope. Release (selector 1) and disconnect
(selector 4) share a body: offsets `+2`…`+3` a BE16 inner length fixed at `0x0030` (48); offsets
`+8`…`+11` the token id1, compared against the session slot's first token word; offsets `+12`…`+15`
the token id2, compared against the slot's second token word — both words read in the byte order
byte 9, byte 8, byte 10, byte 11. The reply is a fixed 48-byte body (built by the common reply
sender), class `0x02`, the selector echoed, the envelope echoed, and a 32-bit result: 0 for OK, or
a negative error such as −9 or −2. The radio frees resources differently for the two selectors — a
release frees the login/token slot, a disconnect frees only the audio-busy flag — which is in
[firmware-implementation.md](firmware-implementation.md#6-lan).

**Keepalive and sequencing** (**confirmed (emulator)** unless marked):

- **Pings.** The radio pings every stream (control, CI-V and audio) every 100 ms of its own clock:
  type 7, 21 bytes, byte `0x10` = 0 for a request and 1 for a reply, bytes `0x11`-`0x14` a request
  id the reply must echo. A client must answer each ping on the same stream with the same id and the
  reply flag.
- **Token.** Right after login the radio expects two token packets back to back, confirm (code
  `0x02`) then renew (code `0x05`); thereafter a `0x05` renew every 60 s, which the radio answers
  within about 3 s; logout sends a remove (code `0x01`).
- **Idles.** Type-0 packets with a 16-byte header and no payload, each consuming a sequence number.
  On the control and CI-V streams the radio sends an idle every 100 ms for 1 s after any real
  packet, then once a second, in both directions; the audio stream sends no idles in either
  direction.
- **In-order delivery and retransmits.** The receiver delivers in sequence order; on a gap it asks
  for the missing range, holds the later packets for a short window (100 ms on CI-V and audio),
  then gives up on whatever is still missing. A gap of more than 10 packets is never requested. The
  give-up window for the control stream is not documented, so a control-stream gap can stay open
  (**inferred** / not fully documented for the control stream).
- **Retransmit request (type 1).** The single form is 16 bytes, header only, with the wanted
  sequence number in the header's own seq field at offset `0x06` (2 bytes little-endian). The range
  form is 16 + 4*n* bytes: *n* pairs of (first, last) after the header, each two bytes plus two
  bytes little-endian, inclusive. The radio sends each request twice. The answering side resends the
  real data packet if it still holds it, or an idle carrying that same sequence number once it does
  not, to release the slot. (This settles the list form as (first, last) pairs; see rs-ba1.md,
  "Disagreements".)

**Where the sequence counters start** (**confirmed (emulator)**). The handshake packets are not
tracked: type 3 and type 4 are both seq 0, and the type-6 ready is seq 1 in both directions — but
the first type-0 data packet is **also** seq 1, so the ready does not consume a data sequence
number. After that, data and idles draw from one shared per-stream counter: on the CI-V stream the
`0xC0` open is seq 1 and the first command seq 2; on the control stream the login is seq 1, the
`0x02` token seq 2 and the `0x05` token seq 3. The radio's own first CI-V data packet is seq 1.

- **A client's first data packet must be seq 1.** A client that numbers its first data packet seq 2
  is sent repeated type-1 requests for seq 1 and is never served (**confirmed (emulator)**).
- When a command was dropped, the radio asked for its sequence as soon as the next idle arrived — a
  16-byte single request, sent twice — and answered the command only once the real packet was
  resent. When asked to resend audio, the radio served both a 16-byte single request and a
  (first, last) range request, sending each resent packet twice (**confirmed (emulator)**).

**CI-V over LAN (type-0 data on the CI-V stream).** The per-frame wrapper is rs-ba1.md's: offset
`0x10` the kind, `0xC1` for a data frame and `0xC0` for an open/close; offset `0x11` the payload
length low byte; offset `0x12` zero; offsets `0x13`-`0x14` a CI-V stream counter, **big-endian**,
separate from the outer sequence. The radio writes this counter big-endian on its own outbound
frames but does not validate it on frames it receives — the put only checks the `0x11` length — so a
client may write it in either byte order (a client's own counter is typically little-endian) and the
radio simply keeps its own independent outbound counter (**confirmed (emulator)**). Offset `0x15`
onward is the payload, the whole `FE FE <radio> <controller> … FD` frame, not a stripped command;
the length and counter fields must be present, so a frame placed at offset `0x11` (immediately after
the kind, with no length or counter) draws no echo (**confirmed (emulator)**). The radio first
echoes the frame exactly as sent, then sends its answer with the addresses reversed; both arrive as
type-0 `0xC1` packets on the CI-V stream (**confirmed (emulator)**). The `0xC0` open has no
documented acknowledgement.

- **The shortest sequence that draws a CI-V answer** is: log in, send the `0x03` stream grant on
  the control port, run the CI-V-stream handshake, then send a `0xC1` data frame. The `0xC0`/`0x05`
  open and the audio stream are not required. A CI-V stream handshaken **without** the control-port
  `0x03` grant gets neither an echo nor an answer, so the grant is what arms CI-V
  (**confirmed (emulator)**).

## SCIF3 is the [REMOTE] port, not an internal link

**Corrected 8 Dec 2026.** Earlier versions of this page said the IC-7610 also used CI-V
internally: that the operate-screen data (frequency, mode, the "operate codes") reached the main
CPU from a "sub CPU" as CI-V frames on SCIF3. That was wrong. SCIF3 at `0xe8008800` is the
[REMOTE] jack's single-wire CI-V UART, owned by the main CPU (**confirmed (static)**, init
`0x20016cc4`, refresh `0x20016eac`; firmware study of Main 1.45). USB CI-V is on SCIF6
(`0xe800a000`). The main CPU has no internal CI-V link: the display CPU talks to it through the
shared CS2 RAM, and the panel MCU through the SCI ([firmware-implementation.md](firmware-implementation.md),
sections 2, 9 and 10). The frames the earlier reading saw were simply CI-V arriving on the
[REMOTE] port from a stand-in peer.

What stands from the earlier tracing is the shape of the [REMOTE] path itself:

| Stage | Address (Main 1.45) | Notes |
|---|---|---|
| De-framer | `0x2001698c` | accepts a single or double leading `FE`; an `FC` is a reception reset or collision, not an escape, and zeroes the frame count (`0x20016a24`); keeps frames for the radio's address |
| Ingress | `0x2000ec3c` | polls the [REMOTE], USB, [USB 2] and LAN queues in that order and records which one a frame came from (0 [REMOTE], 2 USB, 3 [USB 2], 1 LAN) |
| Dispatcher | `0x2000e924` | the one CI-V engine: command table `0x20115f00`, route records `0x20116058` ([civ-commands.md](civ-commands.md)) |
| Set frequency `00`, mode `01` | workers `0x2000fefc`, `0x2000ffe0` | ordinary CI-V handlers |

**Sending on [REMOTE]** (**confirmed (static)** unless marked). Replies to the USB CI-V port go
out on SCIF6 through `0x20018b18` → `0x20017dd0` and the transmit interrupt `0x20018104`
(also **confirmed (emulator)**). The [REMOTE] bus is different: a shared single wire, so the main
CPU's superloop (`0x200747fc` → `0x20017854`) waits for the bus to be idle before it talks.
- **Re-arming the wait:** the gate `0x200177cc` re-arms whenever IRQRR bit 3 is set,
  `0x2020007b` bit 7 is set, or P4_11 (`CRXD/CBSY`) reads 0.
- **The backoff:** once the idle count `0x202cc728` (MTU2 channel 3 tick) reaches the backoff
  in `0x20200074`, `0x20017464` sends the first byte. The backoff is 5 ticks for a reply, and 9
  plus a pseudo-random amount for anything else.
- **Echo pacing:** each later byte is sent only after the receive interrupt `0x200168a0` has
  read back the radio's own echo of the one before. A mismatched echo, which is a collision, is
  retried up to five times. The transmit-empty flags are not used.
- **Restarting the wait:** any byte received on SCIF3 restarts the idle wait.

So [REMOTE] replies need `CRXD/CBSY` to idle high, which on the radio it does: the line is driven high whenever the bus is released, and it echoes the radio's own bits in hardware (**confirmed (manual)**, [hardware-reference.md](hardware-reference.md#5-interface-hardware)).

Seen running (**confirmed (emulator)**), with `CRXD/CBSY` modelled as a driven line that drops
while any byte is on the wire, the radio's own echo included:
- **Replies:** the access latch `0x20200070` went from `0x82` (waiting for idle) to `0x81`
  (granted). Replies left on SCIF3 within 50 ms of the query, `03` answered with the frequency
  and `15 02` with the meter, echo-paced, with nothing on SCIF6.
- **A busy bus:** while another device sent a frame every 20 ms the gate never opened. Each
  received byte clears the latch's low bits and restarts the idle count, as CI-V's collision rule
  intends. So a controller that polls the [REMOTE] bus without pauses will get no answers.
- **A line held low:** holding P4_11 at 0 also stops all sending.

The collision retry (latch bit 4, up to five tries counted in `0x20200073`) has not been run, and
the edge sense the firmware programs for IRQ3 has not been read (**unknown**).

(**confirmed (static)**.) Settings at `0x20868d1c+0xeb`…`+0xf2` hold the [REMOTE] baud, address,
transceive, Link/Unlink and USB baud and echo; Link drives P8_10 high and disables SCIF6
([firmware-implementation.md](firmware-implementation.md#9-ci-v-notes-adding-to-civmd)).

## Radio-specific notes

- **`29` prefix (Main/Sub).** Added at 1.10. The firmware handles it before the table lookup
  (bit 9 says which commands accept it). Icom's guide says `15 07` accepts the prefix; the 1.44
  and 1.45 tables do not mark it so. See [civ-commands.md](civ-commands.md).
- **`07 C2`, `07 D2`** (Main/Sub band selection forms) and the IC-7610's `07` set: see
  [../common/civ/command-reference.md](../common/civ/command-reference.md).
- **`16 66` is TX Inhibit, `16 67` is DPD** (1.41 notice and the 2025 guide), not undocumented.
- **`1C 05`** (read-only; an independent static analysis, 24 Nov 2026, found it aliases the `1E 00` record-count reader, sharing capability index 135) and **`2A 00`–`02`** arrived between 1.30 and 1.44 and are in no Icom
  document. SQ6EMM reads `2A 00` as a ring of four 13-byte VFO records; unconfirmed here.
- **Service block `1A D0`–`E6`**: 13 codes. `1A D0` erases all settings with **no password**
  (traced on the IC-9700; inferred here from the same entry and permission bits).
  `1A D7` arms a MAC-address write (`SX-3864 MAC Write`); there is no `1A D2` on this radio,
  whatever older notes say. Read [../common/civ/undocumented.md](../common/civ/undocumented.md)
  first, and do not probe the block on a real radio.
- **Scope data.** `27 00` waveform output is 689 points, values 0–200: one frame on LAN
  (division 01, length 704), fifteen divisions on USB: the first 15 bytes long with the wave
  information only, the second to fourteenth 53, the last 42. 1.11 fixed the USB format. Not
  available on [REMOTE].
- **The `1A 05` SET menu** runs to item `0310` (IC-PW2 dual connection) from 1.41/1.44.
- **CI-V time-out timer.** The IC-7610 alone has "Time-Out Timer (CI-V)", limiting a
  transmission started over CI-V.

## Disagreements and open points

- **Which SCIF each USB bridge and the [REMOTE] line use** (resolved 8 Dec 2026): [REMOTE] is
  SCIF3, USB CI-V (the first CP2102 bridge) is SCIF6; the second bridge's lines go to the SUB CPU
  (see [hardware-reference.md](hardware-reference.md#5-interface-hardware)). Earlier versions
  said "not traced".
- **The [REMOTE] wake pin** (resolved 25 Dec 2026): it is IRQ3, very likely P4_11's alternate
  function on the `CRXD/CBSY` net (**inferred**). The P0_7 in earlier versions does not exist on
  this package.
- **How [USB 2] commands reach the dispatcher**: the ingress poll has a [USB 2] queue (context 3,
  `0x20202fd8`), but how frames reach that queue from the FT601Q is not traced.
- **The internal SCIF3 path (withdrawn 8 Dec 2026)**: there is none; SCIF3 is the [REMOTE] port
  (above). Earlier versions gave it "its own" command table, then found its addresses were the
  external engine's (23 Nov 2026 audit) — consistent with it simply being external CI-V.
- **`27 00` on USB**: earlier versions of this page said "fifteen 53-byte divisions (the last
  42)". Icom's V1.30 sheet makes the first division 15 bytes, carrying the wave information
  without waveform data (corrected in the 23 Nov 2026 audit).
- **The LAN protocol** has now been read from the IC-7610 Main 1.45 firmware and seen running in
  the emulator; the IC-7610's own wire contract is in
  [The LAN side](#the-lan-side-rs-ba1-over-udp) above, reconciled with the common protocol on
  [../common/civ/rs-ba1.md](../common/civ/rs-ba1.md) (which was read in the IC-9700 and IC-705
  firmware and measured on an IC-9700). Earlier versions of this page said the IC-7610 LAN had not
  been checked; the open points that remain are in [open-questions.md](open-questions.md), claims
  8, 9 and 19.
- **`15 07` and the `29` prefix**: guide and table disagree.

## Evidence

| Claim | Source | Confidence |
|---|---|---|
| Default `98h`, transports, LAN ports, settings | Icom, *IC-7610 Basic Manual* A7380D-1EX (PDF pages 55, 59, 60); [../common/civ/overview.md](../common/civ/overview.md) | confirmed |
| CTXD, CRXD/CBSY, UDTXD1, UDRXD1/UDBSY pins | *IC-7610 Service Manual* S-15418XZ-C1, MAIN 5/11 (PDF page 88) | confirmed |
| Bridges and hub | SM parts list (PDF page 19) | confirmed |
| `FE` preamble before `18 01` | Icom, *IC-7610 CI-V Reference Guide* A7380-7EX-4, printed p. 9 | confirmed |
| BSY lines wake the CPU | names; standby via external IRQ (`feature/7610-fw:notes/ic7610-emulation.md:107-126`) | inferred |
| [USB 2] framing, endpoints, allow-list, `1A 0B` | Icom, *IC-7610 I/Q Output Reference Guide* A7380-10EX, printed pp. 3–12 | confirmed |
| `1A 0B` lacks bit 3; bit 4 = [USB 2] | [civ-commands.md](civ-commands.md) (tables read from 1.30, 1.44, 1.45) | confirmed (static) |
| `1A 0B` ends in a CS1 mailbox word; the main CPU never drives the FT601Q | Main 1.45 `0x20012fa8`, `0x2004a7e8`; the IC-7610 Emulator session, icom-emu `notes/ic7610-rx.md` at `102def4`, §8 (`:281-288`) | confirmed (static); the word goes to IC5001's logic, not the display CPU (confirmed (static), icom-emu `notes/ic7610-rx.md` at `a825b46`, §8) |
| `16 66` TX Inhibit, `16 67` DPD, `1A 05 0310` | *IC-7610 Firmware Update Information*, V1.41 sheet, p. 5; CI-V guide A7380-7EX-4 | confirmed |
| `27 00` point counts and division sizes | *Firmware Update Information*, V1.30 sheet, PDF page 8 (sheet page 3) | confirmed |
| Service block, passwords | [../common/civ/undocumented.md](../common/civ/undocumented.md) | confirmed (static) |
| `2A 00` VFO records | SQ6EMM, `ic7610-bring-your-own-firmware` `UNDOCUMENTED_CIV.md` (f950094) | SQ6EMM's reading |
| Internal CI-V on SCIF3: framing, node `0x98`, router and tables, frequency and mode workers, S-meter computed | IC-7610 session handover, 23 Nov 2026, §5; icom-emu `feature/7610-fw:notes/ic7610-emulation.md` Advances 39, 44, 46; `feature/7610-fw:machines/ic7610/hw/subcpu3.c` (header comment: clock-synchronous echo, `FC` escape) | withdrawn 8 Dec 2026: SCIF3 is the [REMOTE] port; the de-framer and workers stand as the [REMOTE] path |
| Internal router is the external engine | lookup and table addresses on [civ-commands.md](civ-commands.md); Advance 46 (`0x2000e924` as the CI-V command dispatcher) | confirmed (static) |
| Internal feed as transceive-style reports | opcode meanings only | withdrawn 8 Dec 2026 |
| [REMOTE] on SCIF3, USB CI-V on SCIF6, ingress order, wake interrupts IRQ3 and P1_7/IRQ7 | firmware study of Main 1.45 (`0x20016cc4`, `0x20018594`, `0x2000ec3c`); [firmware-implementation.md](firmware-implementation.md) | confirmed (static) |
| LAN connection-request field layout and which fields the radio checks; the `0x50` status and `0x90`-notice field positions; result-code set | IC-7610 LAN wire study: Main 1.45, read statically | confirmed (static) |
| LAN three-stream handshake; the `0x50` grant (ports at `0x40`/`0x44` BE, defaults 50002/50003) and the `0x90`-notice trap; result codes on rejection; 100 ms pings and the idle discipline (none on audio); type-1 retransmit single and (first,last)-pair forms; CI-V frame echoed then answered with addresses reversed; CI-V needs the control-port grant | IC-7610 LAN wire study: Main 1.45 seen running in the emulator | confirmed (emulator) |
| LAN sequence counters: handshake seq 0/0/1, first type-0 data also seq 1 (ready consumes no data number), data and idles share one per-stream counter; a client's first data must be seq 1 or it is never served; dropped command and dropped audio asked for and resent | IC-7610 LAN wire study: Main 1.45 seen running in the emulator | confirmed (emulator) |
| CI-V frame must sit at payload offset `0x15` (a frame at `0x11`, with no length/counter, draws no echo); the `0x13`-`0x14` inner counter is not validated on input (only `0x11` length is), so the radio keeps its own big-endian outbound counter while a client's is typically little-endian | IC-7610 LAN wire study: Main 1.45 seen running in the emulator | confirmed (emulator) |
| Control-stream retransmit give-up window | not documented | inferred |
| Release/disconnect wire format: selector from datagram offsets 20 (class `0x01`) and 21 (selector), as `(class<<8\|sel)−0x100`, handler fed datagram+16; shared body `+2..+3` BE16 inner length `0x0030`, `+8..+11` token id1 and `+12..+15` token id2 (byte order 9,8,10,11) matched to the session slot; reply a fixed 48-byte body, class `0x02`, selector and envelope echoed, 32-bit result (0 ok, or a negative error such as −9/−2) | a static reading of Main 1.45, 26 Dec 2026 | confirmed (static) |

Credits: the table work is this project's, on jeskko's IC-7300 reading of the CI-V engine (MIT).
The service-block numbering and the `2A` readings are SQ6EMM's (MIT). Command meanings are Icom's,
summarised.
