# The CI-V engine: how the firmware dispatches commands

All four radios run the same CI-V design, evidently one code base carried from the IC-7300 to
the later radios. A frame arrives on one of several transports, is checked for its address,
and is handed to a single dispatcher. The dispatcher looks the command and sub-command up in
two tables and calls a handler that either changes something or reports something. The reply
is built in a scratch buffer and sent back on the transport the frame came from. The tables
are the most useful thing to know about. They list every command the radio accepts, they have
the same shape on every radio and every release, and they can be found in a new build with a
56-byte search. This page gives their location in every release read so far, the shape of their
entries, how they grew, how replies are framed and how the transports feed the dispatcher.

See also: [overview.md](overview.md) (the wire protocol),
[command-reference.md](command-reference.md) (what the tables contain),
[undocumented.md](undocumented.md), [../firmware/memory-map.md](../firmware/memory-map.md).
The full per-radio lists, read from every release held with `tools/civ_tables.py`, are
[../../ic7300/civ-commands.md](../../ic7300/civ-commands.md),
[../../ic9700/civ-commands.md](../../ic9700/civ-commands.md),
[../../ic705/civ-commands.md](../../ic705/civ-commands.md) and
[../../ic7610/civ-commands.md](../../ic7610/civ-commands.md).

## The path of a frame

```
 [REMOTE] ───────┐
 USB serial ─────┤   receive state machine        dispatcher                handler
 [DATA] jack ────┼─► FE FE sync, address test ─► command < bound? ───────► permission check
 LAN / WLAN ─────┤   (own address or 00),        look up cmd in the        (flags vs radio state)
 Bluetooth ──────┘   frame to a buffer at FD     command table, match      set / read / precheck
                                                  sub-command in its list        │
                                                        │ no match: NG           ▼
                                                        ▼                 reply builder:
                                                  reply FA ◄───────────── to, from, cmd, [sub],
                                                                          data, FD → send pump
```

Not every transport exists on every radio ([overview.md](overview.md), "Transports"), and the
UART behind each differs: [REMOTE] is SCIF0 on the IC-7300 but SCIF2 on the IC-9700.

## The two tables

### Command table: one 8-byte entry per command byte

| Offset | Size | Field |
|---|---|---|
| +0 | 1 | **base index**: the first handler-table row for this command. 0 = command not implemented |
| +1 | 1 | sub-command length in bytes: 1 normally, 2 for `20` and `24` on the IC-9700 and IC-705. Only those two radios' lookups use it (they compare that many bytes); the IC-7300 stores 1 and the IC-7610 0 throughout, and both lookups ignore the byte and match one |
| +2 | 2 | padding |
| +4 | 4 | pointer to the sub-command list, or 0 for a command without sub-commands |

The sub-command list is a byte string ended by `FD`. A leading `FE` is not a sub-command: it
marks a **fallback row**. A frame goes there when it has no sub-command, or when the byte after
the command matches nothing in the list, and every byte after the command is then treated as
data. That is how values the guides write as sub-commands but the list does not hold reach a
handler: the ΔF scan spans `0E A1`–`0E A7`, for example, arrive at `0E`'s fallback row with one
data byte. The handler row for a (command, sub-command) pair is the base index plus the
sub-command's position in the list, with the fallback row, when present, counting as
position 0. Row 0 of the handler table is never used, so the base indexes start at 1:
commands `00` to `06` have no sub-commands and bases 1 to 7 on every radio and every release.

### Handler table: one 16-byte row per (command, sub-command)

| Offset | Field | Use |
|---|---|---|
| +0x0 | flags | permission bits (allowed in normal operation, in the service state), plus packed length limits for the data area |
| +0x4 | set handler | called when the frame carries data to apply; 0 for a read-only entry |
| +0x8 | read handler | called when the data length equals the entry's read length; appends the reply data and returns the advanced write pointer |
| +0xc | read precheck | must return 0, or the read is refused with NG |

The handler table starts immediately after the command table, at *command table + 8 × number
of slots*. The table design and field names come from jeskko's IC-7300 work. The IC-9700, IC-705
and IC-7610 tables have the same shape. On the IC-9700 the handler rows were matched to known
handlers (see [undocumented.md](undocumented.md)).

The flags' two low bits follow the same pattern on all four radios: 1 for ordinary commands,
2 for the service codes that act only in alignment mode, 3 for the two service reads allowed
in both. The reading as "normal" and "service" permission bits is inferred. The upper bits
differ between radios. Three of them are packed length fields (the exact read length, the
minimum and the maximum set length), and their positions move between radios and releases:

| Radio and release | Read length | Set minimum | Set maximum |
|---|---|---|---|
| IC-7300 1.11–1.41 | bit 6 | bit 8 | bit 13 |
| IC-7300 1.42; IC-9700 (all) | bit 7 | bit 9 | bit 14 |
| IC-705 (all) | bit 7 | bit 10 | bit 16 |
| IC-7610 1.30 | bit 10 | bit 12 | bit 17 |
| IC-7610 1.44, 1.45 | bit 13 | bit 15 | bit 20 |

A table of positions per radio would be silently wrong for older releases, so
`tools/civ_tables.py` reads them from the three `ubfx` instructions in each release's lookup.
On the IC-7610 two further bits are permissions by port: bit 3 is required for frames from any
channel except channel 3 and is set on every entry except `1A 0B`; bit 4 is required on channel
3 and set on exactly the 17 entries Icom's I/Q Output Reference Guide lists as accepted on
[USB 2], `1A 0B` (I/Q output) among them. Channel 3 is therefore [USB 2] and bit 4 its permission
bit (**confirmed**: the guide and the code agree). Bit 9 marks the commands that may follow the
`29` Main/Sub prefix (below).

### Where the tables are

Addresses are in the decoded main image (load address `0x20005000` on all four). The lookup
function is the one whose literal pool holds the command table's address.

**IC-7300.** All ten releases read. The handler table follows at +0x140, +0x148 or +0x158.

| Release | Command table | Slots |
|---|---|---|
| 1.11 | `0x2017ac3c` | 40 (`00`–`27`) |
| 1.12 | `0x2017b284` | 40 |
| 1.13 | `0x2017b294` | 40 |
| 1.14 | `0x2017b32c` | 40 |
| 1.20 | `0x2017ca04` | 41 (`00`–`28`) |
| 1.21 | `0x2017cbec` | 41 |
| 1.30 | `0x2017db7c` | 41 |
| 1.40 | `0x20188e10` | 41 |
| 1.41 | `0x2018a274` | 41 |
| 1.42 | `0x2018aa2c` (handler table `0x2018ab84`) | 43 (`00`–`2A`) |

In 1.42 the lookup is `civ_dispatch_lookup_validate` at `0x2000b03c`. It refuses any command
from `2B` up, finds the entry, and passes it to `civ_dispatch_invoke_handler` (`0x2000acd8`),
which applies the permission check and calls the handler. Frames reach it from
`civ_rx_frame_stage_and_dispatch` (`0x2000b258`). This lookup and its two tables are the whole
dispatch: VK3TR's HB-7300 reported a single 143- or 144-case switch at `0x201114c8` running
every entry, and that switch does exist (144 cases, jump table at `0x20111654`, indexed by a
byte at `[r4,#0x170]`), but it is reached only through a function-pointer literal at
`0x201136ec` and nothing in the CI-V path calls it. What it serves is open; in 1.41 it is
elsewhere (IC-7300 session test results, 23 Nov 2026, H7; **confirmed (static)**).

**IC-9700.** All 31 releases were read by the 9700 session. Selected rows:

| Release | Dispatch | Command table |
|---|---|---|
| J1.02 | `0x2000f8e8` | `0x20288a98` |
| E1.05 | `0x2000f89c` | `0x2028a010` |
| E1.10 | `0x2000f8ec` | `0x2028eb34` |
| E1.20 | `0x2000f8f0` | `0x202c7a44` |
| E1.30 | `0x2000f9e4` | `0x202d4084` |
| J1.40 | `0x2000fb04` | `0x202e10b8` |
| J1.44 | `0x2000fb04` | `0x202e1138` |
| E1.50 | `0x2000faac` | `0x202e8e4c` (handler table `0x202e8f94`) |
| J1.50 | `0x2000fb04` | `0x202e8e5c` |

The "dispatch" address in the 9700 notes is the bound test itself (`cmp` against `0x29`). In
E1.50 it lies inside a function that starts at `0x2000fa58`. The table is 41 slots (`00`–`28`)
in every release. Elsewhere J builds sit 0x10 above E, but the CI-V dispatch is region-specific
code and does not follow that rule.

**IC-705.** All 24 releases read; 41 slots in every one. The handler table is at +0x148.

| Release | E command table | J command table |
|---|---|---|
| 1.08 | — | `0x202cc68c` |
| 1.09 | — | `0x202ce58c` |
| 1.10 | `0x202ce93c` | `0x202ce824` |
| 1.11 | `0x202cf3ec` | `0x202cf304` |
| 1.12 | `0x202cfdb8` | `0x202cfcd0` |
| 1.20 | `0x202dff0c` | `0x202dfe24` |
| 1.24 | `0x202e015c` | `0x202e0074` |
| 1.26 | `0x202e157c` | `0x202e1494` |
| 1.27 | `0x202e1584` | `0x202e14a4` |
| 1.30 | `0x202eab68` | `0x202eaa80` |
| 1.31 | `0x202eadc0` | `0x202eace0` |
| 1.32 | `0x202eeac0` | `0x202ee9e0` |
| 1.40 | `0x202daa00` | `0x202da920` |

The lookup function starts at `0x2001b648` in E1.40 and `0x2001b73c` in J1.40. BI1BIF traced
the J1.40 one as "mailbox dispatch `0x2001B988` → `0x2001B73C`, through two tables at
`0x202DA920`/`0x202DAA68`". Those two tables are the command and handler tables. On the 705 the
J command table sits 0xe0 to 0x118 *below* E's, while the J lookup function sits above E's: the
fixed E+0x10 offset of the IC-9700 does not carry over.

**IC-7610.** All three releases held read:

| Release | Command table | Handler table | Lookup | Slots | Entries |
|---|---|---|---|---|---|
| 1.30 | `0x2010be1c` | `0x2010bf6c` | `0x2000dfdc` | 42 (`00`–`29`) | 158 |
| 1.44 | `0x20115f00` | `0x20116058` | `0x2000e924` | 43 (`00`–`2A`) | 165 |
| 1.45 | `0x20115f00` | `0x20116058` | `0x2000e924` | 43 | 165 |

The lookup tests for `29`, the Main/Sub prefix, before the bound test, and consumes it: the
byte after `29` must be `00` (Main) or `01` (Sub), the rest of the frame moves down two bytes,
and the inner command is dispatched only if its entry carries flag bit 9; the Main/Sub choice is
stored for its handler. `29` itself has a slot but no entry. **Confirmed (static).**

All four lookups compare the command with `F0` before the bound test, and on every radio that
branch goes to the common exit, not to the NG path: commands `F0` and above are **dropped with
no reply** (IC-7300 1.42 at `0x2000b054`; IC-9700 E1.50 at `0x2000fa90`). Since `F0`–`FF` can
never be a command byte on the wire anyway, this only matters to a fuzzer, which will see
silence rather than `FA`.

### Finding the tables in a build not listed here

Commands `00` to `06` are present on every radio and take no sub-command, so the first seven
entries are always base 1 to 7 with null pointers. Search the decoded main image for those 56
bytes (the words 1, 0, 2, 0 … 7, 0, little-endian). The pattern occurs exactly once in every
image read so far. Read entries forward until a base index goes backwards; that entry is row 0
of the handler table, and the count read so far is the number of slots. The lookup function
is the code whose literal pool holds the table's address. The method needs no Icom bytes to be
stored or published, only the user's own image.

## Growth across releases

The tables only grow. No entry was removed in any release of any radio, and E and J builds of
one version have the same set.

| Radio | First read | Last read | Entries | Slots |
|---|---|---|---|---|
| IC-7300 | 1.11: 137 | 1.42: 143 | +6 over 10 releases | 40 → 41 (1.20) → 43 (1.42) |
| IC-9700 | J1.02: 188 | 1.50: 192 | +4 over 31 releases | 41 throughout |
| IC-705 | 1.08/1.10: 185 | 1.40: 190 | +5 over 24 releases | 41 throughout |
| IC-7610 | 1.30: 158 | 1.45: 165 | +7 between 1.30 and 1.44 (`16 66`, `16 67`, `1A D7`, `1C 05`, `2A 00`–`02`) | 42 → 43 (by 1.44) |

The additions per release are listed in [command-reference.md](command-reference.md), "How the
sets grew". Two observations bear on how Icom works:

- **Handlers change far more than the table.** The IC-9700's table changed four times in 31
  releases, but handlers changed at almost every feature release: about 30 at 1.10, 74 at 1.20,
  105 at 1.30, 72 at 1.40 and 81 at 1.50. Most were the shared precheck, so they come from
  refactoring. A release-note line such as "CI-V commands 25 and 26 work correctly" (9700 1.10)
  is fixed in a shared callee, not in the table or the entry functions.
- **The table extends only to reach a new command number.** The IC-7300 went from 40 to 41
  slots to add `28`, and from 41 to 43 to add `2A`. Slot `29` was added empty, because the
  table is indexed by command byte.

## Reply framing

Traced on the IC-7300 (1.42); the other radios have the same table and handler conventions,
so the same shape is assumed for them.

1. `civ_rx_frame_stage_and_dispatch` copies the completed frame into a scratch buffer and
   calls the dispatcher.
2. The handler-calling code writes a three-byte header: the requester's address, the radio's
   own address (a RAM byte, `0x203de525`), the command. It then appends the matched sub-command
   if there is one.
3. The read or set handler appends its payload and returns the new end.
4. `FD` is appended. Short OK and NG replies (`FB`, `FA`) take a shorter path of the same shape.
5. A ready flag is set. The completed reply, at most 100 bytes, is copied into the transport's
   buffer. The staging routine moves frames and replies in fixed 100-byte copies, three per
   port (`mov r2,#0x64` at `0x2000b280`, `0x2000b2b4`, `0x2000b2f8`). An over-long frame does no
   harm: in the emulator, frames of 10 to 140 bytes were each answered `FA` and the next normal
   read was answered correctly (IC-7300 session test results, 23 Nov 2026, H7;
   **confirmed (static, emulator)**). Where the receive interrupt cuts a long
   frame was not found. Nothing checks the length of a reply either, so code that builds one must
   keep it within the 100 bytes itself (zarthur `research/civ-diagnostic-transport.md` reaches the
   same conclusion from the USB transmit path, which scans to `FD` with no length guard).
6. `civ_tx_pump` (`0x20011384`), run from the main idle loop, prefixes `FE FE` and starts the
   echo-checked send ([overview.md](overview.md), "Why the [REMOTE] jack echoes and
   collides").

There is no length field anywhere: the buffer, like the wire, is ended by `FD`. That matters to
anyone adding code that emits CI-V. The safe way is to stage a frame as a handler would and let
the pump send it. Writing bytes straight to the UART bypasses the collision handling. jeskko's
notes give the exact sequence of flag checks for an app.

On the IC-705, BI1BIF traced the transmit path (`0x2002AE74`, J1.40) adding the `FE FE`
preamble in the same way. A CI-V transmit request on the 705 sets bit `0x8000` of the radio's
PTT-request word, which is how CI-V `1C 00` joins the other PTT sources.

On the IC-9700, a data byte of `FA` or above is sent as `FF` and its low nibble by the D-STAR
fast-data copier (`civ_put_fastdata`, E1.50 `0x20010320`) and the `1A E6` service window, and
`0x20063590` undoes the escape on the way in (icom-emu `machines/ic9700/notes/firmware/04-civ.md`;
**confirmed (static)**). This page used to name `0x2005c9c4` and `0x2005ca04` as the IC-9700's
CI-V frame builder and escape encoder, after the CIV-reference work; the firmware study places
them in the updater's code for the sub CPU and front unit, where `0x2005c9c4` scrambles a
bootloader command frame. They are not CI-V code.

## Transport fan-in

**IC-7300.** CI-V is serviced without a task of its own. `civ_rx_frame_stage_and_dispatch` is
polled from three sites piggybacked on periodic ticks, and the pump runs in the main idle loop.
The SCIF0 receive interrupt feeds the frame state machine (`0x2001099c`), which does the
address test. The dispatcher's context block (`0x20390031`) carries a channel selector (0 or 2)
and a busy flag for the second channel: there are two independent CI-V channels. SCIF0 is the
[REMOTE] bus; when "Link to [REMOTE]" is set the USB bridge is joined to it by an analogue
switch and is just another station on that bus. The other channel is SCIF1, the USB bridge's
own UART, used only when the port is unlinked (**confirmed (static, 1.42)** and **confirmed
(emulator)**; [overview.md](overview.md), "Transports"). zarthur first traced it: a set-up
routine (`0x20011d38`) programs the controller at `0xe8007800` (SCIF1), whose receive callback
feeds a frame parser (`0x20011618`) and then this dispatcher, and whose replies leave by
SCIF1's transmit register (`research/civ-diagnostic-transport.md`, commit `2a29126`). The 7300
Emulator session repeated the trace in 1.42 and ran it: receive callback `0x20011964`, byte
read `0x2001187c` (FRDR1), parser `0x20011618`, frame state at `0x20396bc8`, the shared
dispatcher, the reply copied to `0x20396bc8+0x66` with a pending flag at `+0xca`, staged with
`FE FE` at `0x20396eaf` by the transmit service `0x20012854`, and sent by `0x20011a68` and the
byte writer `0x20011968` (FTDR1). The transmit service holds a reply while P7_12 (`UDBSY`)
reads low or IRQ4 has flagged a byte, as the [REMOTE] driver waits on `CBSY` (P7_11, IRQ3).
Transceive broadcasts go to SCIF1 only when unlinked (`0x2000a98c`). With "USB Serial
Function" set to RTTY Decode the service returns at once, so the port carries no CI-V (icom-emu
`notes/kernel-rtos.md:609-634`, commit `128e004`).

**IC-9700.** Traced in E1.50, in the firmware and the emulator (icom-emu
`machines/ic9700/notes/bring-up.md`, gate 26), and completed by the 9700 Emulator session's
firmware study (`machines/ic9700/notes/firmware/04-civ.md` §1–§4, commit `97d124a`). Main keeps
four CI-V **sources**, each a mailbox
of `0x248` bytes from `0x204170b0`: a ready flag, the frame, its length at `+0x81` and the reply
from `+0x82`. A poller (around `0x2000fccc`) copies a ready frame to `0x20417d92`, records which
source it came from at `0x2041005a`, and calls the lookup function at `0x2000fa58`.

| Source | Transport | UART | Notes |
|---|---|---|---|
| 0 | [REMOTE] | SCIF2 (driver `0x2001ef00`–`0x2001ff40`) | single wire, so echo; `FC` jam on collision; busy input P3_0 with IRQ2 |
| 1 | LAN | none | filled by the task `lan_civ_rx_task` (`0x20202738`), which echoes every frame back to the client before the address check |
| 2 | [DATA] | SCIF5 (`civ_data_rx_byte` `0x2001dcf8`) | only while DATA Function is CI-V, and not in DV gateway mode (**confirmed (static)**, study 04); this page called it "not identified" and guessed a second RS-BA1 client until 24 Nov 2026 |
| 3 | USB (A) | SCIF0 (driver `0x2001ff60`–`0x20022100`) | echo only with `1A 05 0130`; busy input P4_8 with IRQ0 |

Each driver holds its reply while its busy input reads low. Handlers can see the source: `27 11`
(scope output) is accepted only from sources 1 and 3, and on source 3 only when the USB speed
index (`0x2041753f`) is 5 (115200). This is the IC-9700's equivalent of the IC-7610's per-port
permission bits, done in the handler rather than in the flags word. The main loop serves one
frame per pass, in the order [REMOTE], USB, LAN, [DATA]. SCIF1 is USB (B), a data port with no
CI-V. Gate 26 saw SCIF5 fill no mailbox only because DATA Function was not CI-V in that run.

**Modelling the [REMOTE] bus.** The IC-9700's [REMOTE] driver switches its receiver off and on
(SCR `0` → `0x30` → `0x78`) while bytes may still be arriving on the single wire. On the RZ/A1H
the receive interrupt is the level RIE AND RDF, so a byte that lands while RIE is off interrupts
the moment RIE comes back. icom-emu's SCIF model raised it only when a byte arrived, so a byte
caught in that window sat in the receive register for good and CI-V on [REMOTE] went dead until a
reset; in real-time runs this ended ten-minute tests. Fixed by raising the interrupt when RIE is
set with a byte waiting (icom-emu `hw/rza1/scif.c`, commit `f61f4cf`; `machines/ic9700/notes/bring-up.md`
gate 29). Anyone modelling an Icom [REMOTE] UART should copy the chip's rule, not "interrupt on
arrival": the radio's echo checking relies on every byte being read.

**IC-7610.** [REMOTE], two USB bridges and LAN; the UARTs behind them have not been traced. Its
CI-V task, like the 9700's and 705's, has a message-queue switch (below).

**IC-705.** The on-chip USB function, the Bluetooth module and the CC3120 WLAN. BI1BIF calls
the J1.40 entry a "mailbox dispatch", and the CIV-reference work found the internal command
index arriving on a kernel message queue. The two traced paths (E1.40) show that the transports
do not all arrive the same way: USB delivers bytes that the main firmware frames, Bluetooth
delivers frames.

| Transport | From the hardware | Into the dispatcher | How known |
|---|---|---|---|
| USB, Serial Port A | USB0 PIPE1 (bulk EP1 OUT), armed one transaction at a time and read from D0FIFO by the CPU | CDC packet buffer `0x20403424 + 0x50 × function` (handed over and cleared by `0x2010f6c8`); `0x2002a050` copies it into a 256-byte ring at `0x203899ec` and feeds each byte to the per-port frame assembler `0x20029ea0` (state `0x20389660 + 0x38c × port`), which passes complete frames to the dispatcher (entry `0x2001b648`; `0x2001b688`, as first given, is inside it) | traced and run in the emulator (icom-emu `machines/ic705/notes/bring-up.md`, "CI-V over USB", commit `e3b8028`) |
| Bluetooth | SCIF4 receiver `0x20015a74`, which restarts a frame on every `FE` | `0x20015a1c` routes by address: `F1` to the module's handlers (`0x200158a0`), which take the byte after `F1` as the command, with no source address on that link; `EE` re-sent on another port; every other address posted whole, via `0x20014934`, to `0x20388b62` | static (IC-705 session test results, 22 Nov 2026, claims 1 and 2) |
| WLAN (RS-BA1 serial port 50002) | CC3120 on RSPI1 | not traced | **unknown** |

The frame assembler keeps state per port, so more than one transport uses it; USB Serial Port B
is the likely other (**inferred**). Earlier versions of this page, following the claim 1 result,
called `0x20388b62` the shared CI-V input queue; USB does not pass through it, so it is at least
not shared by USB (see "Disagreements").

### The message-queue switch

The CIV-reference analysis found, on the IC-9700, IC-705 and IC-7610, a computed-goto switch
in the CI-V task. It takes an internal index received from a message queue: on the 9700 at
`0x20061f18`, 56 cases of which 40 are implemented; on the 705 at `0x20071bfc`, 64 cases, 48
implemented; on the 7610 at `0x200625b8`, 40 cases, 21 implemented. That analysis took it to be
the command dispatcher. The table-driven lookup above is the command dispatcher: its slot count
equals the command range and its sub-command lists match the guides. The switch is a separate,
message-driven layer. The indexes reaching it are set by many small "enqueue" helpers, and some
are remapped by mode, which reads like the task's internal event space: transceive output,
deferred work, replies. How the two layers connect has not been traced.

## Disagreements and open points

- **How frames reach the IC-9700's lookup.** Earlier versions of this page guessed that the
  message queue merged the sources. On the IC-9700 it is the source mailboxes and a poller
  (above); the message-queue switch is not on that path.
- **Two "dispatchers".** As above. The CIV-reference "inbound command dispatcher" (`0x20061f18`
  and its siblings) and the 9700 notes' dispatcher (`0x2000faac`) are different code. The table
  lookup is the one that decides which commands exist. **The switch's role is inferred.**
- **The "`1A 05` SET table".** The CIV-reference note places the service handlers in a SET-menu
  table near `0x202e9000`. That is the CI-V handler table (`0x202e8f94`, 16 bytes per row); see
  [undocumented.md](undocumented.md).
- **"A table of command → handler pointers".** SQ6EMM's description is close to right: the
  table maps commands to handler rows through a base index and a sub-command list. The
  CIV-reference correction ("not a `{cmd, ptr}` array, a computed goto") was about the other
  layer.
- **The IC-7610's RTOS.** The CIV-reference note says the 7610 runs a different RTOS from the
  9700 and 705. All four radios' manuals name RTX in their software licences. The 7610 may use
  a different build or calling convention. "A different RTOS" is **doubtful**.  On the IC-7300 the notice is borne out by the SVC handler (see
  [../firmware/boot-chain.md](../firmware/boot-chain.md)).
- **IC-705 `0x20388b62`: shared queue or Bluetooth mailbox?** The claim 1 result calls it the
  shared CI-V input queue; icom-emu's USB trace calls it the Bluetooth mailbox and finds USB
  going through the frame assembler instead. Whether WLAN posts there is unknown, so "shared"
  is **doubtful**.
- **IC-7300 SCIF1 (resolved, 23 Nov 2026).** jeskko's notes and the peripheral map called it
  the service/calibration link; it is the USB port's own CI-V UART, as above. The old name is
  not wrong so much as incomplete: the factory service mode (`svc_mode_idle_loop`) also talks
  over SCIF1, through the same CP2102, which is what the earlier reading saw (icom-emu
  `notes/kernel-rtos.md:609-615`, commit `128e004`). See [overview.md](overview.md).
- **HB-7300's single dispatch switch (resolved, 23 Nov 2026).** HB-7300 has every IC-7300 CI-V
  entry run through one switch at `0x201114c8`. The switch exists but is not on the CI-V path;
  the lookup at `0x2000b03c` and the handler rows are the dispatch, as this page says (H7,
  above). The switch's own purpose is open.
- **IC-7610 sub-command length byte (resolved).** Always 0 on the 7610; its lookup, like the
  IC-7300's, ignores the byte and matches one. Only the IC-9700 and IC-705 use it.
- **IC-7610 1.30 (resolved).** Earlier versions of this page had not read it; the table is
  above.
- **The `F0` branch (resolved).** Earlier versions called it unexplained. It drops the frame
  without a reply on all four radios.
- **Length fields "decoded only on the IC-7300" (superseded).** They are now decoded for every
  radio and release held, and their positions differ (table above).

## Evidence

| Claim | Source | Confidence |
|---|---|---|
| IC-7300 dispatch chain, table addresses (1.42), handler row layout, reply build order, pump, two channels | icom-emu `sdk/api/serial-civ.md`; `notes/kernel-rtos.md:177-185`, `:366-405` (jeskko; line numbers at icom-emu `6112eed`, corrected at audit, 23 Nov 2026) | confirmed (static + emulator) |
| `0x201114c8` is a 144-case switch off the CI-V path; three 100-byte copies per port; frames of 10–140 bytes answered `FA` | IC-7300 session test results, 23 Nov 2026, H7 | confirmed (static, emulator) |
| IC-7300 CI-V USB settings program SCIF1 (`0xe8007800`), which feeds the dispatcher | zarthur `research/civ-diagnostic-transport.md` (commit `2a29126`) | reported (zarthur), static |
| IC-7300 SCIF1 is the unlinked USB CI-V channel: receive and reply path, UDBSY/IRQ4 hold-off, transceive only when unlinked, nothing while RTTY Decode is selected (1.42) | icom-emu `notes/kernel-rtos.md:609-634` (commit `128e004`); first traced by zarthur, above | confirmed (static, 1.42); confirmed (emulator) |
| IC-7300 table addresses and slots, 1.11–1.41 | table read of the ten decoded bodies (Icom Docs session, 22 Nov 2026) | confirmed (static) |
| IC-9700 dispatch and table addresses, 31 releases; handler changes per release; E/J offsets | icom-emu `machines/ic9700/notes/firmware-versions-diff.md` §3, §5, §6; IC-9700 session handover, 22 Nov 2026 (relayed message) | confirmed (static) |
| IC-9700 E1.50 function start `0x2000fa58`, bound `cmp` at `0x2000faac` | instruction read of E1.50 (this page) | confirmed (static) |
| IC-9700 four mailbox sources, poller, source byte, SCIF2/SCIF0 drivers, busy inputs, `27 11` source and speed checks | icom-emu `machines/ic9700/notes/bring-up.md`, gate 26; IC-9700 session test results, 22 Nov 2026, claim 15 | confirmed (static + emulator) |
| IC-9700 source 2 as LAN; SCIF1/SCIF5 as USB (B)/[DATA] | the same gate | superseded |
| IC-9700 sources 1 and 2 (LAN task with echo; [DATA] on SCIF5 when DATA Function is CI-V); service order; SCIF1 = USB (B); escape sites | icom-emu `machines/ic9700/notes/firmware/04-civ.md` §1–§4, verifier (commit `97d124a`); `firmware/README.md` §2.1 | confirmed (static) |
| SCIF receive interrupt owed when RIE comes on with a byte waiting; the [REMOTE] driver's re-initialisation | icom-emu `hw/rza1/scif.c` (commit `f61f4cf`); `machines/ic9700/notes/bring-up.md` gate 29 (commit `d16c653`) | confirmed (emulator); the chip's rule per the RZ/A1H manual as the commit states it |
| IC-705 table addresses (24 releases), lookup starts, handler-table offset | table and literal-pool read of the 24 decoded mains (this page) | confirmed (static) |
| IC-705 mailbox dispatch, transmit path, PTT bit `0x8000` (J1.40) | BI1BIF `docs/IC705_VFO_SPLIT.md:24-30` (dispatch), `docs/IC705_RX_AUDIO.md:199` (request word `0x8000`); `machines/ic705/notes/bring-up.md:319-321`; IC-705 session handover, 22 Nov 2026, §4 | confirmed (BI1BIF replay) |
| IC-705 SCIF4 receive routing: `F1` to the module handlers, `EE` re-sent, others to `0x20388b62` (E1.40) | IC-705 session test results, 22 Nov 2026, claims 1 and 2 | confirmed (static) |
| IC-705 USB receive path: PIPE1/D0FIFO, CDC packet `0x20403424`, `0x2010f6c8`, ring `0x203899ec`, assembler `0x20029ea0`, dispatcher entry `0x2001b648` (E1.40; `0x2001b688`, as first noted, is an instruction inside it, per [../../ic705/civ.md](../../ic705/civ.md)) | icom-emu `machines/ic705/notes/bring-up.md` ("CI-V over USB"), commit `e3b8028`; CI-V checks through it, `machines/ic705/tools/civ_check.py`, 21/21 (commit `0f011a8`) | confirmed (emulator) |
| IC-7610 table addresses (1.30, 1.44, 1.45), lookup starts, `29` prefix handling and bit 9 | [../../ic7610/civ-commands.md](../../ic7610/civ-commands.md) ("The `29` prefix", "Where the tables are"); `tools/civ_tables.py` | confirmed (static) |
| IC-7610 bit 4 = [USB 2] permission, bit 3 on all but `1A 0B` | [../../ic7610/civ-commands.md](../../ic7610/civ-commands.md) (flags legend); Icom, *IC-7610 I/Q Output Reference Guide* A7380-10EX (2018), p. 8 | confirmed |
| `FE` fallback row; sub-command length used by 9700/705 only; `F0` and above dropped | [../../ic7300/civ-commands.md](../../ic7300/civ-commands.md), [../../ic9700/civ-commands.md](../../ic9700/civ-commands.md), [../../ic705/civ-commands.md](../../ic705/civ-commands.md), [../../ic7610/civ-commands.md](../../ic7610/civ-commands.md) (notes); lookups at `0x2000b03c` (7300 1.42), `0x2000fa58` (9700 E1.50), `0x2001b648` (705 E1.40), `0x2000e924` (7610 1.45) | confirmed (static) |
| Length-field positions per radio and release | `tools/civ_tables.py` (header, "Decoding the flags word"), reading the lookups' `ubfx` instructions | confirmed (static) |
| Message-queue switch addresses, case counts, enqueue helpers | internal reverse-engineering notes | confirmed (static); role inferred |
| IC-9700 frame builder and escape encoder at `0x2005c9c4`/`0x2005ca04` | `CIV-reference.md` §2 | superseded: updater code per `firmware/11-storage-update.md` §6, `12-front-usb-io.md` §2 |
| Permission-bit pattern | flags of all four handler tables (this page) | confirmed pattern; meaning inferred |
| RTX in all four products | IC-7300 Full Manual, 2021 edition; IC-9700 Instruction Manual (Basic); IC-705 Basic Manual; IC-7610 Basic Manual (each PDF page 2) | confirmed |

Credits: the IC-7300 CI-V engine (dispatch chain, tables, reply staging, the send pump) was
traced by jeskko (icom-emu, MIT). The IC-9700 cross-version table is the 9700 Emulator
session's. The message-queue switch and the 9700 frame builder are GM4BRI's CIV-reference
work. The IC-705 mailbox and transmit path are BI1BIF's; its USB receive path is the 705
Emulator session's (icom-emu, MIT). SQ6EMM first described the table as a
command-to-handler map (MIT). The IC-705, IC-7610 and remaining IC-7300 table locations were
read for this page. The test of HB-7300's dispatch and buffer claims is the 7300 Emulator
session's; the IC-7300 USB transport map is zarthur's (`ic-7300_firmware`, MIT), and its
confirmation in 1.42 and on the emulator is the 7300 Emulator session's.
