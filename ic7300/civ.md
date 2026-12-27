# IC-7300 CI-V

The IC-7300 speaks CI-V on two transports: the [REMOTE] 3.5 mm jack, a single-wire bus shared with
any other Icom equipment plugged into it, and the USB port's virtual COM port, which can be joined
to that bus ("Link") or run on its own ("Unlink"). Its default address is `94h`. The command set is
read in full from the firmware on [civ-commands.md](civ-commands.md): 143 entries in 1.42, of which
13 are undocumented. Framing, addressing, transceive and baud rates are common to the family and
are on [../common/civ/overview.md](../common/civ/overview.md). This page collects what is
particular to the IC-7300 and the traps a program writer meets.

See also: [civ-commands.md](civ-commands.md), [../common/civ/overview.md](../common/civ/overview.md),
[../common/civ/command-reference.md](../common/civ/command-reference.md),
[../common/civ/undocumented.md](../common/civ/undocumented.md),
[../common/civ/civ-engine.md](../common/civ/civ-engine.md).

## At a glance

| | IC-7300 |
|---|---|
| Default address | `94h` (settable `02h`–`DFh`) |
| Transports | [REMOTE] jack; one USB COM port (CP2102, IC641). No LAN, no Bluetooth |
| [REMOTE] speed | 4800, 9600, 19200 or Auto (default Auto) |
| USB speed | 4800 to 115200 or Auto, only when unlinked; at most 19200 when linked |
| USB Link/Unlink default | Link before 1.40, **Unlink from 1.40** (applies to a radio reset on 1.40 or later) |
| USB echo | off unless "CI-V USB Echo Back" is set |
| Scope waveform output (`27 00`) | USB only, unlinked, 115200 bps; `27 11 01` is refused on [REMOTE] |
| Wake from off (`18 01`) | preceded by about 150 `FE` bytes at 115200 bps (about 13–15 ms of `FE` at any speed) |
| Official command list | the Full Manual's section 19 and the 1.30, 1.40/1.41 and 1.42 information sheets; Icom publishes no separate CI-V guide for the original IC-7300 |

## Inside the radio

| Path | CPU side | Notes |
|---|---|---|
| [REMOTE] | SCIF0, P6_9 `CTXD`, and one net `CRXD/CBSY` on P6_10 (receive) and P7_11 (bus-busy, IRQ3) | the jack's single wire is both send and receive, through Q711/Q712 and IC701 |
| USB | SCIF1 (P6_12 `UDTXD`, P6_13 = P7_12 `UDRXD/UDBSY`), wired to the CP2102's RXD and TXD | the wiring is permanent (service manual, PDF page 65); whether SCIF1 is used is the firmware's choice, below |
| USB, unlinked | IC691 open (`UCLKS` low); SCIF1 enabled. Replies wait while P7_12 (`UDBSY`, IRQ4) reads low or has just flagged a byte, as [REMOTE]'s wait on `CBSY` | its own UART, baud rate and echo, and its own channel in the dispatcher. **Confirmed (static, 1.42)** and **confirmed (emulator)** |
| USB, linked | `UCLKS` high closes analogue switch IC691, joining the CP2102's two data lines to the [REMOTE] jack through a second transceiver (Q691/Q692 and IC701); **SCIF1 is switched off** | one bus, served by SCIF0: the PC is one more station on the jack and sees everything on it. **Confirmed (static, 1.42)** and **confirmed (emulator)** |
| USB SEND, USB Keying | the CP2102's RTS and DTR, to P6_4 (`USSENI`) and P6_5 (`USKI`) | **inputs**, active high, plain GPIO polled by the meter scan (no interrupt): RTS reads as P6_4, DTR as P6_5. **Confirmed** statically and in the emulator (claim 13), agreeing with Icom's USB note |

The choice is made by one routine, `0x20011bb8` in 1.42, run at power-on and when the menu item
changes. It reads "CI-V USB Port" from the settings block and either drives `UCLKS` (P6_11) low,
enables SCIF1's interrupts and its transmitter and receiver, and gives it P6_12/P6_13 (Unlink),
or drives `UCLKS` high and turns SCIF1 off (Link). In neither setting does the firmware copy
frames from one port to the other: linked, the USB port reaches the radio over the wire, not
through software. That fits Icom's 19200 bps limit for a linked port, the [REMOTE] bus's top
speed, and is why a linked port hears every other station's traffic. Transceive broadcasts go to SCIF1 only when unlinked
(`0x2000a98c`). With "USB Serial Function" set to RTTY Decode, the USB CI-V service returns at
once and SCIF1 is set to transmit only (`0x200120a8`), so the port carries no CI-V; by the
setting's meaning it then sends the decoded RTTY text, which was not traced (icom-emu
`notes/kernel-rtos.md:609-634`, commit `128e004`; the absence of forwarding is stated in
icom-emu commit `47bd9ff`).

The command lookup is the firmware's 43-slot table and its handler rows; how they are found and read
is on [../common/civ/civ-engine.md](../common/civ/civ-engine.md).

### The CI-V USB settings in the configuration block

The settings block at `0x203de4cc` (1.42) holds the five SET > Connectors items for the
USB port in consecutive bytes. Read from the code that uses each, checked against the menu's
order and against the `1A 05` read-backs in the emulator:

| Offset | Address (1.42) | Item | Values | `1A 05` | Read by |
|---|---|---|---|---|---|
| `+0x5d` | `0x203de529` | CI-V USB Port | 0 Link to [REMOTE], 1 Unlink (the default from 1.40) | `0074`, read only | `0x20011bb8` (above) |
| `+0x5e` | `0x203de52a` | CI-V USB Baud Rate | 0–5 = 4800, 9600, 19200, 38400, 57600, 115200; 6 = Auto, which starts at 9600 | none | `0x20011d38`, through the baud helper `0x200b076c` |
| `+0x5f` | `0x203de52b` | CI-V USB Echo Back | off, on | `0075` | the receive path copies each byte to a ring at `0x20396f13`, and `0x200119bc` sends it back: the echo is the firmware's own, not the wire's |
| `+0x60` | `0x203de52c` | USB Serial Function | 0 CI-V, 1 RTTY Decode | `0076` | non-zero: SCIF1 is set to transmit only (`0x200120a8`) and the CI-V service `0x20012854` returns at once |
| `+0x61` | `0x203de52d` | RTTY Decode Baud Rate | 0–3 = 4800–38400 | `0077` | `0x20011d38`, in RTTY Decode mode |

Source: icom-emu `notes/kernel-rtos.md:617-626`, commit `128e004` (**confirmed (static, 1.42)**;
the read-backs **confirmed (emulator)**: `1A 05 0076` and `0077` read back `00` and `01` against
those bytes, and Link reads back as `1A 05 0074 00`, as icom-emu commit `47bd9ff` records). zarthur's names for these bytes are one
field late; see "Disagreements".

## Things that catch programs out

- **Collisions on [REMOTE].** The jack echoes every byte, and the radio checks its own echo. If a
  controller's frame arrives while the radio is answering, both are corrupted, the radio sends `FC`
  (jam) and retries up to five times. Its transceive broadcasts go through the same path, so turning
  the dial while a program polls causes collisions too. In the emulator, before frames were
  serialised one per answer, about one read in four came back wrong (14.1 MHz read as 141 kHz).
  Program writers should wait for each answer, or use an unlinked USB port.
- **The 1.40 default change.** A radio that kept its settings from before 1.40 may still be linked,
  and so limited to 19200 bps with no scope output. One reset on 1.40 or later comes up unlinked:
  in the emulator, 1.42's own All Reset leaves `1A 05 0074` at `01` and the menu reads "CI-V USB
  Port: Unlink from [REMOTE]".
- **`1A 05` numbering.** Items `0001`–`0217`, with `0198`–`0216` added at 1.40 and `0217` (PTT Port
  Function) at 1.41. The IC-7300MK2 renumbers them (below).
- **`16 66` (TX inhibit)** arrived in 1.42 for the IC-PW2's Transmitter Lockout. An inhibited radio
  shows "TX Inhibit" and does not transmit; the DSP's transmit bit is never set.
- **`2A 01`** (undocumented, 1.42) shares the tuner-start routine with `1C 01` and so keys a
  carrier. Treat it as a transmit command.
- **`1A D0`** resets all settings with no password; `1A E0` with `SX-3765 Adjust` opens alignment.
  Do not send either to a radio you care about. See
  [../common/civ/undocumented.md](../common/civ/undocumented.md).
- **`27 1C`** is in the 2021 manual and in the 1.42 table, but answered "not a command" in an
  emulator sweep; the handler may need the scope or the USB port in a particular state. Open.

## The IC-7300MK2

The IC-7300MK2 (2025) is a different radio here. Its default address is **`B6h`**, it adds LAN
(CI-V, audio and NTP), HDMI and USB-C, and its `1A 05` items are renumbered: CI-V Transceive is
`1A 05 0089` where the original uses `0071`. Software written for the original sends the wrong
settings to an MK2. The renumbering is wider than Transceive, and Hamlib's numbers are right
(**confirmed** against the MK2 guide, claim 11):

| Item | Original (`1A 05`) | IC-7300MK2 (`1A 05`) |
|---|---|---|
| Beep | `0023` | `0024` |
| LCD Backlight | `0081` | `0115` |
| Screen Saver | `0089` | `0123` |
| Time | `0095` | `0133` |
| VOX Delay | `0191` | `0267` |
| Key Type | `0164` | `0224` |
| CI-V Transceive | `0071` | `0089` |
| USB SEND | `0078` (OFF, DTR, RTS) | `0096` (0–4: USB (A) or (B), each DTR or RTS, for the two virtual COM ports) |
| USB Keying (CW), (RTTY) | — | `0097`, `0098` |
| PTT Port Function | `0217` | `0099` |
| Network Control, Default Gateway | — | `0108`, `0104` (new LAN block) |

So every item checked from `0023` on has moved, each by a different amount: a program must carry a
separate table for the MK2. See [../common/civ/overview.md](../common/civ/overview.md), "IC-7300MK2", and
[README.md](README.md).

## Emulator notes

The emulated radio's [REMOTE] bus is shared over TCP by `civ_hub.py`; Hamlib's model 3073 and
rigctld work against it. Since 23 Nov 2026 the USB serial port that `usb_link.py` offers to
WSJT-X and fldigi is the radio's own SCIF1, as on the radio: the machine takes the CP2102 as its
second serial port, and the firmware decides what crosses from "CI-V USB Port" and "CI-V USB
Echo Back". Unlinked, the port carries the radio's answers and its transceive broadcasts and
nothing else from the bus, with the firmware's echo if Echo Back is on; linked, the machine
shows the switch as `usb-linked` and the port moves onto the CI-V hub, the whole bus. Twenty
fresh Hamlib connections each read the frequency on the first command, 20 of 20, unlinked,
unlinked with Echo Back on, and linked (icom-emu `machines/ic7300/README.md:477-493`,
`:530-536`, commit `128e004`; **confirmed (emulator)**). Point rigctld at this port rather than
at the hub, for the same reason a real radio is best unlinked.

DTR/RTS keying is still not offered to programs through the pseudo-terminal, because a Linux
pseudo-terminal has no modem lines. The radio's side works: with USB SEND set to RTS or DTR,
the machine's `usb-rts` or `usb-dtr` property keys it (`1C 00` reads `01`) and releases it
(`machines/ic7300/README.md:502-505`, `:519-523`, commit `128e004`). See
[emulator.md](emulator.md) and [../common/tools/web-panels.md](../common/tools/web-panels.md).

## Another reading of the table: HB-7300

VK3TR's HB-7300 dumped the same table from 1.42 independently (`docs/CI-V_command_table.md`,
with `tools/civ_extract.py`). [civ-commands.md](civ-commands.md) is generated from all ten
releases' firmware and stays the reference for what the firmware dispatches; this section
records how the two compare, without changing it.

**Where they agree.** The table and handler-row addresses (`0x2018aa2c`, `0x2018ab84`) and the
lookup (`0x2000b03c`); 33 commands and 143 entries; every sub-command list, command by command
(`14` 18 entries, `15` 10, `16` 19, `1A` 20, `27` 16 and so on); and the data lengths that can be
compared (`00`/`05` one to five bytes, `17` up to 30, `25` two to six, `26` two to four). Neither
side lists a command the other lacks. HB-7300's final names for the `16` sub-commands, taken
from Icom's manual after two rounds of guessing that it marks as superseded, match the table.

**Where they differ.**

| Point | HB-7300 | This set | Followed |
|---|---|---|---|
| Empty slots | eight slots (`0C`, `0D`, `12`, `1F`, `20`, `22`–`24`), read as commands present but switched off because the radio lacks the hardware | ten empty slots: those eight, and `1D` and `29` | this set: the slot count (43) less the 33 commands leaves ten |
| Flag bits 0 and 1 | bit 0 read as marking an implemented entry, bit 1 a read-only command | permission bits N and S, tested against the mode byte `0x203902de`; S on a read is the radio's "allowed in the service state" ([civ-commands.md](civ-commands.md), flags legend) | this set, which reads the test from the lookup code. HB-7300's "read" bit is the S bit: it is set on `02`, `03`, `04` and `19 00`, but not on the `15` meter reads, which are reads too |
| Bits 3 and 6 | read together as marking power and service entries | in 1.42, bit 3 is carried only by `2A 01`; the power bit moved to bit 4 at 1.42; b6 marks `18 00` and the dangerous `1A` service entries | this set |
| `28` | a voice or audio service command | `28 00`, voice TX memory, documented (Full Manual p. 19-8) | this set |
| `2A` | an extended service command | `2A 01`, the tuner routine of `1C 01`, probably the IC-PW2 link; keys a carrier | this set |
| Dispatch | one 143-case (or 144-case) switch at `0x201114c8` runs every entry | each handler row holds its own set and read handler pointers | this set (settled, 23 Nov 2026). The switch is real: 144 cases, a jump table at `0x20111654` (`cmp r6,#0x90`), indexed by a byte at `[r4,#0x170]`. But nothing on the CI-V path calls it; it is referenced only as a function-pointer literal at `0x201136ec`. A static read closes what it serves: it is FreeType's TrueType hinting interpreter (`TT_RunIns`), a font-rendering bytecode VM, not radio logic — the `0x90` compare splits short opcodes (jump table `0x2011165c`) from the arithmetic ones, and it is installed as the glyph-hinting hook, so it never sees a CI-V frame (**confirmed (static)**). The CI-V dispatcher is `0x2000b03c`, with the command table `0x2018aa2c` (8 bytes × 43 commands, `00`–`2A`) and the handler table `0x2018ab84` (16-byte rows). HB-7300's "143" counts command and sub-command pairs, which is this set's 143 entries, not rows of a switch. In 1.41 the switch is not at `0x201114c8` (IC-7300 session test results, 23 Nov 2026, H7; **confirmed (static)**) |

**HB-7300's other CI-V claims, tested** (all 1.42; IC-7300 session test results, 23 Nov 2026,
H7):

- **The frame buffer, about 100 bytes: agreed.** Each port's frame is staged with three
  100-byte copies (`mov r2,#0x64` at `0x2000b280`, `0x2000b2b4` and `0x2000b2f8`, inside the
  staging routine `0x2000b258`; **confirmed (static)**). Over the emulator's CI-V, frames of 10
  to 140 bytes (a `03` followed by zero filler) were each answered `FA`, and a normal `03` read
  sent next was answered correctly (**confirmed (emulator)**). So
  an over-long frame is refused without harm. Nothing changes visibly at 100 or 101 bytes with
  a command that is refused anyway, and where the receive interrupt truncates a long frame was
  not found.
- **`16 65` (IP+) is bit 3 of `0x203902f9`: confirmed.** The set handler inserts the bit with
  `bfi r2,r0,#3,#1` at `0x20030014`. Live, the byte went `0x01` → `0x09` → `0x01`, each set
  answered `FB` and read back (**confirmed (static, emulator)**).
- **`16 66` (TX inhibit) is bit 5 of `0x203902d8`: confirmed.** `bfi` at `0x2000cce8`; live,
  `0x00` → `0x20` → `0x00` (**confirmed (static, emulator)**). The timed action HB-7300 mentions
  was not examined.
- **The transceive fast path** for `00`, `01`, `1C 00` and `1C 03`: **tested**
  (**confirmed (static + emulator)**). A producer (`0x2000b588`) runs once per main loop and
  queues the frames that changed; the sender (`0x200110a8`) emits them in the priority order
  `1C 00`, `01`, `1C 03`, `00`. The `00`/`01` broadcasts are gated by CI-V Transceive
  (`1A 05 0071`); `1C 00`/`1C 03` by CI-V Output for ANT (`1A 05 0073`, config `+0x5c`) and go out
  on the [REMOTE] jack only, to address `01`. `0x2001099c` is the [REMOTE] receive routine: after a
  collision it reads back the echoed command and re-queues the lost frame. In the emulator a
  USB-side change is broadcast on [REMOTE] only, a panel dial change on both ports (USB about 5 ms
  first), `1C 03` arrives 10–27 ms before the `00` frame, PTT sends `1C 00 01` then `1C 00 00`, and
  there is one frame per change, not one per dial step. **Open:** what sets the fixed destination
  address `01` (`0x20396cbc`), the exact collision behaviour, and the timing on a real bus.

HB-7300 also has a small script for reading `16` sub-commands from a real radio
(`tools/civ_probe_radio.py`), which reads only until told to toggle.

**Which UART the USB port's CI-V uses (zarthur, now confirmed).** zarthur's `ic-7300_firmware`
maps the settings "CI-V USB Port", "CI-V USB Baud Rate" and "CI-V USB Echo Back" to a set-up
routine (`0x20011d38`) that programs the serial controller at `0xe8007800`, which is SCIF1. Its
receive callback feeds a CI-V frame parser (`0x20011618`) and, through the staging routine
`0x2000b258`, the same dispatcher `0x2000b03c`; replies go back out through SCIF1's transmit
register. The [REMOTE] path is a separate controller, `0xe8007000` (SCIF0), set up from "CI-V
Baud Rate" (`research/civ-diagnostic-transport.md`, commit `2a29126`; static, 1.42). The 7300
Emulator session repeated the trace in 1.42 and ran it on the emulator, and found what zarthur's
trace did not reach: the Link/Unlink routine `0x20011bb8` and its control of `UCLKS` (above;
icom-emu `notes/kernel-rtos.md:609-634`, commit `128e004`). This set's earlier "SCIF1 is the
unlinked USB CI-V port", which was **inferred**, is now **confirmed (static, 1.42)** and
**confirmed (emulator)**. The setting value zarthur left undecoded (6, mapped to 1) is the baud
rate's Auto, which starts at 9600, index 1 in the baud table.

## Disagreements and open points

- **What carries the USB port (resolved, 23 Nov 2026).** SCIF1 when unlinked, SCIF0 through
  the [REMOTE] bus when linked (above). An earlier version of this page said that, linked, IC691
  joined the jack "in addition", leaving the CP2102 on SCIF1 as well. The wiring does connect
  both, but the firmware turns SCIF1 off when linked, so the PC reaches the radio only through
  the bus. jeskko's name for SCIF1, the "service/calibration link", is not withdrawn so much as
  widened: the factory service mode (`svc_mode_idle_loop`) also talks over SCIF1 and the same
  CP2102, which is what that reading saw (icom-emu `notes/kernel-rtos.md:609-615`). See
  [../common/civ/overview.md](../common/civ/overview.md), "Disagreements".
- **zarthur's names for the USB settings bytes.** zarthur's note gives "CI-V USB Port", "CI-V
  USB Baud Rate" and "CI-V USB Echo Back" as `0x203de52a`–`0x203de52c`, which is `+0x5e`–`+0x60`
  of the settings block: each name sits one byte later than the radio has it. This page follows
  the 7300 Emulator session's layout (the table above): CI-V USB Port is `+0x5d`, and `+0x5e`,
  `+0x5f` and `+0x60` are the baud rate, Echo Back and USB Serial Function. The menu order, the
  `1A 05` read-backs and the code that uses each byte all agree with it (icom-emu
  `notes/kernel-rtos.md:625-626`). The routing zarthur traced is unaffected; only the labels
  move.
- **P6_4/P6_5 direction**: the emulator handover listed them as outputs, not driven. That was
  wrong: they are inputs (PM6 = `0x3535`, PMC6 = `0x3603`, PIBC6 = `0x2d35` read back from a booted
  1.42), as Icom's USB note has it (claim 13).
- **`27 1C`** (above).
- **HB-7300's table** (above): the same entries; its flag readings, its names for `28` and `2A`,
  and its eight empty slots (for ten) are not followed. Its single 143-case dispatch switch
  (resolved, 23 Nov 2026): the 144-case switch at `0x201114c8` exists but is not on the CI-V
  path; a static read identifies it as FreeType's TrueType hinting interpreter (`TT_RunIns`), a
  font-rendering VM, so what it serves is now settled, not open (H7).
- **`2A 01`'s purpose**: IC-PW2 linkage is inferred from its arrival with 1.42.
- **MK2 guide page numbers** (audit, 23 Nov 2026): the Evidence row for the MK2 address and
  Transceive cited pp. 1–2 and 8 of the guide. The address `B6h` is on p. 3 and Transceive
  (`1A 05 0089`) on p. 9; the citation is corrected, the claim itself stands.

## Evidence

| Claim | Source | Confidence |
|---|---|---|
| Address, baud options, Link/Unlink, echo, ANT output | Icom, *IC-7300 Full Manual*, A7292-4EX-11, pp. 12-10, 12-11 | confirmed |
| `27 11` needs Unlink and 115200; `FE` wake counts | Full Manual, p. 19-8 | confirmed |
| Unlink default from 1.40; `1A 05 0198`–`0217` | Icom, *IC-7300 Firmware Update Information*, V1.40/1.41 sheet (A7292-10EX-2), pp. 6–7 | confirmed |
| `16 66` TX inhibit at 1.42 | the same document, V1.42 sheet (A7292-13EX) | confirmed |
| RTS/DTR into the CPU, SEND active high | Icom, *Tips for the USB port settings*, RMX-USB_PORT_SETTING-ENG-V1.0 (March 2016), §1, Fig. 1-6, pp. 4–5 | confirmed |
| SCIF0/SCIF1 pins, IC691 and `UCLKS`, IC641, the CI-V transceivers | IC-7300 Service Manual (S-15218XZ-C1), PDF pages 64 (MAIN-2) and 65 (MAIN-3); first read by jeskko (icom-emu `notes/ic7300-signal-chain.md`) | confirmed |
| Echo check, `FC` jam, five retries | icom-emu `notes/kernel-rtos.md`; `sdk/api/serial-civ.md` | confirmed (code) |
| One read in four corrupt without serialising; `27 11 01` NG on [REMOTE] | IC-7300 session handover, 22 Nov 2026, §2 | confirmed (emulator) |
| Command table, 143 entries, `2A 01` | [civ-commands.md](civ-commands.md) | confirmed (static) |
| MK2 address `B6h`, Transceive `1A 05 0089` | Icom, *IC-7300MK2 CI-V Reference Guide*, A7841-8EX (October 2025), pp. 3 (address), 9 (Transceive) | confirmed |
| MK2 `1A 05` renumbering (table above) | the same guide, PDF pages 7–14; originals from IC-7300 session test results, 22 Nov 2026, claim 11 | confirmed |
| P6_4/P6_5 inputs, RTS = P6_4, DTR = P6_5, active high | IC-7300 session test results, 22 Nov 2026, claim 13 | confirmed (static + emulator) |
| HB-7300's independent dump: same entries and sub-command lists; different flag readings and names | HB-7300 `docs/CI-V_command_table.md`; `docs/IC-7300_firmware_analysis.md` §11 | the entries agree with [civ-commands.md](civ-commands.md) (confirmed, static); the differing readings not followed |
| 143-case dispatch at `0x201114c8`; ~100-byte frame buffer; transceive fast path; `16 65`/`16 66` state bits | HB-7300 `docs/IC-7300_firmware_analysis.md` §11, §13; `docs/CI-V_command_table.md` | reported (HB-7300); tested, next rows |
| `0x201114c8` is a 144-case switch not on the CI-V path; CI-V dispatcher `0x2000b03c` with tables `0x2018aa2c`/`0x2018ab84` | IC-7300 session test results, 23 Nov 2026, H7 | confirmed (static) |
| The `0x201114c8` switch is FreeType's TrueType hinting interpreter (`TT_RunIns`), font rendering, not radio logic | a static read | confirmed (static) |
| Three 100-byte copies per port; frames of 10–140 bytes answered `FA` without harm | IC-7300 session test results, 23 Nov 2026, H7 | confirmed (static, emulator) |
| `16 65` bit 3 of `0x203902f9`; `16 66` bit 5 of `0x203902d8` | IC-7300 session test results, 23 Nov 2026, H7 | confirmed (static, emulator) |
| Transceive fast path for `00`, `01`, `1C 00`, `1C 03` | HB-7300 `docs/IC-7300_firmware_analysis.md` §11; IC-7300 session test results, 27 Dec 2026 | reported (HB-7300); tested, confirmed (static + emulator): producer `0x2000b588`, sender `0x200110a8` (priority `1C 00`/`01`/`1C 03`/`00`), gated by `1A 05 0071`/`0073`, collision re-queue `0x2001099c` |
| CI-V USB settings program SCIF1 (`0xe8007800`), feeding the dispatcher; [REMOTE] on SCIF0 (`0xe8007000`) | zarthur `research/civ-diagnostic-transport.md` (commit `2a29126`) | reported (zarthur), static; confirmed, next rows |
| SCIF1 is the unlinked USB CI-V channel; `0x20011bb8` sets `UCLKS` and SCIF1 from CI-V USB Port (Link: IC691 closed, SCIF1 off); no forwarding between ports; replies held on `UDBSY` (P7_12/IRQ4); transceive to SCIF1 only when unlinked | icom-emu `notes/kernel-rtos.md:609-634` (commit `128e004`) | confirmed (static, 1.42); confirmed (emulator) |
| USB settings bytes `+0x5d`–`+0x61` (CI-V USB Port, USB Baud Rate, Echo Back, USB Serial Function, RTTY Decode Baud Rate); firmware echo from a ring | icom-emu `notes/kernel-rtos.md:617-626` (commit `128e004`) | confirmed (static, 1.42); `1A 05 0074`–`0077` read-backs confirmed (emulator) |
| zarthur's labels for `0x203de52a`–`0x203de52c` | zarthur `research/civ-diagnostic-transport.md` (commit `2a29126`) | one field late; not followed (see "Disagreements") |
| Emulated USB port on SCIF1: 20/20 Hamlib connects unlinked, with Echo Back, and linked; `usb-rts`/`usb-dtr` key the radio | icom-emu `machines/ic7300/README.md:477-505`, `:530-536` (commit `128e004`) | confirmed (emulator) |
| 1.40+ All Reset leaves CI-V USB Port at "Unlink from [REMOTE]" | IC-7300 session test results, 22 Nov 2026 ("also checked") | confirmed (emulator) |

Credits: the CI-V transport and send-path analysis is jeskko's (icom-emu, MIT); the emulator's CI-V
hub and USB link, and the confirmation of the USB transport and settings layout, are the 7300
Emulator session's. The `1A` service codes are SQ6EMM's finding.
The independent table read and the reported addresses are VK3TR's HB-7300 (no licence; cited and
paraphrased, nothing copied); the tests of them are the 7300 Emulator session's. The USB
transport map is zarthur's (`ic-7300_firmware`, MIT). See [../SOURCES.md](../SOURCES.md).
